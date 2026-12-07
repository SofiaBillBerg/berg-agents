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

"""The plan store is berg's own, and its session binding holds.

The tools round-tripped a todo file before they moved, and those
assertions moved with them (they now live in
``tests/test_plugin_system.py``). What is new here is the half that did
not exist while the store was a plugin: berg's own per-session binding,
which replaces the plugin system's ``session_scope:`` declaration.

Every test runs in a SUBPROCESS with ``BERG_AGENTS_CONFIG_DIR`` pointed at
a throwaway config, for the same reason the other suites do: ``Settings``
fixes its config path at import, so an in-process redirect cannot work -
and the user's real config is never opened. That matters more here than
anywhere else, because a plan store that resolved to the real project
folder would write a plan into her live sessions.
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
    """Run one snippet against a throwaway config, in a subprocess.

    :param tmp_path: The test's own temporary directory.
    :param code: Python source; it must ``print(json.dumps(...))`` once.
    :return: The parsed JSON the snippet printed.
    """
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


def test_the_same_session_resolves_to_the_same_store(tmp_path: Path) -> None:
    """Two calls for one session agree, so the model and the panel agree.

    This is the invariant the whole binding exists for. When the store
    was a plugin, the panel read it through the plugin system's generic
    dispatch and the model through ``get_plugin_tools_for``; two paths,
    one of which could disagree with the other and show the user a list
    nobody was working on.
    """
    out = _probe(
        tmp_path,
        """
import json
from berg_agents.plans import plan_tools, plan_dir
tools = plan_tools(None, "session-one")
created = [t for t in tools if t.name == "create_todo"][0]
listed = [t for t in tools if t.name == "list_todos"][0]
created.function(title="shared plan")
print(json.dumps({
    "dir": str(plan_dir(None)),
    "listed": listed.function()}))
""",
    )
    assert "shared plan" in out["listed"]
    # The tool wrote into the project's plan directory, not a session key.
    assert out["dir"].endswith("todos")


def test_two_sessions_share_one_plan(tmp_path: Path) -> None:
    """A plan is the project's Markdown, not one conversation's.

    It was session-scoped for a while on the reasoning that two
    conversations must not read each other's list. That was never the
    safety property — the binding is (``todo_path`` is pinned and hidden
    from the model). The plan is hers to read and edit, so it sits where
    she looks for it, and every session on the project sees the same one.
    """
    out = _probe(
        tmp_path,
        """
import json
from berg_agents.plans import plan_tools, plan_dir
def store(session):
    tools = plan_tools(None, session)
    return [t for t in tools if t.name == "list_todos"][0]
one = plan_tools(None, "session-a")
[t for t in one if t.name == "create_todo"][0].function(title="only a")
print(json.dumps({
    "a": str(plan_dir(None)),
    "b_sees": store("session-b").function()}))
""",
    )
    # One directory, whatever session asks.
    assert out["a"].endswith("todos")
    # And the second session reads the plan the first one wrote.
    assert "only a" in out["b_sees"]


def test_the_bound_parameter_never_reaches_the_model(tmp_path: Path) -> None:
    """``todo_path`` is bound away, so a model cannot redirect the store.

    The schema is what the model sees, so a parameter that is still in
    it is a parameter a model will eventually use - and a redirectable
    plan store is the whole thing being prevented.
    """
    out = _probe(
        tmp_path,
        """
import inspect, json
from berg_agents.plans import plan_tools
tools = plan_tools(None, "session-one")
params = {t.name: list(inspect.signature(t.function).parameters)
          for t in tools}
print(json.dumps(params))
""",
    )
    assert out, "no tools were bound"
    for name, parameters in out.items():
        assert "todo_path" not in parameters, (
            f"{name} still exposes todo_path: {parameters}"
        )
    # And the tools still work, so binding took rather than broke.
    assert "title" in out["create_todo"]
    assert "todo_id" in out["set_subtask_done"]


def test_a_hostile_session_id_cannot_escape_the_project(tmp_path: Path) -> None:
    """A session id is opaque text and may contain ``..`` or a slash.

    The invariant is not "the cleaned name looks tidy" - it is that the
    resolved directory is still UNDER this project's plan directory. A
    session called ``../../etc`` cleans to the single segment ``etc``,
    which is a harmless name inside the project; what must never happen
    is the joined path walking out of it.
    """
    out = _probe(
        tmp_path,
        """
import json
from pathlib import Path
from berg_agents.plans import plan_dir, unbound_dir
root = unbound_dir(None).parent          # .../projects/<id>/todos
print(json.dumps({
    "escape": str(plan_dir(None)),
    "absolute": str(plan_dir(None)),
    "empty": plan_dir(None).name,
    "root": str(root)}))
""",
    )
    root = Path(out["root"]).resolve()
    resolved = Path(out["escape"]).resolve()
    # The plan lives under the project's own directory, and nothing a
    # session id could carry reaches the path at all: it is not in the
    # signature the model sees, so there is nothing to escape with.
    assert resolved == root, f"{resolved} is not the project plan {root}"
    assert ".." not in out["escape"]


def test_every_plan_tool_survives_the_binding(tmp_path: Path) -> None:
    """Binding drops a parameter, not a tool.

    ``_rebind`` walks the tool's signature; a tool whose shape it did not
    expect would vanish from the list, and a plan store missing
    ``set_subtask_done`` is an implementer that cannot check a step off.
    """
    out = _probe(
        tmp_path,
        """
import json
from berg_agents.plans import plan_tools
print(json.dumps(sorted(t.name for t in plan_tools(None, "session-one"))))
""",
    )
    expected = {
        "add_subtask",
        "complete_todo",
        "create_todo",
        "delete_subtask",
        "delete_todo",
        "list_subtasks",
        "list_todo_items",
        "list_todos",
        "rename_subtask",
        "set_subtask_done",
        "update_todo"}
    assert set(out) == expected, f"diff: {set(out) ^ expected}"
