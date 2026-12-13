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

"""Complexity routing - single source for complexity → model.

Single axis: task complexity levels (trivial/standard/complex/critical)
map directly onto models. There are no separate "small/medium/large"
tiers - that parallel vocabulary is deleted. Every caller
(`agents/implementation`, `agents/planner`, `core/harness`,
`profiles/router`) imports from here.
"""

from __future__ import annotations

from typing import Any

from berg_agents.config.settings import get_settings

COMPLEXITY_LEVELS = ["trivial", "standard", "complex", "critical"]
DEFAULT_COMPLEXITY = "standard"
#: How a tier's pool is ordered when ``model_routing.pick`` names nothing:
#: the config's own list, head first. ``"cheapest"`` is the alternative,
#: and which one a project uses is its configuration to set.
DEFAULT_PICK = "head"


def model_for_complexity(
    complexity: str, cfg: dict[str, Any] | None = None
) -> str | None:
    """Return the first model id declared for a complexity level.

    Reads ``model_routing.models`` from config; each level carries
    its own ``models`` list plus ``max_tokens``.

    :param complexity: Complexity level (e.g. ``"standard"``).
    :param cfg: Optional plain configuration dictionary.

    :return: First model id of the level, or None when unknown/empty.
    """
    if cfg is None:
        cfg = get_settings().model_dump()
    level = (complexity or DEFAULT_COMPLEXITY).strip().lower()
    if level not in COMPLEXITY_LEVELS:
        level = DEFAULT_COMPLEXITY
    models = _level_models(cfg, level)
    return str(models[0]) if models else None


def price_context_for(cfg: dict[str, Any]) -> dict[str, dict[str, str]]:
    """The per-model price overrides your config declares, as a context.

    An override lives where the config already puts per-model settings -
    ``providers.<name>.models.<id>.options`` - because that is the merge
    the registry already performs, not a second place to configure the
    same thing. The keys are the names ``genai_prices`` resolves: its
    price *variants* are matched on context values, so a model with free
    usage or a non-standard rate is a variant of that model's data rather
    than a berg invention. The value is the context mapping itself, as a
    JSON object in the config, with primitive values only.

    :param cfg: Plain configuration dictionary.
    :return: ``{model_id: context mapping}`` for every model whose
        override is an object. A non-object value is skipped (the price
        then falls back to the model's standard variant).
    """
    blocks = (cfg.get("providers") or {}) if isinstance(cfg, dict) else {}
    out: dict[str, dict[str, str]] = {}
    for block in blocks.values():
        models = (block or {}).get("models") or {}
        for model_id, entry in models.items():
            options = (entry or {}).get("options") or {}
            context = options.get("price_context")
            if isinstance(context, dict):
                out[str(model_id)] = {
                    str(key): str(value) for key, value in context.items()
                }
    return out


def _unit_price(
    model_id: str,
    provider: str,
    base_url: str | None,
    context: dict[str, dict[str, str]],
) -> Any:
    """One input token's price for a model, or None when unknown.

    Read from ``genai_prices``, the same snapshot pydantic-ai uses for its
    own cost accounting - never a copy of the data in this file. A model
    the snapshot does not know prices at None, which is a fact to rank on
    rather than an error to raise: the caller keeps config order among the
    unknowns.

    :param model_id: Model id as declared in the config.
    :param provider: The provider block that owns it.
    :param base_url: The provider's endpoint, a sharper lookup key.
    :param context: The config's per-model price overrides.
    :return: The input price, or None when it cannot be resolved.
    """
    try:
        from genai_prices.data_snapshot import get_snapshot
        from genai_prices.types import Usage

        snapshot = get_snapshot()
        variants = (context or {}).get(model_id)
        for kwargs in (
            {"provider_api_url": base_url},
            {"provider_id": provider},
            {},
        ):
            try:
                prov, info = snapshot.find_provider_model(
                    model_id,
                    None,
                    kwargs.get("provider_id"),
                    kwargs.get("provider_api_url"),
                )
            except LookupError:
                continue
            try:
                return info.calc_price(
                    Usage(input_tokens=1), prov, price_context=variants
                ).input_price
            except Exception:  # ruff: ignore[catch-exception-or-base-exception] - unpriced model
                return None
        return None
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - no snapshot, no price
        return None


def model_from_pool(
    complexity: str, cfg: dict[str, Any] | None = None
) -> str | None:
    """The model a complexity tier runs on, ordered the way you configured.

    ``model_routing.pick`` decides it, and the default is the head of the
    tier's own list - your order, read from bergagents.jsonc, with no
    second copy of it in this file. ``"cheapest"`` reorders the same pool
    by unit price from ``genai_prices``, using the overrides your config
    declares; a model the snapshot has no price for keeps its place
    rather than being dropped, because an unpriced model is a fact about
    the data and not a reason to refuse the tier.

    :param complexity: Complexity level, e.g. ``"standard"``.
    :param cfg: Optional config dict override.
    :return: The chosen model id, or None when the tier is unknown.
    """
    if cfg is None:
        cfg = get_settings().model_dump()
    level = (complexity or DEFAULT_COMPLEXITY).strip().lower()
    if level not in COMPLEXITY_LEVELS:
        level = DEFAULT_COMPLEXITY
    models = _level_models(cfg, level)
    if not models:
        return None
    pick = (
        str((cfg.get("model_routing") or {}).get("pick") or DEFAULT_PICK)
        .strip()
        .lower()
    )
    if pick != "cheapest":
        return str(models[0])

    from berg_agents.providers.registry import list_models

    owners = {
        str(entry.get("model") or ""): (
            str(entry.get("provider") or ""),
            entry.get("base_url"),
        )
        for entry in list_models(cfg)
    }
    context = price_context_for(cfg)
    priced: list[tuple[Any, int, str]] = []
    # Models the snapshot has no price for, in config order. They compete:
    # dropping them once anything is priced would let a cheap model displace
    # the tier's head, which is the configured ordering - and a model the
    # snapshot cannot price is a fact about the data, not a reason to skip it.
    unpriced: list[str] = []
    for index, model in enumerate(models):
        provider, base_url = owners.get(model, ("", None))
        price = _unit_price(model, provider, base_url, context)
        if price is None:
            unpriced.append(str(model))
        else:
            priced.append((price, index, str(model)))
    if not priced:
        # Nothing is priced: the config's own order is the only rule there is.
        return str(models[0])
    # Stable: a tie keeps the config's order, and the unpriced models stay
    # behind the priced ones in their own order.
    priced.sort(key=lambda row: (row[0], row[1]))
    for _, _, model in priced:
        if model in models:
            return model
    return str(models[0])


def _level_models(cfg: dict[str, Any], level: str) -> list[str]:
    """The models one complexity level declares, in order.

    :param cfg: Plain configuration dictionary.
    :param level: Complexity level name.

    :return: The level's model ids in declaration order, best first.
    """
    return [
        str(model)
        for model in (
            ((cfg.get("model_routing") or {}).get("models") or {}).get(level)
            or {}
        ).get("models")
        or []
    ]


def failover_chain(
    model_id: str | None, cfg: dict[str, Any] | None = None
) -> list[str]:
    """The models to try for a run, in order, starting from its own.

    A tier's declared order is the failover order: the first entry is the
    preference and the rest are the fallbacks, which is the only ordering
    berg already maintains. A model that appears in no tier — a one-off the
    caller named explicitly — has no fallback, so its chain is itself alone.

    :param model_id: The model the run would use first.
    :param cfg: Optional plain configuration dictionary.

    :return: Models to try in order, first being ``model_id`` when it is set.
    """
    if cfg is None:
        cfg = get_settings().model_dump()
    if not model_id:
        return []
    for level in COMPLEXITY_LEVELS:
        models = _level_models(cfg, level)
        if model_id in models:
            return models[models.index(model_id) :]
    return [model_id]
