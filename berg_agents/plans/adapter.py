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
        """Map the Markdown items onto pydantic-deep ``Todo`` objects."""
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
    def _id_for_todo(todo: Any, docs: dict[str, schema.TodoDoc]) -> str:
        """Match a library Todo to an on-disk item without creating duplicates.

        A ``write_todos`` call may carry a freshly generated 8-hex id for an
        item already on disk under Berg's slug id; matching by title in that
        case keeps one file per item.
        """
        if todo.id in docs:
            return todo.id
        slug = schema.slug_for(todo.content)
        if slug in docs:
            return slug
        return slug

    def apply_todos(self, todos: list[Any]) -> None:
        """Apply a whole-list ``write_todos`` as per-item diffs on disk.

        Untouched files (and untouched sections within touched files) stay
        byte-identical; files absent from ``todos`` are removed, matching the
        library's replace-list semantics.
        """
        with self._lock():
            self.directory.mkdir(parents=True, exist_ok=True)
            docs = {doc.id: doc for doc in self.read_all()}
            wanted: set[str] = set()
            for todo in todos:
                item_id = self._id_for_todo(todo, docs)
                wanted.add(item_id)
                path = self._path(item_id)
                status = schema.DEEP_TO_STATUS.get(todo.status, "todo")
                blocked_by = list(getattr(todo, "depends_on", []) or [])
                if status == "blocked":
                    # Berg's on-disk state stays todo/in_progress; blocked is
                    # derived from the dependency list on hydration.
                    status = docs[item_id].status if item_id in docs else "todo"
                fields: dict[str, Any] = {
                    "title": todo.content,
                    "status": status,
                    "blocked_by": blocked_by,
                    "active_form": getattr(todo, "active_form", "") or None}
                if not path.is_file():
                    path.write_text(
                        schema.new_file(todo.content), encoding="utf-8"
                    )
                existing = path.read_text(encoding="utf-8")
                updated = schema.patch(existing, **fields)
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
