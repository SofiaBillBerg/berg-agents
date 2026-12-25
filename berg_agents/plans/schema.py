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

"""The on-disk schema of Berg's CollabTodo, and its mapping to pydantic-deep.

One Markdown file per todo item lives in the pinned plan directory. Berg's
own fields stay authoritative on disk (human-readable slug id, ``todo`` /
``in_progress`` / ``done`` status, description, ``## Subtasks`` checklist,
``## Notes``). Coordination fields pydantic-deep's Teams API needs are
stored as optional metadata lines beside ``**Status:**`` so the same files
can back ``DeepAgentDeps.todos`` and ``AgentTeam.shared_todos`` without a
second store.

Every write is field-scoped: :func:`patch` rewrites only the targeted lines
and sections and leaves everything else byte-identical, so hand edits to
untouched sections survive agent updates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

#: Sentinel distinguishing "leave this field alone" from "clear this field".
UNSET = object()

STATUS_TO_DEEP: dict[str, str] = {
    "todo": "pending",
    "in_progress": "in_progress",
    "done": "completed",
    "blocked": "blocked"}
DEEP_TO_STATUS: dict[str, str] = {
    "pending": "todo",
    "in_progress": "in_progress",
    "completed": "done",
    "blocked": "in_progress"}

#: Metadata keys Berg owns, in their on-disk order.
BASIC_META: tuple[str, ...] = ("Status", "Created", "Updated", "Completed")
COORD_META: tuple[str, ...] = (
    "Assigned to",
    "Blocked by",
    "Created by",
    "Active form",
)
ALL_META: tuple[str, ...] = BASIC_META + COORD_META


@dataclass
class TodoDoc:
    """One todo item parsed from its Markdown file."""

    id: str
    title: str
    status: str = "todo"
    created: str = ""
    updated: str = ""
    completed: str = ""
    assigned_to: str | None = None
    blocked_by: list[str] = field(default_factory=list)
    created_by: str | None = None
    active_form: str | None = None
    description: str = ""
    subtasks: list[dict[str, Any]] = field(default_factory=list)
    notes: str = ""
    file: str = ""


def meta_value(lines: list[str], key: str) -> str | None:
    """Read one ``**Key:** value`` metadata line, or ``None`` when absent."""
    prefix = f"**{key}:**"
    for line in lines:
        if line.startswith(prefix):
            return line[len(prefix) :].strip()
    return None


def parse_doc(content: str, todo_id: str, file: str = "") -> TodoDoc:
    """Parse a todo Markdown file into a :class:`TodoDoc`.

    :param content: Full file text.
    :param todo_id: The item's id (the filename stem).
    :param file: Optional path, reported on UI surfaces.
    :return: The parsed document.
    """
    lines = content.split("\n")
    title = lines[0].removeprefix("# ").strip() if lines else todo_id
    blocked_raw = meta_value(lines, "Blocked by") or ""
    blocked_by = [
        part.strip() for part in blocked_raw.split(",") if part.strip()
    ]
    return TodoDoc(
        id=todo_id,
        title=title,
        status=meta_value(lines, "Status") or "todo",
        created=meta_value(lines, "Created") or "",
        updated=meta_value(lines, "Updated") or "",
        completed=meta_value(lines, "Completed") or "",
        assigned_to=meta_value(lines, "Assigned to"),
        blocked_by=blocked_by,
        created_by=meta_value(lines, "Created by"),
        active_form=meta_value(lines, "Active form"),
        description="",
        subtasks=[],
        notes="",
        file=file,
    )


def _parse_subtasks(lines: list[str]) -> list[dict[str, Any]]:
    """Parse the ``## Subtasks`` checklist section."""
    items: list[dict[str, Any]] = []
    in_section = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## Subtasks"):
            in_section = True
            continue
        if in_section and stripped.startswith("## "):
            break
        if not in_section:
            continue
        lowered = stripped.lower()
        if lowered.startswith("- [x]"):
            items.append({
                "index": len(items),
                "text": stripped[5:].strip(),
                "done": True})
        elif lowered.startswith("- [ ]"):
            items.append({
                "index": len(items),
                "text": stripped[5:].strip(),
                "done": False})
    return items


def _render_subtasks(items: list[dict[str, Any]]) -> str:
    """Render subtask items back to checklist Markdown lines."""
    return "\n".join(
        f"- [{'x' if item.get('done') else ' '}] {item.get('text', '')}"
        for item in items
    )


def parse(content: str, todo_id: str, file: str = "") -> TodoDoc:
    """Parse a todo file completely, including description, subtasks and notes."""
    doc = parse_doc(content, todo_id, file)
    lines = content.split("\n")
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in lines:
        if line.startswith("## "):
            current = line[3:].strip()
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    doc.description = "\n".join(sections.get("Description", [])).strip()
    doc.notes = "\n".join(sections.get("Notes", [])).strip()
    doc.subtasks = _parse_subtasks(lines)
    return doc


def _set_meta(lines: list[str], key: str, value: Any) -> None:
    """Replace, insert or remove one ``**Key:**`` metadata line in place."""
    prefix = f"**{key}:**"
    for index, line in enumerate(lines):
        if line.startswith(prefix):
            if value is UNSET:
                return
            if value is None or not value:
                lines.pop(index)
            else:
                lines[index] = f"{prefix} {value}"
            return
    if value is UNSET or value is None or not value:
        return
    # Insert coordination metadata after the last basic metadata line, or
    # right after the heading when no metadata block exists yet.
    insert_at = 1
    for index, line in enumerate(lines[:12]):
        if any(line.startswith(f"**{k}:**") for k in ALL_META):
            insert_at = index + 1
    lines.insert(insert_at, f"{prefix} {value}")


def _set_section(lines: list[str], name: str, body: str) -> None:
    """Replace one ``## Name`` section's body, keeping its heading in place."""
    heading = f"## {name}"
    start: int | None = None
    for index, line in enumerate(lines):
        if line.strip() == heading:
            start = index + 1
            break
    if start is None:
        return
    end = start
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    replacement = body.split("\n") if body else []
    lines[start:end] = replacement


def patch(
    content: str,
    *,
    title: Any = UNSET,
    status: Any = UNSET,
    assigned_to: Any = UNSET,
    blocked_by: Any = UNSET,
    created_by: Any = UNSET,
    active_form: Any = UNSET,
    description: Any = UNSET,
    subtasks: Any = UNSET,
    notes: Any = UNSET,
    touch_updated: bool = True,
) -> str:
    """Apply a field-scoped mutation to a todo file's text.

    Untouched metadata lines, sections and any hand-written content stay
    byte-identical. ``UNSET`` means "do not touch"; ``None`` clears an
    optional metadata line.

    :param content: Existing Markdown text.
    :return: Updated Markdown text.
    """
    lines = content.split("\n")
    if title is not UNSET and lines:
        lines[0] = f"# {title}"
    if blocked_by is UNSET:
        blocked_by_value: Any = UNSET
    elif blocked_by is None:
        blocked_by_value = None
    else:
        blocked_by_value = ", ".join(blocked_by)
    for key, value in (
        ("Status", status),
        ("Assigned to", assigned_to),
        ("Blocked by", blocked_by_value),
        ("Created by", created_by),
        ("Active form", active_form),
    ):
        _set_meta(lines, key, value)
    if touch_updated:
        _set_meta(lines, "Updated", datetime.now().isoformat())
    if status == "done":
        _set_meta(lines, "Completed", datetime.now().isoformat())
    elif status is not UNSET and status != "done":
        _set_meta(lines, "Completed", None)
    if description is not UNSET:
        _set_section(lines, "Description", description)
    if subtasks is not UNSET:
        _set_section(lines, "Subtasks", _render_subtasks(subtasks))
    if notes is not UNSET:
        _set_section(lines, "Notes", notes)
    return "\n".join(lines)


def new_file(title: str, description: str = "", timestamp: str = "") -> str:
    """Build a new todo file in Berg's canonical layout."""
    stamp = timestamp or datetime.now().isoformat()
    return (
        f"# {title}\n\n"
        f"**Status:** todo\n"
        f"**Created:** {stamp}\n"
        f"**Updated:** {stamp}\n\n"
        f"## Description\n\n{description}\n\n"
        f"## Subtasks\n\n"
        f"## Notes\n"
    )


def slug_for(title: str) -> str:
    """The human-readable id Berg derives from a todo title."""
    slug = title.lower().replace(" ", "_").replace("/", "_")[:50]
    return slug.rstrip(".,;:!?\"'()[]{}-_") or "todo"
