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

"""Bind the plan store to a directory, and keep that directory the user's.

A plan is Markdown the user reads and edits, so it lives at project scope
where she looks for it. What the binding buys is not the scope but the
PIN: ``todo_path`` is bound to one directory and removed from the
model-visible schema, so a model cannot point the store somewhere else.
That is the whole safety property, and it holds at any scope.

It is written here rather than imported from the plugin system because
the plan store is core: a core capability reaching into a plugin
manifest for its own storage binding would put a declaration in charge of
where berg keeps its plans.
"""

from __future__ import annotations

import inspect
import logging
from pathlib import Path
from types import FunctionType
from typing import Any

from berg_agents.config.paths import resolve_data_dir

logger = logging.getLogger(__name__)

#: The subdirectory a session's plan lives in, under the project folder.
SUBDIR = "todos"

#: The directory a session with no id (or an unusable one) reads and
#: writes. A sessionless turn still has to land somewhere stable; naming
#: it keeps two such turns on one list rather than scattering them.
DEFAULT_KEY = "_default"

#: The parameter every plan tool carries and berg binds away.
PARAMETER = "todo_path"


def plan_tools(root_dir: str | Path | None) -> list[Any]:
    """The plan store's tools, bound to this project's plan directory.

    One call, so the chat turn and the UI read and write the same list.

    :param root_dir: Project root, which resolves the project folder.
    :return: Ready-to-use tools, every one with ``todo_path`` bound.
    """
    from berg_agents.plans.tools import (
        add_subtask,
        complete_todo,
        create_todo,
        delete_subtask,
        delete_todo,
        list_subtasks,
        list_todo_items,
        list_todos,
        rename_subtask,
        set_subtask_done,
        update_todo,
    )

    directory = plan_dir(root_dir)
    return bind(
        [
            add_subtask,
            complete_todo,
            create_todo,
            delete_subtask,
            delete_todo,
            list_subtasks,
            list_todo_items,
            list_todos,
            rename_subtask,
            set_subtask_done,
            update_todo],
        directory,
    )


def plan_dir(root_dir: str | Path | None) -> Path:
    """The directory this project's plan lives in.

    PROJECT scope, which is where it started and where it belongs: a plan
    is Markdown the user reads and edits by hand, so it sits where she
    looks for it rather than under a session key she never typed. It was
    session-scoped for a while on the reasoning that two conversations
    must not read each other's list — but that was never the safety
    property. The property is the binding: ``todo_path`` is pinned and
    stripped from the model-visible schema, so a model cannot redirect
    the store whichever directory it points at. Scope decides whose
    plan it is, not whether it can be stolen.

    WHERE it lives is not this module's to decide: ``resolve_data_dir``
    owns the rule, so a named root gives
    ``~/.berg-agents/projects/<project-id>/todos`` and no root gives the
    global ``~/.berg-agents/todos``. A plan is never derived from the
    working directory.

    :param root_dir: Project root, or ``None`` when no project is known.
    :return: Absolute path (created here, so a first write always lands).
    """
    directory = resolve_data_dir(SUBDIR, root_dir)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def unbound_dir(root_dir: str | Path | None) -> Path:
    """The plan directory when no session is in play.

    Used by the paths and diagnostics surfaces, which need to name a
    directory without building tools for one.

    Same rule as :func:`plan_dir`, from the same
    ``resolve_data_dir`` - the point of the centralized resolver is that
    this module does not hold a second copy of the fallback.

    :param root_dir: Project root, or ``None``.
    :return: Absolute path (not created here).
    """
    return resolve_data_dir(SUBDIR, root_dir) / DEFAULT_KEY


def bind(tools: list[Any], directory: Path) -> list[Any]:
    """Pin every tool's plan parameter to one directory.

    A tool without the parameter is passed through unchanged rather than
    dropped: an unscoped tool in a scoped store is a bug to surface, not
    one to hide, and returning it keeps the list complete.

    :param tools: The plan tools.
    :param directory: Directory each must read and write.
    :return: New tools, each exposing every argument except the bound one.
    """
    from pydantic_ai.tools import Tool

    out: list[Any] = []
    for tool in tools:
        function = getattr(tool, "function", None) or tool
        signature = inspect.signature(function)
        if PARAMETER not in signature.parameters:
            logger.warning(
                "plan tool %s has no %r to bind; it stays unscoped",
                getattr(tool, "name", getattr(function, "__name__", tool)),
                PARAMETER,
            )
            out.append(tool)
            continue
        out.append(
            Tool(
                _pin(function, directory),
                name=getattr(tool, "name", function.__name__),
            )
        )
    return out


def _pin(function: FunctionType, directory: Path) -> FunctionType:
    """Return ``function`` with its plan parameter pinned.

    The wrapper drops the parameter from ``__signature__`` and
    ``__annotations__`` so the generated schema never offers it: a
    model shown a ``todo_path`` argument would eventually use one, and a
    redirectable store is the whole thing being prevented.

    :param function: The plan tool function to wrap.
    :param directory: Value the pinned parameter always takes.
    :return: A new function with one fewer parameter.
    """
    signature = inspect.signature(function)
    kept = [
        param
        for name, param in signature.parameters.items()
        if name != PARAMETER
    ]

    def pinned(*args: Any, **kwargs: Any) -> Any:
        kwargs.pop(PARAMETER, None)
        return function(*args, **{PARAMETER: str(directory)}, **kwargs)

    pinned.__name__ = function.__name__
    pinned.__qualname__ = function.__qualname__
    pinned.__doc__ = function.__doc__
    # The annotations are the WRAPPED function's, so the names they
    # resolve against must come with them: ``Annotated[str, ...]`` on a
    # tool argument is resolved through the module that defined it, and a
    # wrapper whose globals lack that name fails to build a schema.
    pinned.__globals__.update({
        name: value
        for name, value in function.__globals__.items()
        if name not in pinned.__globals__
    })
    pinned.__annotations__ = {
        name: value
        for name, value in function.__annotations__.items()
        if name != PARAMETER
    }
    # The schema is generated from ``__signature__``, so dropping the
    # parameter there is what keeps it off the wire. A plain function
    # has no such attribute until it is set.
    pinned.__signature__ = signature.replace(parameters=kept)  # ty: ignore[missing-attribute]
    return pinned


def _safe_segment(raw: str, *, fallback: str) -> str:
    """One path segment, safe to join under the project folder.

    A session id is opaque text; it can carry ``..``, a slash or a NUL,
    and a session named ``../../etc`` must not be able to walk out of the
    project directory. Anything unusable falls back rather than raising -
    a turn's storage path is not the place to fail a turn.

    :param raw: Session id, possibly empty or hostile.
    :param fallback: Segment to use instead.
    :return: A single safe path segment.
    """
    cleaned = "".join(
        character
        for character in raw.strip()
        if character.isalnum() or character in "-_."
    ).lstrip(".")
    if not cleaned or cleaned in {".", ".."}:
        return fallback
    return cleaned[:120]


__all__ = [
    "DEFAULT_KEY",
    "PARAMETER",
    "SUBDIR",
    "bind",
    "plan_dir",
    "plan_tools",
    "unbound_dir"]
