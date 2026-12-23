# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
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

"""A peer session's parent link survives the round trip through its record.

The sidebar nests a delegated peer's session under the session that
spawned it. The subtitle used to be the only parent hint, but the first
message replaces it, so the link has to ride the record's metadata instead
and come back on every read.
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from berg_agents.durable_management import conversation_store


def _summary(parent: str) -> conversation_store.SessionSummary:
    """A child session summary with the given parent."""
    return conversation_store.SessionSummary(
        id="child-session",
        title="berg-agents · 2026-12-23",
        subtitle="## Your Task",
        workspace="berg-agents",
        updated_at=datetime.now(UTC),
        message_count=0,
        model="",
        agent="",
        parent=parent,
    )


def test_the_parent_rides_the_record_metadata() -> None:
    """Writing a summary stores its parent, and reading it back returns it."""
    summary = _summary("parent-session")
    metadata = conversation_store._metadata_for(summary, 2, summary.updated_at)
    assert metadata["parent"] == "parent-session"

    record = SimpleNamespace(
        conversation_id="child-session",
        title=summary.title,
        updated_at=summary.updated_at,
        metadata=metadata,
        revision="r1",
    )
    assert conversation_store._summary_from_record(record).parent == (
        "parent-session"
    )


def test_the_parent_is_owned_not_preserved_from_a_stale_copy() -> None:
    """A save writes the summary's parent, never an unrelated leftover key.

    Ownership matters: were ``parent`` left in the preserved set, a record
    rewritten from a summary that lost the field would keep a value the
    summary no longer has.
    """
    record = SimpleNamespace(metadata={"parent": "old-parent", "rebuild": {}})
    assert "parent" not in conversation_store._extra_metadata(record)

    summary = _summary("new-parent")
    metadata = conversation_store._metadata_for(
        summary,
        1,
        summary.updated_at,
        preserve=conversation_store._extra_metadata(record),
    )
    assert metadata["parent"] == "new-parent"
    assert metadata["rebuild"] == {}


def test_the_sessions_api_exposes_the_parent() -> None:
    """The list the sidebar reads carries the parent field."""
    payload = conversation_store.summary_to_dict(_summary("parent-session"))
    assert payload["parent"] == "parent-session"


def test_a_root_session_carries_no_parent() -> None:
    """A session with no parent serializes as empty, not None."""
    payload = conversation_store.summary_to_dict(_summary(""))
    assert not payload["parent"]
