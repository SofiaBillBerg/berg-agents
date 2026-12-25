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

"""A member's park is durable on the member's own record.

A delegated peer that pauses on a gated call used to keep its park only on
the in-memory task handle: the peer's own session showed nothing to answer,
the parent could not adopt it, and a restart lost it. The record is the
durable place a park lives, so it is written at park time - messages and
deferred requests in one record write - and the resume that consumes it
advances the same record.

These tests pin that contract at the seams the live path uses:

* a peer run that parks writes its park (and its rebuild spec) to its record;
* resuming from that record runs the gated call exactly once and clears it;
* a record that cannot be written never breaks the peer's run;
* ``record_turn`` carries messages and park in one record write;
* the task-handle reconcile releases a parked handle to later runs and
  settles one whose record no longer parks;
* the peer driver skips an entry that another surface already settled,
  instead of replaying it;
* a steer queued while parked is delivered by the resume pass.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any
from unittest.mock import AsyncMock

import pytest

from pydantic_ai import Agent, DeferredToolRequests
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai.conversation_store import ConversationEntry, ConversationRecord
from pydantic_ai.exceptions import ApprovalRequired
from pydantic_ai.messages import (
    DeferredToolResults,
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    UserPromptPart,
)
from pydantic_ai.models.test import TestModel
from pydantic_ai.tools import ToolApproved
from pydantic_ai.usage import RunUsage

from berg_agents.coordination import subagents
from berg_agents.coordination.peer_sessions import PeerSessionRecord
from berg_agents.durable_management import conversation_store
from berg_agents.durable_management.conversation_store import (
    SessionStore,
    SessionSummary,
)
from berg_agents.ui import live_run


_PARENT = "parent__berg-agents"
_PEER = "peer__berg-agents"


class FakeRawStore:
    """An in-memory raw store with the entry-chain semantics berg uses."""

    def __init__(self) -> None:
        """Start empty: no record, no entries."""
        self.record: ConversationRecord | None = None
        self.entries: dict[str, ConversationEntry] = {}
        self.record_writes = 0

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
        """Write the record, CAS-guarded on the revision."""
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
        self.record_writes += 1

    async def write_details(
        self,
        conversation_id: str,
        details: dict[str, Any],
        *,
        expected_revision: str,
        expected: dict[str, Any] | None = None,
    ) -> Any:
        """Merge the details column into the held record."""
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
        updated_at=conversation_store.datetime.now(conversation_store.UTC),
        message_count=0,
        model="probe-model",
        agent="",
        outcome="",
    )


def _store(history: list[Any] | None = None) -> SessionStore:
    """An in-memory store, seeded with a chain of ``history``."""
    raw = FakeRawStore()
    chain: list[ConversationEntry] = []
    for message in history or []:
        parent = chain[-1].id if chain else None
        chain.append(ConversationEntry(parent_id=parent, message=message))
    for entry in chain:
        raw.entries[entry.id] = entry
    raw.record = ConversationRecord(
        conversation_id=_PEER,
        head_id=chain[-1].id if chain else None,
        usage=RunUsage(),
        metadata={"message_count": len(chain)},
    )
    return SessionStore(raw)


@dataclass
class _Gate(AbstractCapability[Any]):
    """A gated tool: the call parks until the user approves it."""

    async def before_tool_execute(
        self, ctx: Any, *, call: Any, tool_def: Any, args: Any
    ) -> Any:
        """Park every unapproved call, as berg's gates do."""
        if getattr(ctx, "tool_call_approved", False):
            return args
        raise ApprovalRequired(metadata={"origin": "probe.gate"})


def _peer_agent(ran: list[str] | None = None) -> Agent[Any, Any]:
    """A peer carrying the real recorder, with one gated tool."""
    agent: Agent[Any, Any] = Agent(
        TestModel(call_tools=["write_probe"]),
        capabilities=[
            _Gate(),
            PeerSessionRecord(
                peer_name="reader",
                parent_session=_PARENT,
                root_dir="/tmp/berg-test",
                spec={"name": "reader", "instructions": "read"},
            )],
    )

    @agent.tool_plain
    def write_probe(path: str) -> str:
        """A call that writes, so it waits for approval."""
        if ran is not None:
            ran.append(path)
        return f"wrote {path}"

    return agent


@pytest.fixture
def peer_store(monkeypatch: pytest.MonkeyPatch) -> SessionStore:
    """Point the recorder at an in-memory store."""
    store = _store()
    monkeypatch.setattr(
        conversation_store, "get_store", lambda root=None: store
    )
    return store


async def _park(agent: Agent[Any, Any]) -> Any:
    """Run the peer until its gated call parks."""
    return await agent.run(
        "go", output_type=[str, DeferredToolRequests], conversation_id=_PEER
    )


@pytest.mark.asyncio
async def test_a_peer_park_lands_on_its_record_at_park_time(
    peer_store: SessionStore,
) -> None:
    """The park is on the record, with the spec a restart rebuilds from.

    The run ends by RETURNING the deferred requests here, but the write
    belongs to the park itself (``handle_deferred_tool_calls``), so it
    lands whichever route the run ends by.
    """
    agent = _peer_agent()

    result = await _park(agent)

    assert isinstance(result.output, DeferredToolRequests)
    conversation = await peer_store.conversation(_PEER)
    assert conversation is not None
    assert conversation.deferred_tool_requests is not None
    assert conversation.messages
    view = await peer_store.record_view(_PEER)
    assert view is not None
    assert view["metadata"]["spec"] == {
        "name": "reader",
        "instructions": "read"}
    # The member's own session renders the park as an answerable card:
    # the status route reads the same record, with no live run of its own.
    status = await live_run.durable_pending_status(_PEER, "/tmp/berg-test")
    assert status is not None
    assert status["state"] == "waiting"
    call_id = (conversation.deferred_tool_requests.approvals or [])[
        0
    ].tool_call_id
    assert [call["tool_call_id"] for call in status["pending"]] == [call_id]


@pytest.mark.asyncio
async def test_resuming_the_record_runs_the_gated_call_exactly_once(
    peer_store: SessionStore,
) -> None:
    """The recorded park is resumable, and the resume clears it.

    A second answer must find nothing: the record is advanced in the same
    pass that consumes the park, so switching sessions away and back never
    brings the answered card back.
    """
    ran: list[str] = []
    agent = _peer_agent(ran)
    await _park(agent)
    assert ran == []
    conversation = await peer_store.conversation(_PEER)
    assert conversation is not None
    parked = conversation.deferred_tool_requests
    assert parked is not None
    call_id = (parked.approvals or parked.calls)[0].tool_call_id

    resumed = await agent.run(
        None,
        output_type=[str, DeferredToolRequests],
        conversation=conversation,
        deferred_tool_results=DeferredToolResults(
            approvals={call_id: ToolApproved()}
        ),
    )

    assert "wrote a" in str(resumed.output)
    assert ran == ["a"]
    after = await peer_store.conversation(_PEER)
    assert after is not None
    assert after.deferred_tool_requests is None
    assert any(
        "wrote a" in str(getattr(part, "content", ""))
        for message in after.messages
        for part in getattr(message, "parts", ())
    )


@pytest.mark.asyncio
async def test_a_second_answer_of_a_consumed_park_is_stale(
    peer_store: SessionStore,
) -> None:
    """Once the resume consumed the park, a re-sent answer resumes nothing.

    The record is advanced by the pass that took the answer, so the second
    answer finds no park to rebuild a run from - it is reported stale
    instead of replaying the peer.
    """
    from types import SimpleNamespace

    from berg_agents.ui.route_handlers import chat as chat_module

    agent = _peer_agent()
    await _park(agent)
    conversation = await peer_store.conversation(_PEER)
    assert conversation is not None
    parked = conversation.deferred_tool_requests
    assert parked is not None
    call_id = (parked.approvals or parked.calls)[0].tool_call_id
    await agent.run(
        None,
        output_type=[str, DeferredToolRequests],
        conversation=conversation,
        deferred_tool_results=DeferredToolResults(
            approvals={call_id: ToolApproved()}
        ),
    )

    sessions: Any = SimpleNamespace(_harness_root_dir=lambda: "/tmp/berg-test")
    outcome = await chat_module._resume_parked_turn(
        sessions,
        session_id=_PEER,
        deferred=None,
        agent="",
        model_id="",
        build_agent=lambda **kwargs: None,
    )

    assert outcome is None


@pytest.mark.asyncio
async def test_a_peer_resume_rebuilds_with_its_recorded_parent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The standalone resume runs as the peer, recorded under its parent.

    Passing the peer's own id as the recorder's parent made every write a
    no-op (a peer is not its own parent), so the park the resume consumed
    was never advanced. The record names the delegating session, and the
    rebuild uses it while keeping the peer as the run's identity.
    """
    from types import SimpleNamespace

    from berg_agents.ui.route_handlers import chat as chat_module

    captured: dict[str, Any] = {}

    def _factory(spec: Any, **kwargs: Any) -> Any:
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(subagents, "berg_agent_factory", _factory)
    monkeypatch.setattr(chat_module, "_turn_deps", AsyncMock(return_value=None))
    monkeypatch.setattr(
        live_run.LiveRun, "resume_from_park", lambda self, **kwargs: True
    )
    monkeypatch.setattr(chat_module, "register_live_run", lambda run: run)
    store = SimpleNamespace(
        record_view=AsyncMock(
            return_value={
                "metadata": {
                    "spec": {"name": "reader"},
                    "parent_session": _PARENT}
            }
        )
    )
    parked = DeferredToolRequests(
        approvals=[
            ToolCallPart(tool_name="write_file", args={}, tool_call_id="pc1")
        ]
    )

    sessions: Any = SimpleNamespace()
    outcome = await chat_module._resume_peer_session(
        sessions,
        store,
        object(),
        parked,
        _PEER,
        "/tmp/berg-test",
        "",
        {"pc1": {"kind": "approval", "approved": True}},
        live_run.pending_calls,
    )

    assert outcome is not None
    assert captured["session_id"] == _PEER
    assert captured["parent_session"] == _PARENT


@pytest.mark.asyncio
async def test_a_finished_peer_resumes_the_parent_without_a_card(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A decided park does not wait for an answer nobody has to give.

    The delegation call a finished peer stood for is not pending any more:
    its recorded output is delivered straight into the parent's resume.
    """
    from pydantic_ai.tools import ToolReturn

    run = live_run.LiveRun(_PARENT)
    monkeypatch.setattr(live_run.LiveRun, "_finish_pass", AsyncMock())
    from types import SimpleNamespace

    def _adopt(
        run_: Any, agent: Any, result: Any, pending: dict[str, Any]
    ) -> dict[str, Any]:
        run_._predelivered["d1"] = ToolReturn("done")
        return {}

    monkeypatch.setattr(
        live_run, "_adopt_deferred_peers", AsyncMock(side_effect=_adopt)
    )
    seen: dict[str, Any] = {}

    def _drive(initial: dict[str, Any] | None = None) -> dict[str, Any]:
        seen["initial"] = dict(initial or {})
        return dict(initial or {})

    monkeypatch.setattr(
        live_run.LiveRun, "_drive_parked_peers", AsyncMock(side_effect=_drive)
    )
    kwargs: dict[str, Any] = {}
    pending = {"d1": {"tool_name": "task", "args": {}, "kind": "approval"}}

    ok = await run._await_park(
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=pending,
        kwargs=kwargs,
    )

    assert ok is True
    assert seen["initial"]["d1"].return_value == "done"
    assert "d1" in kwargs["deferred_tool_results"].calls


@pytest.mark.asyncio
async def test_a_failed_resume_advances_the_record_it_consumed(
    peer_store: SessionStore,
) -> None:
    """A resume that dies after applying its answers leaves no card behind.

    ``after_run`` never runs on a raised pass, so the recorder takes the
    conversation the library stamps on the error and writes it: the park
    the answers consumed is gone, and the card cannot come back.
    """
    from types import SimpleNamespace

    from pydantic_ai import Conversation
    from pydantic_ai.exceptions import AgentRunError

    conversation = await peer_store.conversation(_PEER)
    assert conversation is not None
    conversation.deferred_tool_requests = DeferredToolRequests(
        approvals=[
            ToolCallPart(tool_name="write_file", args={}, tool_call_id="c1")
        ]
    )
    await peer_store.save_conversation_state(_PEER, conversation)

    record = PeerSessionRecord(
        peer_name="reader", parent_session=_PARENT, root_dir="/tmp/berg-test"
    )
    failure = AgentRunError("boom")
    # What the library does to a failed run's error before it reaches the
    # caller (there is no public setter for it).
    failure._pydantic_ai_conversation = Conversation(
        messages=[ModelRequest(parts=[UserPromptPart(content="hi")])],
        conversation_id=_PEER,
    )

    ctx: Any = SimpleNamespace(conversation_id=_PEER)
    with pytest.raises(AgentRunError):
        await record.on_run_error(ctx, error=failure)

    after = await peer_store.conversation(_PEER)
    assert after is not None
    assert after.deferred_tool_requests is None


@pytest.mark.asyncio
async def test_a_record_write_failure_never_breaks_the_peer(
    peer_store: SessionStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The recorder is failure-isolated: the park still reaches the parent."""
    monkeypatch.setattr(
        conversation_store,
        "record_turn",
        AsyncMock(side_effect=RuntimeError("store down")),
    )
    agent = _peer_agent()

    result = await _park(agent)

    assert isinstance(result.output, DeferredToolRequests)


@pytest.mark.asyncio
async def test_record_turn_carries_messages_and_park_in_one_write() -> None:
    """The park rides the same record write as the messages it belongs to."""
    store = _store()
    raw = store._store
    messages = [
        ModelRequest(parts=[UserPromptPart(content="hello")]),
        ModelResponse(
            parts=[
                ToolCallPart(
                    tool_name="write_file",
                    args={"path": "a.txt"},
                    tool_call_id="c1",
                )
            ]
        )]
    parked = DeferredToolRequests(
        approvals=[
            ToolCallPart(
                tool_name="write_file",
                args={"path": "a.txt"},
                tool_call_id="c1",
            )
        ]
    )

    await conversation_store.record_turn(
        store, _PEER, messages, deferred=parked
    )

    assert raw.record_writes == 1
    assert raw.record is not None
    assert raw.record.deferred_tool_requests is not None
    assert len(await raw.read_history(raw.record.head_id)) == 2


def _handle(**overrides: Any) -> Any:
    """A task handle as the library's task manager holds it."""
    from types import SimpleNamespace

    from subagents_pydantic_ai.types import TaskStatus

    values: dict[str, Any] = {
        "task_id": "t1",
        "subagent_name": "reader",
        "description": "read the files",
        "status": TaskStatus.DEFERRED,
        "conversation_id": _PEER,
        "chat_trace_id": _PEER,
        "deferred_requests": DeferredToolRequests(
            approvals=[
                ToolCallPart(
                    tool_name="write_file",
                    args={"path": "a.txt"},
                    tool_call_id="c1",
                )
            ]
        ),
        "parent_run_id": "run-1",
        "result": None,
        "error": None,
        "exception": None}
    values.update(overrides)
    return SimpleNamespace(**values)


@pytest.mark.asyncio
async def test_a_parked_handle_is_released_to_later_runs(
    peer_store: SessionStore,
) -> None:
    """A handle whose run ended is readable by the next run.

    The library scopes handles to the run that started them, so
    ``check_task`` answered "not found" for a task the runs panel listed.
    A parked handle's task is over; the scope is released while its park
    stays answerable.
    """
    handle = _handle()
    manager = _manager(handle)
    # The record still carries the park: the member really is waiting.
    conversation = await peer_store.conversation(_PEER)
    assert conversation is not None
    conversation.deferred_tool_requests = handle.deferred_requests
    await peer_store.save_conversation_state(_PEER, conversation)

    await subagents.settle_task_handles(manager)

    assert handle.parent_run_id is None
    assert handle.deferred_requests is not None


@pytest.mark.asyncio
async def test_a_handle_whose_record_stopped_parking_is_settled(
    peer_store: SessionStore,
) -> None:
    """The record is the truth: no park there means the member finished."""
    store = peer_store
    await store.save(
        summary=_summary(_PEER),
        messages=[
            ModelRequest(parts=[UserPromptPart(content="hello")]),
            ModelResponse(parts=[TextPart(content="all done")])],
    )
    handle = _handle()

    await subagents.settle_task_handles(_manager(handle))

    assert handle.status.value == "completed"
    assert handle.result == "all done"
    assert handle.deferred_requests is None


@pytest.mark.asyncio
async def test_a_running_handle_is_reachable_from_the_next_run() -> None:
    """A member that outlives its pass stays visible to the next one.

    The toolset is session-scoped: the next turn of the same session is
    another run, and the run scope would hide the member from it - the
    "not found" the model got while the member was still working. The
    scope is released; the running status is not touched.
    """
    from subagents_pydantic_ai.types import TaskStatus

    handle = _handle(status=TaskStatus.RUNNING, deferred_requests=None)

    await subagents.settle_task_handles(_manager(handle))

    assert handle.parent_run_id is None
    assert handle.status is TaskStatus.RUNNING


def _manager(handle: Any, tasks: dict[str, Any] | None = None) -> Any:
    """A capability-shaped manager holding one handle."""
    from types import SimpleNamespace

    return SimpleNamespace(
        task_manager=SimpleNamespace(
            handles={handle.task_id: handle}, tasks=tasks or {}
        )
    )


def test_a_deferred_handle_with_calls_is_not_settled() -> None:
    """A park still owes the user a decision; only a terminal one is done."""
    from subagents_pydantic_ai.types import TaskStatus

    assert subagents.handle_is_settled(_handle()) is False
    assert (
        subagents.handle_is_settled(
            _handle(status=TaskStatus.DEFERRED, deferred_requests=None)
        )
        is False
    )
    assert (
        subagents.handle_is_settled(
            _handle(
                status=TaskStatus.COMPLETED,
                deferred_requests=None,
                result="done",
            )
        )
        is True
    )


@pytest.mark.asyncio
async def test_the_peer_driver_never_replays_a_settled_entry() -> None:
    """An entry settled elsewhere delivers its outcome instead of resuming.

    The same park can be answered from the member's own session; the
    parent's entry then holds a handle that already finished, and resuming
    it again would replay an answered run.
    """
    from subagents_pydantic_ai.types import TaskStatus

    handle = _handle(
        status=TaskStatus.COMPLETED, deferred_requests=None, result="done"
    )
    run = live_run.LiveRun(_PARENT)
    run._parked_peers = {
        "d1": {
            "handle": handle,
            # No agent on purpose: a replay would fail on it.
            "agent": None,
            "pending": {"c1": {"tool_name": "write_file", "kind": "approval"}},
            "messages": []}
    }

    delivered = await run._drive_parked_peers()

    assert delivered is not None
    assert delivered["d1"].return_value == "done"
    assert run._parked_peers == {}


@pytest.mark.asyncio
async def test_a_persisted_steer_is_not_prompted_twice(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A steer already in the record rides the conversation, not the prompt.

    The send-time write put the words in the record; prompting them again
    would show the model (and the transcript) the same message twice. The
    strip is drained either way.
    """
    from pydantic_ai import Conversation
    from pydantic_ai.messages import ModelRequest, UserPromptPart

    prompts: list[Any] = []

    class _Events:
        def __init__(self) -> None:
            self._done = False

        def __aiter__(self) -> Any:
            return self

        async def __anext__(self) -> Any:
            if self._done:
                raise StopAsyncIteration
            self._done = True
            from types import SimpleNamespace

            return SimpleNamespace(result=SimpleNamespace(output="done"))

        async def __aenter__(self) -> Any:
            return self

        async def __aexit__(self, *exc: object) -> None:
            return None

    class _Agent:
        def run_stream_events(self, prompt: Any = None, **kwargs: Any) -> Any:
            prompts.append(prompt)
            return _Events()

    run = live_run.LiveRun(_PEER)
    run.conversation = Conversation(
        messages=[ModelRequest(parts=[UserPromptPart(content="steer me")])],
        conversation_id=_PEER,
    )
    run._steers = ["steer me"]
    run._persisted_steers = ["steer me"]
    monkeypatch.setattr(live_run.LiveRun, "_apply_working_history", AsyncMock())
    monkeypatch.setattr(live_run.LiveRun, "_finish_pass", AsyncMock())
    monkeypatch.setattr(live_run.LiveRun, "_settle", AsyncMock())
    monkeypatch.setattr(
        live_run.LiveRun, "_record_peer_outcome", lambda *a: None
    )

    await run._resume(_Agent(), "", DeferredToolResults())

    assert prompts == [None]
    assert run._steers == []
    assert run._persisted_steers == []


@pytest.mark.asyncio
async def test_a_steer_queued_while_parked_rides_the_resume(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The resume pass is the steer's delivery, and drains the strip.

    A message sent while the run was parked waits in the run; nothing
    resumed it when the park was answered from the durable half. The
    resume now takes it as its prompt, so it cannot sit queued forever.
    """
    prompts: list[Any] = []

    class _Events:
        def __init__(self) -> None:
            self._done = False

        def __aiter__(self) -> Any:
            return self

        async def __anext__(self) -> Any:
            if self._done:
                raise StopAsyncIteration
            self._done = True
            from types import SimpleNamespace

            return SimpleNamespace(
                result=SimpleNamespace(output="done"), event_kind="result"
            )

        async def __aenter__(self) -> Any:
            return self

        async def __aexit__(self, *exc: object) -> None:
            return None

    class _Agent:
        def run_stream_events(self, prompt: Any = None, **kwargs: Any) -> Any:
            prompts.append(prompt)
            return _Events()

    run = live_run.LiveRun(_PEER)
    run._steers = ["look at the parser"]
    monkeypatch.setattr(live_run.LiveRun, "_apply_working_history", AsyncMock())
    monkeypatch.setattr(live_run.LiveRun, "_finish_pass", AsyncMock())
    monkeypatch.setattr(live_run.LiveRun, "_settle", AsyncMock())
    monkeypatch.setattr(
        live_run.LiveRun, "_record_peer_outcome", lambda *a: None
    )

    await run._resume(_Agent(), "", DeferredToolResults())

    assert prompts == ["look at the parser"]
    assert run._steers == []
