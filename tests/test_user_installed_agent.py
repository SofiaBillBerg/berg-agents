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
from pathlib import Path
import subprocess
import sys

import pytest

#: A config whose provider declares one model, so the spec can name it.
_CONFIG = """
{
  "providers": { "testprov": { "models": { "test-model": { "name": "test-model" } } } }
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
