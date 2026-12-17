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

"""The persisted selection keeps both of its halves on every write.

The choice is stored as two keys in one file: ``agents`` (a model per
agent) and ``active_agent`` (which agent the surface runs as). They are
two answers that change for different reasons, so they keep their own
keys — and because they are ONE choice in ONE file, each writer has to
carry the half it was not asked about.

The bug this guards: the model writer rebuilt the file from the map
alone, so picking a model silently cleared the agent the chat surface
was running. The pickers looked right for the length of one request,
then the next turn came back as the default agent with no error
anywhere.
"""

from __future__ import annotations

import json

from pathlib import Path

import pytest

from berg_agents.ui import selection


def _write_path(root: Path) -> Path:
    """Where the selection would be written for this root.

    :param root: Workspace root the choice belongs to.
    :return: The project's selection file.
    """
    from berg_agents.config.paths import selection_path
    from berg_agents.durable_management.projects import (
        project_id_for,
        project_name,
    )

    return selection_path(project_id_for(project_name(root)))


def test_model_write_keeps_the_active_agent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Picking a model must not clear which agent the surface runs as."""
    monkeypatch.setenv("BERG_AGENTS_CONFIG_DIR", str(tmp_path / "config"))

    selection.write_active_agent("planner", root_dir=tmp_path)
    selection.write_selection(
        agents={"general": "sofia/logfare"}, root_dir=tmp_path
    )

    assert selection.read_active_agent(tmp_path) == "planner"
    assert selection.read_selection(tmp_path) == {"general": "sofia/logfare"}


def test_agent_write_keeps_the_models(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Switching agent must not clear the per-agent models."""
    monkeypatch.setenv("BERG_AGENTS_CONFIG_DIR", str(tmp_path / "config"))

    selection.write_selection(
        agents={"general": "sofia/logfare", "planner": "openai/gpt-5"},
        root_dir=tmp_path,
    )
    selection.write_active_agent("planner", root_dir=tmp_path)

    assert selection.read_selection(tmp_path) == {
        "general": "sofia/logfare",
        "planner": "openai/gpt-5"}


def test_clearing_a_model_row_is_not_storing_a_blank(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An empty value clears the row back to the tier default.

    "Not chosen" is the absence of a row. Storing a blank instead would
    make a cleared choice indistinguishable from an unpicked agent, and
    a later read would answer "" for a model nobody pinned.
    """
    monkeypatch.setenv("BERG_AGENTS_CONFIG_DIR", str(tmp_path / "config"))

    selection.write_selection(
        agents={"general": "sofia/logfare"}, root_dir=tmp_path
    )
    selection.write_selection(agents={"general": ""}, root_dir=tmp_path)

    assert "general" not in selection.read_selection(tmp_path)


def test_the_file_holds_both_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The written file carries both halves, as the readers expect."""
    monkeypatch.setenv("BERG_AGENTS_CONFIG_DIR", str(tmp_path / "config"))

    selection.write_selection(
        agents={"general": "sofia/logfare"}, root_dir=tmp_path
    )
    selection.write_active_agent("implementation", root_dir=tmp_path)

    payload = json.loads(_write_path(tmp_path).read_text(encoding="utf-8"))
    assert payload == {
        "agents": {"general": "sofia/logfare"},
        "active_agent": "implementation"}


def test_a_broken_file_reads_as_no_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unreadable JSON is no choice, not a crash at startup.

    A selection file half-written by a crash must never take the chat
    surface down with it; the answer is the configured default.
    """
    monkeypatch.setenv("BERG_AGENTS_CONFIG_DIR", str(tmp_path / "config"))

    _write_path(tmp_path).parent.mkdir(parents=True, exist_ok=True)
    _write_path(tmp_path).write_text("{ not json", encoding="utf-8")

    assert selection.read_selection(tmp_path) == {}
    assert selection.read_active_agent(tmp_path) is None
