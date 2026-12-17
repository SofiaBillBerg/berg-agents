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

"""The plan store is berg's own, and its binding is what makes it safe.

The plan is Markdown the user reads and edits, so it lives at project
scope. What the store guarantees is the pin: ``todo_path`` is bound to one
directory and stripped from the model-visible schema, so a model cannot
point the store somewhere else.

Every test runs in a SUBPROCESS with ``BERG_AGENTS_CONFIG_DIR`` pointed at
a throwaway config, for the same reason the other suites do: ``Settings``
fixes its config path at import, so an in-process redirect cannot work -
and the user's real config is never opened. That matters more here than
anywhere else, because a plan store that resolved to the real project
folder would write a plan into the live config.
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


def test_the_panel_and_the_model_read_one_store(tmp_path: Path) -> None:
    """Both entries into the store bind the same directory.

    The panel calls ``/api/plans/tools/{tool}`` and a turn gets the same
    tools through ``plan_tools``; both go through :func:`plan_dir`, so a
    panel that read a different directory than the model writes to cannot
    happen.
    """
    out = _probe(
        tmp_path,
        """
import json
from berg_agents.plans import plan_tools, plan_dir
tools = plan_tools(None)
created = [t for t in tools if t.name == "create_todo"][0]
listed = [t for t in tools if t.name == "list_todos"][0]
created.function(title="shared plan")
print(json.dumps({
    "dir": str(plan_dir(None)),
    "listed": listed.function()}))
""",
    )
    assert "shared plan" in out["listed"]
    assert out["dir"].endswith("todos")


def test_one_project_keeps_one_plan(tmp_path: Path) -> None:
    """Every turn on the project sees the same list.

    The plan belongs to the project, not to one conversation: it is the
    user's Markdown to read and edit, and a second tool build has to land
    in the same directory or the list forks.
    """
    out = _probe(
        tmp_path,
        """
import json
from berg_agents.plans import plan_tools, plan_dir
create = [t for t in plan_tools(None) if t.name == "create_todo"][0]
read = [t for t in plan_tools(None) if t.name == "list_todos"][0]
create.function(title="only a")
print(json.dumps({
    "a": str(plan_dir(None)),
    "b_sees": read.function()}))
""",
    )
    assert out["a"].endswith("todos")
    assert "only a" in out["b_sees"]


def test_the_bound_parameter_never_reaches_the_model(tmp_path: Path) -> None:
    """``todo_path`` is bound away, so a model cannot redirect the store.

    The schema is what the model sees, so a parameter that is still in it
    is a parameter a model will eventually use - and a redirectable plan
    store is the whole thing being prevented.
    """
    out = _probe(
        tmp_path,
        """
import inspect, json
from berg_agents.plans import plan_tools
tools = plan_tools(None)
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


def test_a_caller_supplied_path_is_ignored(tmp_path: Path) -> None:
    """A stray ``todo_path`` argument cannot move a write.

    The schema hides the parameter, but a direct call can still pass it;
    the binding discards it rather than honouring it, so the file lands in
    the project's plan directory either way.
    """
    out = _probe(
        tmp_path,
        """
import json
from pathlib import Path
from berg_agents.plans import plan_dir, plan_tools
create = [t for t in plan_tools(None) if t.name == "create_todo"][0]
create.function(title="redirected", todo_path="/tmp/elsewhere")
print(json.dumps({
    "dir": str(plan_dir(None)),
    "files": sorted(p.name for p in plan_dir(None).glob("*.md"))}))
""",
    )
    assert out["files"], "the todo was not written"
    assert not Path("/tmp/elsewhere").exists()


def test_every_plan_tool_survives_the_binding(tmp_path: Path) -> None:
    """Binding drops a parameter, not a tool.

    ``bind`` walks each tool's signature; a tool whose shape it did not
    expect would vanish from the list, and a plan store missing
    ``set_subtask_done`` is an implementer that cannot check a step off.
    """
    out = _probe(
        tmp_path,
        """
import json
from berg_agents.plans import plan_tools
print(json.dumps(sorted(t.name for t in plan_tools(None))))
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


def test_a_todo_round_trips_through_the_tools(tmp_path: Path) -> None:
    """Create, read back, add a subtask, toggle it and complete the todo.

    The panel renders exactly these values, so a tool that writes a file
    the list tools cannot read back is a panel showing nothing.
    """
    out = _probe(
        tmp_path,
        """
import json
from berg_agents.plans import plan_tools

tools = {t.name: t.function for t in plan_tools(None)}
created = tools["create_todo"](title="round trip", description="with a body")
items = tools["list_todo_items"]()
todo = items[0] if isinstance(items, list) else json.loads(items)[0]
tools["add_subtask"](todo_id=todo["id"], text="step one")
tools["set_subtask_done"](todo_id=todo["id"], index=0, done=True)
subtasks = tools["list_subtasks"](todo_id=todo["id"])
tools["complete_todo"](todo_id=todo["id"])
final = tools["list_todo_items"]()
print(json.dumps({
    "created": created,
    "items": items,
    "subtasks": subtasks,
    "final": final}))
""",
    )
    assert out["items"], "list_todo_items returned nothing after a create"
    assert out["items"][0]["title"] == "round trip"
    assert "step one" in str(out["subtasks"])
    assert out["final"][0]["status"] == "done"


def test_the_panel_listens_for_the_tools_the_store_offers() -> None:
    """The Todos surface refreshes on exactly the plan store's tools.

    The panel's refresh list and the tools the store binds are one list;
    a name the store no longer defines would leave the panel stale after
    an agent call.
    """
    from berg_agents.plans.surface import surface
    from berg_agents.plans.tools import TOOLS

    declaration = surface()
    assert declaration["id"] == "todos"
    assert declaration["label"]
    assert set(declaration["refresh_tools"]) == {t.__name__ for t in TOOLS}
