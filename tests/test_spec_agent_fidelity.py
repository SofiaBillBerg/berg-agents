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

"""A user-installed agent's spec must reach the agent it builds.

Sofia: "a user installed agent is just as valid" as a built-in one, and a
spec is "the source of the agent's own choices". pydantic-ai's
``Agent.from_spec`` accepts a far wider surface than berg was using:
``retries``, ``model_settings``, ``tool_timeout``, ``end_strategy``,
``output_schema``, ``deps_schema`` and ``metadata`` are all declarable.

Two defects made those fields dead, and both are guarded here:

1. ``build.py``'s ``_shared`` adapts the one entry point to the per-agent
   builders through an explicit allow-list. ``spec`` was not on it, so the
   spec stopped there: ``_assemble`` never saw it, ``Agent.from_spec`` was
   never reached, and every field beyond name/model/instructions was
   dropped. This is the whole of why a spec agent felt vanilla.
2. ``_assemble`` passes ``retries`` / ``model_settings`` / ``tool_timeout``
   unconditionally, and pydantic-ai's documented merge is "scalar spec
   fields are used as defaults that explicit arguments override" - so a
   spec that declared one still ran with berg's.

The settings model resolves its config path once at import, so these tests
run the reader in a SUBPROCESS with ``BERG_AGENTS_CONFIG_DIR`` pointed at a
throwaway config - the user's real config is never opened.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from pathlib import Path

import pytest


#: A config whose provider declares one model, so a spec can name it.
#: ``baseURL`` is declared on purpose: a provider block without an
#: endpoint used to be pointed silently at api.openai.com, and that
#: silent paid default is gone - a missing endpoint is now the loud
#: config error it always should have been.
_CONFIG = """
{
  "providers": { "testprov": { "models": { "test-model": { "name": "test-model" } }, "options": { "baseURL": "http://localhost:11434/v1" } } }
}
"""

#: A spec that declares its own choices beyond name/model/instructions.
_DECLARING_SPEC = """name: reviewer
description: Reviews a diff for correctness and risk.
model: test-model
tool_timeout: 90
retries: 5
instructions: |
  You review changes. Read before you judge.
"""

#: A spec that declares nothing beyond the basics.
_BARE_SPEC = """name: plain
model: test-model
instructions: You are a plain agent.
"""

_PROBE = """
import json
from berg_agents.agent_utilities.specs import load_specs
from berg_agents.agents.build import build_agent
from berg_agents.agent_utilities.agent_card import DEFAULT_AGENT

def built(spec_name, model_id):
    specs = {a.name: a.spec for a in load_specs()}
    return build_agent(DEFAULT_AGENT, spec=specs[spec_name], model_id=model_id,
                       root_dir=ROOT)

out = {}
a = built('reviewer', 'test-model')
out['spec_tool_timeout'] = a._tool_timeout
out['spec_tool_retries'] = a._max_tool_retries
out['spec_output_retries'] = a._max_output_retries
b = built('plain', 'test-model')
out['bare_tool_timeout'] = b._tool_timeout
out['bare_tool_retries'] = b._max_tool_retries
c = build_agent(DEFAULT_AGENT, model_id='test-model', root_dir=ROOT)
out['builtin_tool_timeout'] = c._tool_timeout
out['builtin_tool_retries'] = c._max_tool_retries
print(json.dumps(out))
"""


def _probe(tmp_path: Path, files: dict[str, str]) -> dict:
    """Run the reader in a subprocess against a throwaway config.

    :param tmp_path: The temp directory holding the config.
    :param files: ``{relative path: content}`` to write, so a test can
        supply its own spec files.
    :return: The parsed answers from the child process.
    """
    for relative, content in files.items():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    env = dict(os.environ)
    env["BERG_AGENTS_CONFIG_DIR"] = str(tmp_path / ".berg-agents")
    result = subprocess.run(
        [sys.executable, "-c", _PROBE.replace("ROOT", repr(str(tmp_path)))],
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


def _config(tmp_path: Path, spec: str, *, extra: str = "") -> dict[str, str]:
    """The files one probe run needs: config plus spec(s)."""
    return {
        ".berg-agents/bergagents.jsonc": _CONFIG,
        ".berg-agents/agents/reviewer.yaml": _DECLARING_SPEC,
        ".berg-agents/agents/plain.yaml": _BARE_SPEC,
        **({"extra": extra} if extra else {})}


def test_a_specs_declared_fields_reach_the_agent(tmp_path: Path) -> None:
    """`tool_timeout` and `retries` the spec declares are the ones used.

    Both were dead before: `spec` never reached `_assemble`, and berg's
    defaults would have overridden them anyway.
    """
    out = _probe(tmp_path, _config(tmp_path, _DECLARING_SPEC))
    assert out["spec_tool_timeout"] == 90
    assert out["spec_tool_retries"] == 5
    assert out["spec_output_retries"] == 5


def test_a_spec_that_declares_nothing_keeps_bergs_defaults(
    tmp_path: Path,
) -> None:
    """Berg's defaults still apply to an agent with no opinion."""
    out = _probe(tmp_path, _config(tmp_path, _BARE_SPEC))
    assert out["bare_tool_timeout"] == 30
    assert out["bare_tool_retries"] == 3


def test_a_builtin_agent_is_unaffected(tmp_path: Path) -> None:
    """The fix changes the spec path only; built-ins keep their own."""
    out = _probe(tmp_path, _config(tmp_path, _DECLARING_SPEC))
    assert out["builtin_tool_timeout"] == 30
    assert out["builtin_tool_retries"] == 3
