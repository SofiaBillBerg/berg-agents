# Berg Agents is a sophisticated multi-agent system built on a modular, extensible architecture.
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
# along with this program.  If not, see <https://www.gnu.org/licenses/gpl-3.0.html>.

"""Teams spawned through pydantic-deep share Berg's CollabTodo store.

``spawn_team`` builds ``AgentTeam`` without ``shared_todos``, so teams
silently get the library in-memory ``SharedTodoList``. ``bind_team_shared_todo_list``
swaps the one symbol the library's spawn closure resolves, so a team
constructed through it carries a ``BergCollabTodoList`` and assigning a
task writes the todo into the bound store directory.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from berg_agents.coordination.subagents import bind_team_shared_todo_list
from berg_agents.plans.adapter import BergCollabTodoList


def test_bind_swaps_agent_team_global_and_assign_writes_store(
    tmp_path: Path,
) -> None:
    """The patched AgentTeam carries a BergCollabTodoList and assigns write into its store."""
    import pydantic_deep.features.teams.toolset as teams_toolset_module

    original = teams_toolset_module.AgentTeam
    # A coordinating agent built earlier in the suite already applied the
    # bind process-wide; the swap is then a no-op and identity holds.
    already = getattr(original, "_berg_shared_todo_list", False)
    try:
        bind_team_shared_todo_list(root_dir=str(tmp_path))
        # Idempotent: a second call must not rebind or fail.
        bind_team_shared_todo_list(root_dir=str(tmp_path))

        patched = teams_toolset_module.AgentTeam
        if not already:
            assert patched is not original
        assert getattr(patched, "_berg_shared_todo_list", False)

        team = patched(name="t", members=[], task_manager=None)
        assert isinstance(team.shared_todos, BergCollabTodoList)

        async def assign() -> None:
            await team.assign("m1", "do the thing")

        asyncio.run(assign())
        files = list(team.shared_todos.store.directory.glob("*.md"))
        assert any(f.stem == "do_the_thing" for f in files)
    finally:
        teams_toolset_module.AgentTeam = original
