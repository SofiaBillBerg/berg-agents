# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture. The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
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

"""Provider listing and selection endpoints.

Extracted from ``create_router`` — one concern per module. The active
provider/model pair lives on the injected ``SessionManager``.
"""

from __future__ import annotations

from typing import Any

from berg_agents.ui.schemas import (
    ActiveProvider,
    DelegateModel,
    ModelTier,
    ProviderInfo,
    ProviderListResponse,
    ResolvedModel,
    SpecialistModels,
    TierListResponse,
)
from berg_agents.ui.selection import write_selection
from berg_agents.ui.sessions import SessionManager
from fastapi import APIRouter


def register_provider_routes(
    router: APIRouter, sessions: SessionManager, providers: list[dict[str, Any]]
) -> None:
    """Register provider listing and selection endpoints.

    :param router: Router to attach endpoints to.
    :param sessions: Session store holding the active selection.
    :param providers: Configured provider/model pairs.
    """

    @router.get("/api/providers")
    async def list_providers() -> ProviderListResponse:
        """List all configured provider/model pairs, as of THIS request.

        Read fresh per request rather than from the list ``create_app`` built at
        startup, so a config edit — a new model, a renamed tag — is visible
        without a restart. The active pair stays on the session (that is state);
        the catalog is configuration.

        :return: Provider list response.
        """
        from berg_agents.config.settings import Settings
        from berg_agents.providers.registry import list_models

        # ``Settings()``, not ``get_settings()``: get_settings is @lru_cache, so
        # it hands back the same object forever. Constructing fresh is what
        # makes the edit visible without a restart.
        settings = Settings()
        # An explicit ``provider_list`` override still wins, exactly as
        # ``create_app`` resolves it — one rule, not two.
        if settings.provider_list:
            pairs = [
                # `name`, not `provider`: ProviderInfo's field is `name`.
                {"name": item.get("name", ""), "model": item.get("model", "")}
                for item in settings.provider_list
            ]
        else:
            # list_models reports `provider`, so it is mapped to `name` here —
            # the same mapping create_app does, so one rule not two.
            pairs = [
                {"name": m["provider"], "model": m["model"]}
                for m in list_models(settings.model_dump())
            ]

        return ProviderListResponse(
            providers=[ProviderInfo(**item) for item in pairs]
        )

    @router.get("/api/tiers")
    async def list_tiers() -> TierListResponse:
        """List the routing tiers and the models each offers, best first.

        Read from configuration, as ``/api/providers`` is: a tier list is edited
        in ``bergagents.jsonc`` and should be visible without a restart. This is
        what makes tier routing steerable from the UI rather than something only
        the config file decides — a delegated sub-agent resolves its model from
        these lists, and until now nothing surfaced which one it would get.

        :return: The tiers, in the order configuration declares them.
        """
        from berg_agents.config.settings import Settings

        settings = Settings()
        routing = settings.model_routing or {}
        tiers = [
            ModelTier(
                name=str(tier),
                models=[str(model) for model in (cfg or {}).get("models", [])],
            )
            for tier, cfg in routing.get("models", {}).items()
        ]
        return TierListResponse(tiers=tiers)

    @router.get("/api/providers/active")
    async def get_active_provider() -> ActiveProvider:
        """Get the currently active provider/model pair.

        :return: Active provider response.
        """
        return ActiveProvider(
            provider=sessions.active_provider, model=sessions.active_model
        )

    @router.get("/api/providers/resolve")
    async def resolve_provider_model(model: str = "") -> ResolvedModel:
        """Resolve a model id to the endpoint that serves it.

        The orchestrator agent runs on the TypeScript side of the language
        boundary, so it has to build its own model object — and building one
        needs to know which endpoint and which wire. That knowledge already
        lives here, in ``providers`` in ``bergagents.jsonc`` and the resolver
        every Python agent uses, so this endpoint answers with it rather than
        letting a second implementation of the rule grow on the other side of
        the boundary. ``/api/providers`` lists pairs without endpoints, which
        is not enough to build anything.

        Empty ``model`` resolves the configured default, exactly as
        :func:`berg_agents.providers.registry.resolve_model` does — one rule
        for "the one I picked" and "the default".

        TRUST BOUNDARY, deliberately: ``api_key`` travels in this response. The
        caller is berg's own front-end server, on loopback, in the same trust
        domain as the environment the key came from — the same domain the
        Python agents themselves run in. This is an internal berg-to-berg
        call, not a public surface.

        :param model: Model id as declared under a provider's ``models`` map,
            or empty for the configured default.
        :return: The resolved endpoint and wire.
        :raises HTTPException: 404 when the model is not declared anywhere.
        """
        from berg_agents.providers.registry import resolve_model
        from fastapi import HTTPException

        try:
            resolved = resolve_model(model or None)
        except KeyError as exc:
            # The resolver's message already names the known models and where
            # to add a missing one, so it is passed through rather than
            # paraphrased into something vaguer.
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        raw_key = resolved.get("api_key", "") or ""
        raw_timeout = resolved.get("timeout")
        return ResolvedModel(
            model=str(resolved.get("model", "")),
            provider=str(resolved.get("_provider", "")),
            api=str(resolved.get("api", "") or ""),
            base_url=str(resolved.get("base_url", "")),
            # Normalized exactly as ``resolve_model_instance`` normalizes it:
            # a placeholder empty string is not a credential, and sending one
            # as a bearer yields opaque 401s instead of clean keyless behaviour.
            api_key=(
                raw_key.strip().strip("'\"").strip()
                if isinstance(raw_key, str)
                else str(raw_key)
            ),
            # Milliseconds, as declared — the conversion to whatever the
            # caller's HTTP stack wants is that caller's business, and the
            # declaration is unit-free only if everyone agrees on the unit.
            timeout_ms=(
                int(raw_timeout)
                if isinstance(raw_timeout, (int, float))
                and not isinstance(raw_timeout, bool)
                and raw_timeout > 0
                else None
            ),
        )

    @router.post("/api/providers/active")
    async def set_active_provider(selection: ActiveProvider) -> ActiveProvider:
        """Switch the active provider/model pair.

        :param selection: Provider/model to activate.
        :return: The activated provider.
        """
        sessions.active_provider = selection.provider
        sessions.active_model = selection.model
        # Persisted: the choice belongs to the user, not to this process.
        write_selection(model=selection.model)
        return selection

    @router.get("/api/providers/delegate")
    async def get_delegate_model() -> DelegateModel:
        """Read the model delegated sub-agents run on.

        Empty means the tier default from configuration is still in charge, so a
        caller can tell "explicitly set to X" from "not chosen yet".

        :return: The chosen model, or empty when the tier default applies.
        """
        return DelegateModel(model=sessions.delegate_model)

    @router.post("/api/providers/delegate")
    async def set_delegate_model(selection: DelegateModel) -> DelegateModel:
        """Choose the model delegated sub-agents run on.

        An empty string clears the choice, handing the model back to the tier
        default. Cleared rather than rejected, because "not chosen" is a real
        state worth being able to return to.

        :param selection: Model to run delegated sub-agents on.
        :return: The activated model.
        """
        sessions.delegate_model = selection.model.strip()
        return DelegateModel(model=sessions.delegate_model)

    @router.get("/api/providers/specialists")
    async def get_specialist_models() -> SpecialistModels:
        """Read the per-specialist model overrides.

        Absent agents have no choice of their own: the delegation default
        still applies, exactly as before this existed.

        :return: The overrides, keyed by agent name.
        """
        return SpecialistModels(
            models=getattr(sessions, "specialist_models", {}) or {}
        )

    @router.post("/api/providers/specialists")
    async def set_specialist_models(
        selection: SpecialistModels,
    ) -> SpecialistModels:
        """Choose which model each specialist runs on.

        The map replaces wholesale — there is no per-agent endpoint to
        drift from the collection — and every value is stripped, so a
        blank entry clears that specialist back to the default rather
        than pinning it to the empty string.

        :param selection: The full override map, keyed by agent name.
        :return: The overrides now in force.
        """
        sessions.specialist_models = {
            agent.strip(): model.strip()
            for agent, model in (selection.models or {}).items()
            if agent.strip() and model.strip()
        }
        return SpecialistModels(models=sessions.specialist_models)
