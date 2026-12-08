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

"""The plan store's own endpoint — one list, read by the model and the user.

The Todos panel used to reach the plan through the plugin system's
generic dispatch (``POST /api/plugins/{id}/tools/{name}``), because the
tools lived in a plugin. Now that the plan store is berg's own, the panel
talks to berg directly and the plugin system is not in the path at all.

What matters is that this endpoint and the agent's tools resolve the SAME
tools for the SAME session: both call
:func:`berg_agents.plans.store.plan_tools`, which binds ``todo_path`` to
the session's directory. A panel that read a different directory than the
model writes to would show the user a list nobody is working on, which is
the exact failure the old dispatch endpoint's docstring warned about.
"""

from __future__ import annotations

import logging
from typing import Any

from berg_agents.plans import plan_tools
from berg_agents.ui.sessions import SessionManager
from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)


def register_plan_routes(
    router: APIRouter, *, sessions: SessionManager
) -> None:
    """Register the plan store's endpoints.

    :param router: Router to attach endpoints to.
    :param sessions: Session store, for the active project's root - the
        same one the chat turn resolves its plan store from, so the
        panel and the turn never read different directories.
    """

    @router.get("/api/plans")
    async def plan_dir_endpoint() -> dict[str, Any]:
        """Where this project's plans live, for diagnostics and the UI.

        :return: The project's plan directory and its session subdirectory.
        """
        from berg_agents.plans import unbound_dir

        return {"directory": str(unbound_dir(sessions._harness_root_dir()))}

    @router.post("/api/plans/tools/{tool_name}")
    async def plan_tool_endpoint(
        tool_name: str, args: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Run one plan tool against the session's own store.

        The session is named by the CALL, not by the connection: the
        panel follows whichever session the host is displaying, and it
        changes without a reload.

        :param tool_name: Plan tool to run (``create_todo``, ``list_todos``…).
        :param args: Arguments for the tool. A ``sessionId`` key is read
            and removed rather than passed through: the plan is the
            project's, so the session does not scope the tools anymore.
        :return: ``{"result": <the tool's return value>}``.
        :raises HTTPException: 404 for an unknown tool, 400 for a bad call.
        """
        body = dict(args or {})
        body.pop("sessionId", None)

        tools = plan_tools(sessions._harness_root_dir())
        for tool in tools:
            candidates = {
                str(getattr(tool, "name", "") or ""),
                str(getattr(getattr(tool, "function", None), "__name__", ""))}
            if tool_name not in candidates:
                continue
            function = getattr(tool, "function", tool)
            try:
                return {"result": function(**body)}
            except TypeError as exc:
                # A model-shaped call the tool does not take; name it
                # rather than letting it read as a server failure.
                raise HTTPException(
                    status_code=400, detail=f"{tool_name}: {exc}"
                ) from exc
        raise HTTPException(
            status_code=404, detail=f"Unknown plan tool: {tool_name}"
        )
