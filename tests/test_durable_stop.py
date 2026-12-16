# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.

"""A durable stop must actually stop the session.

A run parked on a crashed or restarted process leaves its deferred calls on
the conversation record; F4 made those calls answerable again from the
status endpoint. This file pins the other half of that contract: pressing
Stop - or POSTing /api/chat/stop with no live run - clears the park and
records the stop on the record, so the status no longer reports the
session as waiting, and reports the cancelled outcome a live stop leaves
behind instead.
"""

from __future__ import annotations

import dataclasses
import json

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

import pytest

from pydantic_ai.conversation_store import (
    ConversationConflict,
    ConversationRecord,
)
from pydantic_ai.messages import DeferredToolRequests, ToolCallPart

from berg_agents.durable_management import conversation_store
from berg_agents.durable_management.conversation_store import (
    SessionStore,
    SessionSummary,
)


def _parked_record(**overrides: Any) -> ConversationRecord:
    call = ToolCallPart(
        tool_name="write_file",
        args={"path": "probe.txt", "content": "x"},
        tool_call_id="call_1",
    )
    record = ConversationRecord(
        conversation_id="s1__berg-agents",
        head_id=None,
        deferred_tool_requests=DeferredToolRequests(
            approvals=[call],
            metadata={"call_1": {"origin": "berg-agents.console_gate.v1"}},
        ),
        metadata={
            "subtitle": "s",
            "workspace": "w",
            "model": "m",
            "agent": "chat",
            "message_count": 3},
        revision="rev-1",
    )
    return dataclasses.replace(record, **overrides) if overrides else record


class FakeRawStore:
    """The harness store's CAS behavior, in memory."""

    def __init__(self, record: ConversationRecord | None = None) -> None:
        """Hold one record in memory, CAS-checked on write."""
        self.record = record
        self.write_calls = 0
        self.details_writes: list[dict] = []
        self.forced_conflicts = 0

    async def read_record(
        self, conversation_id: str
    ) -> ConversationRecord | None:
        """Return the held record, or None when it was never written."""
        return self.record

    async def write_record(
        self,
        record: ConversationRecord,
        *,
        new_entries: Iterable[Any] = (),
        expected_revision: str | None = None,
    ) -> None:
        """Write the record; CAS on the revision when one is expected."""
        if self.forced_conflicts:
            self.forced_conflicts -= 1
            raise ConversationConflict(record.conversation_id)
        if (
            self.record is not None
            and expected_revision is not None
            and str(self.record.revision) != str(expected_revision)
        ):
            raise ConversationConflict(record.conversation_id)
        self.record = record
        self.write_calls += 1

    async def write_details(
        self,
        conversation_id: str,
        details: dict[str, Any],
        *,
        expected_revision: str,
        expected: dict[str, Any] | None = None,
    ) -> ConversationRecord:
        """Apply the details' metadata to the held record."""
        if self.record is None:
            raise LookupError(conversation_id)
        if str(self.record.revision) != str(expected_revision):
            raise ConversationConflict(conversation_id)
        metadata = details.get("metadata")
        if isinstance(metadata, dict):
            self.record = dataclasses.replace(self.record, metadata=metadata)
        self.details_writes.append(details)
        return self.record


def _store(record: ConversationRecord) -> SessionStore:
    """A session store over the in-memory raw store."""
    return SessionStore(FakeRawStore(record))


async def test_stop_parked_clears_park_and_marks() -> None:
    """A parked record is unparked and marked; other metadata survives."""
    raw = FakeRawStore(_parked_record())
    store = SessionStore(raw)

    marker = await store.stop_parked("s1__berg-agents", "stopped by user")

    assert marker is not None
    assert marker["detail"] == "stopped by user"
    assert raw.record is not None
    assert raw.record.metadata is not None
    assert raw.record.deferred_tool_requests is None
    # The pre-existing metadata keys survive; the marker is added, not replacing.
    assert raw.record.metadata["subtitle"] == "s"
    assert raw.record.metadata["model"] == "m"
    stored = json.loads(raw.record.metadata["stop"])
    assert stored["detail"] == "stopped by user"


async def test_stop_parked_without_park_is_a_noop() -> None:
    """A record with no park is left alone and reports no stop."""
    record = _parked_record(deferred_tool_requests=None)
    raw = FakeRawStore(record)
    store = SessionStore(raw)

    marker = await store.stop_parked("s1__berg-agents", "stopped by user")

    assert marker is None
    assert raw.write_calls == 0
    assert raw.details_writes == []
    assert raw.record is not None
    assert raw.record.metadata is not None
    assert raw.record.metadata.get("stop") is None


async def test_stop_parked_missing_record_is_none() -> None:
    """A missing record yields no marker rather than an error."""
    store = SessionStore(FakeRawStore(None))
    assert await store.stop_parked("nope", "stopped by user") is None


async def test_stop_parked_retries_a_write_conflict() -> None:
    """A conflicted write is retried until the park clears."""
    raw = FakeRawStore(_parked_record())
    raw.forced_conflicts = 1
    store = SessionStore(raw)

    marker = await store.stop_parked("s1__berg-agents", "stopped by user")

    assert marker is not None
    assert raw.record is not None
    assert raw.record.deferred_tool_requests is None


async def test_stop_parked_conflict_exhaustion_raises() -> None:
    """A conflicted write that never lands propagates the conflict."""
    raw = FakeRawStore(_parked_record())
    raw.forced_conflicts = 99
    store = SessionStore(raw)

    with pytest.raises(ConversationConflict):
        await store.stop_parked("s1__berg-agents", "stopped by user")


async def test_stop_marker_roundtrip_and_garbage() -> None:
    """A stored marker reads back; a malformed one reads as absent."""
    raw = FakeRawStore(_parked_record())
    store = SessionStore(raw)
    await store.stop_parked("s1__berg-agents", "stopped by user")

    marker = await store.stop_marker("s1__berg-agents")
    assert marker == {"detail": "stopped by user"}

    assert raw.record is not None
    raw.record = dataclasses.replace(raw.record, metadata={"stop": "not json"})
    assert await store.stop_marker("s1__berg-agents") is None


async def test_stop_marker_absent() -> None:
    """A record that never stopped reports no marker."""
    store = SessionStore(
        FakeRawStore(_parked_record(deferred_tool_requests=None))
    )
    assert await store.stop_marker("s1__berg-agents") is None


async def test_metadata_rebuild_drops_the_stop_marker() -> None:
    """The marker must not outlive the next turn's save.

    ``save`` rebuilds metadata from the keys berg owns; the ``stop``
    marker is not one of them, so a session that has turned since the
    stop stops reporting it. That is what keeps a stale "cancelled" from
    shadowing a later, successful turn.
    """
    summary = SessionSummary(
        id="s1__berg-agents",
        title="t",
        subtitle="s",
        workspace="w",
        updated_at=datetime.now(UTC),
        message_count=1,
        model="m",
        outcome="",
        revision="r",
    )
    record = _parked_record(
        metadata={
            **(_parked_record().metadata or {}),
            "stop": '{"detail": "stopped by user", "at": "2026-12-14T00:00:00+00:00"}'}
    )
    raw = FakeRawStore(record)
    store = SessionStore(raw)

    await store.save(summary=summary, messages=[])

    assert "stop" not in raw.details_writes[-1]["metadata"]
    assert raw.record is not None
    assert "stop" not in (raw.record.metadata or {})


async def test_durable_stop_status_shape(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The status payload matches a live stop's settled shape."""

    class _StubStore:
        async def stop_marker(self, session_id: str) -> dict[str, str] | None:
            return {"detail": "stopped by user"}

    monkeypatch.setattr(
        conversation_store, "get_store", lambda root_dir: _StubStore()
    )
    from berg_agents.ui import live_run

    status = await live_run.durable_stop_status("s1__berg-agents", "/tmp")
    assert status is not None
    assert status["live"] is False
    assert status["state"] == "cancelled"
    assert status["outcome"] == {
        "kind": "run",
        "detail": "stopped by user",
        "success": False}


async def test_durable_stop_status_absent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A session that never stopped reports no durable stop status."""

    class _StubStore:
        async def stop_marker(self, session_id: str) -> dict[str, str] | None:
            return None

    monkeypatch.setattr(
        conversation_store, "get_store", lambda root_dir: _StubStore()
    )
    from berg_agents.ui import live_run

    assert await live_run.durable_stop_status("s1__berg-agents", "/tmp") is None
