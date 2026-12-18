# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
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

"""MCP servers as pydantic-ai toolsets for chat agents.

Reads ``.berg-agents /mcp.json`` in its native ``{"mcpServers": {...}}``
shape (Claude-style dict — *not* the list shape
:func:`~berg_agents.tools.mcp.load_mcp_server_configs` expects, which
is why that file was previously configured but consumed by nothing):

- ``type: "remote"`` + ``url`` → streamed HTTP transport.
- ``type: "local"`` + ``command: [bin, ...args]`` → stdio transport.
- ``enabled: false`` → skipped. Missing flag means enabled.
- ``${VAR}`` / ``${env:VAR}`` placeholders expand from the environment.

Every toolset is renamed to ``mcp_<server>__<tool>`` to match the
documented tool contract the system prompt teaches, and tools from
sensitive servers (see :func:`~berg_agents.tools.mcp.is_sensitive_server`)
are wrapped to require user approval — read-only servers stay
approval-free. Toolsets are cached process-wide and built
best-effort: a dead server logs a warning and is skipped, never
breaking chat.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
from typing import Any, Self

from loguru import logger
from pydantic_ai.toolsets.wrapper import WrapperToolset

_ENV_RE = re.compile(r"\$\{(?:env:)?([A-Za-z_][A-Za-z0-9_]*)\}")


def _expand(value: Any) -> Any:
    """Expand ``${VAR}``/``${env:VAR}`` placeholders using the env."""
    if isinstance(value, str):
        return _ENV_RE.sub(lambda m: os.environ.get(m.group(1), ""), value)
    if isinstance(value, dict):
        return {k: _expand(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand(v) for v in value]
    return value


def _config_path() -> Path | None:
    """Locate ``mcp.json`` inside the resolved config directory.

    Uses the shared resolver (``BERG_AGENTS_CONFIG_DIR`` → project
    ``.berg-agents/`` → ``~/.berg-agents/``), so MCP config follows the
    same rule as everything else instead of re-deriving the repo root.
    """
    from berg_agents.config.paths import project_root, resolve_config_dir

    candidate = resolve_config_dir(project_root()) / "mcp.json"
    return candidate if candidate.is_file() else None


def _load_config() -> dict[str, Any]:
    """Read the ``mcpServers`` mapping (empty dict on any problem)."""
    path = _config_path()
    if path is None:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning("MCP configuration unreadable ({}): {}", path, exc)
        return {}
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    return servers if isinstance(servers, dict) else {}


#: Module-level cache holders, kept in one dict so no global statement
#: is needed to rebind them.
_CACHE_KEY = "cache"
_NAMES_KEY = "names"
_STATE: dict[str, Any] = {_CACHE_KEY: {}, _NAMES_KEY: []}


class _ResilientToolset(WrapperToolset[None]):
    """Best-effort wrapper: a dead server yields no tools, never an error.

    MCP servers are external processes (stdio spawns, remote tunnels);
    any of them can fail between construction and use — cold-start
    races, revoked keys, dropped connections. Listing degrades to
    "no tools from this server" and calling degrades to a plain
    message, so one sick server cannot fail the chat turn. Approval
    handling, naming, retries, and lifecycle stay delegated.

    The session entry is degraded too, and that half matters most: a
    toolset that cannot connect raises inside ``__aenter__`` — at RUN
    START, before the first token. Without the guard below one dead
    server takes every turn down.
    """

    async def __aenter__(self) -> Self:
        """Open the wrapped session; a server that will not connect degrades.

        :return: This toolset, entered or not.
        """
        try:
            await super().__aenter__()
        except Exception as exc:
            logger.warning("MCP server connect failed, hiding server: {}", exc)
        return self

    async def __aexit__(self, *exc_info: object) -> bool | None:
        """Close the wrapped session; a close that fails changes nothing.

        :param exc_info: The exception triple leaving the run, if any.
        :return: False always — this wrapper suppresses nothing.
        """
        try:
            return await super().__aexit__(*exc_info)
        except Exception as exc:
            # The framework pairs a degraded entry with an exit anyway,
            # so the inner toolset reports its own entry-count mismatch.
            # Harmless, once per dead server per run — and never worth
            # failing a run that is already leaving.
            logger.debug("MCP server close failed: {}", exc)
            return False

    async def get_tools(self, ctx: Any) -> dict[str, Any]:
        try:
            return await super().get_tools(ctx)
        except Exception as exc:
            logger.warning("MCP listing failed, hiding server: {}", exc)
            return {}

    async def call_tool(
        self, name: str, tool_args: dict[str, Any], ctx: Any, tool: Any
    ) -> Any:
        try:
            return await super().call_tool(name, tool_args, ctx, tool)
        except Exception as exc:
            logger.warning("MCP call {} failed: {}", name, exc)
            return f"Tool {name} is currently unavailable: {exc}"


def list_servers() -> list[dict[str, Any]]:
    """List configured MCP servers without spawning anything.

    Names plus enabled flags only - live tool names need a running
    session, so the slash palette and Context tab show servers from
    here and resolve tools at call time.

    :return: List of ``{"name", "enabled"}`` dicts.
    """
    return [
        {"name": name, "enabled": entry.get("enabled", True) is not False}
        for name, entry in _load_config().items()
        if isinstance(entry, dict)
    ]


def _transport_for(name: str, entry: Any) -> Any:
    """The client transport one MCP server's config names.

    keep_alive is the fastmcp default (True); set it explicitly so a stdio
    subprocess survives between runs instead of respawning per chat
    message. Returns None when the entry names no usable transport.
    """
    from pydantic_ai.mcp import StdioTransport, StreamableHttpTransport

    server_type = str(entry.get("type", "")).strip().lower()
    if server_type == "remote" and entry.get("url"):
        headers = _expand(entry.get("headers") or None)
        return StreamableHttpTransport(
            url=str(entry["url"]),
            headers=headers if isinstance(headers, dict) else None,
        )
    if server_type == "local" and entry.get("command"):
        command = [_expand(c) for c in entry["command"]]
        command = [str(c) for c in command if str(c)]
        if not command:
            raise ValueError("empty command")
        env = _expand(entry.get("environment") or entry.get("env"))
        return StdioTransport(
            command=command[0],
            args=command[1:],
            env=env if isinstance(env, dict) else None,
            keep_alive=True,
        )
    logger.warning("MCP server {!r} has no usable transport, skipping", name)
    return None


def _build_one_toolset(name: str, entry: Any) -> Any:
    """Build one MCP server's toolset, or None when it cannot be built.

    A server that dies between build and run (cold stdio races, revoked
    keys, dropped tunnels) degrades to "no tools from this server" —
    never a failed turn — so the caller logs and moves on.
    """
    from berg_agents.tools.mcp import is_sensitive_server
    from pydantic_ai.mcp import MCPToolset

    try:
        client = _transport_for(name, entry)
        if client is None:
            return None
        toolset = MCPToolset(
            client, id=f"mcp-{name}", tool_error_behavior="failed"
        )
        if is_sensitive_server(name):
            toolset = toolset.approval_required()
        # PrefixedToolset joins as f"{prefix}_{tool}", so a single
        # trailing underscore yields the documented mcp_<srv>__<tool>.
        toolset = toolset.prefixed(f"mcp_{name}_")
        # Every tool here is marked for tool search rather than sent
        # whole. This is the LIBRARY's marker - the same one ToolSearch
        # discovers - so which tools wait for a search is decided where
        # the toolset is built, not in a second list somewhere else.
        # The workspace's own file and shell tools are left unmarked and
        # therefore always sent.
        toolset = toolset.defer_loading()
        # A dead server degrades here rather than in the caller: this is
        # where the transport was just built.
        return _ResilientToolset(toolset)
    except Exception as exc:
        logger.warning("MCP server {!r} unavailable, skipping: {}", name, exc)
        return None


#: Prefix an MCP server's plugin id carries in the plugin registry.
_MCP_PLUGIN_PREFIX = "berg-plugin-mcp-"


def user_disabled_servers() -> set[str]:
    """The MCP servers the user has switched OFF, as the registry knows them.

    The user's choice is the single source of truth for whether a server
    runs, and it is expressed in two places that carry the SAME choice:

    * the configuration's ``enabled: false``, which warmup syncs into
      plugin state (``sync_mcp_config_states``), and
    * the toggle in the UI, which writes plugin state directly.

    Reading the registry therefore answers both, and answers them
    consistently - which is the point. The alternative, a caller passing
    an ``exclude`` list it remembered to build, is how the choice got
    ignored: the one real call site passed none at all, so every
    configured server was built and the user's "off" meant nothing while
    the config and the UI both showed it as off.

    A server nobody has an opinion about is not in this set, so the
    default stays "configured means on" and a toggle is what turns one
    off.

    :return: Server names to withhold; empty when nothing is switched off.
    """
    try:
        from plugin_system.chat_integration import get_plugin_manager

        manager = get_plugin_manager()
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - no manager, no choice
        # Not warmed yet (a standalone call, a test, an import): the
        # config is then the only readable expression of the choice, so
        # fall back to reading it directly rather than assuming "on".
        return _config_disabled_servers()
    try:
        entries = manager.registry.list_plugins()
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - registry unreadable
        return _config_disabled_servers()
    off: set[str] = set()
    for entry in entries:
        plugin_id = getattr(entry.metadata, "id", "")
        if not str(plugin_id).startswith(_MCP_PLUGIN_PREFIX):
            continue
        if str(getattr(entry, "state", "")).lower() in {
            "disabled",
            "disabled_by_config"}:
            off.add(str(plugin_id).removeprefix(_MCP_PLUGIN_PREFIX))
    return off


def _config_disabled_servers() -> set[str]:
    """Servers the configuration marks ``enabled: false``, read directly.

    The fallback when the plugin system is not warm: it reads the same
    choice, from the place it is written.

    :return: Server names withheld by configuration.
    """
    try:
        config = _load_config()
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - unreadable config
        return set()
    return {
        str(name)
        for name, entry in config.items()
        if isinstance(entry, dict) and entry.get("enabled", True) is False
    }


def build_mcp_toolsets(
    *, refresh: bool = False, exclude: frozenset[str] = frozenset()
) -> list[Any]:
    """Build one toolset per enabled MCP server (cached per process).

    Toolset objects are shared across requests; the stdio transports
    underneath default to keep-alive, so server subprocesses persist
    instead of respawning per chat message. Each agent run still opens
    its own session through the framework lifecycle, and the
    resilient wrapper degrades a dead server to "no tools" rather
    than failing the turn.

    The user's choice decides what builds: a server the user switched
    OFF - through the configuration's ``enabled: false`` or the UI toggle,
    which are the same choice read from the same registry - is not built,
    EVER, whether or not the caller remembered to pass an exclude list.

    That last clause is the whole change. The exclusion used to be the
    caller's job, and the one real call site passed nothing, so every
    configured server was built and started: a server the config said
    was disabled and the UI showed as disabled still spawned its
    subprocess and spent its context. A choice the user made must not
    depend on a caller remembering.

    :param refresh: Rebuild instead of reusing cached toolsets.
    :param exclude: Extra server keys to withhold, on top of the ones the
        user has already switched off (a narrower build for one caller).
        Filtering applies on top of the full cache, so toggling needs
        no rebuild and never disturbs live transports.
    :return: Toolsets ready for ``Agent(toolsets=[...])``.
    """
    # The user's own off-switch, honoured here rather than left to the
    # caller (see the docstring): a disabled server is not handed to an
    # agent, and its subprocess is never started for it.
    withhold = set(exclude or ()) | user_disabled_servers()
    cache = _STATE[_CACHE_KEY]
    if cache and not refresh:
        # NOTE: Exclusion filters the cached build (see docstring).
        return [ts for name, ts in cache.items() if name not in withhold]

    toolsets: dict[str, Any] = {}
    for name, entry in _load_config().items():
        if not isinstance(entry, dict):
            continue
        if name in withhold:
            # The user switched this one off: not built, and its server
            # never started. Starting it "anyway because the covenant
            # happened to be called" is the behaviour being removed.
            continue
        # NOTE: No config `enabled` check here — enablement is plugin
        # state (see docstring); the loader syncs config-off servers
        # to disabled plugins at warmup.
        built = _build_one_toolset(name, entry)
        if built is None:
            continue
        toolsets[name] = built
        logger.debug("MCP toolset ready: {}", name)
    _STATE[_CACHE_KEY] = toolsets
    _STATE[_NAMES_KEY] = sorted(toolsets)
    return list(toolsets.values())


def mcp_toolset_names() -> list[str]:
    """Names from the most recent build (for diagnostics)."""
    return list(_STATE[_NAMES_KEY])


def named_mcp_toolsets() -> list[tuple[str, Any]]:
    """The built toolsets WITH their server names, newest build first.

    The name is not an attribute of the toolset — it is the key it is cached
    under, because a toolset is a wrapper around a transport and the server
    identity never reaches it. Callers that need to address one server (the
    direct-call route does: ``/api/mcp/{server}/tools/{tool}``) would otherwise
    be guessing at attributes that do not exist.

    :return: ``[(server_name, toolset), ...]``.
    """
    build_mcp_toolsets()
    return list(_STATE[_CACHE_KEY].items())


__all__ = ["build_mcp_toolsets", "mcp_toolset_names", "named_mcp_toolsets"]
