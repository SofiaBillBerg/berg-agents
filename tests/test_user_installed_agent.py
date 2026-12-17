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

"""A user's own agent file becomes an agent berg can actually run.

Sofia: "a user installed agent is just as valid", and a spec is "the source
of the agent's own choices". Three things had to be true for that, and none
of them were:

1. the spec's fields reached the agent - `_shared`'s allow-list did not
   carry `spec`, so `Agent.from_spec` was unreachable and a spec's own
   `retries` / `model_settings` / `tool_timeout` were dropped;
2. berg's defaults did not override the fields a spec DID declare;
3. the ONE entry point, `build_agent`, knew a user-installed agent by name
   - it did not, so an installed agent was selectable in the roster and
   then failed with "not a buildable agent".

This is the end-to-end proof of all three: a YAML file in the spec
directory, loaded, registered, and built through `build_agent` by name,
carrying its own declared values.

Run in a SUBPROCESS with `BERG_AGENTS_CONFIG_DIR` on a throwaway config,
because the settings model fixes its config path at import - an
in-process redirect cannot work, and the user's real config is never
opened.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from pathlib import Path

import pytest


#: A config whose provider declares one model, so the spec can name it.
#: ``baseURL`` is declared on purpose: a provider block without an
#: endpoint used to be pointed silently at api.openai.com, and that
#: silent paid default is gone - a missing endpoint is now the loud
#: config error it always should have been.
_CONFIG = """
{
  "providers": { "testprov": { "models": { "test-model": { "name": "test-model" } }, "options": { "baseURL": "http://localhost:11434/v1" } } }
}
"""

#: A user's own agent: the fields a person would actually write.
_SPEC = """name: myreviewer
description: Reviews a diff for correctness and risk, in my own words.
model: test-model
tool_timeout: 120
retries: 7
instructions: |
  You review changes. Read before you judge, and say what you verified.
"""

_PROBE = """
import json
from berg_agents.core.harness import Harness
from berg_agents.agent_utilities.specs import register_spec_agents
from berg_agents.agents.build import build_agent

harness = Harness(enable_inference=False)
registered = register_spec_agents(harness)
roster = [i['name'] for i in harness.get_agent_info()]
out = {}
out['registered'] = registered
out['in_roster'] = 'myreviewer' in roster
out['description'] = harness.get_agent('myreviewer').get_info().get('description')
# can_handle is 0.0: selection is explicit, routing never picks a spec agent.
out['never_auto_routed'] = harness.get_agent('myreviewer').can_handle({'task': 'anything'}) == 0.0
agent = build_agent('myreviewer')
out['tool_timeout'] = agent._tool_timeout
out['tool_retries'] = agent._max_tool_retries
out['instructions_lead'] = str(agent._instructions)[:60]
builtin = build_agent('general')
out['builtin_timeout'] = builtin._tool_timeout
out['builtin_retries'] = builtin._max_tool_retries
# The provider-prefixed spelling the UI shows must resolve, exactly as the
# bare key does.
from berg_agents.providers.registry import resolve_model
out['prefixed_provider'] = resolve_model('testprov/test-model')['_provider']
out['prefixed_model'] = resolve_model('testprov/test-model')['model']
out['bare_model'] = resolve_model('test-model')['model']
try:
    resolve_model('nope/nope')
    out['unknown_fails'] = False
except KeyError:
    out['unknown_fails'] = True
print(json.dumps(out))
"""


def _probe(tmp_path: Path) -> dict:
    """Register and build a throwaway user agent in a subprocess."""
    for relative, content in {
        ".berg-agents/bergagents.jsonc": _CONFIG,
        ".berg-agents/agents/myreviewer.yaml": _SPEC}.items():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    env = dict(os.environ)
    env["BERG_AGENTS_CONFIG_DIR"] = str(tmp_path / ".berg-agents")
    result = subprocess.run(
        [sys.executable, "-c", _PROBE],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(tmp_path),
        timeout=300,
        check=False,
    )
    if result.returncode != 0:
        pytest.fail(f"probe failed:\n{result.stderr[-1500:]}")
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_the_users_file_registers_into_the_roster(tmp_path: Path) -> None:
    """A file in the spec directory becomes a registered agent."""
    out = _probe(tmp_path)
    assert out["registered"] == 1
    assert out["in_roster"] is True
    assert out["description"] == (
        "Reviews a diff for correctness and risk, in my own words."
    )


def test_a_spec_agent_is_never_auto_routed(tmp_path: Path) -> None:
    """Selection is explicit: routing never picks a user's agent for them."""
    assert _probe(tmp_path)["never_auto_routed"] is True


def test_the_one_entry_point_builds_it_by_name(tmp_path: Path) -> None:
    """`build_agent` answers for a user-installed agent.

    Before, the agent was in the roster and then failed with
    "not a buildable agent" - selectable but not buildable, which is the
    wall every path that reaches for an agent by name would hit.
    """
    out = _probe(tmp_path)
    assert out["tool_timeout"] == 120
    assert out["tool_retries"] == 7


def test_the_specs_own_instructions_are_the_agents(tmp_path: Path) -> None:
    """The file's instructions are the agent's, not berg's base prompt."""
    out = _probe(tmp_path)
    assert "You review changes" in out["instructions_lead"]


def test_a_built_in_still_gets_bergs_defaults(tmp_path: Path) -> None:
    """The user-agent path changes nothing for the built-ins."""
    out = _probe(tmp_path)
    assert out["builtin_timeout"] == 30
    assert out["builtin_retries"] == 3


def test_a_provider_prefixed_model_id_resolves(tmp_path: Path) -> None:
    """``provider/model`` is the spelling the UI shows, so it must resolve.

    A config key that happens to be bare (``test-model``) rejected the
    prefixed spelling, while one that carried its prefix (``logfare/auto``)
    accepted it - so whether a user's spelling worked depended on how the
    config was typed rather than on what they meant.
    """
    out = _probe(tmp_path)
    assert out["prefixed_provider"] == "testprov"
    assert out["prefixed_model"] == "test-model"
    assert out["bare_model"] == "test-model"
    assert out["unknown_fails"] is True


_SPEC_CONFIG = """
{
  "providers": { "testprov": { "models": { "test-model": { "name": "test-model" } }, "options": { "baseURL": "http://localhost:11434/v1" } } }
}
"""

#: A user's spec naming the LIBRARY capabilities berg also constructs -
#: the case that used to fail at construction, because the library
#: rejects two capabilities sharing a native tool id.
_DECLARING_SPEC = """name: mine
description: My own agent with my own skills.
model: test-model
instructions: You are my agent.
capabilities:
- WebSearch
- ToolSearch: {}
- Skills:
    directories: .agents/skills
"""


def _probe_spec_capabilities(tmp_path: Path) -> dict:
    """Build a spec that declares library capabilities, in a subprocess."""
    for relative, content in {
        ".berg-agents/bergagents.jsonc": _SPEC_CONFIG,
        ".berg-agents/agents/mine.yaml": _DECLARING_SPEC}.items():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    env = dict(os.environ)
    env["BERG_AGENTS_CONFIG_DIR"] = str(tmp_path / ".berg-agents")
    code = """
import json
from berg_agents.agents.build import build_agent
agent = build_agent('mine')
caps = [type(c).__name__ for c in agent.root_capability.capabilities]
skills = [c for c in agent.root_capability.capabilities if type(c).__name__ == 'Skills']
out = {
    'built': type(agent).__name__,
    'skills': 'Skills' in caps,
    'tool_search': 'ToolSearch' in caps,
    # The directories come from the SPEC, not from berg's settings.
    'directories': list(getattr(skills[0], 'directories', ()) or ()) if skills else []}
print(json.dumps(out))
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(tmp_path),
        timeout=300,
        check=False,
    )
    if result.returncode != 0:
        pytest.fail(f"probe failed:\n{result.stderr[-1200:]}")
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_a_spec_declaring_a_library_capability_builds(tmp_path: Path) -> None:
    """A file naming ToolSearch/Skills builds instead of colliding.

    The library rejects two capabilities sharing a native tool id
    ("Native tool ids must be unique within a capability layer"), so a
    spec that named one of the capabilities berg also adds failed at
    construction - the file the user wrote being the thing that broke
    it. The spec's own choice now wins and berg's copy is dropped.
    """
    out = _probe_spec_capabilities(tmp_path)
    assert out["built"] == "Agent"
    assert out["skills"] is True
    assert out["tool_search"] is True


def test_the_specs_own_arguments_reach_the_capability(tmp_path: Path) -> None:
    """The values in the file are the ones the agent runs with."""
    out = _probe_spec_capabilities(tmp_path)
    assert out["directories"] == [".agents/skills"]


#: A user's spec naming berg's OWN guards, with arguments. This is the
#: case that needed the guards converted to dataclasses: the spec
#: registry refuses a plain class outright ("All custom capability
#: classes must be decorated with `@dataclass`"), so a spec that named
#: RunawayGuard failed at build time until the conversion landed.
_DECLARING_GUARDS_SPEC = """name: mine
description: My own agent, with my own limits.
model: test-model
instructions: You are my agent.
capabilities:
- RunawayGuard:
    limit: 9
- WallClockGuard:
    limit_seconds: 45
- BergSubAgents:
    max_nesting_depth: 2
"""


def _probe_guard_spec(tmp_path: Path) -> dict:
    """Build a spec declaring berg's guards, in a subprocess."""
    for relative, content in {
        ".berg-agents/bergagents.jsonc": _SPEC_CONFIG,
        ".berg-agents/agents/mine.yaml": _DECLARING_GUARDS_SPEC}.items():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    env = dict(os.environ)
    env["BERG_AGENTS_CONFIG_DIR"] = str(tmp_path / ".berg-agents")
    code = """
import json
from berg_agents.agents.build import build_agent
agent = build_agent('mine')
selected = {}
for c in agent.root_capability.capabilities:
    name = type(c).__name__
    if name in ('RunawayGuard', 'WallClockGuard', 'BergSubAgents'):
        selected[name] = c
out = {
    'built': type(agent).__name__,
    # The clamp moved to __post_init__ with the dataclass conversion, so
    # a spec-declared limit survives the build whole rather than raw.
    'limit': selected['RunawayGuard'].limit
    if 'RunawayGuard' in selected else None,
    'limit_seconds': selected['WallClockGuard'].limit_seconds
    if 'WallClockGuard' in selected else None,
    'max_nesting_depth': selected['BergSubAgents'].max_nesting_depth
    if 'BergSubAgents' in selected else None,
    # Exactly one of each: berg's own copy must yield, not duplicate.
    'counts': {n: 1 for n in ()}}
counts = {}
for c in agent.root_capability.capabilities:
    n = type(c).__name__
    counts[n] = counts.get(n, 0) + 1
out['counts'] = counts
print(json.dumps(out))
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(tmp_path),
        timeout=300,
        check=False,
    )
    if result.returncode != 0:
        pytest.fail(f"probe failed:\n{result.stderr[-1200:]}")
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_a_spec_declaring_bergs_own_guards_builds(tmp_path: Path) -> None:
    """A file naming berg's guards builds, once the guards are dataclasses.

    The spec registry requires ``@dataclass`` and refuses a plain class,
    so these three were kwargs-only until the conversion. This is the
    proof the conversion did what it was for: the file names them, the
    build succeeds, and each arrives exactly once - berg's own copy
    yielding to the spec's rather than colliding with it.
    """
    out = _probe_guard_spec(tmp_path)
    assert out["built"] == "Agent"
    for name in ("RunawayGuard", "WallClockGuard", "BergSubAgents"):
        assert out["counts"].get(name) == 1, (
            f"{name} count: {out['counts'].get(name)}"
        )
    # The spec's own arguments are the ones that arrive. A tolerant
    # comparison for the float: the value is a wall-clock limit set in a
    # file, and the assertion is that the FILE's number arrived rather
    # than berg's default.
    assert out["limit"] == 9
    assert out["limit_seconds"] == pytest.approx(45.0)
    assert out["max_nesting_depth"] == 2


def test_the_suite_runs_from_any_directory() -> None:
    """The tests do not depend on the invoker's working directory.

    ``Settings`` resolves its config from the CWD, so building an agent
    from a subdirectory used to raise "No models configured" - a suite
    that passes only from the repo root is one nobody else can run.
    """
    root = Path(__file__).resolve().parent.parent
    assert (root / "pyproject.toml").is_file()
    # The conftest pins it, and the pin is this file's own parent.
    assert Path.cwd() == root
