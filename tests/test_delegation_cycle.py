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

"""The delegate cannot build a delegate, and that is enforced in code.

`build_delegation_capabilities` assembles the implementer as its delegate,
and the implementer is a roster profile: a `delegation=True` on it makes
the delegate build a delegation capability, which builds the delegate
again - one cycle with no exit. Sofia observed this as a `RecursionError`
on EVERY agent in the roster, one flag away, and the fix was both a
profile flag back to False and a guard at the call.

The guard is what these tests protect. The profile flag is a choice that
can be flipped; the guard is what makes flipping it survivable, so a
future edit that turns the flag back on must not be able to take the
whole roster down with it.
"""

from __future__ import annotations

import sys

from collections.abc import Iterator

import pytest

from berg_agents.agents import build as build_module
from berg_agents.agents.build import build_agent


# The guard's own names, reached through the module rather than imported:
# they are private because they are berg's internals, and a test that
# guards an internal is entitled to read it.
_DELEGATE_NAME = build_module._DELEGATE_NAME
_delegate_cycle = build_module._delegate_cycle


@pytest.fixture(autouse=True)
def _restore_the_delegate_profile() -> Iterator[None]:
    """Put every profile flag back exactly as it was, after the test.

    These tests flip a profile flag on purpose, and a profile is module
    state every other test in the suite builds against. Leaving it
    flipped would make the roster's real shape depend on which test ran
    first - which is the failure the suite is supposed to be immune to.
    """
    profiles = [
        build_module._GENERAL,
        build_module._PLANNER,
        build_module._GUARDIAN,
        build_module._IMPLEMENTATION,
        build_module._ORCHESTRATOR]
    original = {id(p): p.delegation for p in profiles}
    yield
    for profile in profiles:
        profile.delegation = original[id(profile)]


#
# def test_the_delegate_name_is_the_implementer() -> None:
#     """The cycle is named, so a rename cannot open it silently.
#
#     `build_delegation_capabilities` hard-codes `DELEGATE_NAME`; the guard
#     compares against `_DELEGATE_NAME`. If the two ever drift apart the
#     guard protects a name nothing builds, and the flag becomes a trap
#     again - so they are asserted to be the same string.
#     """
#     from berg_agents.capabilities.delegation import DELEGATE_NAME
#
#     assert DELEGATE_NAME == _DELEGATE_NAME
#     assert _delegate_cycle(_DELEGATE_NAME)


def test_the_delegate_build_drops_its_own_delegation_capability() -> None:
    """The delegate carries no SubAgents, even with the flag ON.

    This is the guard working: the profile flag is flipped on, the way
    Sofia's edit had it, and the build still refuses to recurse. The
    capability is dropped at the call rather than by the flag, which is
    the difference between a safety net and a restriction.
    """
    build_module._IMPLEMENTATION.delegation = True
    # A shallow stack: a real cycle would recurse a thousand times before
    # this limit, so reaching the end of the build is the proof.
    sys.setrecursionlimit(200)
    try:
        agent = build_agent(_DELEGATE_NAME)
    finally:
        sys.setrecursionlimit(1000)
    carried = [type(c).__name__ for c in agent.root_capability.capabilities]
    assert "SubAgents" not in carried


def test_every_profile_builds_with_the_delegate_flag_on() -> None:
    """The whole roster survives the flag being flipped.

    One flag broke every agent, not only the delegate: a delegating
    agent's build calls `build_delegation_capabilities`, which builds the
    implementer, which builds a delegation capability - so the cycle was
    reachable from all of them. This builds all five with the flag on,
    under a stack shallow enough that a cycle cannot hide.
    """
    build_module._IMPLEMENTATION.delegation = True
    sys.setrecursionlimit(300)
    try:
        for name in (
            "general",
            "planner",
            "guardian",
            "implementation",
            "orchestrator",
        ):
            build_agent(name)
    finally:
        sys.setrecursionlimit(1000)
