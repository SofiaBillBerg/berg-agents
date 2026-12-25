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

"""A user-installed spec agent builds through the ONE construction path.

A spec used to branch at the end of ``_assemble``: pydantic-ai's
``Agent.from_spec`` instead of berg's deep entry point - a second
construction with no subagent engine, no teams and no bus, so a
user-installed agent was not the peer the roster promises it is. These
tests pin the unification: a spec's declarations (capabilities AND
fields) cross into the same deep build every other agent gets, berg's
copy of a declared capability is dropped rather than duplicated, and
the session-scoped state a file cannot know is bound by berg.
"""

from __future__ import annotations

from typing import Any

import pytest

from pydantic_ai import AgentSpec

from berg_agents.agents.build import build_agent


def _tree(agent: Any) -> list[Any]:
    """Every capability in the built agent's tree.

    :param agent: The agent just built.
    :return: The capability instances, parents before children.
    """
    out: list[Any] = []

    def walk(cap: Any) -> None:
        out.append(cap)
        for child in getattr(cap, "capabilities", None) or []:
            walk(child)

    root = getattr(agent, "root_capability", None)
    if root is not None:
        walk(root)
    return out


def _build_spec(agent: str, **fields: Any) -> Any:
    """One spec agent, built through the one entry point.

    The session id is the agent's own name, so an assertion about
    session-scoped state has a value to expect. Capabilities are passed
    in the MAPPING form (``{'RunawayGuard': {'limit': 7}}``) - the shape
    ``AgentSpec.from_file`` parses a YAML file's ``- Name: {args}``
    into, which is what a user's installed file carries.

    :param agent: The spec agent's name.
    :param fields: The spec's own declared fields and capabilities.
    :return: The built agent.
    """
    spec = AgentSpec.from_dict({"name": agent, "model": "", **fields})
    return build_agent(agent, spec=spec, session_id=agent)


def test_a_spec_agent_is_a_peer_with_the_deep_wiring() -> None:
    """The whole point: a spec agent carries the subagent engine.

    ``_task_manager`` is what the deep entry point wires - the registry,
    the teams and the message bus ride on it. A spec agent without it
    could neither delegate nor be addressed as a peer.
    """
    agent = _build_spec("probe-deep", capabilities=[{"ToolSearch": {}}])
    assert getattr(agent, "_task_manager", None) is not None


def test_a_declared_capability_replaces_bergs_copy_exactly_once() -> None:
    """One guard, carrying the spec's limit and berg's session.

    The library refuses two capabilities sharing a native tool id, so
    berg's copy is dropped when the spec declares one - and the declared
    one arrives with berg's session bound, or it is a guard that never
    counts.
    """
    agent = _build_spec(
        "probe-guard", capabilities=[{"RunawayGuard": {"limit": 7}}]
    )
    guards = [c for c in _tree(agent) if type(c).__name__ == "RunawayGuard"]
    assert len(guards) == 1
    assert guards[0].limit == 7
    assert guards[0].session_id == "probe-guard"


def test_a_spec_that_declares_nothing_keeps_bergs_own_guards() -> None:
    """An empty declaration is not a stripped agent.

    berg's own capability list still rides, including the session-bound
    guard the profile asks for.
    """
    agent = _build_spec("probe-bare")
    guards = [c for c in _tree(agent) if type(c).__name__ == "RunawayGuard"]
    assert guards
    assert guards[0].session_id == "probe-bare"


def test_the_specs_declared_fields_cross() -> None:
    """A declared budget, end strategy and settings are the agent's.

    The old path reached these through the library's from_spec merge;
    building from agent_kwargs alone has to write them in, or a file
    that declares them is decorative. ``_max_tool_retries`` is the
    budget the entry point binds - the entry point takes an int, so it
    is the observable surface of a declared retry count.
    """
    agent = _build_spec(
        "probe-fields",
        retries=5,
        end_strategy="exhaustive",
        model_settings={"temperature": 0.3},
    )
    assert agent._max_tool_retries == 5
    assert agent.end_strategy == "exhaustive"
    assert agent.model_settings["temperature"] == pytest.approx(0.3)


def test_a_spec_built_as_a_peer_does_not_coordinate() -> None:
    """Inside delegation, a spec agent carries no subagent engine.

    Building the coordinating agent compiles every roster peer at
    construction time. When the peer is a spec agent, the spec branch
    used to drop ``_inside_delegation``, so the peer built as a
    coordinator again and compiled the roster again — unbounded
    recursion that took the whole chat turn down with it. The flag
    either crosses, or construction never terminates.
    """
    spec = AgentSpec.from_dict({"name": "probe-peer", "model": ""})
    agent = build_agent(
        "probe-peer",
        spec=spec,
        session_id="probe-peer",
        _inside_delegation=True,
    )
    assert getattr(agent, "_task_manager", None) is None


def test_a_spec_resolved_by_name_does_not_coordinate_as_a_peer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The by-name spec branch forwards the flag the same way.

    Same seam, second branch: an installed agent addressed by name
    reaches the peer factory through roster compilation, so dropping
    the flag there recurses exactly as the explicit-spec branch did.
    """
    import berg_agents.agents.build as build_module

    spec = AgentSpec.from_dict({"name": "probe-by-name", "model": ""})
    monkeypatch.setattr(
        build_module,
        "_spec_for",
        lambda name: spec if name == "probe-by-name" else None,
    )
    agent = build_agent(
        "probe-by-name", session_id="probe-by-name", _inside_delegation=True
    )
    assert getattr(agent, "_task_manager", None) is None
