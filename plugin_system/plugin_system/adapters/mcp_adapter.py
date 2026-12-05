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

"""Front one MCP server (.berg-agents /mcp.json entry) as a plugin.

Migration-guide Phase 1: MCP servers keep working exactly as before —
no configuration file moves and no rewrites. Each server becomes one
``MCPPluginAdapter`` exposing an ``MCPCapability`` descriptor, so
servers gain plugin lifecycle, events, and UI visibility while the
chat agent keeps attaching their toolsets through the existing
:mod:`berg_agents.tools.mcp_toolsets` path.
"""

from __future__ import annotations

import logging

from typing import Any

from berg_agents.config.paths import resolve_config_dir
from plugin_system.discovery.plugin_metadata import PluginMetadata
from plugin_system.discovery.plugin_sources import PluginSource
from plugin_system.lifecycle.bergplugin import BergPlugin
from plugin_system.plugin_context import PluginContext
from plugin_system.plugin_contract import MCPCapability, PluginCapability


logger = logging.getLogger(__name__)

#: Entry point shared by every MCP plugin (the server key travels via
#: per-plugin settings, see register_mcp_plugins).
ENTRY_POINT = "plugin_system.adapters.mcp_adapter:MCPPluginAdapter"


def mcp_plugin_id(server_name: str) -> str:
    """Plugin id for an MCP server (``berg-plugin-mcp-<name>``).

    :param server_name: MCP server key from .berg-agents /mcp.json.
    :return: Namespaced plugin identifier.
    """
    return f"berg-plugin-mcp-{server_name}"


class MCPPluginAdapter(BergPlugin):
    """Wraps one MCP server as a plugin.

    The server key arrives via plugin settings (``server_name``),
    seeded by :func:`register_mcp_plugins` — the shared entry point
    cannot carry per-server arguments. Live tool enumeration stays
    with the toolset layer (it needs a running session); this adapter
    owns descriptor, lifecycle, and events.
    """

    def __init__(self) -> None:
        """Initialize the adapter (descriptor loads in on_load)."""
        super().__init__()
        self.server_name = ""
        self.server_type = ""
        self.enabled = True
        self.sensitive = False

    async def on_load(self, context: PluginContext) -> None:
        """Read the server entry from .berg-agents /mcp.json.

        :param context: Plugin context carrying ``server_name`` settings.
        """
        self._set_event_bus(context.event_bus, context.plugin_id)
        server_name = (context.settings or {}).get("server_name", "")
        if not server_name:
            logger.warning(
                "MCP plugin %s has no server_name setting", context.plugin_id
            )
            return
        # NOTE: Reuses the chat MCP config reader so transport rules
        # stay identical between the adapter and the chat agent.
        from berg_agents.tools.mcp import is_sensitive_server
        from berg_agents.tools.mcp_toolsets import (
            _load_config,  # ruff: ignore[import-private-name]
        )

        entry = _load_config().get(server_name)
        if not isinstance(entry, dict):
            logger.warning(
                "MCP server %r not in .berg-agents, skipping", server_name
            )
            return
        self.server_name = server_name
        self.server_type = str(entry.get("type", "")).strip().lower()
        self.enabled = entry.get("enabled", True) is not False
        self.sensitive = is_sensitive_server(server_name)
        logger.info(
            "MCP plugin loaded: %s (%s, sensitive=%s)",
            server_name,
            self.server_type,
            self.sensitive,
        )

    async def on_enable(self, context: PluginContext) -> None:
        """Announce the server as live on the event bus.

        The adapter owns lifecycle and events, so enabling one is a fact
        other plugins and the UI can observe — not just a log line. The
        payload carries the descriptor's own fields (type, sensitivity)
        because a listener deciding whether to warn about a sensitive
        server should not have to re-read the config to find out.

        :param context: Plugin context.
        """
        await self.emit(
            "mcp.enabled",
            {
                "server": self.server_name,
                "type": self.server_type,
                "sensitive": self.sensitive},
        )
        logger.info("MCP plugin enabled: %s", self.server_name)

    async def on_error(self, context: PluginContext, error: Exception) -> None:
        """Record the failure against this server, then re-raise nothing.

        The base implementation logs against the plugin id alone; this
        adapter knows WHICH server failed and whether it was ever
        successfully read, so the event carries both. A server that
        failed during ``on_load`` has no ``server_name`` yet, and saying
        so is the difference between "MCP broke" and "this config entry
        is unreadable".

        :param context: Plugin context.
        :param error: The failure the manager caught.
        """
        await self.emit(
            "mcp.error",
            {
                "server": self.server_name or "(unread config)",
                "type": self.server_type,
                "error": f"{type(error).__name__}: {error}"},
        )
        logger.error("MCP plugin %s failed: %s", self.server_name, error)

    async def on_config_change(
        self, context: PluginContext, new_config: dict[str, Any]
    ) -> None:
        """Re-read the server entry when .berg-agents/mcp.json changes.

        The same read ``on_load`` does, because the same things can
        change: the server can be enabled or disabled, its transport
        swapped, or its sensitivity re-declared. Without this the adapter
        keeps the descriptor it loaded at boot and a config edit takes
        effect only on restart — which reads as "the toggle did
        nothing".

        :param context: Plugin context.
        :param new_config: The plugin's new settings, carrying the
            ``server_name`` this adapter reads.
        """
        server_name = (new_config or {}).get("server_name", "")
        if not server_name:
            logger.warning(
                "MCP plugin %s lost its server_name on config change",
                context.plugin_id,
            )
            return
        from berg_agents.tools.mcp import is_sensitive_server
        from berg_agents.tools.mcp_toolsets import (
            _load_config,  # ruff: ignore[import-private-name]
        )

        entry = _load_config().get(server_name)
        if not isinstance(entry, dict):
            logger.warning(
                "MCP server %r no longer in .berg-agents, skipping", server_name
            )
            return
        self.server_name = server_name
        self.server_type = str(entry.get("type", "")).strip().lower()
        self.enabled = entry.get("enabled", True) is not False
        self.sensitive = is_sensitive_server(server_name)
        logger.info("MCP plugin reloaded: %s", server_name)

    async def on_disable(self, context: PluginContext) -> None:
        """Disable the plugin (toolset sessions close via their owner).

        :param context: Plugin context.
        """
        logger.info("MCP plugin disabled: %s", self.server_name)

    async def on_unload(self, context: PluginContext) -> None:
        """Unload the plugin.

        :param context: Plugin context.
        """
        logger.info("MCP plugin unloaded: %s", self.server_name)

    def get_capabilities(self) -> list[PluginCapability]:
        """Return the MCP server descriptor (empty when unloaded).

        :return: One ``MCPCapability`` once on_load read the configuration file in .berg-agents directory.
        """
        if not self.server_name:
            return []
        return [
            MCPCapability(
                id=self.server_name,
                server_type=self.server_type,
                enabled=self.enabled,
                sensitive=self.sensitive,
                tool_prefix=f"mcp_{self.server_name}_",
            )
        ]


def build_mcp_metadata(
    server_name: str, server_type: str = ""
) -> PluginMetadata:
    """Build registry metadata for one MCP server.

    :param server_name: MCP server key from .berg-agents /mcp.json.
    :param server_type: Transport kind (``remote``/``local``/``""``).
    :return: Plugin metadata pointing at the shared adapter entry point.
    """
    return PluginMetadata(
        id=mcp_plugin_id(server_name),
        version="0.0.1",
        name=f"MCP: {server_name}",
        description=(
            f"MCP server '{server_name}' ({server_type or 'unknown type'}). "
            "Tools attach to the chat agent via its toolset."
        ),
        source=PluginSource.LOCAL,
        path=resolve_config_dir(),
        entry_point=ENTRY_POINT,
        tags=["mcp"],
    )


def describe_mcp_server(server_name: str) -> dict[str, Any] | None:
    """Describe an MCP server from configuration without a running plugin.

    Used for descriptors of disabled plugins (whose capabilities are
    unregistered): same reader as the adapter and the chat toolsets.

    :param server_name: MCP server key from .berg-agents /mcp.json.
    :return: Capability-style descriptor, or None when unconfigured.
    """
    from berg_agents.tools.mcp import is_sensitive_server
    from berg_agents.tools.mcp_toolsets import (
        _load_config,  # ruff: ignore[import-private-name]
    )

    entry = _load_config().get(server_name)
    if not isinstance(entry, dict):
        return None
    return {
        "type": "mcp",
        "id": server_name,
        "name": server_name,
        "server_type": str(entry.get("type", "")).strip().lower(),
        "enabled": entry.get("enabled", True) is not False,
        "sensitive": is_sensitive_server(server_name)}


async def register_mcp_plugins(manager: Any) -> list[str]:
    """Register every configured MCP server as an adapter plugin.

    Uses the manager's existing machinery only: metadata goes into the
    registry, the server key goes into per-plugin settings (unpersisted),
    and the standard load_all/enable_all lifecycle picks them up.

    :param manager: Initialized ``PluginManager``.
    :return: Registered plugin ids.
    """
    # NOTE: Same config reader as the chat toolsets — adapter and chat
    # can never disagree about which servers exist.
    from berg_agents.tools.mcp_toolsets import (
        _load_config,  # ruff: ignore[import-private-name]
    )
    from plugin_system.exceptions import PluginError

    registered: list[str] = []
    for server_name, entry in _load_config().items():
        if not isinstance(entry, dict):
            continue
        metadata = build_mcp_metadata(
            server_name, str(entry.get("type", "")).strip().lower()
        )
        if manager.registry.get(metadata.id) is not None:
            continue
        try:
            await manager.registry.register(metadata)
        except PluginError as exc:
            logger.warning("MCP plugin registration skipped: %s", exc)
            continue
        # NOTE: persisted. The server key must survive a restart: an
        # in-memory cache dies with the process, so every adapter
        # reloaded with empty settings (observed as "has no server_name
        # setting" spam at startup and inert MCP plugins).
        await manager.config_manager.update(
            metadata.id, {"server_name": server_name}, persist=True
        )
        registered.append(metadata.id)
        logger.info("MCP plugin registered: %s", metadata.id)
    return registered


async def sync_mcp_config_states(manager: Any) -> None:
    """Align plugin states with ``enabled: false`` configuration entries.

    Runs once after enable_all at warmup: config-off servers move to
    disabled state so the config kill-switch works through the same
    mechanism as the UI toggles (and the chat exclusion sets pick
    them up). Never enables anything — user toggles are one-way here.

    :param manager: Initialized ``PluginManager`` with MCP plugins.
    """
    from berg_agents.tools.mcp_toolsets import (
        _load_config,  # ruff: ignore[import-private-name]
    )

    config = _load_config()
    for mcp_entry in manager.registry.list_plugins():
        plugin_id = mcp_entry.metadata.id
        if not plugin_id.startswith("berg-plugin-mcp-"):
            continue
        server_name = plugin_id.removeprefix("berg-plugin-mcp-")
        cfg = config.get(server_name)
        config_off = (
            not isinstance(cfg, dict) or cfg.get("enabled", True) is False
        )
        if config_off:
            try:
                await manager.disable_plugin(plugin_id)
                logger.info(
                    "MCP plugin disabled by configuration: %s", server_name
                )
            except Exception as exc:
                logger.warning("MCP configuration sync failed: %s", exc)
