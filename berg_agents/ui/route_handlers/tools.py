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

"""Tool endpoints.

Extracted from ``create_router`` — one concern per module. Covers the
tool catalog (workspace file tools + harness entry points) and the
synchronous tool-execution endpoint the webapp's slash commands use.
"""

from __future__ import annotations

import asyncio
from functools import lru_cache
import json
import logging
from typing import Any

from berg_agents.core.harness import Harness
from berg_agents.ui.schemas import ToolExecuteRequest, ToolExecuteResponse
from berg_agents.ui.sessions import SessionManager
from fastapi import APIRouter, HTTPException, Request

logger = logging.getLogger(__name__)


async def _run_task_tool(
    harness: Harness, args: dict[str, Any]
) -> ToolExecuteResponse:
    """Run one task through the harness and return its tool response.

    Isolated helper so ``register_tool_routes`` stays under the complexity
    threshold. A gated (mutating) task returns the plan for approval
    instead of executing; approval happens in the chat approval flow,
    not through a re-invoke on this endpoint.

    :param harness: Shared harness.
    :param args: Tool arguments.
    :return: Tool response with the JSON-encoded result.
    """
    task: dict[str, Any] = {
        "description": str(args.get("description", "")),
        "task_type": str(args.get("task_type", "generic")),
        "metadata": {}}
    if not task["description"]:
        return ToolExecuteResponse(
            tool="run_task",
            output="Missing 'description': tell me what to do, "
            'e.g. /run_task {"description": "summarize README"}.',
            status="error",
        )
    result = await asyncio.to_thread(
        harness.execute_task, task, task_id=f"tool-{id(task)}"
    )
    if isinstance(result, str):
        output = result
    else:
        import json as _json

        try:
            output = _json.dumps(result, indent=2, default=str)
        except (TypeError, ValueError):
            output = str(result)
    return ToolExecuteResponse(tool="run_task", output=output)


#: The MCP surfaces an agent may use DIRECTLY, without an agent run.
#
#  an advisor that can only read the files is half
# an advisor, so the orchestrator can also look things up — documentation, code
# intelligence, memory — without delegating. Two ways an MCP server can be
# listed here:
#
# - **autonomous** — every tool from this server may be called directly. That is
#   berg's existing `READONLY_SERVERS` policy (`codegraph`, `context7`), which is
#   already the "safe to run without asking" set, plus the two knowledge stores
#   that is chosen to open fully (`memory`, `mempalace-light`) — writing to
#   memory is not a workspace write, and the file gate was never protecting it.
# - **reads** — only the named tools may be called. Used for `github`, where
#    searching an issue is a lookup, opening one is not.
#
# MCP schemas do not declare which of their tools mutate, so an explicit list is
# the only honest mechanism — `READONLY_SERVERS` says as much about a whole
# server, and here it is said tool by tool.
AUTONOMOUS_MCP_SERVERS: frozenset[str] = frozenset({
    "codegraph",
    "context7",
    "memory",
    "mempalace-light"})

#: GitHub's read-only tools, named explicitly (the server cannot say which of
#: its tools mutate).
GITHUB_READ_TOOLS: frozenset[str] = frozenset({
    "get_issue",
    "get_pull_request",
    "get_pull_request_diff",
    "get_pull_request_files",
    "list_issues",
    "list_pull_requests",
    "list_commits",
    "search_code",
    "search_issues",
    "search_users"})

#: How far to unwrap berg's toolset wrappers looking for the MCP client. Two is
#: what today's stacking needs (prefixed → resilient → MCP toolset); the bound
#: is there so a future wrapper cannot make this walk forever.
_MAX_TOOLSET_UNWRAP = 5


def _tool_schema(tool: Any) -> dict[str, Any]:
    """One MCP tool's argument schema, in berg's own JSON-Schema dialect.

    Uses berg's existing conversion (`_params_from_schema`, `ToolSpec.to_openai_tool`)
    rather than a second hand-written passthrough: the dialect the whole webapp
    already speaks, and the MCP → ToolParam translation that already existed.

    :param tool: A tool object as the MCP client lists one.
    :return: ``parameters`` in berg's schema shape, empty when the tool
        advertises none.
    """
    from collections.abc import Mapping

    from berg_agents.tools.mcp import _params_from_schema
    from berg_agents.tools.tool_spec import ToolSpec

    # `input_schema` is the MCP SDK v2 name; `inputSchema` is the deprecated
    # alias, so both are read.
    raw = getattr(tool, "input_schema", None)
    if raw is None:
        raw = getattr(tool, "inputSchema", None)
    if not isinstance(raw, Mapping):
        return {}
    spec = ToolSpec(
        name=str(getattr(tool, "name", "")),
        description=str(getattr(tool, "description", "") or ""),
        params=_params_from_schema(raw),
    )
    return spec.to_openai_tool()["function"]["parameters"]


def _mcp_client(toolset: Any) -> Any:
    """The MCP client behind berg's wrapped toolset.

    ``_ResilientToolset`` wraps the real toolset (a ``WrapperToolset``), so
    ``client`` — the MCP server, with ``list_tools``/``call_tool`` — is one
    ``wrapped`` away. Reaching it is what lets a route ask a server directly,
    without a run context.

    :param toolset: A toolset as :func:`named_mcp_toolsets` returns one.
    :return: The MCP client, or None when it cannot be reached.
    """
    seen = 0
    candidate = toolset
    while candidate is not None and seen < _MAX_TOOLSET_UNWRAP:
        client = getattr(candidate, "client", None)
        if client is not None:
            return client
        candidate = getattr(candidate, "wrapped", None)
        seen += 1
    return None


def _allowed_mcp_call(server: str, tool: str) -> bool:
    """Whether *server*'s *tool* may be called directly, outside an agent run.

    Deliberately a deny-by-default: an unnamed server or tool is not allowed,
    because the alternative is that a new MCP server appears in the config and
    becomes callable by an agent that never asks.

    :param server: The MCP server key.
    :param tool: The tool name as the server advertises it.
    :return: Whether the call is permitted here.
    """
    if server in AUTONOMOUS_MCP_SERVERS:
        return True
    if server == "github":
        return tool in GITHUB_READ_TOOLS
    return False


async def _list_mcp_tools() -> dict[str, Any]:
    """List the MCP tools an agent may call directly, with their schemas.

    Built from the live toolsets (cached process-wide, best-effort: a dead
    server is skipped rather than failing the list), because tool names and
    arguments are the SERVER's to define — hard-coding them here would mean a
    list that silently drifts from the servers it describes.

    Only servers on the direct-call allowlist are listed, so what a caller sees
    is what it may actually call.

    :return: ``{tools: [...]}``, one entry per allowed tool.
    """
    from berg_agents.tools.mcp_toolsets import named_mcp_toolsets

    tools: list[dict[str, Any]] = []
    for server, toolset in named_mcp_toolsets():
        client = _mcp_client(toolset)
        if client is None:
            continue
        try:
            # The toolset's `client` is the MCP server itself. Asking the
            # toolset (`get_tools(ctx)`) would need a live run context that only
            # an agent turn has; asking the client needs nothing, which is what
            # a direct route is for.
            async with client as entered:
                specs = await entered.list_tools()
                rows = [
                    (
                        str(getattr(t, "name", "")),
                        str(getattr(t, "description", "") or ""),
                        # The argument SCHEMAS, not just the name. A model cannot
                        # infer nested argument names from a one-line
                        # description, so a generic "call any tool" surface
                        # without these is a trap: it will guess, fail, and
                        # burn its step budget retrying.
                        #
                        # `input_schema` is the MCP SDK v2 name; `inputSchema`
                        # is the deprecated alias, so both are read.
                        _tool_schema(t),
                    )
                    for t in specs
                ]
        except Exception as exc:  # A dead server must not break the list.
            logger.warning("MCP listing skipped for %s: %s", server, exc)
            continue
        for bare, description, schema in rows:
            if not _allowed_mcp_call(server, bare):
                continue
            tools.append({
                "server": server,
                "tool": bare,
                "description": description,
                "parameters": schema})
    return {"tools": tools}


async def _execute_mcp_tool(
    server: str, tool: str, request: Request
) -> dict[str, Any]:
    """Run one MCP tool directly and return its output.

    The route that makes an MCP server reachable outside an agent run — the
    point being that the orchestrator can look things up (documentation, code,
    the user's own memory) without starting an agent run for a read. The allowlist is
    enforced HERE, in berg, rather than trusted from the caller: what may run
    unattended is berg's decision, not the client's.

    :param server: The MCP server key.
    :param tool: The tool name as the server advertises it.
    :param request: JSON body with ``args`` (the tool's arguments).
    :return: The tool's output as text, and the server/tool that ran it.
    :raises HTTPException: 403 when that server's tool is not on the
        direct-call allowlist, 404 for an unknown server or tool.
    """
    from berg_agents.tools.mcp_toolsets import named_mcp_toolsets

    if not _allowed_mcp_call(server, tool):
        raise HTTPException(
            status_code=403,
            detail=(
                f"{server}.{tool} is not on the direct-call allowlist. "
                "Reads that answer the question are; anything that changes "
                "something belongs in an agent run, behind a gate."
            ),
        )

    body = await request.json()
    args = body.get("args") if isinstance(body, dict) else {}
    if not isinstance(args, dict):
        args = {}

    for name, toolset in named_mcp_toolsets():
        if name != server:
            continue
        client = _mcp_client(toolset)
        if client is None:
            continue
        try:
            # Ask the MCP server itself, not the toolset: `call_tool` on the
            # toolset needs a run context, and the client's does not.
            async with client as entered:
                specs = await entered.list_tools()
                known = {str(getattr(t, "name", "")) for t in specs}
                if tool not in known:
                    raise HTTPException(
                        status_code=404,
                        detail=f"{server} has no tool named {tool!r}",
                    )
                result = await entered.call_tool(tool, args)

                text = (
                    result
                    if isinstance(result, str)
                    else json.dumps(result, default=str)
                )
                return {"server": server, "tool": tool, "output": text}
        except HTTPException:
            raise
        except Exception as exc:
            logger.warning("MCP call %s.%s failed: %s", server, tool, exc)
            raise HTTPException(
                status_code=502, detail=f"{server}.{tool} unavailable: {exc}"
            ) from exc

    raise HTTPException(
        status_code=404, detail=f"No MCP server named {server!r}"
    )


#: The workspace tools this seam serves through the console toolset —
#: the same operations agent runs use
#: (:class:`~berg_agents.agents.console_gate.BergConsoleCapability`),
#: so the route and the agents are one surface.
_SEAM_FILE_TOOLS: frozenset[str] = frozenset({
    "read_file",
    "ls",
    "grep",
    "write_file",
    "edit_file"})

#: One-line descriptions for the palette/`/api/tools` listing. These are UI
#: strings, not the model-facing contract: the model reads the tool's own
#: definition from the toolset when it runs.
_SEAM_TOOL_DESCRIPTIONS: dict[str, str] = {
    "read_file": "Read a file from the workspace.",
    "ls": "List a workspace directory.",
    "grep": "Search file contents (ripgrep; literal at this seam).",
    "write_file": "Create or overwrite a file.",
    "edit_file": "Replace one block of text inside a file.",
    "execute": "Run a shell command in the workspace root."}


class _SeamProfile:
    """The profile the seam's console capability compiles from."""

    read_only = False
    allow_shell = True


@lru_cache(maxsize=1)
def _console_toolset() -> Any:
    """Berg's console toolset, built once and reused.

    Stateless — every call passes its own workspace (a
    :class:`~pydantic_ai.workspaces.Workspace` over the resolved root),
    so one instance serves every root. Which tools the route serves is
    :data:`_SEAM_FILE_TOOLS` plus ``execute``.

    :return: The toolset, or None when it cannot be built.
    """
    try:
        from berg_agents.agents.console_gate import berg_console_capability

        return berg_console_capability(_SeamProfile()).get_toolset()
    except Exception as exc:
        logger.warning("console toolset unavailable: %s", exc)
        return None


def _seam_workspace(root_dir: str) -> Any:
    """The run-less workspace over one resolved root.

    :param root_dir: The workspace root to pin.
    :return: A ``Workspace`` over a local backend at that root.
    """
    from pydantic_ai.workspaces import LocalWorkspaceBackend, Workspace

    return Workspace(LocalWorkspaceBackend(root_dir))


def _seam_args(
    tool: str, args: dict[str, Any], root_dir: str
) -> dict[str, Any]:
    """Map seam arguments onto the console tools' parameter names.

    Paths resolve to absolute against the seam's root first — the
    console tools take absolute paths. ``grep`` stays literal at this
    seam, as its callers have always been promised. ``edit_file`` keeps
    the wire's ``old_text``/``new_text`` spellings.

    :param tool: The seam tool name.
    :param args: The arguments as the caller sent them.
    :param root_dir: The resolved workspace root.
    :return: The kwargs for the console tool function.
    """
    import pathlib

    from pydantic_ai_backends.capability import TOOL_OPERATIONS
    from pydantic_ai_backends.permissions import PermissionDeniedError

    root = pathlib.Path(root_dir).expanduser().resolve()

    # The operation this tool addresses, so a refused path names the
    # operation that refused it rather than a made-up one.
    operation: Any = TOOL_OPERATIONS.get(tool, "read")

    def absolute(value: Any) -> str:
        """One caller-supplied path, pinned inside the workspace root.

        Requests reach this seam from a browser, so every path is
        untrusted: an escape here reads or writes outside the workspace.

        Escaping forms are rejected before a ``Path`` is built from the
        input — an absolute path (which would make ``root / raw`` discard
        the root), a Windows drive or UNC root, or parts that climb out.
        The join is then resolved, which follows a symlink planted inside
        the root, and the result is checked against the root.

        :param value: The caller's path, any type.
        :return: The absolute path, inside the root.
        :raises PermissionDeniedError: When the path escapes the root.
        """
        raw = str(value or ".")
        p_posix = pathlib.PurePosixPath(raw)
        p_windows = pathlib.PureWindowsPath(raw)
        if (
            p_posix.is_absolute()
            or p_windows.is_absolute()
            or p_windows.drive
            or p_windows.root
            or raw.startswith(("\\\\", "//"))
            or ".." in pathlib.PurePosixPath(raw.replace("\\", "/")).parts
        ):
            raise PermissionDeniedError(operation, raw)

        joined = (root / raw).resolve()
        if root not in joined.parents and joined != root:
            raise PermissionDeniedError(operation, raw)
        return str(joined)

    if tool == "read_file":
        return {"path": absolute(args.get("file_path", args.get("path")))}
    if tool == "ls":
        return {"path": absolute(args.get("file_path", args.get("path")))}
    if tool == "grep":
        return {
            "pattern": args.get("pattern", ""),
            "path": absolute(args.get("directory") or ".")}
    if tool == "write_file":
        return {
            "path": absolute(args.get("file_path", args.get("path"))),
            "content": args.get("content", "")}
    if tool == "edit_file":
        return {
            "path": absolute(args.get("file_path", args.get("path"))),
            "old_string": args.get("old_text", args.get("old_string", "")),
            "new_string": args.get("new_text", args.get("new_string", ""))}
    return {
        "command": str(args.get("command", "")),
        "timeout": args.get("timeout")}


def _seam_verdict(tool: str, args: dict[str, Any]) -> str:
    """The compiled policy's verdict for one seam call.

    :param tool: The seam tool name.
    :param args: The arguments as the caller sent them.
    :return: ``"allow"``, ``"ask"`` or ``"deny"``.
    """
    from berg_agents.agents.console_gate import TOOL_OPERATIONS
    from berg_agents.config.permissions import compile_ruleset
    from pydantic_ai_backends.permissions import PermissionChecker

    operation = TOOL_OPERATIONS.get(tool)
    if operation is None:
        return "allow"
    if operation in {"read", "write", "edit"}:
        target = str(args.get("path") or args.get("file_path") or "*")
    elif operation == "execute":
        target = str(args.get("command", "*"))
    else:
        return "allow"
    return PermissionChecker(ruleset=compile_ruleset()).check_sync(
        operation, target
    )


async def _run_seam_tool(tool: str, args: dict[str, Any], root_dir: str) -> str:
    """Run one workspace tool through berg's console toolset.

    The out-of-run shape the console tools support: call the tool
    function directly with a namespace carrying the run's workspace.
    Paths inside the tools resolve against that workspace's root, so
    seam arguments are made absolute first (see :func:`_seam_args`).
    One policy governs the seam: a "deny" verdict is refused before
    execution, an "ask" verdict is refused with the approval pointer -
    this route has no card to park on, and answering happens in a chat
    turn.

    :param tool: The seam tool name.
    :param args: The arguments as the caller sent them.
    :param root_dir: The resolved workspace root.
    :return: The tool's output.
    :raises RuntimeError: When the console toolset is unavailable.
    :raises LookupError: For an unknown tool name.
    """
    import types

    from pydantic_ai_backends.capability import TOOL_OPERATIONS
    from pydantic_ai_backends.permissions import PermissionDeniedError

    toolset = _console_toolset()
    if toolset is None:
        raise RuntimeError("workspace tools unavailable")
    entry = toolset.tools.get(tool) if isinstance(toolset.tools, dict) else None
    if entry is None:
        raise LookupError(f"unknown workspace tool {tool!r}")
    cli_args = _seam_args(tool, args, root_dir)
    verdict = _seam_verdict(tool, cli_args)
    if verdict == "deny":
        raise PermissionDeniedError(
            TOOL_OPERATIONS.get(tool, "execute"),
            str(cli_args.get("command") or cli_args.get("path") or ""),
        )
    if verdict == "ask":
        raise PermissionError(
            "Approval required: ask in a chat turn, where the approval "
            "card can park on it."
        )
    ctx = types.SimpleNamespace(
        workspace=_seam_workspace(root_dir), deps=None, last_attempt=None
    )
    return str(await entry.function(ctx, **cli_args))


async def _execute_seam(
    args: dict[str, Any], root_dir: str
) -> ToolExecuteResponse:
    """Run the execute tool through the seam's console path.

    :param args: The caller's arguments (``command``, optional timeout).
    :param root_dir: The resolved workspace root the command runs in.
    :return: The tool's output, or an error response.
    """
    command = str(args.get("command", ""))
    if not command:
        return ToolExecuteResponse(
            tool="execute",
            output="Missing 'command': e.g. "
            '/execute {"command": "pytest -q"}.',
            status="error",
        )
    try:
        output = await _run_seam_tool("execute", args, root_dir)
    except PermissionError as exc:
        return ToolExecuteResponse(
            tool="execute", output=f"Error: {exc}", status="error"
        )
    except Exception as exc:
        logger.warning("execute failed: %s", exc)
        return ToolExecuteResponse(
            tool="execute", output=f"execute failed: {exc}", status="error"
        )
    return ToolExecuteResponse(tool="execute", output=output)


def register_tool_routes(
    router: APIRouter, *, harness: Harness, sessions: SessionManager
) -> None:
    """Register the tool catalog and synchronous execution endpoints.

    :param router: Router to attach endpoints to.
    :param harness: Shared harness (needed for ``run_task``).
    :param sessions: Session store (root dir for workspace file tools).
    """

    @router.get("/api/tools")
    async def list_tools() -> dict[str, Any]:
        """List tools the ``/api/tool/execute`` endpoint can run.

        The workspace tools (berg's console toolset, the same surface
        agents run) plus the harness entry points. ``plan_task`` /
        ``implement_task`` are marked ``delegated``: they run inside the
        chat turn as chat tools, so the web UI routes ``/plan`` /
        ``/implement`` as chat messages instead of executing them
        directly. MCP *servers* are listed separately - their live tool
        names need a running session.

        :return: Dict with ``tools`` and ``mcp_servers`` lists.
        """
        from berg_agents.tools.mcp_toolsets import list_servers

        tools = [
            {
                "name": name,
                "description": _SEAM_TOOL_DESCRIPTIONS[name],
                "source": "workspace"}
            for name in (
                "read_file",
                "ls",
                "grep",
                "execute",
                "write_file",
                "edit_file",
            )
        ]
        tools.extend([
            {
                "name": "run_task",
                "description": (
                    "Run the full harness pipeline on a description."
                ),
                "source": "harness"},
            {
                "name": "plan_task",
                "description": (
                    "Decompose a task into an ordered step plan. "
                    "Runs inside a chat turn."
                ),
                "source": "delegate"},
            {
                "name": "implement_task",
                "description": (
                    "Execute an approved step plan. Runs inside a chat turn."
                ),
                "source": "delegate"}])
        return {"tools": tools, "mcp_servers": list_servers()}

    @router.get("/api/mcp/tools")
    async def list_mcp_tools() -> dict[str, Any]:
        """The MCP tools an agent may call directly, with their schemas.

        :return: ``{tools: [...]}``, one entry per allowed tool.
        """
        return await _list_mcp_tools()

    @router.post("/api/mcp/{server}/tools/{tool}")
    async def execute_mcp_tool(
        server: str, tool: str, request: Request
    ) -> dict[str, Any]:
        """Run one MCP tool directly and return its output.

        :param server: The MCP server key.
        :param tool: The tool name as the server advertises it.
        :param request: JSON body with ``args``.
        :return: The tool's output, and the server/tool that ran it.
        """
        return await _execute_mcp_tool(server, tool, request)

    @router.post("/api/tool/execute")
    async def execute_tool(request: ToolExecuteRequest) -> ToolExecuteResponse:
        """Execute one tool synchronously and return its output.

        Switches on the tool name: the workspace tools run through
        berg's console toolset (see :func:`_run_seam_tool`), and
        ``run_task`` through the full harness pipeline. This is the
        endpoint the webapp's ``executeTool`` (slash commands like
        ``/ls``) and the orchestrator's own read tools call. Tool
        functions return human-readable messages instead of raising, so
        failures arrive as ``status="error"`` output - never tracebacks.

        :param request: Tool name plus arguments (mapping, or a bare
            string treated as ``file_path``).
        :return: Tool name, string output, and status.
        :raises HTTPException: 404 for unknown tool names.
        """
        name = (request.tool or "").strip()
        args = request.args
        if isinstance(args, str):
            args = {"file_path": args} if args else {}
        if not isinstance(args, dict):
            args = {}

        if name == "run_task":
            return await _run_task_tool(harness, args)

        if name in _SEAM_FILE_TOOLS:
            # Berg's console toolset, called directly with berg's
            # resolved root (see _run_seam_tool). The compiled policy
            # governs deny/ask here as it does in a run.
            try:
                output = await _run_seam_tool(
                    name, args, sessions._harness_root_dir()
                )
                return ToolExecuteResponse(tool=name, output=output)
            except PermissionError as exc:
                return ToolExecuteResponse(
                    tool=name, output=f"Error: {exc}", status="error"
                )
            except Exception as exc:
                logger.warning("File tool %s failed: %s", name, exc)
                return ToolExecuteResponse(
                    tool=name, output=f"{name} failed: {exc}", status="error"
                )

        if name == "execute":
            return await _execute_seam(args, sessions._harness_root_dir())

        raise HTTPException(
            status_code=404,
            detail=f"Unknown tool '{name}'. "
            f"Available: {', '.join(sorted({*_SEAM_FILE_TOOLS, 'execute'}))}"
            ", run_task.",
        )
