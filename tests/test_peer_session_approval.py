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

"""An approval answered from the peer's own session must resume the peer.

A delegated peer's gated call parks both the peer and the parent's
delegation call; the card can be answered from either transcript view.
Answering from the PARENT's session works: the parent's live run holds
the parked peer and resumes it through the delegation, so the peer's
gated call executes and the parent's delegation resolves with it.
Answering from the PEER's own session used to be refused 409 by the
busy-peer gate: written for new turns, it fired on every request shape
and killed the answer before it could be routed. These tests pin the
routing fix - answers pass the gate and are taken by the parent's live
run - and that a NEW message to a live-delegation peer is still
refused, which is the race the gate exists for.

The internals are reached through their modules rather than imported:
they are private because they are berg's internals, and a test that
guards an internal is entitled to read it.
"""

from __future__ import annotations

import json

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any, cast

import pytest

from berg_agents.coordination import subagents
from berg_agents.durable_management.gate import StaleAnswerError
from berg_agents.ui import live_run
from berg_agents.ui.live_run import LiveRun

# ruff: ignore[import-private-name] - the durable step and the busy gate
# are the units under test
from berg_agents.ui.route_handlers.chat import _busy_peer_detail, _durable_step


_PARENT = "parent1"
_PEER = "peer1"
_DELEGATION = "d1"
_PEER_CALL = "pc1"


class _Request:
    """The inbound request's surface the busy check reads.

    The double stands in for FastAPI's ``Request`` and implements only
    the surface ``_busy_peer_detail`` reads; ``_gate``'s cast says
    exactly that: trust the double.
    """

    def __init__(self, body: bytes) -> None:
        """Bind the raw request body."""
        self._body = body

    async def body(self) -> bytes:
        """Return the raw body."""
        return self._body

    async def json(self) -> Any:
        """Return the parsed body."""
        return json.loads(self._body)


def _gate(request: _Request) -> Any:
    """Run the busy gate over the double, as the route does."""
    return _busy_peer_detail(cast(Any, request))


def _answer_body(session_id: str, call_id: str) -> bytes:
    """A submit-message carrying one answered approval, keyed by call id."""
    part: dict[str, Any] = {
        "type": "tool-write_file",
        "toolCallId": call_id,
        "state": "approval-responded",
        "input": {"path": "verify-f3.txt", "content": "hello"},
        "approval": {"id": call_id, "approved": True}}
    return json.dumps({
        "id": "chat-1",
        "trigger": "submit-message",
        "sessionId": session_id,
        "messages": [
            {
                "id": "m0",
                "role": "user",
                "parts": [{"type": "text", "text": "go"}]},
            {"id": "m1", "role": "assistant", "parts": [part]}]}).encode()


def _text_body(session_id: str) -> bytes:
    """A plain new-message body, carrying no answers."""
    return json.dumps({
        "id": "chat-2",
        "trigger": "submit-message",
        "sessionId": session_id,
        "messages": [
            {
                "id": "m0",
                "role": "user",
                "parts": [{"type": "text", "text": "are you done?"}]}
        ]}).encode()


def _busy_handle(conversation_id: str) -> Any:
    """A suspended peer handle, as the managers hold it."""
    return SimpleNamespace(
        conversation_id=conversation_id,
        chat_trace_id="",
        status="deferred",
        description="write the file",
    )


def _busy(monkeypatch: pytest.MonkeyPatch) -> Any:
    """The peer's delegation reads as live; every other session is free."""
    handle = _busy_handle(_PEER)
    monkeypatch.setattr(
        subagents,
        "busy_delegation",
        lambda session_id: handle if session_id == _PEER else None,
    )
    return handle


def _parked_parent() -> LiveRun:
    """A parent run parked on its delegation, holding the peer."""
    run = LiveRun(_PARENT)
    run.state = "waiting"
    run._parked_peers = {
        _DELEGATION: {
            "handle": _busy_handle(_PEER),
            "agent": object(),
            "pending": {
                _PEER_CALL: {
                    "tool_name": "write_file",
                    "args": {"path": "verify-f3.txt"},
                    "kind": "approval"}
            },
            "messages": []}
    }
    run.pending = {
        _PEER_CALL: {
            "tool_name": "write_file",
            "args": {"path": "verify-f3.txt"},
            "kind": "approval",
            "parent_tool_call_id": _DELEGATION}
    }
    return run


def _sessions() -> Any:
    """The session manager's surface the durable step reads on these paths."""
    return SimpleNamespace(_harness_root_dir=lambda: "/tmp/berg-test")


@pytest.fixture
def clean_runs() -> Iterator[None]:
    """Keep the module's run registry clean across tests."""
    before = dict(live_run._runs)
    yield
    live_run._runs.clear()
    live_run._runs.update(before)


@pytest.mark.asyncio
async def test_an_answer_at_a_busy_peer_session_passes_the_gate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The busy-peer gate refuses new turns, not decisions.

    The peer's delegation is live, so a new message is refused - but the
    body carries an answered parked call, the decision the peer's run is
    waiting on, and the gate must let it through to the routing.
    """
    _busy(monkeypatch)
    assert await _gate(_Request(_answer_body(_PEER, _PEER_CALL))) is None


@pytest.mark.asyncio
async def test_a_new_message_at_a_busy_peer_session_is_still_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The race the gate exists for: a new turn mid-delegation."""
    _busy(monkeypatch)
    detail = await _gate(_Request(_text_body(_PEER)))
    assert detail is not None
    assert "still working" in detail


@pytest.mark.asyncio
async def test_a_peer_session_answer_resumes_the_parent_hold(
    monkeypatch: pytest.MonkeyPatch, clean_runs: None
) -> None:
    """An answer at the peer's session is taken by the parent's live run.

    The peer's run is owned by its delegation - there is no live run
    under the peer's own id - so the answer is routed to the parent run
    holding the parked peer: the decision lands on the peer's call, the
    run is armed to resume it through the delegation, and the parent's
    delegation resolves with the peer's output.
    """
    _busy(monkeypatch)
    parent = _parked_parent()
    live_run.register(parent)

    run, minted = await _durable_step(
        _sessions(),
        session_id=_PEER,
        body=_answer_body(_PEER, _PEER_CALL),
        agent="",
        model_id="",
        build_agent=lambda **kwargs: None,
    )

    assert run is parent
    assert minted is None
    # The decision landed on the peer's own call, merged with its park.
    answer = parent._answers[_PEER_CALL]
    assert answer["kind"] == "approval"
    assert answer["approved"] is True
    assert answer["parent_tool_call_id"] == _DELEGATION
    # The park is resolved: the run is armed to drive the peer resume.
    assert parent.pending == {}
    assert parent.resumed.is_set()


@pytest.mark.asyncio
async def test_a_parent_session_answer_still_works(
    monkeypatch: pytest.MonkeyPatch, clean_runs: None
) -> None:
    """The parent's own session answers its parked run directly.

    The parent is not a delegation child, so the gate never refuses it,
    and its live run takes the answer itself - the path that already
    worked must not regress.
    """
    _busy(monkeypatch)
    parent = _parked_parent()
    live_run.register(parent)

    assert await _gate(_Request(_answer_body(_PARENT, _PEER_CALL))) is None

    run, minted = await _durable_step(
        _sessions(),
        session_id=_PARENT,
        body=_answer_body(_PARENT, _PEER_CALL),
        agent="",
        model_id="",
        build_agent=lambda **kwargs: None,
    )

    assert run is parent
    assert minted is None
    assert parent._answers[_PEER_CALL]["approved"] is True
    assert parent.pending == {}
    assert parent.resumed.is_set()


@pytest.mark.asyncio
async def test_a_new_message_to_a_live_delegation_peer_is_refused(
    monkeypatch: pytest.MonkeyPatch, clean_runs: None
) -> None:
    """The message branch still refuses the race the gate exists for.

    Past the pre-check, a new text message to a peer whose delegation is
    live is refused by ``_refuse_busy_peer`` before it can race the
    delegated run for the record.
    """
    _busy(monkeypatch)

    with pytest.raises(StaleAnswerError):
        await _durable_step(
            _sessions(),
            session_id=_PEER,
            body=_text_body(_PEER),
            agent="",
            model_id="",
            build_agent=lambda **kwargs: None,
        )


def test_holder_of_matches_the_run_holding_the_peer(clean_runs: None) -> None:
    """The parent run is found by the peer's session, both adoption ways.

    A handle-adopted peer names its conversation by the handle's id (or
    chat trace id, while the handle has not finished); a record-adopted
    peer carries the id on the entry. A run that is not parked on the
    peer, an unknown peer, and an empty id all hold nothing.
    """
    handle_run = _parked_parent()
    live_run.register(handle_run)
    assert live_run.holder_of(_PEER) is handle_run

    live_run._runs.clear()
    trace_run = _parked_parent()
    trace_run._parked_peers[_DELEGATION]["handle"] = SimpleNamespace(
        conversation_id="", chat_trace_id=_PEER, status="deferred"
    )
    live_run.register(trace_run)
    assert live_run.holder_of(_PEER) is trace_run

    live_run._runs.clear()
    record_run = _parked_parent()
    record_run._parked_peers[_DELEGATION] = {
        "handle": None,
        "conversation_id": _PEER,
        "agent": object(),
        "pending": {_PEER_CALL: {"kind": "approval"}},
        "messages": []}
    live_run.register(record_run)
    assert live_run.holder_of(_PEER) is record_run

    live_run._runs.clear()
    running = _parked_parent()
    running.state = "running"
    live_run.register(running)
    assert live_run.holder_of(_PEER) is None
    assert live_run.holder_of("nobody") is None
    assert live_run.holder_of(None) is None
