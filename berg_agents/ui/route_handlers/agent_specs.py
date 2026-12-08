"""Export an agent's spec from the running app.

The CLI's export builds the agent with a bare ``build_agent``, which is
NOT the agent that runs: the turn path builds through the registry card,
with this session's plugin set, its plan store, its workspace root and
its session id, and the card adds one capability of its own. A file
written from the bare build describes an agent nobody turns under - which
is the complaint this endpoint answers.

So this handler asks the SAME builder the chat turn uses and walks what
comes back. The spec a user downloads then carries the persistence
capability, the plugin tools and everything configuration put in play,
because it was read off the live agent rather than reconstructed.

Writes the file the CLI writes - one derivation in
``spec_export`` - into an ``agent_specs/`` directory beside the project,
which is the documented place a hand-edited spec lives.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from berg_agents.agent_utilities import spec_export as se
from berg_agents.ui.route_handlers.chat import _build_turn_agent
from berg_agents.ui.sessions import SessionManager
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse

logger = logging.getLogger(__name__)


def register_agent_spec_routes(
    router: APIRouter, *, sessions: SessionManager
) -> None:
    """Register the agent-spec export endpoints.

    :param router: Router to attach endpoints to.
    :param sessions: Session store, for the active session and its root -
        the export must describe the agent THIS session runs under.
    """

    def _spec_dir(root_dir: str) -> Path:
        """Where exported specs land: the project's own directory.

        :param root_dir: The workspace root the agent binds to.
        :return: ``<root>/agent_specs``, created on first write.
        """
        from berg_agents.config.paths import resolve_root

        directory = resolve_root(root_dir) / "agent_specs"
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    @router.get("/api/agents/{name}/spec")
    async def export_agent_spec(
        name: str, session: str | None = None
    ) -> PlainTextResponse | JSONResponse:
        """Write one agent's spec, built the way the app builds it.

        :param name: Roster name - a built-in or a user-installed agent's.
        :param session: Session to export for; omitted means the active
            one. The session decides the plugin set and the workspace,
            which is why an export is per session rather than global.
        :return: The spec file as text, or a JSON body describing what it
            could not carry.
        :raises HTTPException: 404 when the agent name is unknown.
        """
        session_id = session or sessions.active_session
        root_dir = str(sessions._harness_root_dir())
        try:
            built = await _build_turn_agent(
                sessions, session_id=session_id, agent=name, model_id=""
            )
        except Exception as exc:  # ruff: ignore[blind-except] - 404 is honest
            logger.info("agent %s could not be built for export: %s", name, exc)
            raise HTTPException(
                status_code=404, detail=f"Agent '{name}' not built: {exc}"
            ) from None

        # The warmed build, not a bare one: the CLI's own helper warms the
        # plugin system and the Postgres pool, and an agent built without
        # them carries FEWER capabilities than the one that runs.
        se._boot_for_export()
        report = se.exportable(name, built=built)
        spec = report["spec"]

        # The file, through the library's own serializer - a hand-written
        # YAML writer would drift from what a spec loader accepts.
        from pydantic_ai import AgentSpec

        target = _spec_dir(root_dir) / f"{name}.yaml"
        try:
            AgentSpec.from_dict(spec).to_file(
                target, schema_path=None, custom_capability_types=_spec_types()
            )
        except Exception as exc:  # ruff: ignore[blind-except] - reported
            return JSONResponse(
                {
                    "error": "the agent could not be written as a spec",
                    "detail": str(exc),
                    "agent": name,
                    "report": report},
                status_code=500,
            )

        body = se._describe_comment(name) + target.read_text(encoding="utf-8")
        target.write_text(body, encoding="utf-8")
        return PlainTextResponse(
            body,
            media_type="text/yaml",
            headers={
                "Content-Disposition": f'attachment; filename="{name}.yaml"',
                "X-Exported-To": str(target)},
        )

    @router.get("/api/agents/{name}/spec/report")
    async def export_agent_spec_report(
        name: str, session: str | None = None
    ) -> dict[str, Any]:
        """What exporting this agent carries, and what it cannot.

        The console equivalent of the CLI's report, from the SAME built
        agent - so the two cannot disagree about what the agent has.

        :param name: Roster name.
        :param session: Session to export for; omitted means the active.
        :return: ``exportable``'s report for the live agent.
        :raises HTTPException: 404 when the agent cannot be built.
        """
        session_id = session or sessions.active_session
        try:
            built = await _build_turn_agent(
                sessions, session_id=session_id, agent=name, model_id=""
            )
        except Exception as exc:  # ruff: ignore[blind-except] - 404 is honest
            raise HTTPException(
                status_code=404, detail=f"Agent '{name}' not built: {exc}"
            ) from None
        return se.exportable(name, built=built)


def _spec_types() -> list[type]:
    """The capability classes a spec file may name.

    :return: Berg's registered types, so the exported schema and the
        loader agree on the names a file can use.
    """
    from berg_agents.agents.build import _spec_capability_types

    return _spec_capability_types()
