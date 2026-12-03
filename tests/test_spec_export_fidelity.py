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

"""An exported spec must describe the agent that actually runs.

Sofia's complaint, verbatim: the export is "very vanilla and doesn't have
all that would be expected" - comparing ``agent_specs/planner/planner.yaml``
against the planner in the app showed a file describing no agent in
particular. The cause was that the export wrote five of the thirteen
fields ``AgentSpec`` accepts, and none of the profile's own
characteristics, so every agent exported to nearly the same shape.

The fix writes the agent's real differences - its retry budget, its
output type, its deps type - and reports the two things a spec file
cannot carry: the capability flags this agent switched OFF, and the
agent's own tools. The second is read from a BUILT agent rather than a
hand-written list, because a list goes stale the day a factory changes
and then lies with a straight face.

These assertions are the anti-vanilla contract: each one fails when the
export stops describing a specific agent.
"""

from __future__ import annotations

from berg_agents.agent_utilities.spec_export import exportable
import pytest


@pytest.fixture
def planner() -> dict:
    """The planner's export, once per test that needs it."""
    return exportable("planner")


@pytest.fixture
def guardian() -> dict:
    """The guardian's export."""
    return exportable("guardian")


def test_the_planners_own_retry_budget_is_exported(planner: dict) -> None:
    """The planner retries less than the generalist, and the file says so.

    ``_PLANNER`` carries ``retries={'output': 2, 'tools': 2}`` against the
    generalist's 3/3. An export that omits it describes an agent that
    retries differently from the one that runs.
    """
    assert planner["spec"]["retries"] == {"output": 2, "tools": 2}


def test_the_planners_deps_type_is_reported_not_faked(planner: dict) -> None:
    """``PlannerDeps`` is reported, not written as a schema that will not build.

    ``AgentSpec`` takes ``deps_schema`` as a dict and a name-only dict does
    not build, so a spec that declared it produced a file that failed on
    its first build. The name belongs in the report.
    """
    assert "deps_schema" not in planner["spec"]
    assert planner["python_only"]["deps_type"] == "PlannerDeps"


def test_the_guardians_output_type_is_reported_not_faked(
    guardian: dict,
) -> None:
    """The guardian returns a decision, not free text.

    A spec cannot carry it (a name-only dict does not build), so the
    export names it in the report and leaves the file valid.
    """
    assert "output_schema" not in guardian["spec"]
    assert guardian["python_only"]["output_type"] == "GuardianDecision"
    assert guardian["python_only"]["deps_type"] == "GuardianDeps"


def test_an_agent_with_no_own_values_writes_none_of_them(planner: dict) -> None:
    """The additions are conditional, not boilerplate in every file.

    A field is written when the agent's value DIFFERS from the
    generalist's - so a spec for an agent that matches the default is
    not filled with restatements of it.
    """
    general = exportable("general")
    assert "retries" not in general["spec"]
    assert "python_only" not in general or not general["python_only"]
    assert "retries" in planner["spec"]


def test_the_capability_flags_switched_off_are_reported(
    planner: dict, guardian: dict
) -> None:
    """A spec's silence about a capability must be legible.

    The planner and the guardian have no MCP toolsets; that is a choice,
    and a user comparing an exported file against the roster needs to see
    which agents chose what rather than guessing at an omission.
    """
    assert planner["withheld"] == ["mcp_toolsets"]
    assert guardian["withheld"] == ["mcp_toolsets"]
    assert exportable("general")["withheld"] == []


def test_the_implementation_agents_withheld_flags_are_reported() -> None:
    """The implementer's restrictions are the widest set, so it proves
    the report is not hardcoded to one agent.
    """
    withheld = exportable("implementation")["withheld"]
    assert "ask_user" in withheld
    assert "skills" in withheld
    assert "web_tools" in withheld


def test_the_agents_own_tools_are_named_from_the_built_agent(
    planner: dict, guardian: dict
) -> None:
    """The planner's tools are the difference between it and the roster.

    Read from a built agent, so a factory that gains or loses a tool
    cannot leave this report lying.
    """
    assert planner["own_tools"] == [
        "decompose_task",
        "estimate_task_complexity"]
    assert guardian["own_tools"] == ["assess_task_risk", "check_hitl_policy"]
    # The generalist adds none of its own, and says so.
    assert exportable("general")["own_tools"] == []


def test_a_user_installed_agent_reports_only_its_spec() -> None:
    """A spec agent carries no profile, so there is nothing to add.

    Its spec IS its description - the report must not invent profile
    fields for an agent that has none. The lookup itself is what returns
    None, so the guard is asserted where it lives.
    """
    from berg_agents.agent_utilities.spec_export import profile_for

    assert profile_for("no-such-agent") is None
    assert profile_for("planner") is not None


def test_the_exported_spec_round_trips_through_agentspec(planner: dict) -> None:
    """The dict is a valid ``AgentSpec`` - it can be read back.

    A spec that only exists as a dict the exporter prints would be a
    dead end; the point is a file the user can edit and berg can build.
    """
    from pydantic_ai import AgentSpec

    spec = planner["spec"]
    parsed = AgentSpec.from_dict(spec)
    assert parsed.name == "planner"
    assert parsed.retries == {"output": 2, "tools": 2}
    assert parsed.tool_timeout is None  # not declared: berg's default applies
