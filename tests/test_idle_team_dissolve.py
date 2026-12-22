# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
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
# along with this program.  If not, see <https://www.gnu.org/licenses/agpl-3.0.html>.

"""An idle team must not block the next team spawn.

pydantic_deep's team state lives in a closure inside its team toolset, so a
team whose members are finished - or whose process restarted - still makes
``spawn_team`` answer "A team is already active". The arm wraps that
toolset's own ``spawn_team`` so it dissolves an idle team first, while a
team with a running member stays intact.
"""

from __future__ import annotations

import asyncio

from types import SimpleNamespace
from typing import Any

import pytest

from berg_agents.coordination.subagents import (
    BergIdleTeamCapability,
    arm_idle_team_dissolve,
)


class _Tool:
    """The surface of a FunctionToolsetTool that the arm uses."""

    def __init__(self, call: Any) -> None:
        """Bind the async callable."""
        self.call_func = call


def _toolset(report: str) -> tuple[Any, list[str]]:
    """A real-shaped team toolset with the three tools the arm reads."""
    events: list[str] = []

    async def check(_args: dict[str, Any], _ctx: Any) -> str:
        await asyncio.sleep(0)
        events.append("check")
        return report

    async def dissolve(_args: dict[str, Any], _ctx: Any) -> str:
        await asyncio.sleep(0)
        events.append("dissolve")
        return "Team 't' dissolved."

    async def spawn(_args: dict[str, Any], _ctx: Any) -> str:
        await asyncio.sleep(0)
        events.append("spawn")
        return "Team 'next' created"

    ts = SimpleNamespace(
        id="deep-team",
        tools={
            "check_teammates": _Tool(check),
            "dissolve_team": _Tool(dissolve),
            "spawn_team": _Tool(spawn)},
    )
    return ts, events


@pytest.mark.asyncio
async def test_an_idle_team_is_dissolved_before_spawn() -> None:
    """A team with no running members is cleared so the spawn proceeds."""
    ts, events = _toolset(
        "Team 't' status:\n\nMembers:\n- readers: completed\n"
    )
    arm_idle_team_dissolve(ts)
    result = await ts.tools["spawn_team"].call_func({}, None)
    assert result == "Team 'next' created"
    assert events == ["check", "dissolve", "spawn"]


@pytest.mark.asyncio
async def test_a_running_team_is_not_dissolved() -> None:
    """A member still working owns the team; spawn must still be refused."""
    ts, events = _toolset("Team 't' status:\n\nMembers:\n- readers: running")

    async def refuse(_args: dict[str, Any], _ctx: Any) -> str:
        await asyncio.sleep(0)
        events.append("spawn")
        return "Error: A team is already active. Dissolve it first."

    ts.tools["spawn_team"].call_func = refuse
    arm_idle_team_dissolve(ts)
    result = await ts.tools["spawn_team"].call_func({}, None)
    assert "already active" in result
    assert events == ["check", "spawn"]


@pytest.mark.asyncio
async def test_no_active_team_needs_no_dissolve() -> None:
    """The common case leaves the toolset alone."""
    ts, events = _toolset("No team is active.")
    arm_idle_team_dissolve(ts)
    await ts.tools["spawn_team"].call_func({}, None)
    assert events == ["check", "spawn"]


@pytest.mark.asyncio
async def test_the_capability_arms_the_real_deep_agent_toolset() -> None:
    """The hook finds the library's deep-team toolset from the request.

    This reaches the capability through a real-shape request context, so
    the toolset id and function_tools lookup are exercised rather than a
    stand-in for the capability's wiring.
    """
    ts, events = _toolset("Team 't' status:\n\nMembers:\n- readers: completed")
    cap = BergIdleTeamCapability()
    ctx = SimpleNamespace(
        model_request_parameters=SimpleNamespace(
            function_tools=[SimpleNamespace(toolset=ts)]
        )
    )
    await cap.before_model_request(None, ctx)
    await ts.tools["spawn_team"].call_func({}, None)
    assert events == ["check", "dissolve", "spawn"]
    assert cap._armed is True
