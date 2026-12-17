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

"""bind_session_scope must confine the directory it creates.

The mkdir trusted its caller since 2026-11-12 - the line the scanner has
reported ever since. The caller does confine its path today (the
segments were refused if they could escape, see session_dir_for), but a
public function that creates whatever path it is handed is the hole: the
base parameter makes the confinement the function's own, and a caller
that ever stops being careful fails here instead of writing outside the
project.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from plugin_system.session_scope import bind_session_scope


def test_an_escaping_directory_is_refused(tmp_path: Path) -> None:
    """A directory outside the base is refused, and never created."""
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside"
    with pytest.raises(ValueError, match="escapes project directory"):
        bind_session_scope(
            [], parameter="todo_path", directory=outside, base=project
        )
    assert not outside.exists()


def test_a_traversal_directory_is_refused(tmp_path: Path) -> None:
    """``..`` inside the directory cannot escape the base either."""
    project = tmp_path / "project"
    project.mkdir()
    escaping = project / "sessions" / ".." / ".." / "outside"
    with pytest.raises(ValueError, match="escapes project directory"):
        bind_session_scope(
            [], parameter="todo_path", directory=escaping, base=project
        )


def test_a_directory_inside_the_base_is_created(tmp_path: Path) -> None:
    """The confined path is still created, and the call still binds."""
    project = tmp_path / "project"
    directory = project / "sessions" / "sess-1"
    bound = bind_session_scope(
        [], parameter="todo_path", directory=directory, base=project
    )
    assert directory.is_dir()
    assert bound == []


def test_none_base_keeps_the_caller_confined_contract(tmp_path: Path) -> None:
    """A caller that has confined the path itself keeps the old shape."""
    project = tmp_path / "project"
    directory = project / "sessions" / "sess-2"
    bound = bind_session_scope([], parameter="todo_path", directory=directory)
    assert directory.is_dir()
    assert bound == []
