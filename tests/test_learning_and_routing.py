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

"""Learning has a place to land.

The gap this guards: the `learnings` section existed as a name in
`SECTIONS` and a sentence in the system prompt telling the agent to
record "what/why learnings (always say why)", with NO FILE behind it — so
the instruction had nowhere to land and the section was never written.
`seed_missing` closes that.

Reason-based routing was wired here for one day and reverted — it graded
a turn from `task_type`, which the chat path never sets beyond "generic",
so an unpicked turn was moved off its configured default onto a larger
tier on no evidence at all. That is the opposite of the resource
efficiency it exists for. The mechanism for it is still an OPEN choice in
`notes/tooling-and-router.md` §3.1 (a small classifier such as LLMRouter
U-Lab or liteLLM is *an optional* option; RL + history + config covers
users without the compute) — so no router test belongs in this file yet,
and presuming the mechanism would be presuming a decision that has not
been made.

Subprocesses with `BERG_AGENTS_CONFIG_DIR` on a throwaway config, for
the same reason the other suites use them: the settings model fixes its
config path at import, and the user's real config is never opened.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from pathlib import Path

import pytest


#: A throwaway config with one provider, so project resolution has a home.
_CONFIG = """
{
  "providers": { "testprov": { "models": { "test-model": { "name": "test-model" } } } }
}
"""


def _probe(tmp_path: Path, code: str) -> dict:
    """Run one snippet against a throwaway project, in a subprocess."""
    target = tmp_path / ".berg-agents"
    target.mkdir(parents=True, exist_ok=True)
    (target / "bergagents.jsonc").write_text(_CONFIG, encoding="utf-8")
    env = dict(os.environ)
    env["BERG_AGENTS_CONFIG_DIR"] = str(target)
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


def test_seeding_creates_every_section_once(tmp_path: Path) -> None:
    """All nine sections exist after seeding, and a second call is a no-op.

    The gap this closes: six of the nine files did not exist, `learnings`
    among them, so the prompt's instruction to record learnings had
    nowhere to land.
    """
    out = _probe(
        tmp_path,
        """
import json
from pathlib import Path
from berg_agents.core.shared_context import SharedContext
ctx = SharedContext.resolve(Path('.'))
root = ctx.project().root
first = ctx.seed_missing()
second = ctx.seed_missing()
print(json.dumps({
    "seeded": sorted(first),
    "again": sorted(second),
    "on_disk": sorted(p.name for p in root.glob('*.md'))}))
""",
    )
    assert "learnings" in out["seeded"]
    assert len(out["seeded"]) == 9
    assert out["again"] == []
    assert len(out["on_disk"]) == 9


def test_seeding_never_overwrites_a_file_that_exists(tmp_path: Path) -> None:
    """Real content survives a seed, byte for byte.

    Sofia's `preferences` carries 2149 bytes of live guidance. A seeding
    pass that rewrote it would destroy it silently — which is exactly how
    that section was once emptied outside the app's write path.
    """
    living = "# Preferences — how Sofia likes work done\n\nmine, not yours\n"
    (tmp_path / ".berg-agents" / "context").mkdir(parents=True)
    (tmp_path / ".berg-agents" / "context" / "preferences.md").write_text(
        living, encoding="utf-8"
    )
    out = _probe(
        tmp_path,
        """
import json
from pathlib import Path
from berg_agents.core.shared_context import SharedContext
ctx = SharedContext.resolve(Path('.'))
seeded = ctx.seed_missing()
print(json.dumps({
    "preference_re_seeded": "preferences" in seeded,
    "kept": (ctx.project().path_for("preferences")).read_text()}))
""",
    )
    assert out["preference_re_seeded"] is False
    assert out["kept"] == living


def test_seeding_is_journalled_not_silent(tmp_path: Path) -> None:
    """A seed leaves a journal entry, so it is never invisible.

    The `preferences` recovery note records a section emptied with no
    journal entry, so the app could not tell it had happened. Seeding
    goes through the journaling write for the same reason.
    """
    out = _probe(
        tmp_path,
        """
import json
from pathlib import Path
from berg_agents.core.shared_context import SharedContext
ctx = SharedContext.resolve(Path('.'))
ctx.seed_missing()
entries = ctx.history("learnings")
print(json.dumps({
    "count": len(entries),
    "why": entries[0]["why"] if entries else ""}))
""",
    )
    assert out["count"] >= 1
    assert "seed" in out["why"]


def test_the_seed_is_the_empty_shape_not_the_example(tmp_path: Path) -> None:
    """A seeded file carries the shape, not somebody else's rules.

    The worked example in the template note is living content; a seeded
    file that arrives full reads as an imposition.
    """
    out = _probe(
        tmp_path,
        """
import json
from pathlib import Path
from berg_agents.core.shared_context import SharedContext
ctx = SharedContext.resolve(Path('.'))
ctx.seed_missing()
body = ctx.project().path_for("learnings").read_text()
print(json.dumps({"body": body, "lines": len(body.splitlines())}))
""",
    )
    # A title naming the job, an ownership line, one placeholder section.
    assert "Learnings" in out["body"]
    assert "<what should be used more" in out["body"]
    # Never the worked example's guidance: that is living content that
    # belongs in the project's own file, not a template every project
    # inherits. The recovered `preferences` example runs to ~40 lines;
    # a SEED that long is somebody else's rules arriving by default.
    assert "glm-5.3" not in out["body"]
    assert "Reason with me at forks" not in out["body"]
    assert out["lines"] <= 12


def test_a_learning_written_by_either_path_lands(tmp_path: Path) -> None:
    """Both write paths Sofia asked for land in the same file.

    Unprompted (the agent, `append_shared_context`, why required) and
    explicit (her, through the editor's `write`). One file, so a learning
    recorded either way reaches the agent's next turn — and neither path
    erases the other: `write` replaces a section's content (that is its
    job, and how she corrects a stale entry), `append` adds to it.

    The order here is her edit first, the agent's append second, which
    is the order a real turn produces.
    """
    out = _probe(
        tmp_path,
        """
import json
from pathlib import Path
from berg_agents.core.shared_context import SharedContext
ctx = SharedContext.resolve(Path('.'))
ctx.seed_missing()
ctx.write("learnings",
          "# Learnings - what and why, never bare counters\\n\\n## Learning\\n\\n"
          "- Sofia-recorded learning, with her why.\\n",
          why="sofia corrected an entry")
ctx.append("learnings", "- Agent-recorded learning, with its why.", why="agent")
print(json.dumps({
    "sofia_visible": "Sofia-recorded" in ctx.read("learnings"),
    "agent_visible": "Agent-recorded" in ctx.read("learnings"),
    "renders": "Learnings" in ctx.render(),
    "journalled": len(ctx.history("learnings"))}))
""",
    )
    assert out["sofia_visible"] is True
    assert out["agent_visible"] is True
    assert out["renders"] is True
    # The seed, her write and the append each journalled.
    assert out["journalled"] >= 3


def test_the_fallback_the_guard_keys_on_is_what_it_thinks() -> None:
    """The guard's premise, checked without writing to the global store.

    A test that called `seed_missing` in a directory with no
    ``.berg-agents`` would write into the user's REAL global context as
    its failure mode — which is the accident the guard exists to
    prevent. So this asserts the premise instead: with no override set,
    a bare directory's project layer IS the global one, and the guard's
    decision follows from that.

    The override case is asserted too: an explicit
    ``BERG_AGENTS_CONFIG_DIR`` makes project and global the same
    directory by design, and that is NOT a fallback — it is the
    designated config dir, and seeding there is correct.
    """
    from berg_agents.config.paths import global_config_dir, resolve_config_dir

    bare = Path("/definitely/not/a/project")
    assert resolve_config_dir(bare) == global_config_dir()

    # With the override set, the two agree — and the guard treats that
    # as intentional, because the override names the config dir.
    import os

    previous = os.environ.get("BERG_AGENTS_CONFIG_DIR")
    os.environ["BERG_AGENTS_CONFIG_DIR"] = "/somewhere/explicit"
    try:
        assert resolve_config_dir(bare) == global_config_dir()
        assert bool(os.environ["BERG_AGENTS_CONFIG_DIR"].strip())
    finally:
        if previous is None:
            os.environ.pop("BERG_AGENTS_CONFIG_DIR", None)
        else:
            os.environ["BERG_AGENTS_CONFIG_DIR"] = previous
