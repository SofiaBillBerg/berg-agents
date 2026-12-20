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


def _user_prompt_texts(messages: list[Any]) -> list[str]:
    """The user-prompt contents a message list carries, in order."""
    return [
        str(part.content)
        for message in messages
        for part in message.parts
        if getattr(part, "part_kind", "") == "user-prompt"
    ]


@pytest.mark.asyncio
async def test_conversation_less_failure_persists_the_pass_partials(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """A UserError-class failure still writes the pass's partials.

    The exception carries no conversation, so the pass's own accumulated
    messages (``run_partial`` — what the event-stream handle still held)
    are the only record of what it streamed. They land in the record
    before the failure note: the streamed text and tool calls no longer
    exist only in the browser and the off-read-path step snapshot.
    """
    from pydantic_ai.exceptions import UserError

    originals = _history(2)
    seeded_store(originals)
    run = live_run.LiveRun("probe-session__berg-agents")
    run.root_dir = "/tmp"
    run._full_history = list(originals)
    run.history = []  # the turn's first pass
    partial = [
        ModelRequest(parts=[UserPromptPart(content="the question")]),
        ModelResponse(
            parts=[TextPart(content="a partial answer")],
            timestamp=datetime(2026, 12, 19, tzinfo=UTC),
        )]
    exc = UserError(
        "A deferred tool call was present, but DeferredToolRequests "
        "is not among output types."
    )
    await run._persist_failure(
        "boom",
        list(run._full_history),
        exc,
        prompt="the question",
        run_partial=partial,
    )
    stored = await conversation_store.get_store("/tmp").get(
        conversation_id="probe-session__berg-agents"
    )
    assert len(stored.messages) == len(originals) + len(partial) + 1
    assert stored.messages[: len(originals)] == originals
    assert stored.messages[len(originals) : -1] == partial
    note = stored.messages[-1]
    assert getattr(note.parts[0], "part_kind", "") == "system-prompt"
    assert "boom" in str(note.parts[0].content)


@pytest.mark.asyncio
async def test_send_time_write_leaves_the_message_in_the_record(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """The message is in the record before the pass runs.

    A pass that dies mid-stream — or the backend dying with it — writes
    nothing at pass end, so the send-time write is what leaves the user's
    message in the record for a reconnecting client to restore.
    """
    originals = _history(2)
    store = seeded_store(originals)
    session = "probe-session__berg-agents"
    send_time = ModelRequest(parts=[UserPromptPart(content="the question")])
    await conversation_store.record_turn(
        store, session, [*originals, send_time]
    )
    stored = await store.get(conversation_id=session)
    assert stored.messages[-1] is send_time
    assert "the question" in _user_prompt_texts(stored.messages)


@pytest.mark.asyncio
async def test_pass_end_write_replaces_the_send_time_message_once(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """The pass-end write lands the message once, not twice.

    The record holds the message written at send; the pass builds its
    own copy of the prompt — never equal to it, the copy carrying its
    own timestamp. The chain rebuilds from the first divergence, so the
    pass's copy replaces the send-time one: the message is stored once.
    """
    originals = _history(2)
    store = seeded_store(originals)
    session = "probe-session__berg-agents"
    send_time = ModelRequest(parts=[UserPromptPart(content="the question")])
    await conversation_store.record_turn(
        store, session, [*originals, send_time]
    )

    run = live_run.LiveRun(session)
    run.root_dir = "/tmp"
    run._full_history = list(originals)
    # The library's own copy: same content, different object.
    library_prompt = ModelRequest(
        parts=[UserPromptPart(content="the question")]
    )
    answer = ModelResponse(
        parts=[TextPart(content="the answer")],
        timestamp=datetime(2026, 12, 19, tzinfo=UTC),
    )
    await run._finish_pass(
        _fake_result(
            [*originals, library_prompt, answer], [library_prompt, answer]
        )
    )

    stored = await store.get(conversation_id=session)
    assert _user_prompt_texts(stored.messages).count("the question") == 1
    assert len(stored.messages) == len(originals) + 2
    assert stored.messages[-1] is answer


@pytest.mark.asyncio
async def test_failure_write_keeps_the_send_time_message_single(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """A failure after the send-time write shows the message once.

    The record already holds the message written at send; the pass's
    partials open with the library's re-created copy of it. The failure
    write diverges there and rebuilds, so a reload shows the user
    message, then the streamed partials, then the note — each once.
    """
    from pydantic_ai.exceptions import UserError

    originals = _history(2)
    store = seeded_store(originals)
    session = "probe-session__berg-agents"
    send_time = ModelRequest(parts=[UserPromptPart(content="the question")])
    await conversation_store.record_turn(
        store, session, [*originals, send_time]
    )

    run = live_run.LiveRun(session)
    run.root_dir = "/tmp"
    run._full_history = list(originals)
    run.history = []
    library_prompt = ModelRequest(
        parts=[UserPromptPart(content="the question")]
    )
    partial_answer = ModelResponse(
        parts=[TextPart(content="a partial answer")],
        timestamp=datetime(2026, 12, 19, tzinfo=UTC),
    )
    exc = UserError("Unknown model: some/model")
    await run._persist_failure(
        "boom",
        list(run._full_history),
        exc,
        prompt="the question",
        run_partial=[library_prompt, partial_answer],
    )
    stored = await store.get(conversation_id=session)
    assert _user_prompt_texts(stored.messages).count("the question") == 1
    assert len(stored.messages) == len(originals) + 3
    assert stored.messages[-2] is partial_answer
    note = stored.messages[-1]
    assert "boom" in str(note.parts[0].content)


@pytest.mark.asyncio
async def test_first_pass_failure_writes_the_originals_once(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """A first-pass failure must not write the recorded originals twice.

    The turn's first pass has no prior-pass view — ``history`` is
    empty — while the error's conversation carries the full seeded
    history: the originals plus the partial response the pass died in.
    Offsetting the partial by the empty ``history`` stored the originals
    twice; the record must hold them once, then the turn's tail, then
    the note.
    """
    from pydantic_ai import Conversation
    from pydantic_ai.exceptions import AgentRunError

    originals = _history(4)
    store = seeded_store(originals)
    session = "probe-session__berg-agents"

    run = live_run.LiveRun(session)
    run.root_dir = "/tmp"
    run._full_history = list(originals)
    run.history = []  # the turn's first pass

    turn = [
        ModelRequest(parts=[UserPromptPart(content="the question")]),
        ModelResponse(
            parts=[TextPart(content="a partial answer")],
            timestamp=datetime(2026, 12, 20, tzinfo=UTC),
        )]
    exc = AgentRunError("model API error")
    exc._pydantic_ai_conversation = Conversation(
        messages=[*originals, *turn], conversation_id=session
    )
    await run._persist_failure(
        "boom", list(run._full_history), exc, prompt="the question"
    )

    stored = await store.get(conversation_id=session)
    assert stored.messages[:-1] == [*originals, *turn]
    note = stored.messages[-1]
    assert "boom" in str(note.parts[0].content)
    assert _user_prompt_texts(stored.messages).count("the question") == 1


@pytest.mark.asyncio
async def test_mid_pass_failure_after_compaction_keeps_the_tail(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """A later pass that dies keeps its tail over a compacted seed.

    An earlier pass compacted, so the failed pass was seeded with the
    compacted view, not the recorded originals: ``history`` holds that
    seed and the partial extends it. Offsetting by the seed stores the
    originals plus the turn's tail; an originals-only offset would drop
    the tail into the compaction branch.
    """
    originals = _history(4)
    seeded_store(originals)
    compacted_seed = list(originals[-2:])
    turn_tail = [
        ModelRequest(parts=[UserPromptPart(content="the question")]),
        ModelResponse(
            parts=[TextPart(content="a partial answer")],
            timestamp=datetime(2026, 12, 20, tzinfo=UTC),
        )]

    run = live_run.LiveRun("probe-session__berg-agents")
    run.root_dir = "/tmp"
    run._full_history = list(originals)
    run.history = compacted_seed

    exc = SimpleNamespace(
        conversation=SimpleNamespace(messages=[*compacted_seed, *turn_tail])
    )
    await run._persist_failure(
        "boom",
        list(run._full_history),
        exc,  # ty: ignore[invalid-argument-type]
        prompt="the question",
    )

    stored = await conversation_store.get_store("/tmp").get(
        conversation_id="probe-session__berg-agents"
    )
    assert stored.messages[:-1] == [*originals, *turn_tail]
    assert "boom" in str(stored.messages[-1].parts[0].content)


@pytest.mark.asyncio
async def test_resumed_pass_failure_keeps_originals_over_working_view(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """A durable resume whose working view was compacted keeps the originals.

    The resumed pass has no ``history`` and was seeded from the stored
    working view, which a compaction rewrote: it is not a prefix of the
    recorded originals, so neither offset applies and the originals
    always win — the record holds them once, plus the prompt and the
    note, never the compacted view.
    """
    originals = _history(4)
    seeded_store(originals)
    working_view = [
        *originals[-2:],
        ModelRequest(parts=[UserPromptPart(content="receipt")])]
    partial_tail = [
        ModelResponse(
            parts=[TextPart(content="a partial answer")],
            timestamp=datetime(2026, 12, 20, tzinfo=UTC),
        )
    ]

    run = live_run.LiveRun("probe-session__berg-agents")
    run.root_dir = "/tmp"
    run._full_history = list(originals)
    run.history = []  # a durable resume: no prior-pass view

    exc = SimpleNamespace(
        conversation=SimpleNamespace(messages=[*working_view, *partial_tail])
    )
    await run._persist_failure(
        "boom",
        list(run._full_history),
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
    assert "boom" in str(tail[-1].parts[0].content)


@pytest.mark.asyncio
async def test_steer_reaches_the_transcript_as_well_as_the_record(
    seeded_store: Any, capture_transcript: dict[str, Any]
) -> None:
    """A steer lands in the JSONL transcript, not only the record.

    The record and the transcript are the two sources a restore reads,
    and a steer written to one and not the other makes them diverge by
    construction: ``_recover_transcript`` prefers the longer source, so
    a transcript lagging the record hides the steer. ``_persist_steer``
    writes both.
    """
    from pydantic_ai import Conversation

    # ruff: ignore[import-private-name] - the steer persister is the unit under test
    from berg_agents.ui.route_handlers.chat import _persist_steer

    originals = _history(1)
    seeded_store(originals)
    session = "probe-session__berg-agents"
    conversation = Conversation(
        messages=list(originals), conversation_id=session
    )
    run = SimpleNamespace(conversation=conversation, _persisted_steers=[])
    await _persist_steer(run, session, "a steer mid-run", "/tmp")

    stored = await conversation_store.get_store("/tmp").get(
        conversation_id=session
    )
    assert "a steer mid-run" in _user_prompt_texts(stored.messages)
    written = capture_transcript["messages"]
    assert written and any(
        getattr(part, "part_kind", "") == "user-prompt"
        and part.content == "a steer mid-run"
        for message in written
        for part in message.parts
    )
    assert run._persisted_steers == ["a steer mid-run"]
