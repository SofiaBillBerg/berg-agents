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

"""The encoder seat where a peer agent's own run is read onto the wire.

A delegated peer's own events reach an application through pydantic-ai's
``EventStreamHandler`` seam: a callable receiving the run context and an
async iterable of that run's native ``AgentStreamEvent`` stream. Both
coordination surfaces accept one there, so berg attaches its handler to
the peer agent its factory builds, and the handler turns that stream into
Vercel protocol chunks with a second encoder of its own - the library's
own translation, reused rather than reimplemented.

Two halves, and neither is useful alone:

* :func:`delegation_event_stream_handler` runs inside a peer and pushes
  its chunks onto a relay.
* :class:`DelegationVercelAIEventStream` drives the parent's turn, opens
  a bracket around the coordinating call that started the peer, and
  drains the relay inside it.

The bracket is what makes a peer's work visible: the WebUI client groups
streamed parts by ``parentToolCallId`` and renders them inside that
call's card, so a delegated run shows what it did instead of a card that
returns one answer at the end.

Turn boundaries belong to the parent, so a relayed ``start``/``finish``
pair is dropped: two of them on one stream leave the client mid-turn with
nowhere to close.
"""

from __future__ import annotations

import asyncio
from contextvars import ContextVar
from typing import Any, Literal

from pydantic_ai.ui import NativeEvent
from pydantic_ai.ui.vercel_ai import VercelAIEventStream
from pydantic_ai.ui.vercel_ai.response_types import (
    DataChunk,
    ReasoningStartChunk,
    TextStartChunk,
)

#: Chunk type of a delegated peer's stream bracket. The WebUI client
#: already reads this exact shape: the parts arriving between a start
#: bracket and an end bracket attach to the tool call the bracket names,
#: which renders them inside that call's card.
DELEGATION_CHUNK_TYPE = "data-subagent"

#: The bracket's extra key, naming the live peer run the delegated work
#: belongs to. The client groups streamed parts by the parent tool call
#: and ignores the rest, so this is additive, and it is the only handle a
#: steer or a stop has on a running delegation.
DELEGATION_TASK_ID_KEY = "taskId"

#: Tools whose calls bracket a delegated peer: one that releases work to
#: another agent, or reaches one already working.
COORDINATION_TOOLS: frozenset[str] = frozenset({
    "task",
    "create_agent",
    "remove_agent",
    "spawn_team",
    "assign_task",
    "check_teammates",
    "message_teammate",
    "dissolve_team",
    "answer_subagent",
    "send_message_to_subagent",
    "soft_cancel_task",
    "hard_cancel_task"})

#: The pending-question chunk type. A peer's question parks on the same
#: approval card every other gate does, through the deferred-call path,
#: so nothing emits this.
DELEGATION_QUESTION_CHUNK_TYPE = "data-delegation-question"


class _Relay:
    """Chunks a peer produced, waiting for the parent's stream to take them.

    A queue rather than a list because the peer's run and the parent's
    stream are the same task at different points: the peer runs while the
    parent is blocked inside the coordinating call, and its chunks are
    only read once the parent's stream asks for them.
    """

    def __init__(self) -> None:
        self.chunks: asyncio.Queue[Any] = asyncio.Queue()

    def push(self, chunk: Any) -> None:
        """Offer one chunk, never blocking the peer that made it."""
        self.chunks.put_nowait(chunk)

    def drain(self) -> list[Any]:
        """Every chunk waiting so far, in the order they were made."""
        out: list[Any] = []
        while True:
            try:
                out.append(self.chunks.get_nowait())
            except asyncio.QueueEmpty:
                return out


#: The relay of the turn currently being encoded. A peer runs inside its
#: parent's turn, so a handler reading this finds the queue that turn's
#: stream drains.
_current_relay: ContextVar[_Relay | None] = ContextVar(
    "berg_delegation_relay", default=None
)


def bind_relay(relay: _Relay) -> Any:
    """Make one relay the one peer handlers push onto.

    :param relay: The turn encoder's relay.
    :return: The context token :func:`reset_relay` needs.
    """
    return _current_relay.set(relay)


def reset_relay(token: Any) -> None:
    """Undo :func:`bind_relay` once the turn's stream is done.

    :param token: The token the bind returned.
    :return: None.
    """
    _current_relay.reset(token)


class DelegationVercelAIEventStream(VercelAIEventStream):
    """The turn's encoder, which also reads a peer's own run.

    Overrides ``handle_event`` - the one place the parent's native events
    become protocol chunks - to bracket a coordinating call and to drain
    the relay inside that bracket. The bracket's id is the parent's own
    tool call id, taken from the call event, because that is the id the
    client groups parts by.
    """

    def __init__(self, sdk_version: Literal[5, 6, 7] = 6) -> None:
        """Create the turn's encoder with an empty relay.

        :param sdk_version: Vercel AI protocol version to encode with.
        :return: None.
        """
        super().__init__(sdk_version=sdk_version)
        self.relay = _Relay()
        #: Open brackets, innermost last, so a nested peer closes its own.
        self._open: list[str] = []
        #: Peer run ids by the call that started them, for a steer or stop.
        self._tasks: dict[str, str] = {}
        #: Text and reasoning part ids this encoder has started on the wire.
        self._started_parts: set[tuple[str, str]] = set()

    def _missing_start(self, chunk: Any) -> Any | None:
        """A start chunk when this chunk deltas a part never started here.

        An encoder instance that joins a stream mid-part (a reconnect, a
        reclaimed feed) sees deltas whose start went out on a previous
        instance; the client rejects those outright, so the start is
        synthesized at this seam, once per part id.

        :param chunk: The chunk about to be yielded.
        :return: The synthesized start chunk, or None when none is due.
        """
        kind = str(getattr(chunk, "type", "") or "")
        cid = str(getattr(chunk, "id", "") or "")
        if not cid:
            return None
        if kind == "text-start":
            self._started_parts.add(("text", cid))
            return None
        if kind == "reasoning-start":
            self._started_parts.add(("reasoning", cid))
            return None
        if kind in {"text-end", "reasoning-end"}:
            self._started_parts.discard((kind.split("-", maxsplit=1)[0], cid))
            return None
        if kind == "text-delta" and ("text", cid) not in self._started_parts:
            self._started_parts.add(("text", cid))
            return TextStartChunk(id=cid)
        if (
            kind == "reasoning-delta"
            and ("reasoning", cid) not in self._started_parts
        ):
            self._started_parts.add(("reasoning", cid))
            return ReasoningStartChunk(id=cid)
        return None

    def _bracket(
        self, phase: Literal["start", "end"], call_id: str
    ) -> list[Any]:
        """The two marker chunks that open and close a peer's bracket."""
        if not call_id:
            # An idless bracket brackets nothing: there is no call to
            # attribute the work to, and one used to crash the render.
            return []
        return [
            DataChunk(
                type=DELEGATION_CHUNK_TYPE,
                data={
                    "phase": phase,
                    "parentToolCallId": call_id,
                    DELEGATION_TASK_ID_KEY: self._tasks.get(call_id, "")},
            )
        ]

    async def handle_event(self, event: NativeEvent) -> Any:
        """Encode one parent event, bracketing coordinating calls.

        :param event: The parent run's native event.
        :return: An async iterator of protocol chunks.
        """
        name = type(event).__name__
        # ToolCallEvent / ToolResultEvent are dataclasses whose only field
        # is ``part``; the name and id live on that part, not the event.
        part = getattr(event, "part", None)
        call_id = str(getattr(part, "tool_call_id", "") or "")
        tool = str(getattr(part, "tool_name", "") or "")

        if (
            name == "FunctionToolCallEvent"
            and tool in COORDINATION_TOOLS
            and call_id
            and call_id not in self._open
        ):
            self._tasks.setdefault(call_id, "")
            for chunk in self._bracket("start", call_id):
                yield chunk
            self._open.append(call_id)

        for chunk in self.relay.drain():
            if (start := self._missing_start(chunk)) is not None:
                yield start
            yield chunk

        async for chunk in super().handle_event(event):
            if (start := self._missing_start(chunk)) is not None:
                yield start
            yield chunk

        if name == "FunctionToolResultEvent" and call_id in self._open:
            # The task id is only known once the call returns, which is
            # also when the client first needs it for a steer or a stop.
            content = getattr(part, "content", None)
            text = content if isinstance(content, str) else str(content or "")
            import re

            found = re.search(r"Task ID:\s*([0-9a-f]{6})", text)
            if found:
                self._tasks[call_id] = found.group(1)
            for relayed in self.relay.drain():
                if (start := self._missing_start(relayed)) is not None:
                    yield start
                yield relayed
            self._open.remove(call_id)
            for chunk in self._bracket("end", call_id):
                yield chunk

    async def after_stream(self) -> Any:
        """Close whatever bracket a turn ended without a result for.

        A turn can die between a call and its result, and an open bracket
        with no close leaves the client grouping every later part into a
        peer that has already stopped.
        """
        async for chunk in super().after_stream():
            yield chunk
        while self._open:
            for chunk in self._bracket("end", self._open.pop()):
                yield chunk


def build_delegation_event_stream(sdk_version: Literal[5, 6, 7] = 6) -> Any:
    """Return the encoder driving one turn, brackets included.

    This function is the seam chat.py imports. The encoder it returns
    carries the relay, so the peer handler finds the same queue without a
    side channel.

    :param sdk_version: Vercel AI protocol version to encode with - the
        parent's, so a relayed chunk has the shape a parent chunk has.
    :return: The ``DelegationVercelAIEventStream`` encoding this turn.
    """
    return DelegationVercelAIEventStream(sdk_version=sdk_version)


#: Chunk types that belong to the parent's turn rather than a peer's.
#: Turn and step boundaries are dropped when relaying: two ``start``
#: chunks on one stream leave the client mid-turn with nowhere to close.
_BOUNDARY_CHUNKS: frozenset[str] = frozenset({
    "start",
    "finish",
    "done",
    "start-step",
    "finish-step"})


def delegation_event_stream_handler(sdk_version: Literal[5, 6, 7] = 6) -> Any:
    """Build the handler that reads one peer's own stream into the relay.

    :param sdk_version: Vercel AI protocol version to encode the peer's
        events with - the parent's, so a relayed chunk has the shape a
        parent chunk has.
    :return: The ``EventStreamHandler`` for one peer run.
    """

    async def handler(ctx: Any, events: Any) -> None:
        relay = _current_relay.get()
        if relay is None:
            # No turn bound: this peer's work has nowhere to belong, and
            # pushing it into an unrelated stream is worse than dropping
            # it. Consume the stream all the same, so the run is not left
            # waiting on a reader that never reads.
            async for _event in events:
                pass
            return
        # One encoder per peer run: the library's own translation of that
        # run's events, so text, reasoning and tool calls keep the shape a
        # parent chunk has.
        encoder = VercelAIEventStream(sdk_version=sdk_version)
        async for chunk in encoder.transform_stream(events):
            kind = str(getattr(chunk, "type", "") or "")
            if kind in _BOUNDARY_CHUNKS:
                continue
            relay.push(chunk)

    return handler
