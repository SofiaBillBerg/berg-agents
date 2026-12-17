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

"""Bind plugin tools to per-session storage (the mechanism).

A plugin that keeps state per conversation declares, in its manifest::

    session_scope:
      parameter: todo_path
      subdir: todos

and the plugin system does the rest: every call to those tools is bound
to ``~/.berg-agents/projects/<project-id>/<subdir>/<session-key>/`` and
the declared argument is **removed from the model-visible schema**, so a
model cannot redirect the store.

This module is deliberately plugin-agnostic: nothing here knows what a
todo is. The dependency direction stays one-way — plugins import the
plugin system and berg_agents, never the reverse.
"""

from __future__ import annotations

from collections.abc import Iterable
import inspect
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import FunctionType
from typing import Any

from loguru import logger

#: Longest single path segment we will create (session ids get long).
_MAX_SEGMENT = 96


def safe_segment(value: str, *, fallback: str) -> str:
    """Make one path segment safe to place under the project folder.

    A segment that escapes its parent would move a plugin's store outside
    the project, so anything outside ``[A-Za-z0-9._-]`` becomes ``-`` and
    a name with nothing usable falls back.

    :param value: Raw segment (session id or project id).
    :param fallback: Used when nothing usable survives sanitizing.
    :return: A single safe path segment.
    """
    cleaned = "".join(
        ch if (ch.isalnum() or ch in "._-") else "-" for ch in value
    ).strip(".-")
    return cleaned[:_MAX_SEGMENT] or fallback


def _reject_escape(raw: str, label: str) -> None:
    """Refuse one raw segment that would leave the project folder.

    Runs on the raw value, before anything is built from it: an absolute
    path (which would drop the project folder from the join), a Windows
    drive or UNC root, or a ``..`` part. Sanitizing and re-checking the
    joined result happen too, but by then the value is already a path.

    :param raw: The segment as configured, or as it arrived.
    :param label: What the segment is, for the refusal message.
    :raises ValueError: When the segment would leave the folder.
    """
    p_posix = PurePosixPath(raw)
    p_windows = PureWindowsPath(raw)
    if (
        p_posix.is_absolute()
        or p_windows.is_absolute()
        or p_windows.drive
        or p_windows.root
        or raw.startswith(("\\\\", "//"))
        # Backslashes are a separator on Windows and a filename character
        # on POSIX, so both spellings are normalized before the check.
        or ".." in PurePosixPath(raw.replace("\\", "/")).parts
    ):
        raise ValueError(f"{label} {raw!r} would leave the project folder")


def session_dir_for(
    project_dir: Path,
    subdir: str,
    session_id: str | None,
    *,
    default_key: str = "_default",
) -> Path:
    """Resolve one plugin's directory for a project session.

    :param project_dir: The project's folder on disk.
    :param subdir: Manifest-declared folder (e.g. ``todos``).
    :param session_id: Session id, or None for the default key.
    :param default_key: Folder name used when there is no session.
    :return: Absolute path (not created here).
    :raises ValueError: When a configured segment would leave the project.
    """
    _reject_escape(subdir, "session scope subdir")
    _reject_escape(default_key, "session scope default key")
    _reject_escape(session_id or "", "session id")
    base = Path(project_dir).resolve()
    safe_subdir = safe_segment(subdir, fallback="session")
    key = safe_segment(session_id or "", fallback=default_key)
    candidate = (base / safe_subdir / key).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as exc:
        raise ValueError(
            f"Session scope path escapes project directory: {candidate}"
        ) from exc
    return candidate


def _rebind_tool(tool: Any, parameter: str, directory: Path) -> Any:
    """Return *tool* with one argument pinned to *directory*.

    :param tool: A ``pydantic_ai.tools.Tool`` (or a bare callable).
    :param parameter: Argument name to bind (e.g. ``todo_path``).
    :param directory: Directory value to supply on every call.
    :return: A new ``Tool`` exposing every argument except *parameter*.
    """
    from pydantic_ai.tools import Tool

    raw_fn = getattr(tool, "function", None) or tool
    if not isinstance(raw_fn, FunctionType):
        raise TypeError(
            f"Expected a function for tool binding, got {type(raw_fn).__name__}"
        )
    function: FunctionType = raw_fn

    signature = inspect.signature(function)
    if parameter not in signature.parameters:
        raise KeyError(
            f"{getattr(tool, 'name', function.__name__)} has no "
            f"parameter {parameter!r}"
        )
    kept = {
        name: param
        for name, param in signature.parameters.items()
        if name != parameter
    }

    def bound(*args: Any, **kwargs: Any) -> Any:
        """Bound version of the original function with *parameter* set to *directory*.

        :param args: Positional arguments for the original function.
        :param kwargs: Keyword arguments for the original function.
        """
        kwargs.pop(parameter, None)
        return function(*args, **{parameter: str(directory)}, **kwargs)

    bound.__name__ = function.__name__
    bound.__qualname__ = function.__qualname__
    bound.__doc__ = function.__doc__
    bound.__globals__.update({
        k: v
        for k, v in function.__globals__.items()
        if k not in bound.__globals__
    })
    bound.__annotations__ = {
        k: v for k, v in function.__annotations__.items() if k != parameter
    }
    bound.__signature__ = signature.replace(  # ty: ignore[missing-attribute]
        parameters=list(kept.values())
    )
    return Tool(bound, name=getattr(tool, "name", function.__name__))


def bind_session_scope(
    tools: Iterable[Any],
    *,
    parameter: str,
    directory: Path,
    base: str | Path | None = None,
) -> list[Any]:
    """Bind every tool's *parameter* to *directory*.

    Tools that do not take the declared parameter are passed through
    unchanged (they simply are not session-scoped), so one plugin may mix
    scoped and unscoped tools.

    :param tools: Tools to bind.
    :param parameter: Manifest-declared argument name.
    :param directory: Directory the bound tools must use.
    :param base: The project folder *directory* must stay inside. None
        keeps the caller-confined contract for a caller that has already
        resolved the path itself; the in-tree caller passes the base it
        resolved from.
    :return: New tool list; unbound tools keep their original identity.
    :raises ValueError: When *directory* is outside *base* - a public
        function that creates whatever path it is handed is the hole the
        scanner has been reporting on the mkdir since 2026-11-12.
    """
    # The confinement is checked HERE, not trusted from the caller: the
    # segments were refused if they could escape (see session_dir_for),
    # and a caller that ever stops being that careful must fail here
    # rather than create a folder outside the project.
    target = Path(directory).resolve()
    if base is not None:
        project_base = Path(base).resolve()
        # parents-containment - the shape the repo's other path guard uses
        # (the seam's absolute() in ui/route_handlers/tools.py): a resolved
        # path is confined when the project root is one of its parents, or
        # is the path itself. Written this way rather than relative_to()
        # because the two must not be "simplified" into each other.
        if project_base not in target.parents and target != project_base:
            raise ValueError(
                f"Session scope directory escapes project directory: {target}"
            )
    target.mkdir(parents=True, exist_ok=True)
    out: list[Any] = []
    for tool in tools:
        try:
            out.append(_rebind_tool(tool, parameter, directory))
        except KeyError:
            out.append(tool)
        except Exception as exc:  # Defensive: never fail a whole turn.
            logger.warning(
                "Could not bind {} to {}: {}",
                getattr(tool, "name", tool),
                directory,
                exc,
            )
            out.append(tool)
    return out
