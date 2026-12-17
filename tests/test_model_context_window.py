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

"""A model that DECLARES its context window in config must be read by the code.

Sofia's request: ``.berg-agents/bergagents.jsonc`` already carries
``limit.context`` per model, and pydantic-ai's agent specs accept them -
so berg's capability builder should READ them, and she could then fill in
windows for every model without the code needing a change each time.

Before this, only one number reached compaction: the global
``context_window.fallback``. That is a single guess shared by every model
at once, so a 1M-window model and an 8K one were compacted against the
same figure, and the gauge reported ``resolved: false`` - "this number is
a guess" - even for a model whose window was written down in the same
file.

The settings model resolves its config path ONCE, at import
(``json_file=resolve_config_dir() / "bergagents.jsonc"``), so an
in-process redirect cannot work: the class attribute is already frozen by
the time a test runs. The reader is therefore exercised in a SUBPROCESS
with ``BERG_AGENTS_CONFIG_DIR`` pointed at a throwaway config in a temp
directory. That is deliberate, and it is also the honest shape: the
user's real config is never opened, let alone edited. Editing it to prove
the reader works was a mistake already made once - a reader is proven by
feeding it a config, not by rewriting the user's.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from pathlib import Path

import pytest


#: A minimal config declaring two models with different windows. Both the
#: BARE and the provider-prefixed spelling are checked, because the id the
#: agent runs on is ``<provider>/<model>`` while the config declares the
#: bare name - and a lookup that tries only one of the two misses.
_DECLARING_CONFIG = """
{
  "context_window": { "fallback": 4096 },
  "providers": {
    "testprovider": {
      "models": {
        "wide-model": { "name": "wide-model", "limit": { "context": 1048576, "output": 262144 } },
        "narrow-model": { "name": "narrow-model", "limit": { "context": 8192 } },
        "undeclared-model": { "name": "undeclared-model" }
      }
    }
  }
}
"""

#: What the child process runs: reads the config it was pointed at and
#: prints the answers the test asserts on. Kept in its own module-level
#: string so the child is a plain python -c and inherits nothing.
_PROBE = """
import json
from berg_agents.capabilities.context_capabilities import (
    _model_context_window, _model_limit, _window_for, build_compaction_capabilities,
)
out = {
    "wide_prefixed": _model_context_window("testprovider/wide-model"),
    "wide_bare": _model_context_window("wide-model"),
    "limit_wide": list(_model_limit("wide-model") or ()),
    "limit_undeclared": list(_model_limit("undeclared-model") or ()),
    "narrow": _model_context_window("narrow-model"),
    "undeclared": _model_context_window("undeclared-model"),
    "unknown": _model_context_window("no-such-model"),
    "fallback_wide": _window_for("wide-model").fallback,
    "model_window_wide": _window_for("wide-model").model_window,
    "fallback_undeclared": _window_for("undeclared-model").fallback,
    "model_window_undeclared": _window_for("undeclared-model").model_window,
    "strategy_wide": str(getattr(
        next(c for c in build_compaction_capabilities("wide-model")
             if type(c).__name__ == "CompactionThreshold"), "context_window", None)),
    "strategy_undeclared": str(getattr(
        next(c for c in build_compaction_capabilities("undeclared-model")
             if type(c).__name__ == "CompactionThreshold"), "context_window", None)),
    "strategy_fallback_undeclared": str(getattr(
        next(c for c in build_compaction_capabilities("undeclared-model")
             if type(c).__name__ == "CompactionThreshold"), "context_window", None))}
print(json.dumps(out))
"""


def _probe(tmp_path: Path, config: str = _DECLARING_CONFIG) -> dict:
    """Run the reader in a subprocess against a throwaway config.

    :param tmp_path: The temp directory holding the config.
    :param config: The JSONC body to write into it.
    :return: The parsed answers from the child process.
    """
    (tmp_path / ".berg-agents").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".berg-agents" / "bergagents.jsonc").write_text(
        config, encoding="utf-8"
    )
    env = dict(os.environ)
    # The config dir env var is the one switch `resolve_config_dir`
    # honours, and it is read when the child imports settings - before
    # any class attribute is frozen.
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


def test_a_declared_window_is_read_by_both_spellings(tmp_path: Path) -> None:
    """The number in config is the number the code answers, either way.

    ``<provider>/<model>`` is what the agent runs on; the bare name is
    what the config writes. Both must resolve, or the feature is
    invisible in exactly the case it was added for.
    """
    out = _probe(tmp_path)
    assert out["wide_prefixed"] == 1_048_576
    assert out["wide_bare"] == 1_048_576
    assert out["narrow"] == 8_192
    # Both limit fields are read, under their own meanings: the window
    # is not silently reused as the output ceiling, and the output is
    # not smuggled into compaction's token budget.
    assert out["limit_wide"] == [1_048_576, 262144]


def test_an_undeclared_model_reads_as_absent(tmp_path: Path) -> None:
    """Not declaring a window is a real state, not an error.

    The opt-in is per model: a model left alone keeps the global
    fallback, and an unknown model reads as absent rather than raising.
    """
    out = _probe(tmp_path)
    assert out["undeclared"] is None
    assert out["unknown"] is None
    assert out["limit_undeclared"] == []  # no limit block at all


def test_the_declared_window_becomes_the_override(tmp_path: Path) -> None:
    """The pair handed to compaction carries the per-model number.

    Reading the config is only half the feature: `_window_for` must
    return the declared window as the OVERRIDE, because that is the
    argument the fraction triggers resolve against. The fallback
    follows it, so a declared window is authoritative.
    """
    out = _probe(tmp_path)
    assert out["model_window_wide"] == 1_048_576
    assert out["fallback_wide"] == 4_096  # the GLOBAL fallback, not the model's


def test_an_undeclared_model_keeps_the_config_fallback(tmp_path: Path) -> None:
    """Nothing declared means the config's own global number still applies.

    The user's ``context_window.fallback`` keeps working for every model
    that has not declared one - the per-model read is additive.
    """
    out = _probe(tmp_path)
    assert out["model_window_undeclared"] is None
    assert out["fallback_undeclared"] == 4_096


def test_the_window_reaches_the_built_capability(tmp_path: Path) -> None:
    """End to end: a declared window lands on the compaction capability.

    The test that would have caught a reader that looked right and was
    never wired to anything.
    """
    out = _probe(tmp_path)
    assert out["strategy_wide"] == "1048576"
    # The window lives on the threshold now (strategies no longer carry
    # it): an undeclared model reads the global fallback there.
    assert out["strategy_undeclared"] == "4096"
    assert out["strategy_fallback_undeclared"] == "4096"


def test_a_string_number_is_forgiving(tmp_path: Path) -> None:
    """Config stays forgiving: a window written as a string still reads."""
    body = json.loads(_DECLARING_CONFIG)
    body["providers"]["testprovider"]["models"]["wide-model"]["limit"][
        "context"
    ] = "32768"
    out = _probe(tmp_path, json.dumps(body))
    assert out["wide_bare"] == 32_768
    assert out["limit_wide"] == [32_768, 262144]


def test_a_broken_config_never_breaks_the_reader(tmp_path: Path) -> None:
    """A malformed config degrades to the fallback, never to an exception.

    This runs inside the agent build path, where a raise would take the
    whole turn down with it - and an unreadable window is not worth that.
    """
    out = _probe(tmp_path, "{ not json at all")
    assert out["wide_bare"] is None
    # The builder still answers with a usable fallback.
    assert int(out["fallback_undeclared"]) > 0
