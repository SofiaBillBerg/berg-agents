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

"""The recorded conversation keeps every original message.

Compaction is applied per model request: each request is sent compacted
against the model's window. The run's own history object is rewritten in
place by the compaction commit, so the tempting persist is "whatever the
run ended with" — and persisting that exchanged the stored conversation
for the compacted view (or duplicated the kept tail once a guard was in
place). The record and transcript must receive the originals plus what
the turns added. These tests pin that:

* ``result.new_messages()`` is exactly the turn's new messages, never
  the compaction artifacts — that is the seam the persist path relies
  on;
* ``_finish_pass`` persists originals + the new turn, never the
  compacted view;
* a failed turn after a compaction persists originals + the failure
  note, never the compacted view;
* ``SessionStore.save`` never replaces the recorded chain with a
  shorter list.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from pydantic_ai.conversation_store import ConversationEntry, ConversationRecord
from pydantic_ai.messages import (
    ModelRequest,
    ModelResponse,
    TextPart,
    UserPromptPart,
)
from pydantic_ai.usage import RunUsage

from berg_agents.durable_management import conversation_store, transcripts
from berg_agents.durable_management.conversation_store import (
    SessionStore,
    SessionSummary,
)
from berg_agents.ui import live_run


def _turn(n: int) -> list[ModelRequest | ModelResponse]:
    return [
        ModelRequest(parts=[UserPromptPart(content=f"question {n}")]),
        ModelResponse(
            parts=[TextPart(content=f"answer {n}")],
            timestamp=datetime(2026, 12, 15, tzinfo=UTC),
        )]


def _history(turns: int) -> list[ModelRequest | ModelResponse]:
    out: list[ModelRequest | ModelResponse] = []
    for n in range(1, turns + 1):
        out.extend(_turn(n))
    return out


class FakeHistoryRawStore:
    """An in-memory raw store with the entry-chain semantics berg uses."""

    def __init__(self) -> None:
        """Start empty: no record, no entries."""
        self.record: ConversationRecord | None = None
        self.entries: dict[str, ConversationEntry] = {}

    async def read_record(self, conversation_id: str) -> Any:
        """The held record, or None when it was never written."""
        return self.record

    async def read_history(self, head_id: str) -> list[ConversationEntry]:
        """The chain ending at ``head_id``, oldest first."""
        chain: list[ConversationEntry] = []
        node_id: str | None = head_id
        while node_id:
            entry = self.entries[node_id]
            chain.append(entry)
            node_id = entry.parent_id
        chain.reverse()
        return chain

    async def write_record(
        self,
        record: Any,
        *,
        new_entries: Iterable[Any] = (),
        expected_revision: str | None = None,
    ) -> None:
        """Write the record; CAS on the revision when one is expected."""
        import dataclasses

        from pydantic_ai.conversation_store import ConversationConflict

        if (
            self.record is not None
            and expected_revision is not None
            and str(self.record.revision) != str(expected_revision)
        ):
            raise ConversationConflict(record.conversation_id)
        for entry in new_entries:
            self.entries[entry.id] = entry
        revision = (
            str(int(self.record.revision) + 1)
            if self.record is not None and str(self.record.revision).isdigit()
            else "1"
        )
        self.record = dataclasses.replace(record, revision=revision)

    async def write_details(
        self,
        conversation_id: str,
        details: dict[str, Any],
        *,
        expected_revision: str,
        expected: dict[str, Any] | None = None,
    ) -> Any:
        """Merge metadata into the held record (the record write path)."""
        import dataclasses

        if self.record is None:
            raise LookupError(conversation_id)
        metadata = details.get("metadata")
        if isinstance(metadata, dict):
            self.record = dataclasses.replace(self.record, metadata=metadata)
        return self.record


def _summary(session_id: str) -> SessionSummary:
    """A throwaway summary for the seeded store."""
    return SessionSummary(
        id=session_id,
        title="probe",
        subtitle="probe",
        workspace="probe",
        updated_at=datetime.now(UTC),
        message_count=0,
        model="bonsai-2:9b",
        agent="",
        outcome="",
    )


def _store_with(history: list[Any]) -> SessionStore:
    """An in-memory store pre-seeded with a chain of ``history``."""
    raw = FakeHistoryRawStore()
    chain: list[ConversationEntry] = []
    for message in history:
        parent = chain[-1].id if chain else None
        chain.append(ConversationEntry(parent_id=parent, message=message))
    for entry in chain:
        raw.entries[entry.id] = entry
    kwargs: dict[str, Any] = {}
    if chain:
        kwargs["head_id"] = chain[-1].id
    raw.record = ConversationRecord(
        conversation_id="probe-session__berg-agents",
        usage=RunUsage(),
        metadata={"message_count": len(history)},
        **kwargs,
    )
    return SessionStore(raw)


@pytest.fixture
def seeded_store(
    monkeypatch: pytest.MonkeyPatch,
) -> Any:  # returns the _seed callable
    """Patch ``get_store`` to an in-memory store seeded with messages."""

    def _seed(history: list[Any]) -> SessionStore:
        store = _store_with(history)
        monkeypatch.setattr(conversation_store, "get_store", lambda root: store)
        return store

    return _seed


@pytest.fixture
def capture_transcript(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Capture what ``append_new_messages`` receives instead of writing it."""
    captured: dict[str, Any] = {"messages": None}

    def _fake_append(
        session_id: str, project: Any, messages: Iterable[Any]
    ) -> int:
        captured["messages"] = list(messages)
        return len(captured["messages"])

    monkeypatch.setattr(transcripts, "append_new_messages", _fake_append)
    from berg_agents.durable_management import projects

    monkeypatch.setattr(projects, "resolve_project", lambda root: "proj")
    return captured


def _fake_result(
    all_messages: list[Any], new_messages: list[Any]
) -> SimpleNamespace:
    """A stand-in for AgentRunResult with scripted histories."""
    return SimpleNamespace(
        all_messages=lambda: list(all_messages),
        new_messages=lambda: list(new_messages),
        conversation=None,
    )


@pytest.mark.asyncio
async def test_finish_pass_persists_originals_not_the_compaction_view(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """A pass persists originals plus the turn — never the compacted view."""
    originals = _history(4)
    store = seeded_store(originals)
    new_req, new_resp = _turn(5)
    compacted_view = [*originals[-2:], new_req, new_resp]

    run = live_run.LiveRun("probe-session__berg-agents")
    run.root_dir = "/tmp"
    run._full_history = list(originals)
    run.history = list(compacted_view)

    await run._finish_pass(_fake_result(compacted_view, [new_req, new_resp]))

    stored = await store.get(conversation_id="probe-session__berg-agents")
    assert stored.messages == [*originals, new_req, new_resp]
    assert capture_transcript["messages"] == [*originals, new_req, new_resp]
    assert run.history == compacted_view


@pytest.mark.asyncio
async def test_failed_turn_after_compaction_keeps_originals(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """A compacted pass that dies mid-flight must not cost the originals."""
    originals = _history(4)
    seeded_store(originals)
    # The pass started from the full originals; this pass compacted
    # mid-flight and died inside the model call. The exception carries
    # the compacted view, which is NOT a prefix-extension of the originals.
    compacted_view = [
        *originals[-2:],
        ModelRequest(parts=[UserPromptPart(content="the user asked")])]

    run = live_run.LiveRun("probe-session__berg-agents")
    run.root_dir = "/tmp"
    run._full_history = list(originals)
    run.history = list(originals)

    exc = SimpleNamespace(conversation=SimpleNamespace(messages=compacted_view))
    await run._persist_failure(
        "boom",
        list(run._full_history or []),
        exc,  # ty: ignore[invalid-argument-type]
        prompt="the user asked",
    )

    stored = await conversation_store.get_store("/tmp").get(
        conversation_id="probe-session__berg-agents"
    )
    assert stored.messages[: len(originals)] == originals
    tail = stored.messages[len(originals) :]
    assert len(tail) == 2
    assert tail[0].parts[0].content == "the user asked"


@pytest.mark.asyncio
async def test_save_never_replaces_the_recorded_chain(
    seeded_store: Any,
) -> None:
    """A shorter incoming list is appended to the chain, never swapped in."""
    originals = _history(4)
    store = seeded_store(originals)

    compacted_view = originals[-2:]
    updated = SessionSummary(
        id="probe-session__berg-agents",
        title="probe",
        subtitle="probe",
        workspace="probe",
        updated_at=datetime.now(UTC),
        message_count=len(originals),
        model="bonsai-2:9b",
        agent="",
        outcome="",
    )
    await store.save(summary=updated, messages=compacted_view)
    stored = await store.get(conversation_id="probe-session__berg-agents")
    assert stored.messages[: len(originals)] == originals
    assert len(stored.messages) == len(originals) + len(compacted_view)


def test_new_messages_exclude_the_compacted_view() -> None:
    """The library contract the persist path relies on."""
    from pydantic_ai import Agent
    from pydantic_ai.capabilities import CompactionThreshold
    from pydantic_ai.models.test import TestModel
    from pydantic_ai_harness.compaction import (
        FallbackCompaction,
        SlidingWindowCompaction,
    )

    history = _history(4)
    fallback = FallbackCompaction(
        id="test-fallback",
        fallback_chain=[
            SlidingWindowCompaction(keep_messages=2, receipts=True)
        ],
    )
    agent = Agent(
        TestModel(),
        capabilities=[
            CompactionThreshold(
                tokens=1, capability=fallback, id="test-threshold"
            ),
            fallback],
    )
    result = agent.run_sync("new question", message_history=history)
    compacted = result.all_messages()
    new = result.new_messages()
    assert len(compacted) != len(history) + 2  # the view was compacted
    assert list(compacted[-len(new) :]) == list(new)
    assert [type(m).__name__ for m in new] == ["ModelRequest", "ModelResponse"]
