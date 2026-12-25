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
# along with this program.  If not, see <https://www.gnu.org/licenses/agpl-3.0.html>.

"""Berg's SharedTodo as the durable backing for deep-todo and Teams.

Every test uses a temporary Markdown directory directly, asserting external
behavior: schema round-trips, field-scoped writes that survive hand edits,
claim/dependency semantics, sibling ``plans_dir`` resolution, and hydration
of the deep-agent deps from disk.
"""

from __future__ import annotations

import asyncio

from pathlib import Path
from typing import Any

import pytest

from pydantic_ai_todo.types import Todo

from berg_agents.plans import schema
from berg_agents.plans.adapter import (
    BergCollabTodoList,
    BergPlanStore,
    PlanTodoSync,
)
from berg_agents.plans.capability import PlanTools, build_plans_toolset
from berg_agents.plans.store import plan_lock


def _write(tmp_path: Path, item_id: str, text: str) -> Path:
    """Write one todo Markdown file in the test directory."""
    path = tmp_path / f"{item_id}.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_field_scoped_patch_preserves_hand_edits(tmp_path: Path) -> None:
    """A status/assignment patch leaves hand-written lines and sections intact."""
    original = (
        "# Fix auth\n\n"
        "**Status:** todo\n"
        "**Created:** 2026-12-24T10:00:00\n"
        "**Updated:** 2026-12-24T10:00:00\n"
        "**Hand note:** keep this line\n\n"
        "## Description\n\nHand written description.\n\n"
        "## Subtasks\n\n- [ ] First step\n\n"
        "## Notes\n\nMy own notes.\n\n"
        "## Appendix\n\nExtra section.\n"
    )
    _write(tmp_path, "fix_auth", original)
    store = BergPlanStore(directory=tmp_path)
    doc = store.patch_item(
        "fix_auth",
        status="in_progress",
        assigned_to="alice",
        blocked_by=["design_api"],
    )
    assert doc is not None
    assert doc.status == "in_progress"
    assert doc.assigned_to == "alice"
    assert doc.blocked_by == ["design_api"]
    after = (tmp_path / "fix_auth.md").read_text(encoding="utf-8")
    assert "**Hand note:** keep this line" in after
    assert "Hand written description." in after
    assert "- [ ] First step" in after
    assert "My own notes." in after
    assert "## Appendix\n\nExtra section." in after


def test_to_todos_maps_status_and_derives_blocked(tmp_path: Path) -> None:
    """Markdown statuses map to pydantic-deep Todo statuses with derived blocked."""
    _write(tmp_path, "open", schema.new_file("Open item"))
    store = BergPlanStore(directory=tmp_path)
    store.patch_item("open", status="done")
    store.add("Depends on open", blocked_by=["open"], created_by="lead")
    store.add("Blocked item", blocked_by=["missing"])
    todos = {todo.id: todo for todo in store.to_todos()}
    assert todos["open"].status == "completed"
    assert todos["depends_on_open"].status == "pending"
    assert todos["depends_on_open"].depends_on == ["open"]
    assert todos["blocked_item"].status == "blocked"


def test_apply_todos_diffs_without_clobbering_hand_edits(
    tmp_path: Path,
) -> None:
    """Whole-list write_todos applies per-item diffs and removes dropped items."""
    _write(
        tmp_path,
        "keep",
        "# Keep me\n\n**Status:** todo\n\n## Description\n\nOriginal.\n\n"
        "## Notes\n\nHand edit.\n",
    )
    _write(tmp_path, "drop", schema.new_file("Drop me"))
    store = BergPlanStore(directory=tmp_path)
    store.apply_todos([
        Todo(
            id="keep",
            content="Keep me",
            status="in_progress",
            active_form="Keeping me",
        ),
        Todo(
            id="brand_new",
            content="Brand new",
            status="pending",
            active_form="",
        )])
    kept = (tmp_path / "keep.md").read_text(encoding="utf-8")
    assert "**Status:** in_progress" in kept
    assert "Hand edit." in kept
    assert not (tmp_path / "drop.md").exists()
    assert (tmp_path / "brand_new.md").exists()
    assert {doc.id for doc in store.read_all()} == {"keep", "brand_new"}


def test_write_todos_matches_slug_for_library_ids(tmp_path: Path) -> None:
    """A generated 8-hex Todo id matches an existing Berg slug by title."""
    _write(tmp_path, "fix_auth", schema.new_file("Fix auth"))
    store = BergPlanStore(directory=tmp_path)
    store.apply_todos([
        Todo(
            id="a1b2c3d4",
            content="Fix auth",
            status="completed",
            active_form="",
        )
    ])
    assert [doc.id for doc in store.read_all()] == ["fix_auth"]
    doc = store.get("fix_auth")
    assert doc is not None
    assert doc.status == "done"


def test_apply_todos_writes_children_as_parent_checklist(
    tmp_path: Path,
) -> None:
    """Library children (parent_id) land as checklist lines in the parent file."""
    store = BergPlanStore(directory=tmp_path)
    store.apply_todos([
        Todo(
            id="parent1",
            content="Parent task",
            status="in_progress",
            active_form="Working",
        ),
        Todo(
            id="child_a",
            content="First step",
            status="pending",
            active_form="",
            parent_id="parent1",
        ),
        Todo(
            id="child_b",
            content="Second step",
            status="completed",
            active_form="",
            parent_id="parent1",
        )])
    # One file only: the parent, carrying the checklist.
    assert [doc.id for doc in store.read_all()] == ["parent_task"]
    doc = store.get("parent_task")
    assert doc is not None
    assert doc.subtasks == [
        {"index": 0, "text": "First step", "done": False},
        {"index": 1, "text": "Second step", "done": True}]
    text = (tmp_path / "parent_task.md").read_text(encoding="utf-8")
    assert "- [ ] First step" in text
    assert "- [x] Second step" in text


def test_subtasks_round_trip_through_to_todos(tmp_path: Path) -> None:
    """File checklist subtasks hydrate to child todos and back without loss."""
    _write(
        tmp_path,
        "plan",
        "# Plan\n\n**Status:** todo\n\n"
        "## Subtasks\n\n- [x] Done step\n- [ ] Open step\n\n"
        "## Notes\n",
    )
    store = BergPlanStore(directory=tmp_path)
    todos = store.to_todos()
    children = [t for t in todos if t.parent_id == "plan"]
    assert [(c.id, c.content, c.status) for c in children] == [
        ("plan#0", "Done step", "completed"),
        ("plan#1", "Open step", "pending")]
    store.apply_todos(todos)
    doc = store.get("plan")
    assert doc is not None
    assert doc.subtasks == [
        {"index": 0, "text": "Done step", "done": True},
        {"index": 1, "text": "Open step", "done": False}]
    assert [d.id for d in store.read_all()] == ["plan"]


def test_apply_todos_removed_child_leaves_checklist(tmp_path: Path) -> None:
    """Omitting a child from write_todos removes its checklist line on disk."""
    store = BergPlanStore(directory=tmp_path)
    parent = Todo(id="p1", content="Parent", status="pending", active_form="")
    keep = Todo(
        id="k1",
        content="Keep step",
        status="pending",
        active_form="",
        parent_id="p1",
    )
    drop = Todo(
        id="k2",
        content="Drop step",
        status="pending",
        active_form="",
        parent_id="p1",
    )
    store.apply_todos([parent, keep, drop])
    store.apply_todos([parent, keep])
    doc = store.get("parent")
    assert doc is not None
    assert doc.subtasks == [{"index": 0, "text": "Keep step", "done": False}]
    store.apply_todos([parent])
    doc = store.get("parent")
    assert doc is not None
    assert doc.subtasks == []


def test_apply_todos_orphan_child_becomes_own_file(tmp_path: Path) -> None:
    """A child whose parent resolves nowhere stays visible as its own item."""
    store = BergPlanStore(directory=tmp_path)
    store.apply_todos([
        Todo(
            id="orphan1",
            content="Orphan step",
            status="pending",
            active_form="",
            parent_id="no_such_parent",
        )
    ])
    assert [doc.id for doc in store.read_all()] == ["orphan_step"]


def test_write_todos_strips_echoed_id_prefix(tmp_path: Path) -> None:
    """A ``[id]`` echoed from read_todos output matches its item, title cleaned."""
    _write(tmp_path, "fix_auth", schema.new_file("Fix auth"))
    store = BergPlanStore(directory=tmp_path)
    store.apply_todos([
        Todo(
            id="7",
            content="[fix_auth] Fix auth",
            status="pending",
            active_form="",
        )
    ])
    docs = store.read_all()
    assert [doc.id for doc in docs] == ["fix_auth"]
    assert docs[0].title == "Fix auth"


def test_deep_todo_subtasks_bind_forces_flag() -> None:
    """Berg's bind forces enable_subtasks on pydantic-deep's todo factory."""
    import pydantic_deep.agent as deep_agent_module

    from berg_agents.plans.adapter import (
        READ_TODOS_MAX_RETRIES,
        enable_deep_todo_subtasks,
    )

    original = deep_agent_module.create_todo_toolset
    already = getattr(original, "_berg_subtasks_enabled", False)
    enable_deep_todo_subtasks()
    try:
        patched = deep_agent_module.create_todo_toolset
        assert getattr(patched, "_berg_subtasks_enabled", False)
        if not already:
            assert patched is not original
            toolset = patched(id="test-todos-bind")
            assert "add_subtask" in toolset.tools
            assert "set_dependency" in toolset.tools
            read_tool = toolset.tools["read_todos"]
            assert "check_teammates" in (read_tool.description or "")
            assert "NO arguments" in (read_tool.description or "")
            assert read_tool.max_retries == READ_TODOS_MAX_RETRIES
        # Idempotent: a second call leaves the swap in place.
        enable_deep_todo_subtasks()
        assert deep_agent_module.create_todo_toolset is patched
    finally:
        deep_agent_module.create_todo_toolset = original


@pytest.mark.asyncio
async def test_claim_and_dependencies_survive_restart(tmp_path: Path) -> None:
    """Claims, assignments and dependencies live on disk for a restarted team."""
    team = BergCollabTodoList(directory=tmp_path)
    first = await team.add("Design", created_by="lead")
    second = await team.add("Build", blocked_by=[first], created_by="lead")

    assert await team.claim(second, "bob") is False
    assert await team.claim(first, "alice") is True
    assert await team.claim(first, "bob") is False
    assert [item.id for item in await team.get_available()] == []
    await team.complete(first)
    assert [item.id for item in await team.get_available()] == [second]
    assert await team.claim(second, "bob") is True

    reopened = BergCollabTodoList(directory=tmp_path)
    items = {item.id: item for item in await reopened.get_all()}
    assert items[first].status == "completed"
    assert items[first].assigned_to == "alice"
    assert items[second].status == "in_progress"
    assert items[second].assigned_to == "bob"
    assert items[second].blocked_by == [first]


@pytest.mark.asyncio
async def test_plan_todo_sync_hydrates_and_persists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The capability hydrates deps.todos and persists deep-todo mutations."""
    import berg_agents.plans.store as store_module

    monkeypatch.setattr(
        store_module, "resolve_data_dir", lambda subdir, root: tmp_path / subdir
    )
    todos_dir = tmp_path / "todos"
    todos_dir.mkdir()
    _write(todos_dir, "write_tests", schema.new_file("Write tests"))
    sync = PlanTodoSync(root_dir=str(tmp_path))

    class Deps:
        def __init__(self) -> None:
            self.workspace_root = ""
            self.todos: list[Todo] = []

    class Ctx:
        def __init__(self) -> None:
            self.deps = Deps()

    class ToolDef:
        name = "add_todo"

    ctx = Ctx()
    seen: list[str] = []

    async def run_handler() -> str:
        seen.append(ctx.deps.todos[0].content)
        ctx.deps.todos.append(
            Todo(
                id="new_id",
                content="Run tests",
                status="pending",
                active_form="",
            )
        )
        await asyncio.sleep(0)
        return "ok"

    async def tool_handler(_args: Any) -> str:
        await asyncio.sleep(0)
        return "added"

    assert await sync.wrap_run(ctx, handler=run_handler) == "ok"
    assert seen == ["Write tests"]
    assert (
        await sync.wrap_tool_execute(
            ctx, call=None, tool_def=ToolDef(), args=None, handler=tool_handler
        )
        == "added"
    )
    assert [
        doc.id for doc in BergPlanStore(directory=todos_dir).read_all()
    ] == ["run_tests", "write_tests"]


def test_capability_owns_sibling_plans_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Plan documents live beside per-item todos under one capability."""
    import berg_agents.plans.store as store_module

    monkeypatch.setattr(
        store_module, "resolve_data_dir", lambda subdir, root: tmp_path / subdir
    )
    capability = PlanTools(root_dir=str(tmp_path))
    assert capability.todos_dir == tmp_path / "todos"
    assert capability.plans_dir == tmp_path / "plans"
    assert capability.plans_dir.parent == capability.todos_dir.parent
    toolset = build_plans_toolset(str(tmp_path))
    assert {"ask_user", "save_plan"} <= set(toolset.tools)
    assert capability.plans_dir.is_dir()
    assert plan_lock(capability.todos_dir) is plan_lock(capability.todos_dir)
