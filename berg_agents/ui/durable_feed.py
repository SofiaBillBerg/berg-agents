# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture. The system follows a harness-based execution model with multiple specialized agents working together.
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

"""The durable run's record, replayed as a chat turn's event stream.

The wire contract is pydantic-ai's native events; this module rebuilds
them from the record (snapshots and step events in Postgres), so a
reload or a second tab rejoins the same run. ``DurableRun`` is the
facade the routes drive.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

#: How often the record is polled for a live turn. One settled step is one
#: visible growth, so this bounds the feed's lag without busy-waiting.
POLL_INTERVAL_SECONDS = 0.75

#: Task states a durable run can be in while it still owes the UI a feed.
LIVE_TASK_STATES = ("pending", "running", "waiting")

#: Terminal task states that close the feed without a completion event.
_DEAD_STATES = ("failed", "cancelled")

#: The note a failed turn leaves as its closing message, matching what the
#: in-memory engine journaled so the transcript reads the same.
_FAILURE_PREFIX = "❌ This turn failed:"

#: What a turn the USER stopped closes with. Deliberately not a failure:
#: stopping is an act of control, and calling it a failure made the
#: client raise an error card over a run that ended exactly as asked.
_STOPPED_PREFIX = "⏹ Stopped by user."


async def _latest_snapshot(run_id: str) -> tuple[str, Any] | None:
    """The newest snapshot of the newest store run for a conversation.

    Every pass of a session re-sends the full history, so the newest
    snapshot of the newest run IS the whole conversation as of that pass —
    one object to diff, never a concatenation.

    :param run_id: The durable task id, which addresses the store's run.
    :return: ``(store run id, snapshot)``, or ``None`` before the first step.
    """
    from berg_agents.durable_layer.pgtask_host import read_pool
    from pydantic_ai_harness.step_persistence import PostgresStepStore

    async with read_pool() as pool:
        store = PostgresStepStore(pool)
        runs = await store.list_runs(conversation_id=run_id)
        if not runs:
            return None
        snapshot = await store.latest_snapshot(
            run_id=runs[-1].run_id, include_interrupted=True
        )
        return (str(runs[-1].run_id), snapshot)


async def _run_events(run_id: str) -> list[Any]:
    """The store's step events for the newest run, oldest first.

    :param run_id: The durable task id.
    :return: The recorded events, or an empty list before the first step.
    """
    from berg_agents.durable_layer.pgtask_host import read_pool
    from pydantic_ai_harness.step_persistence import PostgresStepStore

    async with read_pool() as pool:
        store = PostgresStepStore(pool)
        runs = await store.list_runs(conversation_id=run_id)
        if not runs:
            return []
        return list(await store.list_events(run_id=runs[-1].run_id))


def _readable_error(error: Any) -> str:
    """A task's error as a sentence, never the payload around it.

    The task record holds a dict; the store's own ``run_failed`` event
    holds the same thing serialised as a JSON *string*. Both reach a user
    reading a failure card, and neither should show JSON.
    """
    payload: Any = error
    if isinstance(payload, str) and payload.lstrip()[:1] == "{":
        try:
            payload = json.loads(payload)
        except ValueError:
            return payload.strip() or "the run failed"
    if isinstance(payload, dict):
        return str(
            payload.get("message") or payload.get("type") or "the run failed"
        )
    return str(payload or "the run failed")


class _Replay:
    """The diff state between the record and what the wire has seen."""

    def __init__(self) -> None:
        # (message index, part index) -> chars already streamed, for text.
        self._emitted: dict[tuple[int, int], int] = {}
        # The event index each open part was started with, assigned once.
        self._part_index: dict[tuple[int, int], int] = {}
        # Open parts in emit order: a part closes when its message settles
        # or its tool call returns, and closes in reverse open order.
        self._open: list[tuple[int, int]] = []
        # Per message, the next sequential index the wire will see. A user
        # prompt is the model's input and is never streamed, so it takes no
        # index — the sequence stays contiguous for the encoder.
        self._next_index: dict[int, int] = {}

    def _index_for(self, key: tuple[int, int], m_index: int) -> int:
        """The stable event index for a part, assigned on first sight."""
        if key not in self._part_index:
            self._part_index[key] = self._next_index.get(m_index, 0)
            self._next_index[m_index] = self._part_index[key] + 1
        return self._part_index[key]

    def open_events(self, messages: list[Any]) -> list[Any]:
        """Start and grow every streamable part the record shows.

        A text or thinking part streams as start/delta/end; a tool call as
        one start (the record carries it whole, per settled step); a tool
        RESULT travels as its own event, never as a part start, because
        that is the shape the encoder's dispatch reads it in.

        Every other part kind is skipped deliberately: a user prompt and
        the system prompt are the model's input, which a live stream never
        emits, and the encoder reads fields on a part it emits that the
        input kinds do not carry. An unknown kind therefore stays off the
        wire rather than reaching it wrong.
        """
        from pydantic_ai.messages import (
            FunctionToolResultEvent,
            PartDeltaEvent,
            PartStartEvent,
            TextPart,
            TextPartDelta,
            ThinkingPart,
            ThinkingPartDelta,
            ToolCallPart,
            ToolReturnPart,
        )

        events: list[Any] = []
        for m_index, message in enumerate(messages):
            parts = list(getattr(message, "parts", []) or [])
            for p_index, part in enumerate(parts):
                key = (m_index, p_index)
                # Classified by base class, never by name: the harness's
                # file tools arrive as ``WriteFileCallPart`` and friends,
                # subclasses the base kinds cover.
                if isinstance(part, ToolReturnPart):
                    if key not in self._emitted:
                        self._emitted[key] = -1
                        events.append(FunctionToolResultEvent(part=part))
                    continue
                if not isinstance(part, (TextPart, ThinkingPart, ToolCallPart)):
                    continue
                # A live stream closes a part before the next one opens;
                # the record's parts are already whole, so each one closes
                # as soon as the following part starts. Emitting both open
                # and closing afterwards breaks the wire's part
                # bookkeeping ("streaming end for a missing streaming
                # part").
                events.extend(self.close_events(messages, except_key=key))
                index = self._index_for(key, m_index)
                if isinstance(part, (TextPart, ThinkingPart)):
                    content = str(getattr(part, "content", "") or "")
                    if key not in self._emitted:
                        self._emitted[key] = len(content)
                        self._open.append(key)
                        events.append(PartStartEvent(index=index, part=part))
                    elif len(content) > self._emitted[key]:
                        delta = content[self._emitted[key] :]
                        self._emitted[key] = len(content)
                        delta_cls = (
                            TextPartDelta
                            if isinstance(part, TextPart)
                            else ThinkingPartDelta
                        )
                        events.append(
                            PartDeltaEvent(
                                index=index,
                                delta=delta_cls(content_delta=delta),
                            )
                        )
                elif key not in self._emitted:
                    # A tool call: one start, no deltas — the record carries
                    # it whole, per settled step.
                    self._emitted[key] = -1
                    self._open.append(key)
                    events.append(PartStartEvent(index=index, part=part))
        return events

    def close_events(
        self,
        messages: list[Any],
        *,
        only_call: str | None = None,
        except_key: tuple[int, int] | None = None,
    ) -> list[Any]:
        """Close open parts, optionally only the one a call id names.

        :param messages: The record's current message list, which carries
            each part's final form for its ``PartEndEvent``.
        :param only_call: When set, close only the tool-call part with this
            call id; otherwise close every open part (message settled).
        :param except_key: A part to leave open — the one about to start or
            still growing, which a live stream would keep open.
        :return: The ``PartEndEvent``s, in reverse open order.
        """
        from pydantic_ai.messages import (
            PartEndEvent,
            ToolCallPart,
            ToolReturnPart,
        )

        events: list[Any] = []
        for key in reversed(self._open):
            if key == except_key:
                continue
            m_index, p_index = key
            part = self._part_at(messages, m_index, p_index)
            if part is None:
                self._finish(key)
                continue
            if only_call is not None:
                call_id = str(getattr(part, "tool_call_id", "") or "")
                if (
                    not isinstance(part, (ToolCallPart, ToolReturnPart))
                    or call_id != only_call
                ):
                    continue
            events.append(PartEndEvent(index=self._part_index[key], part=part))
            self._finish(key)
        return events

    @staticmethod
    def _part_at(messages: list[Any], m_index: int, p_index: int) -> Any | None:
        """The part at a message/part index, or None when it is gone."""
        if m_index >= len(messages):
            return None
        parts = list(getattr(messages[m_index], "parts", []) or [])
        return parts[p_index] if p_index < len(parts) else None

    def _finish(self, key: tuple[int, int]) -> None:
        """Retire a closed part: no longer open, and never re-opened.

        Only the open set is cleared. The delivered char count and the
        assigned event index are KEPT, because the record's parts keep
        their ``(message, part)`` identity for the whole run and each one
        is delivered exactly once. Forgetting them made every settled
        part re-open on the next poll and re-emit from the top, which is
        the duplicate-thought loop the wire showed as a transcript that
        repeated the same reasoning on every poll.
        """
        self._open.remove(key)

    @property
    def is_open(self) -> bool:
        """Whether any part is still open — a closing frame waits for none."""
        return bool(self._open)


async def record_events(  # ruff: ignore[complex-structure] - one state machine
    run_id: str, *, poll_interval: float = POLL_INTERVAL_SECONDS
) -> AsyncIterator[Any]:
    """Synthesize one turn's native events from the durable record.

    Walks the record until the turn ends: parts start and grow from the
    snapshots, close on the store's own events (a settled tool call, a
    completed model request), and the turn closes on the TASK's own terms —
    settled, failed, cancelled, or parked on its input signal with the pass
    answered and control back with the user. A pass that parks on a gate is
    not the end of the turn: the gate's decision cards are announced once
    and the feed waits for the decision.

    :param run_id: The durable task id.
    :param poll_interval: Seconds between record reads.
    :return: Async iterator of pydantic-ai native events.
    """
    from berg_agents.durable_layer import pgtask_host as host
    from pydantic_ai.messages import (
        DeferredToolRequests,
        DeferredToolRequestsEvent,
        FinalResultEvent,
        PartDeltaEvent,
        PartEndEvent,
        PartStartEvent,
        TextPart,
        TextPartDelta,
        ToolCallPart,
    )

    replay = _Replay()
    seen_events = 0
    announced_gate = False
    finished = False

    def _failure(detail: str) -> list[Any]:
        """The turn's closing note as one synthetic assistant message."""
        note = f"{_FAILURE_PREFIX} {detail}".strip()
        return [
            PartStartEvent(index=0, part=TextPart(content="")),
            PartDeltaEvent(index=0, delta=TextPartDelta(content_delta=note)),
            PartEndEvent(index=0, part=TextPart(content=note))]

    def _stopped() -> list[Any]:
        """The turn's closing note for a run the user stopped."""
        return [
            PartStartEvent(index=0, part=TextPart(content="")),
            PartDeltaEvent(
                index=0, delta=TextPartDelta(content_delta=_STOPPED_PREFIX)
            ),
            PartEndEvent(index=0, part=TextPart(content=_STOPPED_PREFIX))]

    def _parked_requests(pending: list[dict[str, Any]]) -> Any:
        """The parked gate's calls as the encoder's approval cards."""
        return DeferredToolRequests(
            approvals=[
                ToolCallPart(
                    tool_name=str(call.get("tool_name") or ""),
                    args=call.get("args") or {},
                    tool_call_id=str(call.get("tool_call_id") or ""),
                )
                for call in pending
            ]
        )

    while not finished:
        messages: list[Any] = []
        state: dict[str, Any] = {}
        try:
            state = await host.turn_state(run_id)
            snapshot = await _latest_snapshot(run_id)
            if snapshot is not None:
                messages = list(getattr(snapshot[1], "messages", []) or [])
            events = await _run_events(run_id)
        except Exception as exc:  # a read blip must not kill a live feed
            logger.warning("durable feed read skipped: %s", exc)
            await asyncio.sleep(poll_interval)
            continue

        for event in replay.open_events(messages):
            yield event

        for event in events[seen_events:]:
            seen_events += 1
            kind = str(getattr(event, "kind", ""))
            if kind == "tool_call_completed":
                for close in replay.close_events(
                    messages, only_call=str(getattr(event, "tool_call_id", ""))
                ):
                    yield close
            elif kind == "model_request_completed":
                for close in replay.close_events(messages):
                    yield close
            elif kind == "run_completed":
                # The PASS ended — not necessarily the turn: a pass that
                # ends at a gate parks the task, and the turn continues
                # when the decision arrives. The TASK state decides when
                # the turn is over, below.
                for close in replay.close_events(messages):
                    yield close
            elif kind == "run_failed":
                for close in replay.close_events(messages):
                    yield close
                for note in _failure(
                    _readable_error(getattr(event, "error", ""))
                ):
                    yield note
                yield FinalResultEvent(tool_name=None, tool_call_id=None)
                finished = True

        if finished:
            break

        task_state = str(state.get("state") or "")
        waiting_on = state.get("waiting_on")
        if task_state in _DEAD_STATES:
            for close in replay.close_events(messages):
                yield close
            if task_state == "cancelled":
                # Stopping is control, not failure: the turn closes with a
                # stop note, so the client never sees a failure for a run
                # that ended exactly as the user asked.
                for note in _stopped():
                    yield note
            else:
                for note in _failure(_readable_error(state.get("error"))):
                    yield note
            yield FinalResultEvent(tool_name=None, tool_call_id=None)
            break
        if task_state == "succeeded":
            # A single-turn task has settled: its record already holds the
            # answer, so close on the record rather than waiting for an
            # event a one-step run may not have written.
            for close in replay.close_events(messages):
                yield close
            yield FinalResultEvent(tool_name=None, tool_call_id=None)
            break
        if task_state == "waiting" and waiting_on == "input":
            # The pass is over and the session waits on the user's next
            # word: the turn is complete, control returns to the browser.
            for close in replay.close_events(messages):
                yield close
            yield FinalResultEvent(tool_name=None, tool_call_id=None)
            break
        if (
            task_state == "waiting"
            and waiting_on == "gate"
            and not announced_gate
        ):
            # The decision cards: the calls the pass parked, announced once.
            pending = list(state.get("pending") or [])
            if pending:
                yield DeferredToolRequestsEvent(
                    requests=_parked_requests(pending)
                )
                announced_gate = True

        await asyncio.sleep(poll_interval)


class DurableRun:
    """One durable session of the chat surface: subscribe, steer, answer.

    The task id is the session's only address — a reload, a second tab and
    a peer all reach the same run through it, and nothing here is held in
    process memory.
    """

    def __init__(self, task_id: str) -> None:
        """Bind the facade to one durable task.

        :param task_id: The session's task id.
        """
        self.task_id = task_id

    def subscribe(self) -> AsyncIterator[str]:
        """The turn's wire frames: the record replayed through the encoder."""
        from berg_agents.ui.route_handlers.chat import encode_run_stream

        return encode_run_stream(record_events(self.task_id))

    async def steer(self, text: str) -> str | None:
        """Deliver the user's mid-turn message to the durable session.

        A parked session gets it as its next message (or as the decision's
        steer); a working one stores it durably for its next pass.

        :param text: The user's message.
        :return: A truthy token when the text landed, else ``None`` (the
            run was already over, so the caller starts a fresh one).
        """
        from berg_agents.durable_layer import gate
        from berg_agents.durable_layer.pgtask_host import (
            answer_wait,
            turn_state,
        )
        from berg_agents.durable_management.steering import append_steer

        state = await turn_state(self.task_id)
        task_state = state["state"]
        if task_state == "waiting" and state["waiting_on"] == "input":
            await answer_wait(self.task_id, gate.user_message(text))
        elif task_state == "waiting":
            await answer_wait(
                self.task_id, gate.decision(approved=True, steer=text)
            )
        elif task_state in {"pending", "running"}:
            append_steer(self.task_id, text)
        else:
            return None
        return self.task_id

    # ruff: ignore[no-self-use] - called on the parent session's facade,
    # addressing the child task's own wait.
    async def answer_delegated_question(
        self, task_id: str, answer: str
    ) -> bool:
        """Answer the question a delegated peer is waiting on.

        A delegated child is its own task, so its question is a wait on
        its record; the answer rides the same delivery a gate decision
        does. A child no longer parked takes no answer.

        :param task_id: The delegated child's task id.
        :param answer: The user's answer, verbatim.
        :return: Whether the child was parked and took the answer.
        """
        from berg_agents.durable_layer import gate
        from berg_agents.durable_layer.pgtask_host import (
            answer_wait,
            turn_state,
        )

        state = await turn_state(task_id)
        if state["state"] != "waiting":
            return False
        await answer_wait(task_id, gate.user_message(answer))
        return True

    # ruff: ignore[no-self-use] - a method because the routes call it on
    # the parent session's facade; it addresses the child task, not self.
    async def message_delegated_task(self, task_id: str, message: str) -> bool:
        """Steer a delegated peer with a message from the user.

        :param task_id: The delegated child's task id.
        :param message: What to tell it.
        :return: Whether the child is running and took the message.
        """
        return await DurableRun(task_id).steer(message) is not None

    # ruff: ignore[no-self-use] - same shape: called on the parent facade,
    # addressing the child task.
    async def cancel_delegated_task(
        self, task_id: str, *, force: bool = False
    ) -> bool:
        """Stop a delegated peer.

        :param task_id: The delegated child's task id.
        :param force: Interrupt the current step instead of letting it
            finish; kept for the wire's shape, a cancel is a cancel.
        :return: Whether there was a live child to stop.
        """
        from berg_agents.durable_layer.pgtask_host import turn_state

        state = await turn_state(task_id)
        if state["state"] not in LIVE_TASK_STATES:
            return False
        await DurableRun(task_id).cancel("stopped by user")
        return True

    async def answer(self, calls: dict[str, dict[str, Any]]) -> bool:
        """Answer the gate's parked calls, one decision per card.

        :param calls: ``{tool_call_id: {"approved": bool, "reason": str}}``.
        :return: Whether a gate was open to take the answers.
        """
        from berg_agents.durable_layer import gate
        from berg_agents.durable_layer.pgtask_host import (
            answer_wait,
            turn_state,
        )

        state = await turn_state(self.task_id)
        if state["state"] == "waiting" and state["waiting_on"] == "gate":
            await answer_wait(self.task_id, gate.decisions(calls))
            return True
        return False

    async def cancel(self, reason: str) -> None:
        """Stop the run for real — the user's explicit Stop.

        :param reason: Recorded with the stop.
        """
        from berg_agents.durable_layer.pgtask_host import host_dsn
        from pgtask import Client

        client = await Client.connect(host_dsn())
        await client.cancel(self.task_id)

    async def status(self) -> dict[str, Any]:
        """Describe the run for the UI: live state plus unread steering.

        :return: The status dict the status endpoint serves.
        """
        from berg_agents.durable_layer import pgtask_host as host
        from berg_agents.durable_management.steering import read_steers

        state = await host.turn_state(self.task_id)
        task_state = str(state.get("state") or "")
        waiting_on = state.get("waiting_on")
        # The client's liveness model matches the follow rule: a pass in
        # flight, or one parked on a gate whose decision belongs to this
        # turn, is live. A session waiting on the user's next word has
        # answered — reporting it live would keep the browser following a
        # finished turn forever.
        live = task_state in {"pending", "running"} or (
            task_state == "waiting" and waiting_on == "gate"
        )
        outcome = None
        detail = ""
        if task_state == "succeeded" or (
            task_state == "waiting" and waiting_on == "input"
        ):
            outcome = "completed"
        elif task_state in _DEAD_STATES:
            outcome = task_state
            # One rule for how a run's ending reads, shared with
            # :meth:`outcome`: the failure sentence, or the stop note. A
            # hardcoded empty string here is what left the browser's
            # failure card with a title and nothing under it.
            detail = await self._ending_detail(task_state, state)
        return {
            "live": live,
            "generation": 1,
            "outcome": outcome,
            "detail": detail,
            "approvals": list(state.get("pending") or []),
            "questions": [],
            "steering": read_steers(self.task_id),
            "boot": "",
            "state": task_state,
            "waiting_on": state.get("waiting_on")}

    async def record_messages(self) -> list[Any]:
        """The conversation as the durable record holds it.

        :return: The message list, for the transcript's save.
        """
        snapshot = await _latest_snapshot(self.task_id)
        if snapshot is None:
            return []
        return list(getattr(snapshot[1], "messages", []) or [])

    async def outcome(self) -> tuple[str, str]:
        """How the run ended, from its durable record.

        :return: ``(kind, detail)`` — kind is ``completed``, ``failed`` or
            ``cancelled``, matching what the wire journaled.
        """
        from berg_agents.durable_layer import pgtask_host as host

        state = await host.turn_state(self.task_id)
        task_state = str(state.get("state") or "")
        if task_state == "succeeded":
            return ("completed", "")
        return (task_state, await self._ending_detail(task_state, state))

    @staticmethod
    async def _ending_detail(task_state: str, state: dict[str, Any]) -> str:
        """The one sentence that explains how this run ended.

        A failure reads as its message, never the payload around it; a
        stop reads as the stop note the wire journaled. Empty for a state
        that is not an ending at all.

        :param task_state: The task's own state.
        :param state: The record ``turn_state`` returned.
        :return: The sentence, or "" when the run has not ended.
        """
        if task_state == "cancelled":
            return _STOPPED_PREFIX
        if task_state in _DEAD_STATES:
            return _readable_error(state.get("error"))
        return ""
