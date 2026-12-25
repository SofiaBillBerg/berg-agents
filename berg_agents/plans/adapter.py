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

"""Berg's CollabTodo as the durable backing for pydantic-deep's todo surfaces.

Two library surfaces need a todo list, and both are backed here by the same
pinned Markdown directory:

* ``include_todo`` -> ``DeepAgentDeps.todos`` (``list[Todo]``), hydrated at
  run start and persisted after each ``deep-todo`` tool call by
  :class:`PlanTodoSync`.
* ``include_teams`` -> ``AgentTeam.shared_todos`` (``SharedTodoList``), whose
  claim/dependency semantics are provided over the same files by
  :class:`BergCollabTodoList`.

All writers serialize on :func:`berg_agents.plans.store.plan_lock`, re-read
from disk immediately before mutating, and change only targeted fields so
hand edits to untouched sections survive.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import threading
from typing import Any, Literal

from berg_agents.plans import schema
from berg_agents.plans.store import plan_dir, plan_lock
from pydantic_ai.capabilities import AbstractCapability

#: Tools whose completion means ``ctx.deps.todos`` may have changed.
DEEP_TODO_TOOLS: frozenset[str] = frozenset({
    "add_subtask",
    "add_todo",
    "get_available_tasks",
    "read_todos",
    "remove_todo",
    "set_dependency",
    "update_todo_status",
    "update_todo_statuses",
    "write_todos"})

#: ``read_todos`` takes no arguments, but models routinely pass it a
#: hallucinated ``status`` filter. The description names that trap (team
#: status lives in ``check_teammates``) and the retry budget gives a small
#: model room to self-correct instead of failing the turn at 3.
_READ_TODOS_DESCRIPTION = """\
Read the current todo list state, subtask hierarchy included.

Takes NO arguments — there is no status filter; call it with none to see
the whole list. For team member progress and the shared task list's
status, use check_teammates instead.
"""

READ_TODOS_MAX_RETRIES = 6


def enable_deep_todo_subtasks() -> None:
    """Make pydantic-deep's deep-todo toolset carry subtask hierarchy.

    ``create_deep_agent`` builds it with the library default
    ``enable_subtasks=False``, which drops ``parent_id`` (and
    ``depends_on``) in ``write_todos`` — hierarchy the model sent never
    reaches ``deps.todos``, berg's checklist stays empty, and children
    land as orphan files. Berg's file model is authoritative for todos,
    so the flag is forced on at the one seam the library exposes, the
    ``create_todo_toolset`` symbol its entry point resolves from its
    module globals. The same swap carries berg's ``read_todos``
    description (no arguments; team status via ``check_teammates``) and
    its raised retry budget. Idempotent: the swap happens once per
    process.
    """
    import pydantic_deep.agent as deep_agent_module

    original = getattr(deep_agent_module, "create_todo_toolset", None)
    if original is None or getattr(original, "_berg_subtasks_enabled", False):
        return

    def _todo_toolset_factory(*args: Any, **kwargs: Any) -> Any:
        kwargs["enable_subtasks"] = True
        descriptions = dict(kwargs.get("descriptions") or {})
        descriptions.setdefault("read_todos", _READ_TODOS_DESCRIPTION)
        kwargs["descriptions"] = descriptions
        toolset = original(*args, **kwargs)
        read_tool = getattr(toolset, "tools", {}).get("read_todos")
        if read_tool is not None:
            read_tool.max_retries = READ_TODOS_MAX_RETRIES
        return toolset

    _todo_toolset_factory._berg_subtasks_enabled = True  # ty: ignore[missing-attribute]
    deep_agent_module.create_todo_toolset = _todo_toolset_factory  # ty: ignore[invalid-assignment]


class BergPlanStore:
    """Field-scoped, serialized access to one pinned Markdown todo directory."""

    def __init__(
        self,
        root_dir: str | Path | None = None,
        directory: str | Path | None = None,
    ) -> None:
        """Bind to the project's plan directory, or an explicit directory."""
        self.directory = (
            Path(directory) if directory is not None else plan_dir(root_dir)
        )

    def _lock(self) -> threading.RLock:
        """The process-wide lock for this directory."""
        return plan_lock(self.directory)

    def _path(self, item_id: str) -> Path:
        """The file for one item; ids are filename stems."""
        return self.directory / f"{item_id}.md"

    def read_all(self) -> list[schema.TodoDoc]:
        """Parse every todo file in the pinned directory, sorted by id."""
        with self._lock():
            if not self.directory.exists():
                return []
            docs: list[schema.TodoDoc] = []
            for path in sorted(self.directory.glob("*.md")):
                try:
                    docs.append(
                        schema.parse(
                            path.read_text(encoding="utf-8"),
                            path.stem,
                            str(path),
                        )
                    )
                except OSError:
                    continue
            return docs

    def get(self, item_id: str) -> schema.TodoDoc | None:
        """Read one todo item, or ``None`` when the file is absent."""
        with self._lock():
            path = self._path(item_id)
            if not path.is_file():
                return None
            return schema.parse(
                path.read_text(encoding="utf-8"), item_id, str(path)
            )

    def patch_item(self, item_id: str, **fields: Any) -> schema.TodoDoc | None:
        """Re-read one item, apply a field-scoped patch and write it back."""
        with self._lock():
            path = self._path(item_id)
            if not path.is_file():
                return None
            existing = path.read_text(encoding="utf-8")
            updated = schema.patch(existing, **fields)
            if updated != existing:
                path.write_text(updated, encoding="utf-8")
            return schema.parse(updated, item_id, str(path))

    def to_todos(self) -> list[Any]:
        """Map the Markdown items onto pydantic-deep ``Todo`` objects.

        Berg's file checklist is the subtask representation: each subtask
        hydrates to a child ``Todo`` (``parent_id`` set), so the agent and
        the panel read one list.
        """
        from pydantic_ai_todo.types import Todo

        with self._lock():
            docs = self.read_all()
            done = {doc.id for doc in docs if doc.status == "done"}
            out: list[Any] = []
            for doc in docs:
                raw = schema.STATUS_TO_DEEP.get(doc.status, "pending")
                if raw == "pending" and any(
                    dep not in done for dep in doc.blocked_by
                ):
                    status: Literal[
                        "pending", "in_progress", "completed", "blocked"
                    ] = "blocked"
                elif raw == "in_progress":
                    status = "in_progress"
                elif raw == "completed":
                    status = "completed"
                else:
                    status = "pending"
                out.append(
                    Todo(
                        id=doc.id,
                        content=doc.title,
                        status=status,
                        active_form=doc.active_form or doc.title,
                        depends_on=list(doc.blocked_by),
                    )
                )
                for sub in doc.subtasks:
                    out.append(
                        Todo(
                            id=f"{doc.id}#{sub['index']}",
                            content=sub["text"],
                            status=("completed" if sub["done"] else "pending"),
                            active_form=sub["text"],
                            parent_id=doc.id,
                            depends_on=[],
                        )
                    )
            return out

    def _unique_id(self, content: str) -> str:
        """A free slug id for a newly created item."""
        base = schema.slug_for(content)
        candidate = base
        suffix = 2
        while self._path(candidate).exists():
            candidate = f"{base}-{suffix}"
            suffix += 1
        return candidate

    @staticmethod
    def _echoed_id(content: str, docs: dict[str, schema.TodoDoc]) -> str | None:
        """The item a leading ``[id]`` prefix names, when it names one on disk.

        The library renders todos as ``[slug] Title``; a model copying that
        line into ``write_todos`` carries the id inside the content, which
        breaks slug matching (duplicate file, original deleted). The
        bracket counts only when it names an existing item, so a
        legitimate bracketed title is untouched.
        """
        if not content.startswith("["):
            return None
        end = content.find("] ")
        if end <= 0:
            return None
        candidate = content[1:end]
        return candidate if candidate in docs else None

    @staticmethod
    def _id_for_todo(
        todo_id: str, title: str, docs: dict[str, schema.TodoDoc]
    ) -> str:
        """Match a library Todo to an on-disk item without creating duplicates.

        A ``write_todos`` call may carry a freshly generated 8-hex id for an
        item already on disk under Berg's slug id; matching by title in that
        case keeps one file per item.
        """
        if todo_id in docs:
            return todo_id
        return schema.slug_for(title)

    def _apply_root_file(
        self, todo: Any, docs: dict[str, schema.TodoDoc], wanted: set[str]
    ) -> str:
        """Write one root todo to its file; return the file's item id."""
        echoed = self._echoed_id(todo.content, docs)
        title = todo.content[len(echoed) + 3 :] if echoed else todo.content
        item_id = echoed or self._id_for_todo(todo.id, title, docs)
        wanted.add(item_id)
        path = self._path(item_id)
        status = schema.DEEP_TO_STATUS.get(todo.status, "todo")
        blocked_by = list(getattr(todo, "depends_on", []) or [])
        if status == "blocked":
            # Berg's on-disk state stays todo/in_progress; blocked is
            # derived from the dependency list on hydration.
            status = docs[item_id].status if item_id in docs else "todo"
        fields: dict[str, Any] = {
            "title": title,
            "status": status,
            "blocked_by": blocked_by,
            "active_form": getattr(todo, "active_form", "") or None}
        if not path.is_file():
            path.write_text(schema.new_file(title), encoding="utf-8")
        existing = path.read_text(encoding="utf-8")
        updated = schema.patch(existing, **fields)
        if updated != existing:
            path.write_text(updated, encoding="utf-8")
        return item_id

    @staticmethod
    def _subtask_items(kids: list[Any]) -> list[dict[str, Any]]:
        """Render library child todos as berg checklist items."""
        return [
            {"text": kid.content, "done": kid.status == "completed"}
            for kid in kids
        ]

    def apply_todos(self, todos: list[Any]) -> None:
        """Apply a whole-list ``write_todos`` as per-item diffs on disk.

        Untouched files (and untouched sections within touched files) stay
        byte-identical; files absent from ``todos`` are removed, matching the
        library's replace-list semantics.

        Berg's file model is authoritative for subtasks: a library child
        (``parent_id`` set) is a checklist line in its parent's file, never
        a file of its own. A surviving parent's checklist is replaced by
        its children in the list (empty when none), so removals land on
        disk too. A child whose parent resolves nowhere becomes its own
        file — visible beats lost.
        """
        with self._lock():
            self.directory.mkdir(parents=True, exist_ok=True)
            docs = {doc.id: doc for doc in self.read_all()}
            roots = [t for t in todos if not getattr(t, "parent_id", None)]
            children = [t for t in todos if getattr(t, "parent_id", None)]
            wanted: set[str] = set()
            # Library id -> file id for every surviving root, so a child's
            # parent_id resolves to the file its checklist line belongs in.
            root_files: dict[str, str] = {}
            for todo in roots:
                item_id = self._apply_root_file(todo, docs, wanted)
                root_files[todo.id] = item_id
                root_files.setdefault(item_id, item_id)
            by_parent: dict[str, list[Any]] = {}
            for child in children:
                by_parent.setdefault(child.parent_id, []).append(child)
            settled: set[str] = set()
            for parent_ref, kids in by_parent.items():
                parent_file = root_files.get(parent_ref)
                if (
                    parent_file is None
                    and parent_ref in docs
                    and parent_ref in wanted
                ):
                    parent_file = parent_ref
                if parent_file is None:
                    for kid in kids:
                        file_id = self._apply_root_file(kid, docs, wanted)
                        root_files[kid.id] = file_id
                        root_files.setdefault(file_id, file_id)
                    continue
                settled.add(parent_file)
                path = self._path(parent_file)
                existing = path.read_text(encoding="utf-8")
                updated = schema.patch(
                    existing, subtasks=self._subtask_items(kids)
                )
                if updated != existing:
                    path.write_text(updated, encoding="utf-8")
            # Surviving parents with no children in the list lose their
            # checklist (replace-list semantics: removal is a removal).
            for file_id in wanted - settled:
                path = self._path(file_id)
                if not path.is_file():
                    continue
                existing = path.read_text(encoding="utf-8")
                updated = schema.patch(existing, subtasks=[])
                if updated != existing:
                    path.write_text(updated, encoding="utf-8")
            for item_id in set(docs) - wanted:
                self._path(item_id).unlink(missing_ok=True)

    def add(
        self,
        content: str,
        *,
        blocked_by: list[str] | None = None,
        created_by: str | None = None,
    ) -> str:
        """Create one item and return its id (Teams ``SharedTodoList.add``)."""
        with self._lock():
            self.directory.mkdir(parents=True, exist_ok=True)
            item_id = self._unique_id(content)
            text = schema.new_file(content)
            text = schema.patch(
                text,
                blocked_by=list(blocked_by or []),
                created_by=created_by,
                touch_updated=False,
            )
            self._path(item_id).write_text(text, encoding="utf-8")
            return item_id

    def claim(self, item_id: str, agent_name: str) -> bool:
        """Claim a pending, unclaimed, unblocked item for a team member."""
        with self._lock():
            doc = self.get(item_id)
            if (
                doc is None
                or doc.assigned_to is not None
                or doc.status != "todo"
            ):
                return False
            done = {
                other.id for other in self.read_all() if other.status == "done"
            }
            if any(dep not in done for dep in doc.blocked_by):
                return False
            self.patch_item(
                item_id, status="in_progress", assigned_to=agent_name
            )
            return True

    def complete(self, item_id: str) -> None:
        """Mark one item completed, keeping its assignment for the record."""
        self.patch_item(item_id, status="done")


@dataclass
class BergCollabTodoList:
    """A ``SharedTodoList``-compatible view over Berg's Markdown store.

    Holds no state of its own: claims, dependencies and assignments live in
    the pinned files, so a team reconstructed after a restart sees the same
    task board.
    """

    store: BergPlanStore

    def __init__(
        self,
        root_dir: str | Path | None = None,
        *,
        directory: str | Path | None = None,
    ) -> None:
        """Bind to the project's CollabTodo directory."""
        self.store = BergPlanStore(root_dir=root_dir, directory=directory)

    async def add(
        self,
        content: str,
        *,
        blocked_by: list[str] | None = None,
        created_by: str | None = None,
    ) -> str:
        """Add an item and return its id."""
        return self.store.add(
            content, blocked_by=blocked_by, created_by=created_by
        )

    async def claim(self, item_id: str, agent_name: str) -> bool:
        """Claim an available item; ``False`` if taken, closed or blocked."""
        return self.store.claim(item_id, agent_name)

    async def complete(self, item_id: str) -> None:
        """Mark an item done."""
        self.store.complete(item_id)

    async def get_all(self) -> list[Any]:
        """All items as ``SharedTodoItem`` objects."""
        from pydantic_deep.features.teams.primitives import SharedTodoItem

        return [
            SharedTodoItem(
                id=doc.id,
                content=doc.title,
                status=(
                    "completed"
                    if doc.status == "done"
                    else "in_progress"
                    if doc.status == "in_progress"
                    else "pending"
                ),
                assigned_to=doc.assigned_to,
                blocked_by=list(doc.blocked_by),
                created_by=doc.created_by,
            )
            for doc in self.store.read_all()
        ]

    async def get(self, item_id: str) -> Any | None:
        """One item as a ``SharedTodoItem``."""
        doc = self.store.get(item_id)
        if doc is None:
            return None
        from pydantic_deep.features.teams.primitives import SharedTodoItem

        return SharedTodoItem(
            id=doc.id,
            content=doc.title,
            status=(
                "completed"
                if doc.status == "done"
                else "in_progress"
                if doc.status == "in_progress"
                else "pending"
            ),
            assigned_to=doc.assigned_to,
            blocked_by=list(doc.blocked_by),
            created_by=doc.created_by,
        )

    async def get_available(self) -> list[Any]:
        """Pending, unclaimed, unblocked items."""
        from pydantic_deep.features.teams.primitives import SharedTodoItem

        with self.store._lock():
            docs = self.store.read_all()
            done = {doc.id for doc in docs if doc.status == "done"}
            return [
                SharedTodoItem(
                    id=doc.id,
                    content=doc.title,
                    status="pending",
                    assigned_to=None,
                    blocked_by=list(doc.blocked_by),
                    created_by=doc.created_by,
                )
                for doc in docs
                if doc.status == "todo"
                and doc.assigned_to is None
                and all(dep in done for dep in doc.blocked_by)
            ]


@dataclass
class PlanTodoSync(AbstractCapability[Any]):
    """Keep ``DeepAgentDeps.todos`` in sync with Berg's Markdown store.

    Runs on every Berg agent, so the coordinating agent's ``deep-todo``
    tools and every peer's run read and write the same durable plan.
    """

    root_dir: str | None = None
    id: str | None = "chat-plan_todo_sync"

    def _store(self, ctx: Any) -> BergPlanStore:
        """The pinned store for this run's project root."""
        root = self.root_dir or getattr(ctx.deps, "workspace_root", None)
        return BergPlanStore(root_dir=root)

    async def wrap_run(self, ctx: Any, *, handler: Any) -> Any:
        """Hydrate ``deps.todos`` from the Markdown files before the run."""
        ctx.deps.todos = self._store(ctx).to_todos()
        return await handler()

    async def wrap_tool_execute(
        self, ctx: Any, *, call: Any, tool_def: Any, args: Any, handler: Any
    ) -> Any:
        """Persist ``deps.todos`` after a ``deep-todo`` tool call."""
        result = await handler(args)
        if tool_def.name in DEEP_TODO_TOOLS and hasattr(ctx.deps, "todos"):
            self._store(ctx).apply_todos(ctx.deps.todos)
        return result
