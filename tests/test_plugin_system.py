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

"""The plugin system discovers, loads and serves its plugins.

Consolidated from three earlier scratch files that each covered part of
this and asserted nothing: they logged progress and swallowed every
exception, so they passed whether or not discovery worked. Two of them
also wrote todo files into the repository instead of a temp directory.

This file covers the same ground with assertions, and writes only to
``tmp_path``.
"""

from __future__ import annotations

import asyncio

from pathlib import Path
from typing import Any

import pytest


#: The checkout's plugin directory, from this file's location.
PLUGINS_DIR = Path(__file__).parent.parent / "berg_plugins"

#: The plugin every other test in the tree depends on.
SHARED_TODO_ID = "berg-plugin-shared-todo"


def test_discovery_finds_the_shared_todo_plugin() -> None:
    """Discovery finds the plugin the rest of the app is built on.

    Shared-todo is the plan store berg's agents read and write, so
    discovery failing for it would be a outage, not a detail. Asserted by
    id rather than by a count, so "found three things, none of them ours"
    cannot pass.
    """
    from plugin_system.discovery.discovery_process import PluginDiscovery

    discovered = asyncio.run(PluginDiscovery().discover_all([PLUGINS_DIR]))
    ids = {meta.id for meta in discovered}
    assert SHARED_TODO_ID in ids, f"not discovered: {sorted(ids)}"


def test_the_shared_todo_manifest_declares_its_identity() -> None:
    """plugin.yaml parses and names the plugin discovery reports.

    The manifest is the source of the id and version discovery answers
    with, so a manifest that no longer parses is a plugin that silently
    stops being discoverable.
    """
    import yaml

    manifest = PLUGINS_DIR / "shared-todo" / "plugin.yaml"
    data: dict[str, Any] = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    assert data["id"] == SHARED_TODO_ID
    assert data["name"]
    assert data["entry_point"]


def test_the_shared_todo_plugin_contributes_no_capabilities() -> None:
    """The plan store's tools are berg's own, so the plugin registers none.

    The tools used to live here, and ``get_plan_store_tools`` had to
    resolve them for every agent while IGNORING the manifest's role
    list, because a manifest edit had silently taken the plan store away
    from a turn. They moved to ``berg_agents.plans``; registering them
    here as well would be a second registration of one tool set, which
    is the near-duplicate the project rule removes - and two
    capabilities sharing a native tool id is a construction failure.
    """
    from shared_todo import SharedToDoPlugin

    assert SharedToDoPlugin().get_capabilities() == []


def test_the_plugin_manager_loads_and_enables_shared_todo() -> None:
    """The manager reaches ENABLED for the plugin, not merely discovers it.

    Discovery is not loading; a plugin that discovers and never enables
    answers with no tools at all, which is what the log-only version of
    this test could not see.
    """
    from plugin_system import PluginManager

    class _App:
        """The app surface the manager is constructed against."""

        def __init__(self) -> None:
            self.name = "test-app"

    class _Harness:
        def __init__(self) -> None:
            self.name = "test-harness"

    manager = PluginManager(_App(), _Harness())
    asyncio.run(_drive(manager))


async def _drive(manager: Any) -> None:
    """Initialize, discover, load and enable, then report the final state.

    :param manager: The manager under test.
    :raises AssertionError: When the plugin does not reach ENABLED.
    """
    await manager.initialize()
    await manager.discover_plugins([PLUGINS_DIR])
    await manager.load_all()
    await manager.enable_all()
    states = {p["id"]: p["state"] for p in await manager.list_plugins()}
    assert states.get(SHARED_TODO_ID) == "enabled", states


@pytest.mark.parametrize(
    "tool_name", ["create_todo", "list_todos", "complete_todo", "add_subtask"]
)
def test_the_plan_tools_are_importable(tool_name: str) -> None:
    """The tool names berg binds by are importable from BERG.

    They moved out of the plugin and into ``berg_agents.plans``, so the
    import that matters is berg's own - and a plan store that only
    existed inside a plugin would keep failing here.
    """
    from berg_agents.plans import tools

    assert callable(getattr(tools, tool_name))
