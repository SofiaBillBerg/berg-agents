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

The Todos panel calls this directly; the plugin system is not in the
path. What matters is that this endpoint and the agent's tools resolve
the SAME tools for the SAME project: both call
:func:`berg_agents.plans.store.plan_tools`, which binds ``todo_path`` to
the project's directory. A panel that read a different directory than the
model writes to would show the user a list nobody is working on.
"""

from __future__ import annotations

import inspect
import logging
from typing import Any

from berg_agents.plans import plan_tools
from berg_agents.plans.surface import surface
from berg_agents.ui.sessions import SessionManager
from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)


def _declared_kwargs(
    function: Any, body: dict[str, Any], tool_name: str
) -> dict[str, Any]:
    """Keep only the arguments the tool declares.

    Transport layers tack context onto the body (a client sends its
    session id with every call); passing it through to a tool that does
    not declare it turns a harmless extra key into a TypeError. Extra
    keys are dropped, missing declared ones are the tool's own
    responsibility (its defaults or its TypeError).

    :param function: The tool's python callable.
    :param body: The decoded request body.
    :param tool_name: Named in the log when keys are dropped.
    :return: The filtered kwargs.
    """
    try:
        signature = inspect.signature(function)
    except (TypeError, ValueError):
        # No introspectable signature: pass the body through and let
        # the call fail loudly rather than silently strip arguments.
        return dict(body)
    params = signature.parameters
    if any(
        parameter.kind is inspect.Parameter.VAR_KEYWORD
        for parameter in params.values()
    ):
        return dict(body)
    declared = {
        name
        for name, parameter in params.items()
        if parameter.kind
        in {
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY}
    }
    kept = {key: value for key, value in body.items() if key in declared}
    dropped = sorted(set(body) - declared)
    if dropped:
        logger.info("plan tool %s: dropped caller keys %s", tool_name, dropped)
    return kept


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
        """Where this project's plans live, plus the panel's declaration.

        :return: The project's plan directory and the Todos surface
            descriptor the web app mounts.
        """
        from berg_agents.plans import unbound_dir

        return {
            "directory": str(unbound_dir(sessions._harness_root_dir())),
            "surface": surface()}

    @router.post("/api/plans/tools/{tool_name}")
    async def plan_tool_endpoint(
        tool_name: str, args: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Run one plan tool against this project's store.

        :param tool_name: Plan tool to run (``create_todo``, ``list_todos``…).
        :param args: Arguments for the tool. Keys it does not declare are
            dropped: transport layers tack their own context (a session
            id, a trace id) onto the body and must not fail the call.
        :return: ``{"result": <the tool's return value>}``.
        :raises HTTPException: 404 for an unknown tool, 400 for a bad call.
        """
        body = dict(args or {})

        tools = plan_tools(sessions._harness_root_dir())
        for tool in tools:
            candidates = {
                str(getattr(tool, "name", "") or ""),
                str(getattr(getattr(tool, "function", None), "__name__", ""))}
            if tool_name not in candidates:
                continue
            function = getattr(tool, "function", tool)
            try:
                call_args = _declared_kwargs(function, body, tool_name)
            except ValueError as exc:
                raise HTTPException(
                    status_code=400, detail=f"{tool_name}: {exc}"
                ) from exc
            try:
                return {"result": function(**call_args)}
            except TypeError as exc:
                # A model-shaped call the tool does not take; name it
                # rather than letting it read as a server failure.
                raise HTTPException(
                    status_code=400, detail=f"{tool_name}: {exc}"
                ) from exc
        raise HTTPException(
            status_code=404, detail=f"Unknown plan tool: {tool_name}"
        )
