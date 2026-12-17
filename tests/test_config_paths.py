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

"""The global config directory is ``~/.berg-agents``, whatever the CWD.

``global_config_dir`` used to read ``Path.home() / "${HOME}/.berg-agents"``.
``Path.home()`` is absolute, so joining a LITERAL ``${HOME}`` onto it
produced a real directory named ``${HOME}`` under the home directory —
which is where every process that did not set ``BERG_AGENTS_CONFIG_DIR``
wrote its config, its project records and its plan store.

Nothing caught it because everything that runs sets that variable: the dev
server gets it from ``.env``, and every test in the suite pins it to a
throwaway directory. It was found by a bare process creating a plan file
in the wrong tree, which is also why the assertion below is about the
resolved path rather than about the constant.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from berg_agents.config.paths import (
    global_config_dir,
    installed_root,
    project_root,
    projects_dir,
)


@pytest.fixture(autouse=True)
def _no_config_override(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove the override every other test relies on.

    This file's whole subject is what happens WITHOUT it, so it has to
    be absent rather than pinned — and restored afterwards, because the
    suite's other tests set it.
    """
    monkeypatch.delenv("BERG_AGENTS_CONFIG_DIR", raising=False)


def test_the_default_lands_under_the_home_directory() -> None:
    """The default is ``~/.berg-agents``, not a path derived from the CWD."""
    resolved = global_config_dir()
    assert resolved == Path.home() / ".berg-agents"
    assert resolved.is_absolute()
    # A relative name joined onto nothing would resolve against the
    # working directory, and the suite runs from more than one.
    assert resolved != Path(".berg-agents")


def test_no_unexpanded_variable_survives_into_the_path() -> None:
    """A literal ``${HOME}`` segment is the bug, named so it cannot return.

    The failure was silent: the directory was created and used, and
    nothing reported that its name was a variable reference. So the
    assertion is on the PARTS of the path, not just the whole.
    """
    parts = global_config_dir().parts
    for part in parts:
        assert "$" not in part, f"unexpanded variable in {global_config_dir()}"
        assert "{" not in part, f"unexpanded variable in {global_config_dir()}"


def test_projects_dir_follows_the_same_default() -> None:
    """Everything a project owns sits under the correct root.

    The plan store, the transcripts and the selection file all resolve
    through here, so a wrong default put every one of them in the wrong
    tree — which is why this asserts the composition rather than the
    leaf alone.
    """
    assert projects_dir() == Path.home() / ".berg-agents" / "projects"


def test_the_override_still_wins_when_it_is_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An explicit override is honoured, and ``~`` in it is expanded.

    The env var is the documented path for a deployment that keeps its
    config elsewhere; ``.env.example`` ships ``BERG_AGENTS_CONFIG_DIR``
    with a leading ``~``, so the tilde has to survive.
    """
    monkeypatch.setenv("BERG_AGENTS_CONFIG_DIR", "~/somewhere-else")
    assert global_config_dir() == Path.home() / "somewhere-else"


def test_a_dot_root_dir_is_the_project_not_the_launch_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``BERG_AGENT_ROOT_DIR=.`` names this project, not the CWD.

    The server's file tools act on the workspace root, so a root that
    follows the launch directory means ``make``, an IDE, a worktree and
    a subdirectory each hand the agent a different tree to read and
    write - silently, because nothing about the turn would say the
    tools were pointed elsewhere. ``.`` therefore resolves to berg's
    own root, anchored to where the package is installed.

    The directory the process runs from is asserted to be somewhere
    else, so the test fails if the value ever comes from the CWD again.
    """
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("BERG_AGENT_ROOT_DIR", ".")
    assert project_root() == installed_root()

    # And an explicit path still wins, as it must for a deployment that
    # keeps its workspace elsewhere.
    monkeypatch.setenv("BERG_AGENT_ROOT_DIR", str(tmp_path / "explicit"))
    assert project_root() == tmp_path / "explicit"
