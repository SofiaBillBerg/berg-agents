# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture. The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or (at your
# option) any later version.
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

import logging

from pathlib import Path
from typing import Any

import pytest

from berg_agents.agent_utilities.spec_export import (
    _FLAG_CAPABILITIES,  # ruff: ignore[import-private-name]
)
from berg_agents.agent_utilities.spec_export import exportable, profile_for


logger = logging.getLogger(__name__)


@pytest.fixture
def planner() -> dict:
    """The planner's export, once per test that needs it."""
    return exportable("planner")


@pytest.fixture
def guardian() -> dict:
    """The guardian's export."""
    return exportable("guardian")


def _declarable_names() -> dict[str, Any]:
    """The capability classes a spec can name, by serialization name.

    Two sources, both authoritative and neither a list berg keeps in
    step by hand: the library's own built-ins (`pydantic_ai.capabilities`
    classes with a serialization name) and berg's
    `custom_capability_types`. A class whose
    `get_serialization_name()` returns None has opted out of spec
    serialization entirely and can never be named.
    """
    import pydantic_ai.capabilities as library

    from berg_agents.agents.build import (
        _spec_capability_types,  # ruff: ignore[import-private-name]
    )

    found: dict[str, Any] = {}
    for source in (
        vars(library),
        {c.__name__: c for c in _spec_capability_types()},
    ):
        for candidate in source.values():
            if not isinstance(candidate, type):
                continue
            getter = getattr(candidate, "get_serialization_name", None)
            if not callable(getter):
                continue
            try:
                name = getter()
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - unnameable is not a name
                logger.debug("%s is not nameable: %s", candidate.__name__, exc)
                continue
            if name:
                found[name] = candidate
    return found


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


def test_the_declarable_list_is_what_a_file_can_declare() -> None:
    """`declarable` names only capabilities a spec file can actually carry.

    This test asserted the opposite for a while - that `Skills`,
    `RunawayGuard`, `WallClockGuard` and `MCP` were NOT declarable -
    because the export then wrote bare names and those need arguments.
    The export writes three-form entries now, so an argument is not a
    wall any more: the wall is whether the declaration BUILDS, which is
    what ``_builds`` checks and what this test now holds it to.

    `ToolSearch` still ends up as a bare name - its ``__init__`` rejects
    ``function_tool_name`` while its own ``from_spec`` supplies it - so
    it models the fallback rather than the rule.
    """
    report = exportable("general")
    assert "ToolSearch" in report["declarable"], (
        "ToolSearch declares as a bare name, so a spec file can name it"
    )
    # Capabilities that need arguments stay declarable: the file writes
    # the arguments. MCP is asserted where it is carried, because the
    # generalist carries none.
    for name in ("RunawayGuard", "WallClockGuard"):
        assert name in report["declarable"], (
            f"{name} takes arguments a file can name, so it is declarable"
        )
    # CapabilityCreation can never be declared: its arguments are Python.
    # SubAgents is gone - berg's coordination is BergSubAgents now, which
    # IS declarable, so it belongs in the list above rather than here.
    for name in ("CapabilityCreation",):
        assert name not in report["declarable"]
        assert any(name in entry for entry in report["as_kwargs"])


def test_the_exported_file_builds_an_agent(tmp_path: Path) -> None:
    """The whole point: the file the export writes can be loaded back.

    A spec file that fails on its first load is worse than no export, so
    the round trip is the assertion - not a list of names that "looks"
    declarable. The model is supplied because an empty one means "berg's
    configured default", which only a real build can resolve.
    """
    import yaml

    from pydantic_ai import AgentSpec

    from berg_agents.agent_utilities import spec_export as se
    from berg_agents.agents import build as build_module

    se._PROBED.clear()
    target = tmp_path / "general.yaml"
    se.write_spec("general", target, model="ollama:bonsai-2:9b")
    body = "\n".join(
        line
        for line in target.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("#")
    )
    spec = AgentSpec.model_validate(yaml.safe_load(body))
    spec.model = "ollama:bonsai-2:9b"
    # berg's OWN loader, not a bare `Agent.from_spec`: a spec file is
    # merged with berg's assembly, which is where the web tools and the
    # rest of what the file deliberately omits come from. A bare loader
    # only builds what the file names, and so reads as an agent missing
    # half of berg.
    agent = build_module.build_agent("general", spec=spec)
    carried = {
        type(cap).__name__
        for cap in (
            getattr(agent, "_root_capability", None).capabilities
            if getattr(agent, "_root_capability", None)
            else []
        )
    }
    # The two you made declarable, carried by the rebuilt agent.
    assert {"PlanTools", "SharedContextTools"} <= carried
    # Declared by nobody: berg's assembly supplies the working ones. A
    # file that declared them could only name them native-only, which
    # fails on berg's models - so their absence from the file is the fix.
    declared = {
        str(getattr(c, "name", type(c).__name__)) for c in spec.capabilities
    }
    assert "WebSearch" not in declared, (
        "declaring WebSearch replaces berg's local-backend build with a "
        "native-only one, which fails on berg's models"
    )
    assert "RunawayGuard" in carried


def test_the_export_only_claims_capabilities_a_spec_can_name() -> None:
    """Every "declarable" claim must be nameable AND buildable by a spec.

    The export's two lists and the spec registry were three sources that
    had to agree, and nothing checked it. They did not: the export wrote
    `AskUser` into every exported spec while it was absent from
    `custom_capability_types`; `CapabilityCreation` and `CompactOnRequest`
    while neither is nameable at all; and `Skills`, `RunawayGuard`,
    `WallClockGuard` and `MCP` as BARE NAMES while their `from_spec`
    requires arguments. Each reached the user's spec file, and the first
    time one of those files was built as an agent it failed at
    construction.

    The assertion is behavioural — `from_spec()` with no arguments, which
    is exactly what a bare name in a YAML file asks for — because a list
    comparison against berg's own `custom_capability_types` passes while
    the claims are false: the declarable set spans the library, the
    harness AND berg's additions, and the argument requirement is not
    visible in any of them.
    """
    declarable = _declarable_names()
    claimed = {
        name
        for name, is_declarable in _FLAG_CAPABILITIES.values()
        if is_declarable
    }
    assert claimed, "the export claims nothing is declarable"

    unnameable = sorted(name for name in claimed if name not in declarable)
    assert not unnameable, (
        f"the export calls these declarable but no spec can name them: {unnameable}"
    )

    unbuildable = {}
    for name in sorted(claimed):
        try:
            declarable[name].from_spec()
        except TypeError as exc:
            unbuildable[name] = str(exc)[:80]
    assert not unbuildable, (
        "the export writes these as BARE NAMES in the file, but a bare "
        f"declaration cannot build them: {unbuildable}"
    )


def test_the_agents_the_export_wrote_name_only_what_builds() -> None:
    """An exported spec file's capabilities all build declared as written.

    The check above proves the CLAIMS; this proves the FILE. Sofia's
    exported specs named `AskUser` and `CapabilityCreation` at once, and
    the first time one was built as an agent it failed at construction -
    a spec that parses is not a spec that builds.
    """
    from pydantic_ai import AgentSpec

    declarable = _declarable_names()
    root = Path(__file__).resolve().parent.parent
    spec_files = sorted((root / "agent_specs").glob("*/*.yaml"))
    if not spec_files:
        pytest.skip("no exported specs in the checkout")
    for spec_file in spec_files:
        spec = AgentSpec.from_file(spec_file)
        names = [
            getattr(capability, "name", None)
            for capability in (spec.capabilities or [])
        ]
        # An empty list is legitimate: an agent whose capabilities all
        # arrive from berg's assembly rather than from the file.
        for name in names:
            assert name in declarable, (
                f"{spec_file.name} declares {name!r}, which a spec cannot name"
            )


def test_an_export_from_a_built_agent_carries_its_plugins(
    tmp_path: Path,
) -> None:
    """Exporting from an ALREADY-BUILT agent sees what a bare build cannot.

    The in-app export walks the agent the turn runs under, which the
    registry card built with the session's plugin set - so it carries
    capabilities ``build_agent`` alone never produces. Passing the built
    agent through ``exportable`` must reach the profile lookup as a NAME:
    handing it the Agent object instead reported "no profile" and wrote
    an empty file for an agent with fourteen capabilities.

    The bound is a floor, not a census: it exists so "no profile" answers
    empty rather than wrong. It went from fourteen-plus to eleven when
    the library's own ``Thinking`` capability was switched off
    (``context_manager=False, thinking=False`` - it was a duplicate of
    berg's own compaction chain and a thinking budget nobody chose), and
    one FEWER exports is the honest number now.
    """
    import yaml

    from pydantic_ai import AgentSpec

    from berg_agents.agent_utilities import spec_export as se
    from berg_agents.agents import build as build_module

    built = build_module.build_agent("general")
    report = se.exportable("general", built=built)
    # The name survived the walk: eleven capabilities, not none.
    assert len(report["declarable"]) >= 11, report["declarable"]
    # Thinking is not one of them any more, and that is the fix: berg has
    # its own compaction chain and guards, so the library's Thinking and
    # ContextManager defaults are switched off rather than duplicated.
    assert "Thinking" not in report["declarable"], report["declarable"]
    text = se.spec_text(report["spec"])
    spec = AgentSpec.model_validate(yaml.safe_load(text))
    spec.model = "ollama:bonsai-2:9b"
    # berg's own loader, which merges the file with berg's assembly - the
    # path a user's spec actually takes.
    agent = build_module.build_agent("general", spec=spec)
    carried = {
        type(c).__name__
        for c in (
            getattr(agent, "_root_capability", None).capabilities
            if getattr(agent, "_root_capability", None)
            else []
        )
    }
    assert {"PlanTools", "SharedContextTools", "Permissions"} <= carried


def test_the_permissions_capability_calls_the_gate_with_the_real_signature() -> (
    None
):
    """The gate is delegated with the library's KEYWORD-ONLY contract.

    Passing ``call`` positionally here made every tool execution in a live
    turn fail with "takes 2 positional arguments but 3 were given" - the
    turn died on the first tool. The suite stayed green because nothing ran
    a tool: this test drives the delegation the way the library does.
    """
    import inspect

    import anyio

    from berg_agents.config.permissions import Permissions

    cap = Permissions(
        mode="auto", allow_commands=["ls"], deny_commands=["rm -rf /"]
    )
    # The lists became rules, which is the other half of the wrapper.
    assert any(r.command == "ls" for r in cap._rules().rules), (
        "the config lists reached the library's gate"
    )

    # Record what the wrapper hands the library, so the contract under
    # test is berg's own delegation rather than the library's internals.
    seen: dict[str, Any] = {}

    class _StubGate:
        """Records the library call berg makes, instead of running it."""

        async def before_tool_execute(
            self, ctx: Any, **kw: Any
        ) -> dict[str, bool]:
            seen["before"] = kw
            return {"ok": True}

        async def after_tool_execute(
            self, ctx: Any, **kw: Any
        ) -> dict[str, bool]:
            seen["after"] = kw
            return {"ok": True}

    cap._gate = _StubGate()

    async def _run() -> None:
        await cap.before_tool_execute(
            None, call="CALL", tool_def="DEF", args={"a": 1}
        )
        await cap.after_tool_execute(
            None, call="CALL", tool_def="DEF", args={}, result="R"
        )

    anyio.run(_run)
    # Keyword, never positional: the library's own signature is
    # `(self, ctx, *, call, tool_def, args[, result])`.
    assert seen["before"] == {
        "call": "CALL",
        "tool_def": "DEF",
        "args": {"a": 1}}, seen["before"]
    assert seen["after"] == {
        "call": "CALL",
        "tool_def": "DEF",
        "args": {},
        "result": "R"}, seen["after"]
    # And the wrapper advertises the same shape, so a caller matching the
    # library's signature can reach it.
    params = inspect.signature(cap.before_tool_execute).parameters
    assert params["ctx"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    for name in ("call", "tool_def", "args"):
        assert params[name].kind is inspect.Parameter.KEYWORD_ONLY, name
