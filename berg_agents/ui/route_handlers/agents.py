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

"""Agent catalog endpoints.

Extracted from ``create_router`` — one concern per module. Read-only
views over the shared harness's agent registry, plus the session-scoped
active-agent selection (mirrors ``/api/providers/active``).
"""

from __future__ import annotations

import logging
from typing import Annotated, Any

from plugin_system.session_scope import _safe_segment

from berg_agents.agent_utilities import spec_export as se
from berg_agents.agent_utilities.agent_card import DEFAULT_AGENT
from berg_agents.core.harness import Harness
from berg_agents.ui.route_handlers.chat import _build_turn_agent
from berg_agents.ui.selection import write_active_agent
from berg_agents.ui.sessions import SessionManager
from fastapi import APIRouter, HTTPException, Query, Response

logger = logging.getLogger(__name__)


def _sanitize_session_id(raw: str | None) -> str | None:
    """Normalize a user-provided session id for downstream path binding."""
    if raw is None:
        return None
    cleaned = _safe_segment(str(raw), fallback="")
    return cleaned or None


def register_agent_routes(
    router: APIRouter, *, harness: Harness, sessions: SessionManager
) -> None:
    """Register agent listing/detail + active-selection endpoints.

    Specific (literal) paths are registered before the parameterized
    ``{name}`` path so Starlette's ordered matching picks them up
    (otherwise ``/api/agents/active`` is captured by ``{name}``).
    """

    @router.get("/api/agents")
    async def list_agents() -> list[dict[str, Any]]:
        """List all registered agents.

        :return: A list of dictionaries containing information about each agent.
        """
        return harness.get_agent_info()

    # Specific path before the parameterized one (see docstring).
    @router.get("/api/agents/active")
    async def get_active_agent() -> dict[str, Any]:
        """Get the currently active agent (None = default chat agent).

        Mirrors ``/api/providers/active``: a single, session-scoped
        selection the chat turn reads to route to that agent.
        """
        return {"agent": sessions.active_agent}

    @router.put("/api/agents/active")
    async def set_active_agent(body: dict[str, Any]) -> dict[str, Any]:
        """Set the active agent for the chat session.

        :param body: ``{"agent": <name> | null}``.
        :return: The stored selection.
        :raises HTTPException: 404 for an unknown agent.
        """
        name = body.get("agent")
        if name is not None and not isinstance(name, str):
            raise HTTPException(
                status_code=422, detail="agent must be a string or null"
            )
        if isinstance(name, str) and name:
            try:
                harness.get_agent(name)
            except KeyError:
                raise HTTPException(
                    status_code=404, detail=f"Unknown agent '{name}'."
                )
        sessions.active_agent = name if isinstance(name, str) and name else None
        # Persisted: the choice belongs to the project, not to this process.
        write_active_agent(
            sessions.active_agent, root_dir=sessions._harness_root_dir()
        )
        return {"agent": sessions.active_agent}

    @router.get("/api/agents/{name}")
    async def get_agent(name: str) -> dict[str, Any]:
        """Return info for one agent by name.

        :param name: The name of the agent to retrieve.
        :return: A dictionary containing information about the specified agent.
        :raises HTTPException: 404 when the agent name is unknown.
        """
        try:
            return harness.get_agent(name).get_info()
        except KeyError:
            raise HTTPException(
                status_code=404, detail=f"Agent '{name}' not found"
            ) from None

    @router.get("/api/agents/{name}/spec")
    async def export_agent_spec(
        name: str, session: Annotated[str | None, Query()] = None
    ) -> Response:
        """Export one agent as a spec file, from the RUNNING app.

        The file describes the agent that turns, not a second construction
        of it: the export walks the very agent ``_build_turn_agent``
        builds for a turn, so the card's capabilities, the plugin tools
        resolved for this session and the live configuration all appear
        in what you get back. A CLI export that builds its own agent
        omits precisely those, which is the gap this endpoint closes.

        ``name`` may be ``active``, which resolves to the selection
        ``/api/agents/active`` reports - the same one the chat turn routes
        on - so a button in the UI need not know which agent is chosen.

        :param name: The agent to export, or ``active``.
        :param session: Session id whose plugin set and root scope the
            build, the same one a chat turn passes. REQUIRED rather than
            defaulted: the export is of one session's agent, and a
            SessionManager holds no current session to guess at - it is
            per-request state, so naming it is the only honest way.
        :return: The spec text, ready to save beside a schema.
        """
        # The selection the chat turn routes on, not a separate knob.
        agent_name = (
            sessions.active_agent or DEFAULT_AGENT if name == "active" else name
        )
        try:
            harness.get_agent(agent_name)
        except KeyError:
            raise HTTPException(
                status_code=404, detail=f"Agent '{agent_name}' not found"
            ) from None
        try:
            # The turn's own builder, so the export cannot drift from what
            # runs - the card's capabilities, this session's plugin set and
            # its workspace root all included.
            assert session is not None, (
                "session id is required to export an agent"
            )
            sanitized_session = _sanitize_session_id(session)
            assert sanitized_session is not None, (
                "session id is required to export an agent"
            )
            built = await _build_turn_agent(
                sessions,
                session_id=sanitized_session,
                agent=agent_name,
                model_id=sessions.agent_model(agent_name),
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - 404 is honest
            logger.info(
                "agent %s could not be built for export: %s", agent_name, exc
            )
            raise HTTPException(
                status_code=502,
                detail=f"Agent '{agent_name}' could not be built: {exc}",
            ) from None
        report = se.exportable(agent_name, built=built)
        # The header of comments travels with the file, as the CLI writes
        # it, so a download carries the same "what this agent is" the
        # console prints.
        text = se._describe_comment(agent_name) + se.spec_text(report["spec"])
        return Response(
            content=text,
            media_type="application/yaml",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{agent_name}.yaml"'
                )
            },
        )
