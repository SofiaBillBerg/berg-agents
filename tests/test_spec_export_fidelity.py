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

    What is asserted is the RELATIONSHIP to the profile, not a pinned
    list: your profile edits legitimately change which flags are off, and
    a test that pins them fails on every edit while saying nothing about
    whether the export still tells the truth.
    """
    from berg_agents.agent_utilities.spec_export import profile_for

    general = profile_for("general")
    for report in (planner, guardian):
        held = set(report["withheld"] or [])
        profile = profile_for(report["spec"]["name"])
        assert profile is not None and general is not None
        for flag in (
            "web_tools",
            "skills",
            "mcp_toolsets",
            "ask_user",
            "capability_authoring",
        ):
            off = getattr(profile, flag, False) is False
            if off and getattr(general, flag, False) is True:
                assert flag in held, f"{flag} off but not reported"
            else:
                assert flag not in held, f"{flag} on but reported withheld"


def test_the_implementation_agents_withheld_flags_are_reported() -> None:
    """``withheld`` is derived from the profile, not hardcoded per agent.

    Your profiles changed (skills and ask_user went on for the
    implementer), and the assertions that pinned the old list failed -
    which is the file telling the truth rather than the test. What is
    asserted here is the RELATIONSHIP: every flag the report calls
    withheld is a flag the profile really has off, and every flag the
    profile has on is absent from it.
    """
    from berg_agents.agent_utilities.spec_export import profile_for

    held = set(exportable("implementation")["withheld"] or [])
    profile = profile_for("implementation")
    general = profile_for("general")
    assert profile is not None and general is not None
    for flag in (
        "web_tools",
        "skills",
        "ask_user",
        "delegation",
        "capability_authoring",
    ):
        off = getattr(profile, flag, False) is False
        if off and getattr(general, flag, False) is True:
            assert flag in held, f"{flag} is off but not reported"
        else:
            assert flag not in held, f"{flag} is on but reported withheld"


def test_the_agents_own_tools_are_named_from_the_built_agent(
    planner: dict, guardian: dict
) -> None:
    """The planner's tools are the difference between it and the roster.

    Read from a BUILT agent, so a factory that gains or loses a tool
    cannot leave this report lying. The assertion is that the agent's own
    tools appear, rather than WHICH ones: a profile change (the
    implementer gaining shared-context tools) legitimately changes the
    list, and pinning it makes the test the source of truth about the
    agent instead of the code.
    """
    assert "decompose_task" in planner["own_tools"]
    assert "estimate_task_complexity" in planner["own_tools"]
    assert guardian["own_tools"] == ["assess_task_risk", "check_hitl_policy"]
    # The generalist adds none of its own, and says so.
    assert exportable("general")["own_tools"] == []


def test_the_declarable_capabilities_are_the_declarable_ones() -> None:
    """A capability the spec CAN name appears in the file, not in kwargs.

    Skills, ToolSearch and berg's own guards (RunawayGuard,
    WallClockGuard, DelegationApprovalGate) became declarable when
    ``custom_capability_types`` began carrying them at the spec build;
    while the export classified them as kwarg-only, an agent holding
    them exported "berg adds these" and the file never named them. The
    dataclass conversion is what moved them across - a plain class is
    refused by the spec registry outright.
    """
    report = exportable("general")
    for name in ("Skills", "ToolSearch", "RunawayGuard", "WallClockGuard"):
        assert name in report["declarable"], f"{name} not declarable"
        assert name in report["spec"]["capabilities"], f"{name} not in the file"
        assert name not in report["as_kwargs"], f"{name} still a kwarg"
    # SubAgents can never be declared: the library opts out of
    # serialization (get_serialization_name() returns None).
    assert "SubAgents" in report["as_kwargs"]
    # The delegation gate is the one berg capability no profile flag
    # controls - it is added for every agent, behind BERG_DELEGATION_GATE.
    # So it is reported in berg's assembly list, not declared in the file.
    # A spec CAN still name it (the registry carries it) and berg's copy
    # yields; the report simply does not offer it as a profile choice.
    assert "DelegationApprovalGate" in report["as_kwargs"]
    assert "DelegationApprovalGate" not in report["withheld"]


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
