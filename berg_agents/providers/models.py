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

"""Shared Pydantic AI ``provider:model`` string resolution.

This module is the single place where a configured model id
becomes the ``provider:model`` string that Pydantic AI
``Agent`` constructors require. Pydantic AI rejects bare
model ids, so every string built here always carries the
``provider:`` prefix taken from the ``providers`` block of
``.berg-agents/bergagents.jsonc`` (e.g. ``"ollama:qwen3.5:9b"``).

Resolution itself is delegated to
:func:`berg_agents.providers.registry.resolve_model`, which
remains the only source of truth for which provider owns a
model id. This module formats the already-resolved ``_provider`` + ``model``
pair into the string form, or builds an explicit
:class:`~pydantic_ai.models.openai.OpenAIChatModel` from the
resolved connection options.

"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from berg_agents.providers.registry import resolve_model
from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

__all__ = [
    "resolve_model_instance",
    "resolve_model_request_settings",
    "resolve_model_string"]


def resolve_model_string(
    model_id: str | None = None, cfg: dict[str, Any] | None = None
) -> str:
    """Resolve a model id into a ``provider:model`` string.

    The provider prefix comes from provider configuration (the
    ``_provider`` key returned by ``resolve_model``), never
    from a global flag, so adding a new OpenAI-compatible
    endpoint needs zero code changes here.

    :param model_id: Model identifier exactly as declared
            under a provider's ``models`` map (for
            example ``"qwen3.5:9b"``). ``None`` (or an
            empty/blank string) selects the first
            declared model as the default.
    :param cfg: Optional plain configuration dictionary
            override. Defaults to the app settings when
            ``None``.

    :return: The Pydantic AI model string in
        ``provider:model`` format, for example
        ``"ollama:qwen3.5:9b"``. Never a bare id.

    :raises TypeError: If *model_id* is neither ``None``
            nor a string, or *cfg* is neither ``None``
            nor a dictionary.
    :raises KeyError: If *model_id* is not declared in any
            provider block, or no models are
            configured at all.
    :raises ValueError: If the registry resolves to an
            empty provider or model name (defensive;
            should be unreachable).

    Example:
        >>> resolve_model_string(
        ...     "qwen3.5:9b",
        ...     {"providers": {"ollama": {"models": {"qwen3.5:9b": {}}}}},
        ... )
        'ollama:qwen3.5:9b'
    """
    # Validate at the boundary so callers get a clear
    # TypeError instead of a confusing KeyError below.
    if model_id is not None and not isinstance(model_id, str):
        raise TypeError(
            f"model_id must be a string or None, got {type(model_id).__name__}."
        )
    if cfg is not None and not isinstance(cfg, dict):
        raise TypeError(
            f"cfg must be a dict or None, got {type(cfg).__name__}."
        )

    # A blank string means "no preference", matching the
    # falsy-means-default contract of resolve_model.
    key = model_id if model_id and model_id.strip() else None

    # Single source of truth: provider ownership of the
    # model id lives in the registry, not here.
    resolved = resolve_model(key, cfg)

    # Populated by resolve_model for every known model;
    # .get keeps this defensive if the contract shifts.
    provider = resolved.get("_provider", "")
    model = resolved.get("model", "")

    # Never emit a bare model id: Pydantic AI requires
    # the provider prefix, so fail loudly instead.
    if not provider or not model:
        raise ValueError(
            "Registry resolved to an empty provider "
            "or model name; refusing to build a bare "
            "model string."
        )
    return f"{provider}:{model}"


def resolve_model_request_settings(
    model_id: str | None = None, cfg: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Build per-model request options for a chat model.

    The registry already normalizes every option declared under a
    provider's ``models`` entry, but :func:`resolve_model_instance` reads
    only the four keys it needs to construct the client. Everything else
    used to be dropped silently — so a model whose chat template must be
    overridden (Mistral/Devstral enforce a strict one) had no way to say
    so from configuration.

    This returns the request-time options as an OpenAI-compatible
    ``extra_body`` payload. Keys are an explicit allowlist: forwarding
    every unknown key would send berg's own configuration
    (``context_window``, ``complexity``, ...) to the provider.

    Supported today:

    ``chat_template``
        Overrides the server's chat template for this model. A value that
        names an existing file is read as a template file (a Jinja
        string is usually too long to inline in JSONC); anything else is
        sent verbatim. This is what llama-server's ``/v1/chat/completions``
        accepts to override the GGUF's embedded template per request.
    ``chat_template_kwargs``
        Passed through unchanged (llama-server renders the template with
        these as the Jinja context).

    :param model_id: Model id as declared under a provider's ``models``.
    :param cfg: Optional configuration dictionary override.
    :return: Options ready to merge into a model-settings ``extra_body``;
        empty when the model declares none of them.
    """
    if model_id is not None and not isinstance(model_id, str):
        raise TypeError(
            f"model_id must be a string or None, got {type(model_id).__name__}."
        )
    if cfg is not None and not isinstance(cfg, dict):
        raise TypeError(
            f"cfg must be a dict or None, got {type(cfg).__name__}."
        )

    key = model_id if model_id and model_id.strip() else None
    resolved = resolve_model(key, cfg)
    extra: dict[str, Any] = {}
    template = resolved.get("chat_template")
    if isinstance(template, str) and template.strip():
        # A path to a template file is the usable spelling: the Jinja
        # source is far too long to paste into JSONC, and a multi-line
        # value in a config file is unreadable.
        candidate = Path(template.strip()).expanduser()
        try:
            extra["chat_template"] = candidate.read_text(encoding="utf-8")
        except OSError:
            extra["chat_template"] = template.strip()
    kwargs = resolved.get("chat_template_kwargs")
    if isinstance(kwargs, dict) and kwargs:
        extra["chat_template_kwargs"] = kwargs
    return extra


def resolve_agent_model(
    model_id: str | None = None, cfg: dict[str, Any] | None = None
) -> tuple[Model, dict[str, Any]]:
    """Resolve a model and its per-model request options together.

    Every agent builder used to call the two resolvers back to back, and
    every one of them repeated the same two lines plus the same comment
    about ``extra_body`` being request payload rather than client
    construction. One call returns both halves, so a builder cannot
    resolve the model and forget the options - or resolve them from two
    different ``model_id`` values by accident.

    :param model_id: Model id as declared under a provider's ``models``
        map, or None/"" for the configured default.
    :param cfg: Plain configuration override; the global settings when
        None.
    :return: ``(model, extra_body)`` - the ready-to-run model and the
        options that ride the request. ``extra_body`` is empty when the
        model declares none.
    """
    return (
        resolve_model_instance(model_id, cfg),
        resolve_model_request_settings(model_id, cfg),
    )


def resolve_model_instance(
    model_id: str | None = None, cfg: dict[str, Any] | None = None
) -> Model:
    """Build an explicit OpenAI-compatible model from configuration files.

    Uses the same resolution as :func:`resolve_model_string`
    (provider ownership from the registry, first declared model
    as the default) but returns a ready-to-run model object
    pointed at the configured ``base_url`` with the configured
    ``api_key`` - no provider-name guessing, no process-env
    lookups, no network calls. Construction is fully offline.

    The concrete class follows the provider block's ``"api"``
    option: ``"anthropic-messages"`` builds a native
    :class:`~pydantic_ai.models.anthropic.AnthropicModel`,
    anything else (or nothing) builds an
    :class:`~pydantic_ai.models.openai.OpenAIChatModel`.

    A provider-level ``"timeout"`` option is honored: declared in
    milliseconds (the AI SDK convention the configuration file follows),
    converted to seconds once here and applied to the HTTP client of
    either flavor. Without it the provider's own default applies.

    :param model_id: Model identifier exactly as declared
            under a provider's ``models`` map.
            ``None`` (or an empty/blank string) selects
            the first declared model as the default.
    :param cfg: Optional plain configuration dictionary
            override. Defaults to the app settings when
            ``None``.

    :return: A ``Model`` bound to the resolved endpoint - an
        ``OpenAIChatModel``, or an ``AnthropicModel`` when the provider
        block says so - suitable for ``Agent(...)`` directly.

    :raises TypeError: If *model_id* is neither ``None``
            nor a string, or *cfg* is neither ``None``
            nor a dictionary.
    :raises KeyError: If *model_id* is not declared in any
            provider block, or no models are
            configured at all.
    :raises ValueError: If the registry resolves to an
            empty model name or base URL (defensive;
            should be unreachable).
    """
    # Same boundary validation as the string form so both
    # entry points fail identically on bad input.
    if model_id is not None and not isinstance(model_id, str):
        raise TypeError(
            f"model_id must be a string or None, got {type(model_id).__name__}."
        )
    if cfg is not None and not isinstance(cfg, dict):
        raise TypeError(
            f"cfg must be a dict or None, got {type(cfg).__name__}."
        )

    # A blank string means "no preference", matching the
    # falsy-means-default contract of resolve_model.
    key = model_id if model_id and model_id.strip() else None

    # The genai-prices snapshot, loaded once at model construction so the
    # one-time cost never lands on the event loop. pydantic-ai's own cost
    # accounting, context-window lookup and usage limits all read it, so
    # loading it here is what makes those work for berg's models too.
    # ruff: ignore[import-private-name] - the loader is pydantic-ai's own
    # public-API gap: it exists so a host can warm the snapshot at model
    # construction, which is exactly what berg does here.
    from pydantic_ai._genai_prices import preload_pricing_data

    preload_pricing_data()

    # Single source of truth, shared with the string form.
    resolved = resolve_model(key, cfg)

    # Populated by resolve_model for every known model;
    # .get keeps this defensive if the contract shifts.
    name = resolved.get("model", "")
    base_url = resolved.get("base_url", "")
    # Normalize "" to None: the registry defaults keyless local endpoints
    # (e.g. Ollama) to "", but OpenAIProvider only applies its documented
    # keyless-local workaround ('api-key-not-set') when api_key is None.
    # An explicit "" skips both that workaround and the OPENAI_API_KEY
    # env fallback and is rejected by the openai SDK at construction.
    # NOTE: Strip surrounding quotes/whitespace first — a configuration value
    # like '' (empty-quoted, e.g. from a placeholder env var) is not a
    # credential; sending it as a bearer yields opaque 401s ("invalid
    # token payload") instead of clean keyless behavior.
    raw_key = resolved.get("api_key", "")
    api_key = (
        raw_key.strip().strip("'\"").strip()
        if isinstance(raw_key, str)
        else raw_key
    ) or None

    # Never build a model without an endpoint: fail loudly
    # instead of letting the provider SDK guess one.
    if not name or not base_url:
        raise ValueError(
            "Registry resolved to an empty model name "
            "or base URL; refusing to build a model "
            "instance."
        )
    # Request timeout from the provider block (``"timeout": 120000``).
    # The configuration file follows the AI SDK convention - milliseconds -
    # while the HTTP clients take seconds, so convert once here, at the
    # only place a model instance is built. Missing or non-positive means
    # "no override": the provider's own default applies, byte-for-byte the
    # previous behavior.
    raw_timeout = resolved.get("timeout")
    timeout_s: float | None = None
    if (
        isinstance(raw_timeout, (int, float))
        and not isinstance(raw_timeout, bool)
        and raw_timeout > 0
    ):
        timeout_s = float(raw_timeout) / 1000.0
    # pydantic-ai's providers take no timeout parameter, but they ship the
    # documented factory for exactly this: `create_async_httpx2_client`'s
    # own docstring says to call it with the timeout you want and pass the
    # result as `http_client`. The factory keeps the defaults worth
    # keeping - SDK-matching connection-pool limits and pydantic-ai's user
    # agent - and the explicit ``connect=`` preserves its 5-second
    # fast-fail default for dead endpoints. ``None`` leaves client creation
    # entirely to the provider, as before.
    http_client = None
    if timeout_s is not None:
        import httpx2
        from pydantic_ai.models import create_async_httpx2_client

        http_client = create_async_httpx2_client(
            timeout=httpx2.Timeout(timeout_s, connect=5)
        )
    # Provider API flavor (per provider block, e.g.
    # ``"api": "anthropic-messages"``). Default is OpenAI
    # Chat Completions. A Messages-style base URL on the
    # default flavor is a configuration error, not something to
    # guess at: the OpenAI SDK would append
    # ``/chat/completions`` to it and produce a 404.
    api = str(resolved.get("api", "") or "").strip().lower()
    if api in {"anthropic-messages", "anthropic"}:
        from pydantic_ai.models.anthropic import AnthropicModel
        from pydantic_ai.providers.anthropic import AnthropicProvider

        # The Anthropic SDK always appends "/v1/messages" itself, so a
        # base URL already carrying that suffix (the full endpoint path,
        # as users naturally paste it) would double up. Strip it.
        root = base_url.rstrip("/")
        for suffix in ("/v1/messages", "/messages"):
            if root.endswith(suffix):
                root = root[: -len(suffix)] or "/"
                break
        model = AnthropicModel(  # type: ignore[return-value]
            name,
            provider=AnthropicProvider(
                base_url=root, api_key=api_key, http_client=http_client
            ),
        )
        from berg_agents.providers.pricing import attach

        attach(model, resolved)
        return model
    if base_url.rstrip("/").endswith("/messages"):
        raise ValueError(
            f"Provider base URL {base_url!r} looks like an Anthropic "
            "Messages endpoint, but the provider block does not declare "
            '"api": "anthropic-messages". Add that option instead of '
            "letting the OpenAI client append /chat/completions to it."
        )
    model = OpenAIChatModel(
        name,
        provider=OpenAIProvider(
            base_url=base_url, api_key=api_key, http_client=http_client
        ),
    )
    from berg_agents.providers.pricing import attach

    attach(model, resolved)
    return model
