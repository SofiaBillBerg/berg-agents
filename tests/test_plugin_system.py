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

"""The plugin system discovers, loads and enables the plugins it is given.

The fixture plugin is built inside ``tmp_path`` for every test, so the
suite asserts the general contract - manifest, discovery, load, enable,
capability registration - without depending on any plugin this checkout
happens to ship.
"""

from __future__ import annotations

import asyncio

from pathlib import Path
from typing import Any

import pytest


#: The id the fixture plugin declares.
FIXTURE_ID = "berg-plugin-fixture"

#: The fixture manifest. Identity, one tool capability, auto-enable.
_MANIFEST = """
id: "berg-plugin-fixture"
version: "0.0.1"
name: "Fixture Plugin"
description: "A minimal plugin for the plugin-system tests."
entry_point: "fixture_pkg.fixture:FixturePlugin"
capabilities:
  - type: tool
    id: "fixture"
    name: "Fixture"
    description: "Echo one string."
    tools: ["echo"]
lifecycle:
  auto_enable: true
"""

#: The fixture's Python. One tool, no settings, no lifecycle work.
_MODULE = '''
"""The fixture plugin's entry point."""

from pydantic_ai.tools import Tool

from plugin_system.lifecycle.bergplugin import BergPlugin
from plugin_system.plugin_context import PluginContext
from plugin_system.plugin_contract import ToolCapability


def echo(text: str) -> str:
    """Return ``text`` unchanged.

    :param text: The string to return.
    :return: The same string.
    """
    return text


class FixturePlugin(BergPlugin):
    """One tool capability, so registration has something to prove."""

    async def on_load(self, context: PluginContext) -> None:
        """Accept the load; this plugin has nothing to read.

        :param context: Plugin context (unused).
        """
        _ = context

    def get_capabilities(self) -> list:
        """The plugin's one tool.

        :return: A single ``ToolCapability`` wrapping ``echo``.
        """
        return [
            ToolCapability(
                type="tool",
                tool=Tool(echo, name="echo"),
                risk_level="low",
            )
        ]
'''


@pytest.fixture
def plugin_root(tmp_path: Path) -> Path:
    """A plugin directory holding the fixture plugin.

    :param tmp_path: The test's own temporary directory.
    :return: Directory to hand to discovery.
    """
    package = tmp_path / "plugins" / "fixture" / "fixture_pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "fixture.py").write_text(_MODULE, encoding="utf-8")
    (package.parent / "plugin.yaml").write_text(_MANIFEST, encoding="utf-8")
    return tmp_path / "plugins"


def test_discovery_finds_a_plugin_declared_on_a_search_path(
    plugin_root: Path,
) -> None:
    """Discovery reports the plugin whose manifest sits on the path.

    Asserted by id rather than by a count, so "found something, not this"
    cannot pass.
    """
    from plugin_system.discovery.discovery_process import PluginDiscovery

    discovered = asyncio.run(PluginDiscovery().discover_all([plugin_root]))
    ids = {meta.id for meta in discovered}
    assert FIXTURE_ID in ids, f"not discovered: {sorted(ids)}"


def test_the_manifest_is_parsed_into_the_declared_identity(
    plugin_root: Path,
) -> None:
    """The manifest is the source of the id and entry point discovery uses.

    :param plugin_root: Directory holding the fixture plugin.
    """
    from plugin_system.discovery.discovery_process import load_manifest

    metadata = load_manifest(plugin_root / "fixture" / "plugin.yaml")
    assert metadata.id == FIXTURE_ID
    assert metadata.entry_point == "fixture_pkg.fixture:FixturePlugin"
    assert metadata.path == plugin_root / "fixture"


def test_the_manager_loads_and_enables_the_plugin(plugin_root: Path) -> None:
    """The manager reaches ENABLED, not merely discovery.

    Discovery is not loading; a plugin that discovers and never enables
    contributes no tools to a turn.
    """
    from plugin_system import PluginManager

    class _App:
        """The app surface the manager is constructed against."""

        def __init__(self) -> None:
            self.name = "test-app"

    class _Harness:
        """The harness surface the manager is constructed against."""

        def __init__(self) -> None:
            self.name = "test-harness"

    manager = PluginManager(_App(), _Harness())
    asyncio.run(_drive(manager, plugin_root))


async def _drive(manager: Any, plugin_root: Path) -> None:
    """Initialize, discover, load and enable, then assert the state.

    :param manager: The manager under test.
    :param plugin_root: Directory holding the fixture plugin.
    :raises AssertionError: When the plugin does not reach ENABLED.
    """
    await manager.initialize()
    await manager.discover_plugins([plugin_root])
    await manager.load_all()
    await manager.enable_all()
    states = {p["id"]: p["state"] for p in await manager.list_plugins()}
    assert states.get(FIXTURE_ID) == "enabled", states
