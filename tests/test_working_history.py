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

"""The model's working view is derived state beside the append-only record.

Compaction changes what the next request sees, never what happened. These
tests pin the two-track contract:

* the stored view round-trips exactly the messages a real compacting pass
  produced, and an unreadable view falls back to the whole record;
* a pass persists the originals (plus its new messages) to the record and
  the compacted view to the sidecar — neither is copied into the other;
* a later pass, including one after a restart, shows the model the stored
  view while the originals stay authoritative;
* a non-compacting pass carries its new turns onto the view without
  duplicating them in the record.
"""

from __future__ import annotations

import asyncio

from collections.abc import Iterable
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from pydantic_ai.conversation_store import ConversationEntry, ConversationRecord
from pydantic_ai.messages import (
    ModelMessagesTypeAdapter,
    ModelRequest,
    ModelResponse,
    TextPart,
    UserPromptPart,
)
from pydantic_ai.usage import RunUsage

from berg_agents.durable_management import conversation_store
from berg_agents.durable_management import projects as projects_module
from berg_agents.durable_management import transcripts
from berg_agents.durable_management.conversation_store import (
    SessionStore,
    SessionSummary,
)
from berg_agents.durable_management.working_history import (
    WORKING_HISTORY_KEY,
    dump,
    load,
)
from berg_agents.ui import live_run


SID = "probe-working-history__berg-agents"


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


def _seed_summary(session_id: str) -> SessionSummary:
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


class FakeHistoryRawStore:
    """In-memory raw store with the entry-chain semantics berg uses."""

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
        conversation_id=SID,
        usage=RunUsage(),
        metadata={"message_count": len(history)},
        **kwargs,
    )
    return SessionStore(raw)


def _compacting_result(history: list[Any]) -> Any:
    """Run a real (tiny) compaction over `history` with pydantic-ai."""
    from pydantic_ai import Agent
    from pydantic_ai.capabilities import CompactionThreshold
    from pydantic_ai.models.test import TestModel
    from pydantic_ai_harness.compaction import (
        FallbackCompaction,
        SlidingWindowCompaction,
    )

    fallback = FallbackCompaction(
        id="working-history-test-fallback",
        fallback_chain=[
            SlidingWindowCompaction(keep_messages=2, receipts=True)
        ],
    )
    agent = Agent(
        TestModel(),
        capabilities=[
            CompactionThreshold(
                tokens=1,
                capability=fallback,
                id="working-history-test-threshold",
            ),
            fallback],
    )
    return agent.run_sync("new question", message_history=history)


def _result(view: list[Any], new: list[Any]) -> SimpleNamespace:
    """The seam `_finish_pass` reads from an agent result."""
    return SimpleNamespace(
        all_messages=lambda: list(view),
        new_messages=lambda: list(new),
        conversation=None,
        compactions=[SimpleNamespace(model_name="test-model")],
    )


def test_working_history_roundtrips_a_real_compacted_view() -> None:
    """A real compaction's messages survive the metadata round trip."""
    result = _compacting_result(_history(4))
    assert result.compactions, "expected the threshold to fire"
    view = list(result.all_messages())
    assert load(dump(view)) == view


@pytest.mark.parametrize("raw", [None, [], [{"garbage": True}]])
def test_unreadable_working_history_falls_back_to_record(raw: Any) -> None:
    """A missing or invalid view is ignored; the record stays the truth."""
    assert load(raw) is None


def test_store_roundtrip_survives_normal_saves_and_stays_off_status() -> None:
    """The view rides on metadata, survives appends, and stays off polls."""
    history = _history(3)
    store = _store_with(history)
    view = list(_compacting_result(history).all_messages())

    assert asyncio.run(store.save_working_history(SID, view))
    assert asyncio.run(store.working_history(SID)) == view
    # Status polling reads record_view; it must not copy the full view.
    raw = asyncio.run(store.record_view(SID))
    assert raw is not None
    assert WORKING_HISTORY_KEY not in raw["metadata"]

    asyncio.run(store.save(summary=_seed_summary(SID), messages=history))
    assert asyncio.run(store.working_history(SID)) == view


def test_live_run_keeps_two_tracks_across_restart(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A compacting pass writes both tracks; a new run reads the right one."""
    originals = _history(4)
    store = _store_with(originals)
    monkeypatch.setattr(conversation_store, "get_store", lambda root: store)
    monkeypatch.setattr(projects_module, "resolve_project", lambda root: "proj")
    captured: dict[str, Any] = {}

    def _fake_append(
        session_id: str, project: Any, messages: Iterable[Any]
    ) -> int:
        captured["messages"] = list(messages)
        return len(captured["messages"])

    monkeypatch.setattr(transcripts, "append_new_messages", _fake_append)

    lib_result = _compacting_result(originals)
    view = list(lib_result.all_messages())
    new_msgs = list(lib_result.new_messages())

    async def scenario() -> None:
        # Pass 1: the record holds the originals; this pass compacts.
        run = live_run.LiveRun(SID)
        run.root_dir = "/tmp"
        run.conversation = await store.conversation(SID)
        await run._apply_working_history()
        assert run._full_history == list(originals)

        await run._finish_pass(_result(view, new_msgs))

        full = await store.get(conversation_id=SID)
        assert full.messages == [*originals, *new_msgs]
        assert captured["messages"] == full.messages
        assert await store.working_history(SID) == view

        # Pass 2: a fresh process would load the same record and view.
        run2 = live_run.LiveRun(SID)
        run2.root_dir = "/tmp"
        run2.conversation = await store.conversation(SID)
        await run2._apply_working_history()
        assert list(run2.conversation.messages) == view
        assert run2._full_history == full.messages

        # A pass that adds turns carries them on both tracks, once each.
        extra = _turn(5)
        grown_view = [*view, *extra]
        await run2._finish_pass(_result(grown_view, extra))
        assert await store.working_history(SID) == grown_view
        grown = await store.get(conversation_id=SID)
        assert grown.messages == [*full.messages, *extra]

    asyncio.run(scenario())


def test_no_compaction_still_uses_the_record_as_the_view(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With no stored view the model sees every original, and nothing shrinks."""
    originals = _history(3)
    store = _store_with(originals)
    monkeypatch.setattr(conversation_store, "get_store", lambda root: store)
    monkeypatch.setattr(projects_module, "resolve_project", lambda root: "proj")
    monkeypatch.setattr(transcripts, "append_new_messages", lambda *a: 0)

    async def scenario() -> None:
        run = live_run.LiveRun(SID)
        run.root_dir = "/tmp"
        run.conversation = await store.conversation(SID)
        await run._apply_working_history()
        assert list(run.conversation.messages) == list(originals)

        added = _turn(4)
        await run._finish_pass(_result([*originals, *added], added))
        assert await store.working_history(SID) == [*originals, *added]
        full = await store.get(conversation_id=SID)
        assert full.messages == [*originals, *added]

    asyncio.run(scenario())


def test_invalid_stored_view_is_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A corrupt view never hides a single recorded original."""
    originals = _history(3)
    store = _store_with(originals)
    raw_store = store._store
    assert raw_store.record is not None
    raw_store.record = ConversationRecord(
        conversation_id=SID,
        usage=RunUsage(),
        metadata={"working_history": [{"garbage": True}]},
        head_id=raw_store.record.head_id,
    )
    monkeypatch.setattr(conversation_store, "get_store", lambda root: store)

    async def scenario() -> None:
        run = live_run.LiveRun(SID)
        run.root_dir = "/tmp"
        run.conversation = await store.conversation(SID)
        await run._apply_working_history()
        assert list(run.conversation.messages) == list(originals)
        assert run._full_history == list(originals)

    asyncio.run(scenario())


def test_view_does_not_reassign_usage_or_deferred_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Applying a view preserves the authoritative conversation's state."""
    originals = _history(3)
    store = _store_with(originals)
    view = list(_compacting_result(originals).all_messages())
    assert asyncio.run(store.save_working_history(SID, view))
    monkeypatch.setattr(conversation_store, "get_store", lambda root: store)

    from pydantic_ai import Conversation
    from pydantic_ai.usage import RequestUsage

    usage = RunUsage()
    usage.incr(RequestUsage(input_tokens=11, output_tokens=7))
    conv = Conversation(messages=originals, usage=usage, conversation_id=SID)
    assert conv.usage.input_tokens == 11

    async def scenario() -> None:
        run = live_run.LiveRun(SID)
        run.root_dir = "/tmp"
        run.conversation = conv
        await run._apply_working_history()
        assert list(run.conversation.messages) == view
        assert run.conversation.usage is usage
        assert run.conversation.conversation_id == SID

    asyncio.run(scenario())


def test_model_message_adapter_accepts_the_dumped_view() -> None:
    """The sidecar payload is the library's own JSON message shape."""
    view = list(_compacting_result(_history(2)).all_messages())
    dumped = dump(view)
    assert ModelMessagesTypeAdapter.validate_python(dumped) == view
