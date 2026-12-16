# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
#
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.

"""Config-driven provider/model registry.

This module is the *single* source of truth for turning a model id into
a dictionary of chat-model constructor kwargs.  There are **no**
hardcoded provider names here: every provider (Ollama, Omniroute, vLLM,
LM Studio, ...) is just an entry in the ``providers`` block of
``.berg-agents/bergagents.jsonc``::

    "providers": {
      "ollama": {
        "name": "ollama(Local)",
        "options": {
          "baseURL": "{env:OLLAMA_BASE_URL}"
        },
        "models": {
          "qwen3.5:9b": {},
          "mistral:latest": {}
        }
      },
      "omniroute": {
        "options": {
          "baseURL": "http://localhost:20128/v1",
          "apiKey": "{env:OMNIROUTE_API_KEY}"
        },
        "models": {"auto": {}, "best-free": {}}
      }
    }

Resolution rules (the "pure constructor" pattern):

* The provider is derived **from the model id** - never from a global flag.
* A provider's ``options`` map 1:1 onto chat-model constructor kwargs
  (``baseURL`` → ``base_url``, ``apiKey`` → ``api_key``; unknown keys pass
  through verbatim).  Per-model entries may override individual options.
* Missing values become safe defaults (``api_key`` defaults to ``""`` so
  OpenAI-compatible backends that ignore keys keep working).
* ``{env:VAR}`` placeholders in string values are expanded from the
  environment at resolution time.

All call sites (:func:`berg_agents.main.`, the web server, the
dynamic-model middleware) go through :func:`resolve_model`.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any

from berg_agents.config.paths import project_root

logger = logging.getLogger(__name__)

__all__ = [
    "first_declared_model",
    "list_models",
    "load_providers",
    "resolve_model"]

#: camelCase JSONC option names -> python constructor kwarg names.
_OPTION_KEY_ALIASES: dict[str, str] = {
    "baseURL": "base_url",
    "apiKey": "api_key"}

#: Matches a whole-string ``{env:VAR}`` / ``${env:VAR}`` placeholder.
_ENV_PATTERN = re.compile(r"\$\{(?:env:)?([A-Za-z_][A-Za-z0-9_]*)}$")

# Note: there is deliberately no default endpoint here. A provider block
# that omits ``baseURL`` - or whose ``${env:VAR}`` placeholder names an
# unset variable, which expands to an empty string before dotenv loads -
# used to be pointed silently at ``https://api.openai.com/v1``. A typo'd
# env var then routed traffic to a paid API instead of failing loudly,
# and the "keyless local endpoint" normalisation downstream never fired
# to clean it up. A missing endpoint is a config error and says so.


def _expand_value(value: Any) -> Any:
    """Recursively expand ``${env:VAR}`` / ``${VAR}`` placeholders in configuration file values.

    A string that is exactly ``${env:VAR}`` or ``${VAR}`` expands to the environment
    variable's value, or ``""`` when unset.  Non-string values and dicts /
    lists are handled recursively. Falls back to `.env` file when the var
    is not yet in the process env (import-time before dotenv loads).

    :param value: Raw config value.
    :return: Value with placeholders expanded.
    """
    if isinstance(value, str):
        match = _ENV_PATTERN.match(value.strip())
        if match:
            var = match.group(1)
            if var in os.environ:
                return os.environ[var]
            # Fallback to .env file before dotenv has loaded (import-time)
            try:
                from dotenv import dotenv_values

                # registry.py is at berg_agents/providers/registry.py -> root is 3 parents up
                root = project_root()
                vals = dotenv_values(root / ".env") or {}
                if vals.get(var) is not None:
                    return vals[var]
            except Exception as e:
                logger = logging.getLogger(__name__)
                logger.warning(
                    "Failed to read .env file for variable expansion: %s", e
                )
            return ""
        return value
    if isinstance(value, dict):
        return {k: _expand_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_value(v) for v in value]
    return value


def _normalize_options(options: dict[str, Any]) -> dict[str, Any]:
    """Map camelCase option keys onto constructor kwargs, pass the rest through.

    :param options: Provider/model option mapping (already env-expanded).
    :return: Normalized keyword arguments for the chat-model constructor.
    """
    normalized: dict[str, Any] = {}
    for key, val in options.items():
        normalized[_OPTION_KEY_ALIASES.get(key, key)] = val
    return normalized


def load_providers(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Load the ``providers`` block from .berg-agents configuration file.

    When *cfg* is ``None`` the global application settings are used.  Every
    active setup declares a ``providers`` block directly; this function
    returns it unchanged.

    :param cfg: Optional plain configuration dictionary.
    :return: Mapping of provider name -> provider block (with ``options``
        and ``models`` sub-mappings).
    """
    if cfg is None:
        from berg_agents.config.settings import get_settings

        cfg = get_settings().model_dump()

    raw = cfg.get("providers") if cfg else None
    if isinstance(raw, dict) and raw:
        return raw

    return {}


def declared_default_model(cfg: dict[str, Any] | None = None) -> str | None:
    """The configured default model, as a provider block declares it.

    ONE helper for every "which model when none was named" question, so
    the answer cannot depend on which entry point asked it. Matches the
    config key and the prefixed spelling the UI shows, since either may be
    the only one a config declares.

    Not the first model in the providers block: that is file order, which
    would answer with whichever provider happens to be filed first.

    :param cfg: Optional plain configuration dictionary.
    :return: The declared model id, or None when no default resolves.
    """
    if cfg is None:
        from berg_agents.config.settings import get_settings

        cfg = get_settings().model_dump()
    # ``default_model`` is the settings field name; ``defaultModel`` in
    # bergagents.jsonc is mirrored to it. Reading the camel spelling
    # directly missed a default set only in ``.env``.
    default = cfg.get("default_model")
    if not isinstance(default, str) or not default.strip():
        return None
    wanted = default.strip()
    for block in load_providers(cfg).values():
        models = block.get("models") if isinstance(block, dict) else None
        if not isinstance(models, dict):
            continue
        for model_id in models:
            if model_id == wanted or model_id.endswith(f"/{wanted}"):
                return model_id
    # A configured default may itself be qualified (``provider:model``).
    # Keep the spelling: resolve_model then selects that provider block
    # explicitly, rather than the first block that declares the bare name.
    if _qualified_match(wanted, load_providers(cfg)) is not None:
        return wanted
    return None


def resolve_default_model(
    provider: str = "", cfg: dict[str, Any] | None = None
) -> dict[str, str]:
    """The model an unnamed run resolves to, and its provider.

    Boot default and per-turn default both call this, so they cannot
    answer differently. Order: the configured default when it names a
    declared model (the provider follows it); otherwise the first model
    under the acting provider's block, never file order; otherwise the
    first declared model, warned about.

    :param provider: The acting provider's name; settings decides when
        omitted.
    :param cfg: Optional config dict override.
    :return: ``{"model": ..., "provider": ...}``.
    """
    acting_cfg = cfg
    if acting_cfg is None:
        from berg_agents.config.settings import get_settings

        acting_cfg = get_settings().model_dump()
    acting = provider or str(acting_cfg.get("provider") or "")
    asked = declared_default_model(acting_cfg)
    if asked:
        try:
            resolved = resolve_model(asked, acting_cfg)
            return {
                "model": str(resolved.get("model") or ""),
                "provider": str(resolved.get("_provider") or acting)}
        except KeyError:
            # Loud, not fatal: a run must still start, and an undeclared
            # default is a config typo rather than a broken install.
            logger.warning(
                "default_model %r is not declared in any provider block; "
                "using the first model under %r",
                asked,
                acting or "(no acting provider)",
            )
    if not asked and str(acting_cfg.get("default_model") or ""):
        # A default is set but resolves to no declared model - a typo, or
        # a name removed from the providers block. Saying so is the point:
        # a run starting on something else must say which something.
        logger.warning(
            "default_model %r is set but resolves to no declared model; "
            "using the first model under %r.",
            str(acting_cfg.get("default_model") or "").strip(),
            acting or "(no acting provider)",
        )
    elif not asked:
        logger.warning(
            "No default_model is configured; using the first model "
            "declared under %r. Set 'defaultModel' in "
            ".berg-agents/bergagents.jsonc so an unnamed run does not "
            "depend on provider choice.",
            acting or "(no acting provider)",
        )
    block = load_providers(acting_cfg).get(acting) if acting else None
    models = block.get("models") if isinstance(block, dict) else None
    if isinstance(models, dict) and models:
        return {"model": str(next(iter(models))), "provider": acting}
    # Nothing usable under the acting provider. Warn, then fall back to file
    # order so a run still starts: a missing default must be visible, not
    # fatal.
    fallback = str(first_declared_model(acting_cfg) or "")
    logger.warning(
        "No default_model is configured and provider %r declares no "
        "model; falling back to the first declared model (%s). Set "
        "'defaultModel' in .berg-agents/bergagents.jsonc so an unnamed "
        "run does not depend on provider choice.",
        acting or "(no acting provider)",
        fallback or "(none configured at all)",
    )
    return {"model": fallback, "provider": ""}


def first_declared_model(cfg: dict[str, Any] | None = None) -> str | None:
    """The first model id any provider declares, or None when none do.

    Last resort only: providers are iterated in config-file order, so a
    setup that lists a large model first gets the large model. Prefer
    :func:`resolve_default_model`, which never answers by file order.

    :param cfg: Optional plain configuration dictionary.
    :return: Model id as the config declares it, or None.
    """
    for block in load_providers(cfg).values():
        models = block.get("models") if isinstance(block, dict) else None
        if isinstance(models, dict) and models:
            return str(next(iter(models)))
    return None


def _iter_model_kwargs(
    providers: dict[str, Any],
) -> dict[tuple[str, str], dict[str, Any]]:
    """Build ``(provider_name, model_id) -> resolved kwargs`` for every model.

    Merges provider-level ``options`` with per-model overrides and applies
    the one safe default (``api_key=""``). There is no endpoint default:
    a missing ``baseURL`` stays missing, see the module-level note.

    :param providers: Raw providers block.
    :return: Mapping of ``(provider, model_id)`` to constructor kwargs
        (without ``model`` / ``model_provider`` themselves).
    """
    resolved: dict[tuple[str, str], dict[str, Any]] = {}
    for pname, block in providers.items():
        if not isinstance(block, dict):
            continue
        provider_options = _normalize_options(
            _expand_value(block.get("options", {}))
        )
        models = block.get("models", {})
        if not isinstance(models, dict):
            continue
        for model_id, entry in models.items():
            kwargs = dict(provider_options)
            if isinstance(entry, dict):
                kwargs.update(
                    _normalize_options(_expand_value(entry.get("options", {})))
                )
                #: Allow an explicit per-model display/base override key.
                if entry.get("name"):
                    kwargs["_display_name"] = entry["name"]
            # An empty base_url is left empty on purpose: it is what a
            # missing ``${env:VAR}`` produces (before dotenv loads) and
            # what an omitted ``baseURL`` produces, and both are config
            # errors. The model builder raises on an empty endpoint, so
            # the misconfiguration surfaces at the run that needs it
            # instead of quietly reaching a paid default.
            kwargs.setdefault("api_key", "")
            resolved[pname, model_id] = kwargs
    return resolved


def _is_prefixed(provider: str, model_id: str, asked: str) -> bool:
    """Whether *asked* is this provider's prefixed spelling of *model_id*.

    Two spellings of one model exist in practice, and both have to work:

    * the key as the config writes it (``gemma-4-31b-it``, or a key that
      already carries its prefix like ``logfare/auto``), and
    * ``provider/model`` - the spelling the UI shows a user, in the header
      as ``provider (model)`` and in the model picker.

    Matching only the config's own key made the second fail whenever the
    key happened to be bare: ``logfare/auto`` resolved because that is
    literally its key, while ``logfare/gemma-4-31b-it`` did not, because
    its key is bare. So whether a user's spelling worked depended on how
    the config was typed rather than on what they meant - and a spec
    written from the UI's own display failed with "not declared in any
    provider block".

    :param provider: The provider block being considered.
    :param model_id: The key as the config declares it.
    :param asked: The id the caller resolved.
    :return: True when *asked* is the prefixed spelling of this model.
    """
    return asked == f"{provider}/{model_id}"


def _qualified_match(
    model_id: str, providers: dict[str, Any]
) -> tuple[str, str] | None:
    """Resolve a ``provider:model`` id against the configured provider block.

    The prefix is only a provider when it is one the config declares, and
    the remainder must be an exact model key under that provider. A model
    id that itself contains colons (``bonsai-2:9b``) never reaches here
    while it matches a declared key exactly; splitting is the fallback,
    on the FIRST colon only, never a guess from a bare suffix.
    """
    prefix, _, remainder = model_id.partition(":")
    block = providers.get(prefix)
    if not isinstance(block, dict):
        return None
    models = block.get("models")
    if isinstance(models, dict) and remainder in models:
        return (prefix, remainder)
    return None


def _find_declared(
    model_id: str, providers: dict[str, Any], table: dict[tuple[str, str], Any]
) -> tuple[str, str, dict[str, Any]] | None:
    """Find one declared entry for *model_id*, bare match first.

    Bare ids keep their existing behaviour (first declaration wins), then
    the UI's ``provider/model`` spelling, then the config-driven
    ``provider:model`` spelling. Both qualified forms select ONE provider
    block explicitly; no suffix guessing across providers.
    """
    for (pname, mid), kwargs in table.items():
        if mid == model_id:
            return (pname, mid, kwargs)
    for (pname, mid), kwargs in table.items():
        if _is_prefixed(pname, mid, model_id):
            return (pname, mid, kwargs)
    qualified = _qualified_match(model_id, providers)
    if qualified is not None:
        kwargs = table.get(qualified)
        if kwargs is not None:
            return (*qualified, kwargs)
    return None


def resolve_model(
    model_id: str | None, cfg: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Resolve a model id into concrete chat-model constructor kwargs.

    Every OpenAI-compatible backend speaks the same wire protocol, so the
    resolved ``model_provider`` is always ``"openai"`` - the provider block
    only supplies connection options (base_url, api_key, timeouts, ...).

    Both a bare declared id (``"qwen3.5:9b"``) and a config-qualified
    ``"provider:model"`` id are accepted. The bare match wins; only when
    none exists is the first colon treated as a provider separator, and
    only when that provider declares the remainder as an exact model key.

    :param model_id: Model id as declared, or ``provider:model``. When
        ``None`` (or empty), the first declared model is used as the default.
    :param cfg: Optional config dict override (defaults to app settings).
    :return: Flat kwargs ready for a chat-model constructor.
    :raises KeyError: If *model_id* is not declared in any provider block.
    """
    providers = load_providers(cfg)
    table = _iter_model_kwargs(providers)

    if model_id:
        found = _find_declared(model_id, providers, table)
        if found is not None:
            pname, mid, kwargs = found
            display = kwargs.pop("_display_name", None)
            return {
                "model": mid,
                "model_provider": "openai",
                "_provider": pname,
                "_display_name": display or f"{pname}: {mid}",
                **kwargs}
        known = ", ".join(sorted({mid for _, mid in table}))
        raise KeyError(
            f"Model '{model_id}' is not declared in any provider block. "
            f"Known models: {known}. Add it to 'providers' in "
            ".berg-agents/bergagents.jsonc."
        )

    # No explicit id -> the shared default rule, so this and the boot
    # default and a turn default answer alike.
    chosen = resolve_default_model(cfg=cfg)["model"]
    if chosen:
        found = _find_declared(chosen, providers, table)
        if found is not None:
            pname, mid, kwargs = found
            display = kwargs.pop("_display_name", None)
            return {
                "model": mid,
                "model_provider": "openai",
                "_provider": pname,
                "_display_name": display or f"{pname}: {mid}",
                **kwargs}
    # Nothing configured at all: file order, after the warning above.
    for (pname, mid), kwargs in table.items():
        display = kwargs.pop("_display_name", None)
        return {
            "model": mid,
            "model_provider": "openai",
            "_provider": pname,
            "_display_name": display or f"{pname}: {mid}",
            **kwargs}
    raise KeyError(
        "No models configured. Declare a 'providers' block with at least "
        "one model in .berg-agents/bergagents.jsonc."
    )


def provider_for_model(
    model_id: str | None, cfg: dict[str, Any] | None = None
) -> str:
    """Which provider block in the config declares *model_id*.

    The config is the authority on which provider owns which model, so
    attribution is READ from it rather than remembered or derived from a
    process-global "active provider" string. A stale global row is how a
    run on a model declared under ``nvidia`` came back reported as
    ``ollama``: the pair disagreed, and the header showed nothing at all
    because no (provider, model) matched.

    :param model_id: Model id as declared under a provider's ``models``
        map, or None/"" for the configured default.
    :param cfg: Optional config dict override.
    :return: The owning provider's name, or the acting default when the
        model is declared nowhere - a caller must always get an answer,
        and an undeclared id is the one case with no owner to name.
    """
    asked = str(model_id or "")
    if not asked:
        # An empty ask is "the one I picked nothing for", and the answer
        # to that comes from the one rule for an unnamed run - the same
        # one the app's boot default and every chat turn use. Reading
        # the first declared model here made an unnamed run land on
        # whatever block happened to be filed first.
        asked = str(resolve_default_model(cfg=cfg)["model"] or "")
    if not asked:
        asked = str(first_declared_model(cfg) or "")
    # The same lookup as `resolve_model`: bare id first, then the UI's
    # `provider/model` spelling, then a config-qualified `provider:model`
    # id. A bare-suffix test misattributed a qualified id to whichever
    # provider the global setting named, which is what this prevents.
    providers = load_providers(cfg)
    found = _find_declared(asked, providers, _iter_model_kwargs(providers))
    if found is not None:
        return found[0]
    # Undeclared: the configured provider, and nothing invented. An empty
    # answer is honest - a provider nobody declared is better than a name
    # this file made up, which is how a paid block came back as local.
    if cfg is None:
        from berg_agents.config.settings import get_settings

        cfg = get_settings().model_dump()
    return str(cfg.get("provider") or "")


def list_models(cfg: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """List every declared model for UI selectors.

    :param cfg: Optional config dict override.
    :return: List of ``{"provider", "model", "base_url", "display_name"}``
            dicts in declaration order.
    """
    providers = load_providers(cfg)
    models: list[dict[str, Any]] = []
    for (pname, mid), kwargs in _iter_model_kwargs(providers).items():
        display = kwargs.pop("_display_name", None)
        models.append({
            "provider": pname,
            "model": mid,
            "base_url": kwargs.get("base_url"),
            "display_name": display or f"{pname}: {mid}",
            # Per-model options, carried through so a caller can read a
            # model's own settings - a price override among them - without
            # re-deriving the merge. This is the same
            # ``options`` map the config already documents as the
            # per-model override, not a second place to configure.
            "options": kwargs})
    return models
