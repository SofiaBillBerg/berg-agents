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

"""FastAPI application factory for berg_agents.

Builds the web application around one injected harness: routes in
:mod:`berg_agents.ui.routes`, session state in
:mod:`berg_agents.ui.sessions`, schemas in :mod:`berg_agents.ui.schemas`.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import logging
from pathlib import Path
from typing import Any

from berg_agents.agent_utilities.agent_card import DEFAULT_AGENT
from berg_agents.config.paths import web_dist
from berg_agents.config.settings import get_settings
from berg_agents.core.harness import Harness, shared_harness
from berg_agents.providers.registry import resolve_default_model
from berg_agents.ui.routes import create_router
from berg_agents.ui.sessions import SessionManager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# The ``Peers`` capability's message part, imported before any other berg
# import: a stored message that carries one deserializes through a registry
# that must already know the class, and pydantic-ai caches a serializer built
# before the class existed - so a late import is silently too late. Importing
# ahead of `routes` (which builds serializers) is what makes the class known
# from the first read, not only after one.
from pydantic_ai_harness.peers import PeerMessagePart, read_peer_message  # ruff: ignore[unused-import] - registration, not use

#: The ``Peers`` capability's message part, imported at app construction
#: so it is registered before anything deserializes a stored message.
#: A session that received a peer message holds one, and without the
#: class in the registry pydantic-ai falls back to
#: ``UnknownCapabilityPart`` and warns on every read - which is what the
#: sessions endpoint did for every transcript that had been messaged.

logger = logging.getLogger(__name__)


# Static export of the Next.js webapp: ``bun run next build`` writes
# ``berg_agents/ui/webapp/dist/`` (see ``next.config.mjs`` distDir).
_WEB_DIST = web_dist()


def _plugin_asset_file(folder: str, path: str) -> Path | None:
    """One asset inside a plugin's own folder, or None when it is not there.

    Kept out of the handler so the blocking pathlib work runs on a worker
    thread, and so the containment rule — a client-supplied ``../`` must
    not read outside the plugin's folder — is checked in one place.

    :param folder: The plugin's asset folder, from its manifest.
    :param path: Asset path inside it, as the client asked for it.
    :return: The resolved file, or None when missing or outside.
    """
    root = Path(folder).resolve()
    candidate = (root / path).resolve()
    if candidate.is_file() and root in candidate.parents:
        return candidate
    return None


def _register_plugin_asset_route(app: Any) -> None:
    """Serve each plugin's built UI bundle from the plugin's OWN folder.

    One route, not one static mount: the plugin's registry entry names
    the folder its manifest lives in, and that folder is where the
    manifest says the built bundle sits (``ui.entry``). The host
    therefore knows no plugin's location — a plugin found in a checkout
    directory and a plugin installed as a package are served by the
    same code, and installing a plugin needs no host change.

    A route rather than a mount because mounts are matched in
    registration order: this must be registered before the ``/``
    catch-all, and the registry is only warm after the lifespan runs,
    which is later than any mount could be added.
    """

    async def plugin_asset(plugin_id: str, path: str) -> Any:
        """One file from one plugin's declared asset folder.

        :param plugin_id: Plugin id from the URL.
        :param path: Asset path inside the plugin's folder.
        :return: The file, or 404 when it does not exist.
        """
        from plugin_system import get_plugin_manager

        try:
            manager = get_plugin_manager()
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        entry = manager.registry.get(plugin_id)
        folder = getattr(entry.metadata, "path", None) if entry else None
        if folder is None:
            raise HTTPException(
                status_code=404,
                detail=f"Plugin '{plugin_id}' is not loaded or ships no assets",
            )
        candidate = await asyncio.to_thread(_plugin_asset_file, folder, path)
        if candidate is None:
            raise HTTPException(
                status_code=404,
                detail=f"No asset '{path}' on plugin {plugin_id}",
            )
        return FileResponse(candidate, headers={"Cache-Control": "no-cache"})

    app.add_api_route(
        "/berg-plugins/{plugin_id}/{path:path}",
        plugin_asset,
        methods=["GET"],
        name="berg-plugins",
    )
    logger.info("Plugin UI assets served per plugin at /berg-plugins/<id>/")


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Warm the plugin tool cache, then start the durable turn host.

    Failure-isolated: plugin errors only log, the server always starts.

    Three INDEPENDENT try blocks, not one. Spec-agent registration used
    to sit inside the plugin block's ``try``, so a plugin failure —
    which is what happened while every plugin failed to load — skipped
    it, and no user-installed agent was registered at all. The chat
    endpoint then answered ``KeyError: Unknown agent 'master-agent'``
    for an agent the UI was offering, and the only hint was a
    ``Plugin warmup skipped`` warning that named a different problem.
    A user's own agent must not share a fate with the plugin system.
    """
    try:
        from plugin_system import (
            ensure_plugin_system_ready,
            get_plugin_tools_for,
        )

        await ensure_plugin_system_ready()
        # Report only: the chat role's tool count says the manager came
        # up with plugins loaded. Never raise — the server must start.
        tools = await get_plugin_tools_for("chat")
        logger.info("Plugin tools warmed: %d tools", len(tools))
    except Exception as exc:
        logger.warning("Plugin warmup skipped: %s", exc)

    # Declarative agents (.berg-agents/agents/*.yaml) join the harness
    # registry so /api/agents lists them and /api/agents/active selects
    # them. Failure-isolated by design: a malformed spec is logged and
    # skipped, never allowed to stop the server.
    try:
        from berg_agents.agent_utilities.specs import register_spec_agents

        register_spec_agents(app.state.harness)
    except Exception as exc:
        logger.warning("Spec agent registration skipped: %s", exc)

    # Runtime capability authoring: the chat endpoint needs the live
    # instance to inject store.load_active() into every run, so it is
    # held on app state rather than rebuilt per request.
    try:
        from berg_agents.agents.build import authored_capabilities_dir
        from pydantic_ai_harness.capability_creation import CapabilityCreation

        app.state.authored_capabilities = CapabilityCreation(
            directory=authored_capabilities_dir()
        )
    except Exception as exc:
        logger.warning("Capability authoring skipped: %s", exc)

    # Shared Context seeding: a section named in SECTIONS with no file
    # behind it is a name, not a place — the prompt tells the agent to
    # record learnings and there is nowhere for one to land. Seeds the
    # EMPTY shape into the project layer only (the guard in seed_missing
    # refuses the global fallback). Idempotent, and never touches a file
    # that already exists.
    try:
        from berg_agents.core.shared_context import SharedContext

        seeded = SharedContext.resolve(None).seed_missing()
        if seeded:
            logger.info("Shared Context seeded: %s", ", ".join(seeded))
    except Exception as exc:
        logger.warning("Shared Context seeding skipped: %s", exc)
    # The Postgres connection the stores share: the conversation store,
    # the step store, the outcomes and guard-progress tables. The durable
    # execution engine is not started here — a turn runs in this process,
    # and StepPersistence is the observer that records it. Failure-isolated
    # by design: if Postgres cannot start, the app still serves and the
    # error is only logged, exactly like the plugin warmup above.
    try:
        from berg_agents.durable_management import postgres

        await postgres.start()
        logger.info("Postgres pool started")
        # The router dashboard's history, rehydrated from Postgres now
        # that the pool exists. Constructed without it because the
        # harness is built synchronously; this is where it catches up.
        from berg_agents.durable_management.outcomes import rehydrate

        history = await rehydrate()
        stats = getattr(app.state.harness, "router_stats", None)
        if stats is not None and history:
            stats.adopt(history)
        logger.info(
            "Router history rehydrated: %d rows",
            sum(map(len, history.values())),
        )
    except Exception as exc:
        logger.warning("Postgres not started: %s", exc)
    # Sessions whose delegated peer finished while this process was down
    # would otherwise sit parked on a decision nobody needs to make: the
    # peer's recorded output is delivered as the delegation's ToolReturn
    # and the parent turn continues on its own. Bounded and logged.
    try:
        from berg_agents.ui.route_handlers.chat import (
            resume_finished_peer_parks,
        )

        sessions = getattr(app.state, "sessions", None)
        if sessions is not None:
            resumed = await resume_finished_peer_parks(sessions)
            if resumed:
                logger.info(
                    "Auto-delivered peer results on boot for %d session(s): %s",
                    len(resumed),
                    ", ".join(resumed),
                )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a sweep must not block boot
        logger.warning("Peer park auto-delivery skipped: %s", exc)
    try:
        yield
    finally:
        # Open SSE streams have no deadline of their own; end them so
        # uvicorn's stop does not wait on live browser tabs. The stream
        # loops check this event on every wake (2s) and unsubscribe.
        try:
            from berg_agents.ui import live_run as _live_run

            _live_run.request_live_stream_shutdown()
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - shutdown must not fail on this
            logger.warning("live-stream shutdown signal failed: %s", exc)
        try:
            from berg_agents.durable_management import postgres

            await postgres.stop()
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
            logger.warning("Postgres shutdown: %s", exc)


def _boot_selection(
    resolved_providers: list[dict[str, Any]], resolved_model: str, root_dir: str
) -> tuple[dict[str, str], str | None]:
    """The agent->model defaults this process starts with.

    The user's persisted choices win over the configuration's defaults, so
    a restart does not reset the chat surface's pickers. A model the
    configuration no longer lists is dropped rather than honored, and an
    agent the registry no longer has likewise — a stale choice must never
    make the first turn fail.

    :param resolved_providers: The provider/model pairs this app serves.
    :param resolved_model: The configuration's default model.
    :param root_dir: Workspace root the selection belongs to.
    :return: ``(agent_models, active_agent)`` — the map's ``chat`` row
        falls back to the configured default, and the agent is ``None``
        for the default chat agent.
    """
    from berg_agents.ui.selection import read_active_agent, read_selection

    selection = read_selection(root_dir)
    known_models = {str(item.get("model") or "") for item in resolved_providers}
    agent_models = {
        agent: model
        for agent, model in selection.items()
        if model and (not known_models or model in known_models)
    }
    # The chat agent is the session's brain, so its row always has an
    # answer: the user's choice, else the configured default.
    agent_models.setdefault(DEFAULT_AGENT, resolved_model)
    return (agent_models, read_active_agent(root_dir))


def create_app(
    harness: Harness | None = None,
    *,
    providers: list[dict[str, Any]] | None = None,
    active_provider: str | None = None,
    web_port: int = 8001,
) -> FastAPI:
    """Create the BergAgents FastAPI application.

    :param harness: Shared harness; a default one is built when
        None so the app also works standalone.
    :param providers: Provider/model pairs; resolved from settings when None.
    :param active_provider: Active provider override.
    :param web_port: The port this app will serve on, from ``--port``. Forwarded
        to the workflow routes so the runtime's queue client points back at the
        port berg is actually on.
    :return: Configured FastAPI application.
    """
    settings = get_settings()
    # THE ONE registry. This used to build its own ``Harness`` when none was
    # passed, so the app held one agent list while the chat path read
    # another: ``register_spec_agents`` landed a user's agent in THIS
    # object while ``_build_turn_agent`` read ``shared_harness()``, and
    # the chat endpoint answered ``KeyError: Unknown agent`` for an agent
    # the UI was offering. ``registry.py``'s docstring already names this
    # exact failure ("one app held two agent lists"); this call site
    # reintroduced it.
    resolved_harness = harness or shared_harness(enable_inference=True)
    resolved_provider = active_provider or settings.provider
    # Default model: the one rule, the same one every chat turn resolves
    # the unnamed case with (``resolve_default_model``). The configured
    # default wins when it names a declared model - it may live under a
    # different provider block, and the provider follows the model -
    # otherwise the first model under the acting provider is used.
    # Boot and a turn therefore always agree on what an unnamed run is.
    resolved = resolve_default_model(provider=resolved_provider)
    resolved_model = resolved["model"]
    resolved_provider = resolved["provider"] or resolved_provider
    # Provider list: explicit override wins, else every registry pair.
    if providers is not None:
        resolved_providers = providers
    elif settings.provider_list:
        resolved_providers = [
            {"name": item.get("name", ""), "model": item.get("model", "")}
            for item in settings.provider_list
        ]
    else:
        from berg_agents.providers.registry import list_models

        pairs = list_models(settings.model_dump())
        resolved_providers = (
            [{"name": m["provider"], "model": m["model"]} for m in pairs]
            if pairs
            else [{"name": resolved_provider, "model": resolved_model}]
        )
    # The user's last agent and model choices outlive the process: a
    # restart, a reload or a fresh window starts from them rather than
    # from the configuration's defaults.
    agent_models, active_agent = _boot_selection(
        resolved_providers, resolved_model, settings.root_dir
    )
    sessions = SessionManager(
        active_provider=resolved_provider,
        agent_models=agent_models,
        active_agent=active_agent,
        root_dir=settings.root_dir,
    )

    app = FastAPI(title="BergAgents", lifespan=_lifespan)

    @app.middleware("http")
    async def _no_cache_documents(request: Any, call_next: Any) -> Any:
        """Keep browsers from running stale frontend vintages.

        HTML documents are entry points (they reference hashed JS/CSS),
        so they must revalidate every load; the hashed assets under
        /_next/static stay long-cached. Without this, one tab can run
        last week's App next to a fresh page (observed: old chat UI
        beside the new history page on the same origin).
        """
        response = await call_next(request)
        if not request.url.path.startswith("/api"):
            content_type = response.headers.get("content-type", "")
            # HTML entry points revalidate every load (they reference
            # hashed JS/CSS). Plugin UI bundles get the same treatment
            # for a different reason: their URL never changes, but the
            # plugin can rebuild the bundle at any time, so a cached
            # copy silently hides plugin work (observed: stale
            # subtask UI served after a rebuild). revalidate, not
            # no-store - the etag still makes this cheap.
            if "text/html" in content_type or request.url.path.startswith(
                "/berg-plugins/"
            ):
                response.headers["Cache-Control"] = "no-cache"
        return response

    # Local dev CORS: `next dev` (any localhost port) talks to this
    # backend directly when NEXT_PUBLIC_API_BASE_URL is set.
    # Production serves the static export same-origin, so this is
    # a no-op there.
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.harness = resolved_harness
    app.state.sessions = sessions
    router = create_router(
        resolved_harness,
        sessions,
        providers=resolved_providers,
        web_port=web_port,
    )
    print(
        "DEBUG create_router routes:",
        len(router.routes),
        "chat/stream:",
        any(
            getattr(r, "path", None) == "/api/chat/stream"
            for r in router.routes
        ),
    )
    app.include_router(router)

    # Berg's agents are peers over A2A: each registry entry gets a card and a
    # JSON-RPC endpoint under /a2a/<name>. Mounted here, after the router,
    # because the protocol is a second front door onto the same agent registry
    # — not a route handler inside the webapp's own API.
    try:
        from berg_agents.a2a_surface.serve import serve_berg_agents

        serve_berg_agents(
            app,
            harness=app.state.harness,
            base_url=f"http://127.0.0.1:{web_port}",
        )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a protocol must not stop the app
        # Failure-isolated like the plugin warmup above: the web UI, chat and
        # workflow host keep serving even if the A2A surface cannot start.
        logger.warning("A2A agent surface not mounted: %s", exc)

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        """Liveness probe."""
        return {"status": "ok"}

    # Plugin UI assets must be mounted BEFORE the "/" catch-all below:
    # Starlette matches mounts in registration order, so a later "/"
    # would swallow /berg-plugins/* and look for it inside the webapp
    # dist (observed as a 404 for a bundle that exists on disk).
    _register_plugin_asset_route(app)

    # DEPRECATED (2026-11-12) — retained intentionally, not yet removed.
    #
    # This block mounted the static export of the webapp on the API's own
    # origin. It is now inert: `next.config.mjs` removed `output: "export"` so
    # a real Next server can host the Workflow runtime (`withWorkflow`), and
    # `dist/` is a server build with no `index.html` — so the condition below is
    # false and this branch falls through to its warning.
    #
    # keep it until the migration is complete
    # and verified, then decide whether to archive or delete. Do not remove this
    # block as leftover code — it is the fallback shape if the UI returns to
    # being served by FastAPI.
    #
    # The rest of this module is NOT deprecated: `create_app` is imported by
    # `berg_agents/app.py`, and `_register_plugin_asset_route` above is still live.
    if _WEB_DIST.joinpath("index.html").is_file():
        # Production UI on the same origin (single :8001).
        # Mounted after the API router so /api/* always wins.
        #
        # The static export writes each route as a "<route>.html" file
        # (e.g. dist/agents.html, and nested ones like
        # dist/dev/plugins.html). Starlette's StaticFiles only serves a
        # directory's index.html, so a clean "/agents" or nested
        # "/dev/plugins" would 404 without an explicit route. Discover
        # every exported page from disk and register it (GET + HEAD), so
        # adding a route — nested or not — needs no server edit.
        for page_file in sorted(_WEB_DIST.rglob("*.html")):
            rel = page_file.relative_to(_WEB_DIST)
            route_path = "/" + rel.with_suffix("").as_posix()
            # "/" plus Next's framework internals stay with StaticFiles.
            if route_path in {"/index", "/404", "/_not-found"}:
                continue

            def _serve_page(_path: Path = page_file) -> FileResponse:
                return FileResponse(_path, media_type="text/html")

            app.api_route(
                route_path,
                methods=["GET", "HEAD"],
                name="webapp" + route_path.replace("/", "-"),
                include_in_schema=False,
            )(_serve_page)
        app.mount(
            "/", StaticFiles(directory=_WEB_DIST, html=True), name="webapp"
        )
    else:
        # The steady state, not a failure. The UI is served by its own Next
        # server (default http://localhost:3100) because `output: "export"`
        # is gone from next.config.mjs — the Workflow runtime needs server
        # routes and a static export cannot host them. So dist/ has no
        # index.html, the condition above is false by design, and this branch
        # runs on every start. Logged at info: a warning here reads like a
        # broken install when nothing is wrong. Nothing to fix; this mount is
        # only the fallback shape if the UI returns to FastAPI.
        logger.info(
            "The web UI is served by its own Next server (default "
            "http://localhost:3100), not by this API. berg's static-UI mount "
            "is deprecated and inert: %s is expected, because the static "
            "export was replaced by a real Next server.",
            _WEB_DIST / "index.html",
        )

    return app
