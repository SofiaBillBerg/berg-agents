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

"""Bind the plan store to a directory, and keep that directory the user's.

A plan is Markdown the user reads and edits, so it lives at project scope
where the user looks for it. What the binding buys is not the scope but
the PIN: ``todo_path`` is bound to one directory and removed from the
model-visible schema, so a model cannot point the store somewhere else.
That is the whole safety property.
"""

from __future__ import annotations

import inspect
from pathlib import Path
import threading
from types import FunctionType
from typing import Any

from berg_agents.config.paths import resolve_data_dir
from loguru import logger

#: The subdirectory the project's per-item todos live in, under the project folder.
SUBDIR = "todos"
#: The sibling subdirectory for plan documents (``save_plan`` / planner output).
PLANS_SUBDIR = "plans"

#: The parameter every plan tool carries and berg binds away.
PARAMETER = "todo_path"

#: One reentrant lock per pinned plan directory, so every writer - UI,
#: plan tools, deep-todo sync and team claims - serializes read-modify-write
#: against the same files.
_LOCKS_GUARD = threading.Lock()
_LOCKS: dict[str, threading.RLock] = {}


def plan_lock(directory: str | Path) -> threading.RLock:
    """The process-wide reentrant lock for one pinned plan directory."""
    key = str(Path(directory).resolve())
    with _LOCKS_GUARD:
        lock = _LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _LOCKS[key] = lock
        return lock


def plan_tools(root_dir: str | Path | None) -> list[Any]:
    """The plan store's tools, bound to this project's plan directory.

    One call, so the chat turn and the UI read and write the same list.

    :param root_dir: Project root, which resolves the project folder.
    :return: Ready-to-use tools, every one with ``todo_path`` bound.
    """
    from berg_agents.plans.tools import TOOLS

    directory = plan_dir(root_dir)
    return bind(list(TOOLS), directory)


def plan_dir(root_dir: str | Path | None) -> Path:
    """The directory this project's plan lives in.

    A plan is Markdown the user reads and edits by hand, so it lives at
    project scope where the user looks for it. The safety property is the
    binding, not the scope: ``todo_path`` is pinned and stripped from the
    model-visible schema, so a model cannot redirect the store.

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


def plans_dir(root_dir: str | Path | None) -> Path:
    """The plan-documents directory, beside the per-item todos directory.

    Owned by the CollabTodo capability: both directories sit under the
    same resolved project folder, so ``plans_dir`` never lands in an
    unrelated workspace default and never mixes plan documents into the
    per-item todos directory.
    """
    return unbound_dir(root_dir).parent / PLANS_SUBDIR


def unbound_dir(root_dir: str | Path | None) -> Path:
    """The plan directory, without creating it.

    Used by the diagnostics endpoint, which needs to name the directory
    the tools read and write without building tools for it.

    :param root_dir: Project root, or ``None`` when no project is known.
    :return: Absolute path (not created here).
    """
    return resolve_data_dir(SUBDIR, root_dir)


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
                "plan tool {} has no {!r} to bind; it stays unscoped",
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
        """A wrapper for a function with a pinned parameter."""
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


__all__ = [
    "PARAMETER",
    "PLANS_SUBDIR",
    "SUBDIR",
    "bind",
    "plan_dir",
    "plan_lock",
    "plan_tools",
    "plans_dir",
    "unbound_dir"]
