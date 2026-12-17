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

"""The two compaction knobs must reach every consumer in the chain.

``context_window.fraction`` (how full the window gets before compaction
escalates) and ``context_window.keep_fraction`` (the retained tail's share
of the escalation target) are the user-facing replacements for the retired
``summarization_*`` settings, which config carried for months without a
single line of code reading them.

The settings model resolves its config path ONCE, at import, so the reader
is exercised in a SUBPROCESS with ``BERG_AGENTS_CONFIG_DIR`` pointed at a
throwaway config in a temp directory - the same shape
``test_model_context_window.py`` established, and for the same reason: the
user's real config is never opened, let alone edited.

Assertions walk the BUILT chain rather than the constants, because a knob
that only changes a constant - and never the capability the turn runs
under - is the failure this test exists to catch.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from pathlib import Path

import pytest


#: A minimal config: one wide model that declares its window, the global
#: fallback for everything else, and the two knobs under test.
_KNOBS_CONFIG = """
{
  "context_window": { "fallback": 50000, "fraction": 0.5, "keep_fraction": 0.25 },
  "providers": {
    "testprovider": {
      "models": {
        "wide-model": { "name": "wide-model", "limit": { "context": 262144 } }
      }
    }
  }
}
"""

#: The same config with the knobs absent: the code defaults apply.
_DEFAULTS_CONFIG = """
{
  "context_window": { "fallback": 50000 },
  "providers": {
    "testprovider": {
      "models": {
        "wide-model": { "name": "wide-model", "limit": { "context": 262144 } }
      }
    }
  }
}
"""

#: The same config with both knobs malformed: a warning and the defaults,
#: never an exception - compaction runs inside a turn.
_BROKEN_CONFIG = """
{
  "context_window": { "fallback": 50000, "fraction": 1.5, "keep_fraction": "abc" },
  "providers": {
    "testprovider": {
      "models": {
        "wide-model": { "name": "wide-model", "limit": { "context": 262144 } }
      }
    }
  }
}
"""

#: What the child process runs: build the real capabilities and report the
#: fraction and token numbers the built objects carry.
_PROBE = """
import dataclasses, json
from berg_agents.capabilities.context_capabilities import (
    build_compaction_capabilities,
)
caps = build_compaction_capabilities("wide-model")
out = {"threshold_fraction": None, "tier_fraction": None,
       "summarizing_keep": None, "sliding_keep": None}
for cap in caps:
    names = {f.name: getattr(cap, f.name) for f in dataclasses.fields(cap)}
    if "fraction" in names and names["fraction"] is not None:
        out["threshold_fraction"] = names["fraction"]
    if "target_fraction" in names and names["target_fraction"] is not None:
        out["tier_fraction"] = names["target_fraction"]
    for strategy in getattr(cap, "fallback_chain", []) or []:
        strategy_fields = {f.name: getattr(strategy, f.name)
                           for f in dataclasses.fields(strategy)}
        if strategy_fields.get("target_fraction") is not None:
            out["tier_fraction"] = strategy_fields["target_fraction"]
        for tier in getattr(strategy, "tiers", []) or []:
            fields = {f.name: getattr(tier, f.name)
                      for f in dataclasses.fields(tier)}
            if "keep_tokens" in fields and "Summarizing" in type(tier).__name__:
                out["summarizing_keep"] = fields["keep_tokens"]
        if "keep_tokens" in {f.name for f in dataclasses.fields(strategy)}:
            if "Sliding" in type(strategy).__name__:
                out["sliding_keep"] = getattr(strategy, "keep_tokens")
print(json.dumps(out))
"""


def _probe(tmp_path: Path, config: str) -> dict:
    """Run the builder in a subprocess against a throwaway config.

    :param tmp_path: The temp directory holding the config.
    :param config: The JSONC body to write into it.
    :return: The parsed answers from the child process.
    """
    (tmp_path / ".berg-agents").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".berg-agents" / "bergagents.jsonc").write_text(
        config, encoding="utf-8"
    )
    env = dict(os.environ)
    # Read when the child imports settings, before any class attribute
    # freezes the config path.
    env["BERG_AGENTS_CONFIG_DIR"] = str(tmp_path / ".berg-agents")
    result = subprocess.run(
        [sys.executable, "-c", _PROBE],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(tmp_path),
        timeout=180,
        check=False,
    )
    if result.returncode != 0:
        pytest.fail(f"probe failed:\n{result.stderr[-1500:]}")
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_configured_knobs_reach_every_consumer(tmp_path: Path) -> None:
    """Both knobs move the threshold, the tiers and the retained tail.

    The wide model's declared window (262144) is the escalation target, so
    keep_tokens must be the target the knobs describe - 262144 * 0.5 * 0.25
    - and not a constant that merely looked configurable.
    """
    out = _probe(tmp_path, _KNOBS_CONFIG)
    assert out["threshold_fraction"] == pytest.approx(0.5)
    assert out["tier_fraction"] == pytest.approx(0.5)
    assert out["summarizing_keep"] == 32_768
    assert out["sliding_keep"] == 32_768


def test_defaults_apply_when_the_block_is_silent(tmp_path: Path) -> None:
    """A config that names neither knob compacts exactly as the defaults.

    The defaults are the documented ones: 0.8 of the window, half of the
    target kept - 262144 * 0.8 / 2.
    """
    out = _probe(tmp_path, _DEFAULTS_CONFIG)
    assert out["threshold_fraction"] == pytest.approx(0.8)
    assert out["tier_fraction"] == pytest.approx(0.8)
    assert out["summarizing_keep"] == 104_857
    assert out["sliding_keep"] == 104_857


def test_a_malformed_knob_falls_back_to_the_default(tmp_path: Path) -> None:
    """A bad value warns and defaults; it never breaks the build.

    Compaction is built inside the agent assembly, where an exception
    would take the turn down - and a fraction of 1.5 is a user typo, not
    a reason to stop working.
    """
    out = _probe(tmp_path, _BROKEN_CONFIG)
    assert out["threshold_fraction"] == pytest.approx(0.8)
    assert out["summarizing_keep"] == 104_857


def test_the_retired_settings_are_gone() -> None:
    """The dead spellings must not come back.

    ``backend``, ``memory_backend``, ``memory_autosave`` and both
    ``summarization_*`` fields were read by nothing; the compaction knobs
    live on the ``context_window`` block instead. A field that returns
    here is a field config will set again with no code behind it.
    """
    from berg_agents.config.settings import Settings

    fields = set(Settings.model_fields)
    for gone in (
        "backend",
        "memory_backend",
        "memory_autosave",
        "summarization_trigger",
        "summarization_keep",
    ):
        assert gone not in fields, f"{gone} was declared and read by nothing"
