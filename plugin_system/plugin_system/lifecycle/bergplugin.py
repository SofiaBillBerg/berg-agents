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

"""Base class for all berg_agents plugins."""

from __future__ import annotations

import logging

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from plugin_system.plugin_context import PluginContext
from plugin_system.plugin_contract import PluginCapability


if TYPE_CHECKING:
    from plugin_system.events.event_bus import EventBus

logger = logging.getLogger(__name__)


class BergPlugin(ABC):
    """Base class for all berg_agents plugins."""

    def __init__(self) -> None:
        """Initialize the plugin."""
        self._event_bus: EventBus | None = None
        self._plugin_id: str | None = None

    # === Lifecycle Hooks ===

    # ONE hook is abstract, and it is the one every plugin genuinely owes:
    # a plugin that cannot initialise cannot be enabled, and loading is
    # where it reads its settings. The rest are OPTIONAL, with real
    # defaults below.
    #
    # They were all `@abstractmethod` for a while, which is the wrong
    # tool for a lint complaint: ruff's `empty-method-without-abstract-
    # decorator` fires on an empty hook in an abstract base, and adding
    # the decorator silences it — at the price of forcing EVERY plugin to
    # declare hooks most plugins have no work for. That took all seven
    # in-tree plugins down at once with `Can't instantiate abstract
    # class ... without an implementation for ...`. A body is the
    # correct answer to "this method is empty": it is observable, and a
    # subclass overrides only the transitions it cares about.

    @abstractmethod
    async def on_load(self, context: PluginContext) -> None:
        """Read settings and prepare. Called before the plugin is enabled.

        :param context: The plugin context carrying its settings.
        """

    async def on_enable(self, context: PluginContext) -> None:
        """Called when the plugin is enabled. Optional.

        The default records the transition — a lifecycle a plugin never
        logs is one nobody can reconstruct afterwards, and a plugin that
        cares overrides this.

        :param context: The plugin context.
        """
        logger.debug("Plugin %s enabled", self._plugin_id)

    async def on_disable(self, context: PluginContext) -> None:
        """Called when the plugin is disabled. Optional.

        :param context: The plugin context.
        """
        logger.debug("Plugin %s disabled", self._plugin_id)

    async def on_unload(self, context: PluginContext) -> None:
        """Called when the plugin is unloaded. Optional.

        :param context: The plugin context.
        """
        logger.debug("Plugin %s unloaded", self._plugin_id)

    async def on_error(self, context: PluginContext, error: Exception) -> None:
        """Called when the plugin raises. Optional, and logged by default.

        Error is the one transition worth more than a debug line, so the
        default reports it; a plugin that owns recovery overrides this.

        :param context: The plugin context.
        :param error: The failure the manager caught.
        """
        logger.error(
            "Plugin %s encountered an error: %s", self._plugin_id, error
        )

    async def on_config_change(
        self, context: PluginContext, new_config: dict[str, Any]
    ) -> None:
        """Called when the plugin's configuration changes. Optional.

        The default records it; a plugin whose behaviour depends on the
        new values re-reads them, which is the only reason to override.

        :param context: The plugin context.
        :param new_config: The plugin's new settings.
        """
        logger.debug("Plugin %s configuration changed", self._plugin_id)

    async def health_check(self, context: PluginContext) -> Any:  # ruff: ignore[unused-self]
        """Check plugin health.

        :param context: The plugin context.
        :return: A HealthStatus object indicating the health of the plugin.
        """
        from plugin_system.lifecycle.health_status import HealthStatus

        return HealthStatus(status="healthy")

    # === Capabilities ===

    def get_capabilities(self) -> list[PluginCapability]:  # ruff: ignore[unused-self]
        """Return plugin capabilities."""
        return []

    def get_settings_schema(self) -> dict[str, Any] | None:
        """Return JSON schema for plugin settings."""
        return None

    # === Event Helpers ===

    async def emit(
        self,
        event_type: str,
        data: dict[str, Any] | None = None,
        correlation_id: str | None = None,
    ) -> None:
        """Emit an event from this plugin."""
        if self._event_bus and self._plugin_id:
            await self._event_bus.emit(
                event_type=event_type,
                data=data,
                source=self._plugin_id,
                correlation_id=correlation_id,
            )

    def subscribe(
        self, event_pattern: str, handler: Any, priority: int = 0
    ) -> str:
        """Subscribe to events."""
        if self._event_bus:
            return self._event_bus.subscribe(event_pattern, handler, priority)
        return ""

    def unsubscribe(self, event_pattern: str, handler: Any) -> None:
        """Unsubscribe from events."""
        if self._event_bus:
            self._event_bus.unsubscribe(event_pattern, handler)

    # === Internal methods ===

    def _set_event_bus(self, event_bus: EventBus, plugin_id: str) -> None:
        """Set the event bus (called by PluginContext)."""
        self._event_bus = event_bus
        self._plugin_id = plugin_id
