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

"""Chat streaming endpoint.

Extracted from ``create_router`` — one concern per module. The streaming
chat endpoint uses :class:`~pydantic_ai.ui.vercel_ai.VercelAIAdapter`
for native Vercel AI SSE protocol.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
import contextlib
from dataclasses import replace
from typing import Any

from berg_agents.agent_utilities.agent_card import DEFAULT_AGENT
from berg_agents.capabilities.ask_user_repair import repair_questions
from berg_agents.coordination.subagents import settle_peer_handle
from berg_agents.core.harness import Harness
from berg_agents.durable_management.gate import StaleAnswerError
from berg_agents.durable_management.projects import resolve_project
from berg_agents.durable_management.transcripts import ensure_transcript
from berg_agents.ui import delegation_stream
from berg_agents.ui.delegation_stream import build_delegation_event_stream
from berg_agents.ui.live_run import (
    LiveRun,
    _fallback_denial,
    durable_pending_status,
    durable_stop_status,
    holder_of,
    last_status,
    pending_calls,
)
from berg_agents.ui.live_run import get as live_run_for
from berg_agents.ui.live_run import register as register_live_run
from berg_agents.ui.sessions import SessionManager
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from loguru import logger
from pydantic_ai import DeferredToolResults, ToolReturn
from pydantic_ai.messages import (
    ModelRequest,
    ToolCallPart,
    ToolReturnPart,
    repair_messages,
)
from pydantic_ai.tools import ToolApproved, ToolDenied
from pydantic_ai.ui.vercel_ai import VercelAIAdapter
from pydantic_ai.ui.vercel_ai.request_types import (
    DynamicToolApprovalRespondedPart,
    DynamicToolOutputAvailablePart,
    ToolApprovalResponded,
    ToolApprovalRespondedPart,
    ToolOutputAvailablePart,
)
from pydantic_ai_harness.ask_user import TOOL_NAME as ASK_USER_TOOL_NAME
from pydantic_ai_harness.ask_user import (
    AskUserAnswer,
    AskUserRequest,
    AskUserResponse,
    ask_user_result,
)
from starlette.responses import StreamingResponse

#: Seconds a live turn's feed may stay silent before the server
#: sends an SSE comment, keeping the connection warm while the run is
#: parked on the user.
_SSE_HEARTBEAT_SECONDS = 15.0

#: Hard cap on a tool result handed to the stream, in characters.
#: A single tool returning an unbounded blob (a grep over a generated
#: file, a build log) would otherwise be echoed back into the next
#: request and blow the model's request-size limit.
MAX_TOOL_RESULT_CHARS = 100_000

_MAX_EMPTY_STREAM_ATTEMPTS = 2

#: A tool part's type, in either spelling the client may send: the AI
#: SDK's static form (``tool-<name>``) or the dynamic form
#: (``dynamic-tool`` plus ``toolName``).
_TOOL_PART_PREFIX = "tool-"
_DYNAMIC_TOOL_TYPE = "dynamic-tool"


class ResumeBlockedError(Exception):
    """A parked call's peer cannot be produced, so the answer is refused.

    The run is parked and the record readable, but neither the live
    handles nor the peer's record can yield the peer behind a delegation
    call: no record, an unreadable one, or an unbuildable spec. Taking
    the answer would re-execute the delegation, so the refusal carries
    the reason to the answer's HTTP response instead.
    """


def _is_tool_part(kind: object) -> bool:
    """Whether a part's ``type`` names a tool call rather than content."""
    return isinstance(kind, str) and (
        kind.startswith(_TOOL_PART_PREFIX) or kind == _DYNAMIC_TOOL_TYPE
    )


def _recorded_tool_returns(session_id: str, root_dir: str) -> dict[str, Any]:
    """Every tool result the session already recorded, by call id.

    An interrupted turn leaves calls whose results ARE in the transcript
    but not in the conversation record (the pass died between the two
    writes). Recovering them from the append-only copy is what lets the
    next turn close those calls out with the results the tools actually
    returned, instead of telling the model to re-read everything.

    :param session_id: The session to read.
    :param root_dir: Workspace root, for the transcript's location.
    :return: ``{tool_call_id: ToolReturnPart}``, empty when no transcript
        holds any.
    """
    try:
        from berg_agents.durable_management import transcripts
        from berg_agents.durable_management.conversation_store import (
            split_session_id,
        )
        from pydantic_ai.messages import ToolReturnPart

        project = resolve_project(root_dir)
        unique, _suffix = split_session_id(session_id)
        # A transcript is named either way - some ids carry the project
        # suffix, some are a bare uuid - so both are tried.
        for name in dict.fromkeys([session_id, unique]):
            recovered = transcripts.restore_messages(
                transcripts.read_transcript(name, project)
            )
            found: dict[str, ToolReturnPart] = {}
            for message in recovered:
                if getattr(message, "kind", "") != "request":
                    continue
                for part in getattr(message, "parts", None) or []:
                    if not isinstance(part, ToolReturnPart):
                        continue
                    call_id = getattr(part, "tool_call_id", None)
                    if call_id:
                        found[str(call_id)] = part
            if found:
                return found
        return {}
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("Recorded tool returns unreadable: {}", exc)
        return {}


def _normalise_tool_parts(body: bytes) -> bytes:
    """Drop fields the part models do not declare from tool parts.

    ``rawInput``: the AI SDK sends it (the call's args as a JSON *string*)
    beside ``input``; pydantic-ai's part models do not declare it on any
    state a tool call can be in, so an extra-forbidden rejection fails
    the whole request. The loss is invisible: pydantic-ai never sets the
    field, the SDK deprecates it, and ``input`` carries the same args
    parsed.

    ``toolName`` on a ``tool-<name>`` part: the name is already in the
    type, and the static part models forbid the field - a synthesized
    card part carrying it made the whole resume body fail to parse, so
    the answer was dropped and the run stayed parked on a card the user
    had approved. A ``dynamic-tool`` part keeps its ``toolName``: there
    it is the only place the name lives.

    An answered approval re-POSTs the whole history, so one such part
    made every resume fail to parse - the run then waited for a decision
    it could not read, and the client saw the stream end as
    "TypeError: network error".

    Nothing else is touched, and a body with no such part comes back
    byte-identical.

    :param body: Raw request body.
    :return: The body, normalised when it needed it.
    """
    import json

    try:
        payload = json.loads(body)
    except ValueError:
        return body
    if not isinstance(payload, dict):
        return body
    messages = payload.get("messages")
    if not isinstance(messages, list):
        return body
    changed = False
    for message in messages:
        if not isinstance(message, dict):
            continue
        parts = message.get("parts")
        if not isinstance(parts, list):
            continue
        for part in parts:
            if not (isinstance(part, dict) and _is_tool_part(part.get("type"))):
                continue
            if part.pop("rawInput", None) is not None:
                changed = True
            kind = part.get("type")
            if (
                isinstance(kind, str)
                and kind.startswith(_TOOL_PART_PREFIX)
                and kind != _DYNAMIC_TOOL_TYPE
                and part.get("toolName") == kind[len(_TOOL_PART_PREFIX) :]
            ):
                part.pop("toolName", None)
                changed = True
    if not changed:
        return body
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


class BergVercelAIAdapter(VercelAIAdapter):
    """Vercel AI adapter with per-step HITL support for approvals and questions.

    Approvals: the stock adapter maps each answered approval to a bare
    ``True`` or ``False``, discarding the arguments the user edited in the
    UI before approving. This subclass instead maps an *approved* call to
    :class:`pydantic_ai.tools.ToolApproved` carrying the part's ``input`` as
    ``override_args``: the part's input is the original call's args
    when untouched (a no-op override) and the user's edited args when
    they revised them, so edits reach the actual tool execution.
    Denials keep the stock behavior (``False``, or
    ``ToolDenied(message=...)`` when the user gave a reason).

    Questions: an answered ``ask_user_question`` part (the client wrote
    the canonical answer payload into the part's output) is validated
    against the question that was asked and rendered with the harness's
    ``ask_user_result``, landing in ``DeferredToolResults.calls`` - the
    same channel approvals use, so one resume answers both kinds.
    """

    @classmethod
    def build_run_input(cls, body: bytes) -> Any:
        """Read a Vercel AI body, translating the client's tool-part shape.

        The AI SDK (v7) encodes a dynamic tool's name IN the part type
        (``tool-write_file``); pydantic-ai's request model wants
        ``dynamic-tool`` plus a separate ``toolName``. Without this
        translation an ANSWERED approval — the part that re-POSTs the
        whole history — fails to parse: the resume then runs with no
        history and no answer, the stream ends, and the client reports
        "TypeError: network error" for a run that was actually waiting on
        the approval it just gave.

        :param body: Raw request body (Vercel AI protocol).
        :return: The parsed run input.
        """
        return super().build_run_input(_normalise_tool_parts(body))

    @staticmethod
    def deferred_tool_results_from(
        run_input: Any,
    ) -> DeferredToolResults | None:
        """Build the "resume" payload from a parsed run input's answered parts.

        Split off the cached property so a caller holding only the parsed
        body — no agent, never running one — can read the answers without
        constructing an adapter whose ``agent`` field is required by type
        and unused by this parse.

        :param run_input: The parsed Vercel AI request body.
        :return: Deferred results for every answered approval or question
            in it, or ``None`` when it carries no answers.
        """
        approvals: dict[str, ToolApproved | ToolDenied | bool] = {}
        calls: dict[str, Any] = {}

        for msg in run_input.messages:
            if msg.role != "assistant":
                continue
            for part in msg.parts:
                # 1. Handle Approvals. Both part classes carry the same
                # fields: the static tool part and the dynamic one the
                # client's ``tool-<name>`` parts normalize into. Reading
                # only the static class left every file/write approval
                # unanswered, so the run sat waiting for a decision the
                # resume never carried.
                if isinstance(
                    part,
                    (
                        ToolApprovalRespondedPart,
                        DynamicToolApprovalRespondedPart,
                    ),
                ):
                    approval = part.approval
                    if not isinstance(approval, ToolApprovalResponded):
                        continue
                    if approval.approved:
                        approvals[part.tool_call_id] = (
                            ToolApproved(override_args=part.input)
                            if part.input is not None
                            else True
                        )
                    elif approval.reason:
                        approvals[part.tool_call_id] = ToolDenied(
                            message=approval.reason
                        )
                    else:
                        approvals[part.tool_call_id] = False

                # 2. Handle Question Answers (Type: ToolOutputAvailablePart)
                # The AI SDK (v7) marks an answered question as output-available.
                # Typed tool parts carry the name in the `type` prefix, not a
                # separate field (e.g. type == "tool-ask_user_question"); a
                # part the client normalized to a dynamic tool carries a
                # `tool_name` field instead.
                elif (
                    isinstance(part, ToolOutputAvailablePart)
                    and part.type == f"tool-{ASK_USER_TOOL_NAME}"
                ) or (
                    isinstance(part, DynamicToolOutputAvailablePart)
                    and part.tool_name == ASK_USER_TOOL_NAME
                ):
                    answer_data = _ask_user_answer_from_output(
                        part.output, part.input, part.tool_call_id
                    )
                    if answer_data is not None:
                        calls[part.tool_call_id] = answer_data

        return (
            DeferredToolResults(approvals=approvals, calls=calls)
            if approvals or calls
            else None
        )


#: Custom answers are free text from a client; the harness sets no length
#: limit on them, so this is where the cap lives. Truncation should only
#: ever bite a forged body: the card's own input is maxlength-bounded.
_ASK_USER_CUSTOM_ANSWER_MAX_CHARS = 2000


def _ask_user_answer_from_output(
    output: Any, question_args: Any, tool_call_id: str
) -> ToolReturn[dict[str, list[str]]] | dict[str, list[str]] | str | None:
    """Render a client-submitted answer for one ``ask_user_question`` part.

    The card submits a canonical answer payload in the part's output:
    ``{"answers": [{"header", "selected", "custom_answer"}], "cancelled"}``,
    or ``{"answers": [], "cancelled": true}`` for a decline. The part's own
    input carries the question that was asked, so the answer is checked
    against it (:func:`~pydantic_ai_harness.ask_user.ask_user_result` runs
    ``check_response``): a forged body that answers a question it was never
    asked, or picks a label the question never offered, fails here instead
    of reaching the model.

    Anything that is not a well-formed payload returns ``None``. A
    completed turn's part carries the *rendered* result (``{header:
    [labels]}`` or the DECLINED sentence), which never matches this
    shape, so spent answers cannot re-arm a resume.

    :param output: The answered part's ``output`` (the canonical payload).
    :param question_args: The part's ``input`` - the original call args.
    :param tool_call_id: The answered call's id.
    :return: The rendered tool result for ``DeferredToolResults.calls``,
        or ``None`` when the output is not a well-formed answer payload.
    """
    if not isinstance(output, dict) or not isinstance(
        output.get("cancelled"), bool
    ):
        return None
    entries = output.get("answers")
    if not isinstance(entries, list):
        return None
    answers: list[AskUserAnswer] = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(
            entry.get("header"), str
        ):
            return None
        selected = entry.get("selected") or []
        custom = entry.get("custom_answer")
        if not isinstance(selected, list) or not all(
            isinstance(label, str) for label in selected
        ):
            return None
        if custom is not None and not isinstance(custom, str):
            return None
        answers.append(
            AskUserAnswer(
                header=entry["header"],
                selected=tuple(selected),
                custom_answer=(
                    custom[:_ASK_USER_CUSTOM_ANSWER_MAX_CHARS]
                    if custom is not None
                    else None
                ),
            )
        )
    try:
        # The part's input is the original call's args; rebuild the exact
        # request the harness deferred, so validation runs against what
        # the model actually asked. The model's raw shape is repaired
        # first, with the SAME function the call-time capability uses -
        # an answer dropped because the model wrote a `value` key or left
        # `question` out is a question the run never gets answered, which
        # is the auto-resend loop.
        call = ToolCallPart(
            tool_name=ASK_USER_TOOL_NAME,
            args=repair_questions(question_args) or question_args,
            tool_call_id=tool_call_id,
        )
        request = AskUserRequest.from_tool_call(call)
        response = AskUserResponse(
            answers=tuple(answers), cancelled=bool(output["cancelled"])
        )
        return ask_user_result(request, response)
    except (ValueError, TypeError) as exc:
        # An answer that does not fit its question (unknown header, a label
        # the question never offered, unreadable args) is dropped: the run
        # simply stays paused and the card stays up.
        logger.warning("question answer skipped for {}: {}", tool_call_id, exc)
        return None


async def _wire_events(events: Any) -> Any:
    """Only the events the wire format understands.

    A run's native stream carries core agent events alongside the
    capability events the attached capabilities emit — a usage
    measurement, a compaction note. The Vercel encoder knows the core
    ones and raises on the rest, so a capability event would end the
    turn's stream. Capability events are for the record and the
    telemetry path, not for the browser.

    :param events: Async iterator of a run's native events.
    :return: The same stream with everything the encoder cannot take
        dropped.
    """
    from pydantic_ai import CapabilityEvent

    async for event in events:
        # A capability event is what an attached capability reports - a
        # usage measurement, a compaction note. It is not part of the
        # agent's own stream, and the encoder has no idea what it is.
        if not isinstance(event, CapabilityEvent):
            yield event


async def cap_tool_results(events: Any) -> Any:
    """Cap every tool result before it is sent back to the model.

    Tool results accumulate in the conversation and are re-sent with each
    later request, so one enormous result does not just bloat that turn -
    it bloats every turn after it, until the provider rejects the request
    outright (observed: a looping tool returned 65 MB, and the provider's
    50 MB limit turned every retry into an HTTP 413 that ended the
    session).

    This sits on the event stream rather than in any one tool because the
    cap must hold for every tool, including plugin tools written later
    that know nothing about it. It serves both streams the server writes:
    the chat turn's own events, and the subagent events the relay carries
    into the same journal, where an uncapped read would put a whole file
    into a journalled chunk. Truncation is marked in the text so the model
    can tell its view is partial and narrow the call, rather than
    reasoning from a silently gutted result.

    :param events: Async iterator of pydantic-ai native events.
    :return: The same events, with oversized tool-return parts trimmed.
    """
    async for event in events:
        part = getattr(event, "part", None)
        content = getattr(part, "content", None)
        if (
            part is not None
            and isinstance(content, str)
            and len(content) > MAX_TOOL_RESULT_CHARS
        ):
            name = str(getattr(part, "tool_name", "") or "tool")
            dropped = len(content) - MAX_TOOL_RESULT_CHARS
            logger.warning(
                "tool {} returned {} chars; capped to {} before streaming",
                name,
                len(content),
                MAX_TOOL_RESULT_CHARS,
            )
            part.content = _truncated_result(name, content, dropped)
        yield event


def _truncated_result(name: str, content: str, dropped: int) -> str:
    """Render a capped tool result with an explicit truncation notice.

    :param name: Tool name, named in the notice.
    :param content: The full result text.
    :param dropped: Characters that did not fit.
    :return: The head of the result plus a notice telling the model what
        was cut and how to get the rest.
    """
    return (
        content[:MAX_TOOL_RESULT_CHARS]
        + f"\n\n[... TRUNCATED by berg-agents: {dropped} more characters "
        f"were dropped from this {name} result. Only the first "
        f"{MAX_TOOL_RESULT_CHARS} characters are shown. Re-run the call "
        "with a narrower scope if you need the rest.]"
    )


async def encode_run_stream(
    events: Any, *, on_cancel: Callable[[Any], Awaitable[None]] | None = None
) -> Any:
    """Encode a run's native event stream as Vercel AI SSE frames.

    The run owns the graph (the durable task's record); this
    function owns the wire format. It delegates to the adapter's own
    ``run_stream``, so message identities, step boundaries, approval parts and
    the cancellation/error close-out stay in one place. The bytes are what
    ``VercelAIAdapter.dispatch_request`` produced when the response *was* the
    run.

    The encoder spans the whole turn, not one node: the protocol's ``start``
    and ``finish`` frames bracket a turn, so a per-node encoder would open the
    message repeatedly.

    :param events: Async iterator of pydantic-ai native events.
    :param on_cancel: Notified once when the run ends in a first-party
        cancellation, so the run can record why it stopped.
    :return: Async iterator of ``data: {...}`` frames.
    """

    async def _on_cancel(cancelled: Any) -> Any:
        """Forward the first-party cancellation to the run, then yield nothing."""
        if on_cancel is not None:
            await on_cancel(cancelled)
        return
        yield  # pragma: no cover - makes this an async generator

    # The encoder comes from the delegation seam: a peer agent's own
    # stream reaches this turn through an `event_stream_handler`, and the
    # delegation_stream module owns that seam. The relay is bound for the
    # duration of the stream, because the handler runs inside a peer's own
    # run in the same turn and finds it through a context variable.
    stream = build_delegation_event_stream(sdk_version=6)
    token = delegation_stream.bind_relay(stream.relay)
    try:
        async for frame in _with_heartbeat(
            stream.encode_stream(
                stream.transform_stream(
                    cap_tool_results(_wire_events(events)), on_cancel=_on_cancel
                )
            )
        ):
            yield frame
    finally:
        delegation_stream.reset_relay(token)


async def _with_heartbeat(
    source: Any, interval: float = _SSE_HEARTBEAT_SECONDS
) -> AsyncIterator[str]:
    """Pass a stream's frames through, pinging when it goes quiet.

    A parked turn says nothing for minutes: the decision card is out, the
    durable task waits on the user, and the record stops moving. Proxies
    and browsers drop a connection silent that long, which is what turned
    a healthy parked run into a reconnect loop (the client saw
    ERR_INCOMPLETE_CHUNKED_ENCODING on a 200 and rejoined forever, never
    able to answer the card it was showing). An SSE comment keeps the
    connection warm and carries nothing the client has to understand.

    :param source: The encoded frame stream to keep alive.
    :param interval: Seconds of silence before a comment is sent.
    :return: The frames, with comments interleaved on idle.
    """
    frames = aiter(source)
    pending: asyncio.Future | None = None
    while True:
        if pending is None:
            pending = asyncio.ensure_future(anext(frames))
        done, _ = await asyncio.wait({pending}, timeout=interval)
        if pending not in done:
            # Still quiet: a comment, then keep waiting on the same read.
            yield ": berg-heartbeat\n\n"
            continue
        try:
            frame = pending.result()
        except StopAsyncIteration:
            return
        pending = None
        yield frame


class _ShutdownQuietStreamingResponse(StreamingResponse):
    """An SSE response that ends quietly when its task is cancelled.

    Uvicorn cancels stream tasks when the graceful-shutdown timeout
    expires — before lifespan shutdown ever runs, so no application
    flag can end these streams first. Letting that cancellation
    propagate logs an ASGI exception on every restart. The reader
    rejoins from the durable record (or the next live frame), so
    ending the response here is safe and silent.
    """

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        """Run the stream; a cancellation at shutdown ends it silently.

        :param scope: ASGI scope.
        :param receive: ASGI receive callable.
        :param send: ASGI send callable.
        """
        try:
            await super().__call__(scope, receive, send)
        except asyncio.CancelledError:
            return


def _follow_response(run: Any, session_id: str | None = None) -> Response:
    """Return the run's journal as an SSE response.

    The response is a *reader*. When the browser goes away the generator is
    closed and nothing else happens - the run keeps going, and a later
    request replays the journal from the start.

    :param run: The durable run to read (the record replayed).
    :param session_id: Session the run belongs to, echoed as a header. A
        client that sent no id had one minted for it, and this is how it
        learns which conversation it is now in - without it, Stop and
        follow would address nothing until a reload.
    :return: StreamingResponse in the Vercel AI SSE protocol.
    """
    headers = {
        # SSE must not be buffered by a proxy: the browser sees chunks as the
        # run produces them, not after the run ends.
        "Cache-Control": "no-cache, no-transform",
        "X-Accel-Buffering": "no",
        "x-vercel-ai-ui-message-stream": "v1"}
    if session_id:
        headers["x-berg-session-id"] = session_id
    return _ShutdownQuietStreamingResponse(
        run.subscribe(), media_type="text/event-stream", headers=headers
    )


async def _steer_live_run(
    run: Any, session_id: str | None, text: str, root_dir: str
) -> bool:
    """Steer a running or parked run with the user's words.

    A steer sent while parked exists only in the run's memory until
    the next pass consumes it: switching sessions reloads the
    transcript from the durable record and the words vanish. Those
    steers are persisted into the record now; the boundary drain
    recognises them as already-recorded and does not prompt them
    twice (see ``live_run._steer_text``).

    Mid-run steers (run state "running") are also persisted so that
    a session switch or restart does not lose the user's words.

    :param run: The session's live run, or None.
    :param session_id: The session the words belong to, if known yet.
    :param text: The user's steering words.
    :param root_dir: Workspace root the session's store resolves under.
    :return: Whether the run took the words as a steer.
    """
    if run is None or run.state not in {"running", "waiting"}:
        return False
    if not run.steer(text):
        return False
    if session_id:
        await _persist_steer(run, session_id, text, root_dir)
    return True


async def _persist_steer(
    run: Any, session_id: str, text: str, root_dir: str
) -> None:
    """Write a run's steer into its conversation record now.

    The steer joins the run's conversation and the record is saved, so
    a session switch (which reloads the transcript from the record)
    keeps the user's words. The text is also remembered on the run so
    the boundary drain does not prompt it a second time.

    Called for both parked (waiting) and running runs.

    :param run: The live run (parked or running).
    :param session_id: The session whose record takes the message.
    :param text: The user's steering words.
    :param root_dir: Workspace root the session's store resolves under.
    """
    conversation = getattr(run, "conversation", None)
    logger.info(
        "steer persist: conversation={} session={}",
        conversation is not None,
        session_id,
    )
    if conversation is None:
        return
    try:
        from pydantic_ai.messages import ModelRequest, UserPromptPart

        steer_message = ModelRequest(parts=[UserPromptPart(content=text)])
        conversation.messages.append(steer_message)
        from berg_agents.durable_management import (
            conversation_store,
            transcripts,
        )
        from berg_agents.durable_management.projects import resolve_project

        store = conversation_store.get_store(root_dir)
        # Persist the messages (including the new steer) to the history chain.
        # save_conversation_state only carries usage/deferred_tool_requests;
        # record_turn writes the message list to the store.
        await conversation_store.record_turn(
            store, session_id, conversation.messages
        )
        # The JSONL transcript is the other half of what a restore
        # reads, and it only ever received what a pass wrote: the steer
        # joins it here too, so the record and the transcript cannot
        # diverge by construction. append_new_messages dedupes on the
        # stable signature, so a repeated steer text is written once.
        transcripts.append_new_messages(
            session_id, resolve_project(root_dir), [steer_message]
        )
        await store.save_conversation_state(session_id, conversation)
        run._persisted_steers.append(text)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("steer persistence skipped: {}", exc)


def _take_answers(run: LiveRun, calls: dict[str, dict[str, Any]]) -> None:
    """Take a waiting run's answers, refusing a blocked approval.

    A delegation call whose peer the records cannot produce would
    re-execute the delegation on approval: refuse with the reason
    instead. A denial of the same call is not blocked — it ends the call
    without running it.

    The client answers one card at a time and re-sends the answers it has
    so far, so the run waits for the LAST card: a partial batch must not
    resume the pass and deny the calls still on screen.
    """
    blocked = run.blocked_approval(calls)
    if blocked is not None:
        raise ResumeBlockedError(blocked)
    run.answer(calls)


async def _answer_parked(
    sessions: SessionManager,
    *,
    session_id: str | None,
    run: LiveRun | None,
    deferred: DeferredToolResults,
    agent: str,
    model_id: str,
    build_agent: Any,
) -> tuple[Any, str | None]:
    """Take an answer for a parked run - live, held by a parent, or rebuilt.

    An answer arriving at a peer's own session has no live run to give
    it to there: the peer's run is owned by its delegation. When the
    parent's live run still holds the peer parked, the answer belongs to
    it - it resumes the peer through the delegation, so the peer's gated
    call executes and the parent's delegation resolves with it.
    Otherwise the run is rebuilt from the record (a restart left the
    park behind), or the answer is stale.

    :param sessions: Session manager (active selection + workspace root).
    :param session_id: The session the answer names.
    :param run: The session's live run, when it has one.
    :param deferred: The parsed answers.
    :param agent: Registry name for the resumed run.
    :param model_id: Model the resumed run continues on.
    :param build_agent: Builds the agent for a turn.
    :return: The run to follow and ``None``.
    :raises StaleAnswerError: When nothing is parked to answer.
    :raises ResumeBlockedError: When an answer approves a delegation whose
        peer neither the handles nor the records can produce.
    """
    if run is None:
        # The peer's run is owned by its delegation, so there is no live
        # run under the peer's own id to take the answer here. The
        # parent's run holds the parked peer and resumes it through the
        # delegation; that is where the answer belongs while it lives.
        holder = holder_of(session_id)
        if holder is not None:
            _take_answers(holder, _answers_from_deferred(deferred))
            return holder, None
    if run is None or run.state != "waiting":
        # No live run: the process restarted while this turn was
        # parked, or another process owns it. The conversation's own
        # record carries the calls it is waiting on, so the answer
        # resumes a run from there rather than being told the run
        # died — which is what a restart used to do to a card.
        resumed = await _resume_parked_turn(
            sessions,
            session_id=session_id,
            deferred=deferred,
            agent=agent,
            model_id=model_id,
            build_agent=build_agent,
        )
        if resumed is not None:
            return resumed
        # Nothing is parked to answer: say so plainly instead of
        # failing the request, so the client can expire the card.
        raise StaleAnswerError("the run this answer belongs to has ended")
    calls = _answers_from_deferred(deferred)
    _take_answers(run, calls)
    return run, None


async def _durable_step(
    sessions: SessionManager,
    *,
    session_id: str | None,
    body: bytes,
    agent: str,
    model_id: str,
    build_agent: Any,
) -> tuple[Any, str | None]:
    """Advance the session's live run: answer, steer, or start.

    Three request shapes share this one path:

    * approval answers - the decisions the parked run resumes with, one
      per card the body carries;
    * text while a run is live - steering, queued for the next pass;
    * text with no run to join - a fresh turn in this process.

    :param sessions: Session manager (active selection + workspace root).
    :param session_id: The session's id, or ``None`` for a fresh chat.
    :param body: Raw request body (Vercel AI protocol).
    :param agent: Registry name of the selected agent, or "" for the
        default chat agent.
    :param model_id: Model override for this turn.
    :param build_agent: Builds the agent for a turn, bound to the session.
    :return: The run to follow and the minted session id when this step
        started a fresh one, else ``None``.
    :raises StaleAnswerError: When the body answers a run that is no longer
        parked, or carries nothing to send.
    :raises ResumeBlockedError: When an answer approves a delegation whose
        peer neither the handles nor the records can produce.
    """
    deferred = _deferred_from_body(body)
    run = live_run_for(session_id)

    if deferred is not None:
        return await _answer_parked(
            sessions,
            session_id=session_id,
            run=run,
            deferred=deferred,
            agent=agent,
            model_id=model_id,
            build_agent=build_agent,
        )

    text = _latest_user_text(body)
    if not text:
        if run is not None and run.state in {"running", "waiting"}:
            # No text, no answers: follow the run that is already going.
            return run, None
        raise StaleAnswerError("nothing to send")

    if await _steer_live_run(
        run, session_id, text, str(sessions._harness_root_dir())
    ):
        return run, None

    if session_id:
        # A peer whose delegation is still running owns its conversation; a
        # new turn in the same session would race it for the record, so the
        # message is refused until the delegation finishes. The user can
        # talk to the peer from then on, and the peer keeps its own history.
        _refuse_busy_peer(session_id)

    # A turn, on the session the client already names. The id it holds is
    # the conversation it is in — a session the server minted for a new
    # chat and the client adopted — so the turn belongs THERE. Minting a
    # fresh id here left every message in its own empty session, which is
    # what filled the history panel with duplicates and left the real
    # conversation with nothing to restore.
    from berg_agents.durable_management import conversation_store

    root_dir = str(sessions._harness_root_dir())
    store = conversation_store.get_store(root_dir)
    workspace = conversation_store.project_name(root_dir)
    if session_id is None:
        session_id = conversation_store.mint_session_id(workspace)
        minted = session_id
    else:
        minted = None
    # Record the choice this turn starts with, so the session carries it
    # from here on: opening it again runs what it ran. A session the
    # server already minted is read rather than re-created, so its title
    # and its recorded model survive the turn.
    try:
        view = await store.get(conversation_id=session_id)
        saved = view.summary
    except LookupError:
        saved = await conversation_store.ensure_session(
            store, session_id, workspace=workspace, model=model_id
        )
    run = register_live_run(LiveRun(session_id))
    run.root_dir = root_dir
    # Continue the session's own conversation when it has one: its usage
    # and the calls it is parked on travel with it, which is what makes a
    # turn restart-resumable rather than a fresh message list.
    try:
        run.conversation = await store.conversation(session_id)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("conversation load skipped: {}", exc)
    await _restore_peer_snapshot(session_id, store, saved, run)
    if run.conversation is not None:
        # A turn interrupted mid-tool-loop leaves calls with no answer,
        # and pydantic-ai refuses every later prompt until they are
        # closed out. The transcript is the append-only copy of what DID
        # return, so it is where the recorded results are recovered from;
        # calls with no recorded result are closed with a note saying so
        # rather than a fabricated success (see
        # ``close_unprocessed_tool_calls``).
        try:
            from berg_agents.ui.live_run import close_unprocessed_tool_calls

            recovered = _recorded_tool_returns(session_id, root_dir)
            unverified = close_unprocessed_tool_calls(
                run.conversation, recovered
            )
            if unverified:
                # The closing-out is part of the turn's own history, so it
                # is persisted before the pass runs: without this the same
                # calls are closed again on every send.
                await store.save_conversation_state(
                    session_id, run.conversation
                )
                # And the gap is stated to the model in the OPERATOR's
                # words, not left as prose in a tool return. Observed
                # failure: 25 calls closed, 3 with no recorded result, and
                # the next pass reported the work finished without
                # re-running anything - the 22 real results outvoted the 3
                # notes. A directive attached to the turn's own prompt is
                # read differently from a tool result it can rationalise.
                verification_note = (
                    "[berg] The previous turn in this session was interrupted "
                    "before it finished. These tool calls returned NO result "
                    "and were never verified: "
                    f"{'; '.join(unverified)}. "
                    "Their effects are UNKNOWN - do not assume they succeeded "
                    "and do not report any work they stood for as done. "
                    "Re-run them (or the work they stood for) and confirm the "
                    "outcome before answering."
                )
                # The note travels as its OWN message, in the
                # operator's voice. Joined onto the user's prompt it
                # shipped as one user message - the transcript read as
                # the user having said it, and the model answered a
                # person rather than its operator. A system prompt part
                # is both: the UI renders it as a System message and the
                # model reads it in the application's voice.
                from pydantic_ai.messages import ModelRequest, SystemPromptPart

                run.conversation.messages.append(
                    ModelRequest(
                        parts=[SystemPromptPart(content=verification_note)]
                    )
                )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
            logger.warning("tool-call close-out skipped: {}", exc)
    # The user's message reaches the record at send, before the pass
    # runs: a pass that dies mid-stream (or the backend dying with it)
    # would otherwise leave it only in the browser — ``_persist`` runs
    # at pass end and ``_persist_failure`` only on a handled failure.
    # The pass builds its own copy of the prompt when it starts, and
    # that copy is never equal to this one (its own timestamp): the
    # record's chain rebuilds from the first divergence, so the later
    # full-pass write replaces this message with the pass's copy and it
    # lands once. The write goes to the record's chain, not to
    # ``run.conversation.messages``: the pass must not see the message
    # twice. The transcript is left to the pass-end write, which
    # carries the pass's copy. Failure-isolated like every other store
    # write — a store hiccup must not end the turn that is about to run.
    from pydantic_ai.messages import ModelRequest, UserPromptPart

    user_message = ModelRequest(parts=[UserPromptPart(content=text)])
    base = (
        list(run.conversation.messages) if run.conversation is not None else []
    )
    try:
        await conversation_store.record_turn(
            store, session_id, [*base, user_message]
        )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("send-time message persist skipped: {}", exc)
    # The session's own choice is recorded here, at the turn that made it:
    # its agent and the model each agent in the tree runs on. The map is
    # what a resume restores, so a session reopened later runs what it ran.
    await store.select(
        source=saved,
        agent=agent,
        agent_models={
            **sessions.agent_models,
            DEFAULT_AGENT: model_id or sessions.agent_model(DEFAULT_AGENT)},
    )
    # root_dir, explicitly. Without it `_assemble` falls back to "." and the
    # run's LocalWorkspace pins the server process's cwd, which agrees with
    # `settings.root_dir` only because the server is started from the project
    # root - a cwd accident, not a rule. The gated rebuild at line 1415 passes
    # it; these two must too, or the same turn pins its workspace differently
    # on its first pass and its second.
    agent_obj = await build_agent(
        session_id=session_id, agent=agent, model_id=model_id, root_dir=root_dir
    )
    run.deps = await _turn_deps(sessions, session_id, model_id)
    run.start(
        agent=agent_obj,
        prompt=text,
        model_id=model_id,
        agent_name=agent or DEFAULT_AGENT,
    )
    return run, minted


def configured_default_model() -> str:
    """The configured default model, from ``bergagents.jsonc``.

    The config is the authority on what a session runs when the user has
    configured nothing for it. The process-global "active" row is NOT:
    it holds whatever the newest WebUI pick wrote, so reading it as the
    default made one session's choice the default for every fresh
    session - a paid model included.

    One rule, shared with ``server.py``'s boot default: both call
    ``resolve_default_model``, so the app cannot boot on one model while
    a fresh turn lands on another. The configured model wins when it is
    declared (it may live under another provider block, and the provider
    follows the model); otherwise the first model under the acting
    provider is used, with a warning naming what was wrong with the
    configured default.

    :return: The model id, or "" when the acting provider declares no
        model at all.
    """
    from berg_agents.providers.registry import resolve_default_model

    return resolve_default_model()["model"]


async def _recorded_model(sessions: Any, request: Any) -> str:
    """The model THIS session already runs on, or "" when it has none.

    The session's own record is the bound a resumed conversation is
    promised: opening it runs what it ran. Reading it here - before any
    global row is consulted - is what makes that true, because the
    global row is only the default a FRESH chat starts from.

    :param sessions: Session manager (workspace root).
    :param request: The streaming request, whose body names the session.
    :return: The recorded model, or "" for a session that has none.
    """
    try:
        body = await request.json()
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - no body, no record
        return ""
    raw = body.get("sessionId") if isinstance(body, dict) else None
    if not isinstance(raw, str) or not raw.strip():
        return ""
    try:
        from berg_agents.durable_management import conversation_store

        root_dir = str(sessions._harness_root_dir())
        store = conversation_store.get_store(root_dir)
        view = await store.get(conversation_id=raw.strip())
        return str(getattr(view.summary, "model", "") or "")
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - unreadable record
        # A missing or unreadable record is the fresh-session case: the
        # caller falls back on configuration, which is the right answer.
        return ""


def _answers_from_deferred(deferred: Any) -> dict[str, dict[str, Any]]:
    """The body's answers, per call id, for both kinds of parked call.

    An approval answers with a decision; a question answers with its
    rendered result. Both are already parsed by the adapter — this only
    re-keys them into the shape the live run takes, and marks the kind so
    the resume knows which half of ``DeferredToolResults`` each belongs in.

    :param deferred: The parsed ``DeferredToolResults``.
    :return: ``{tool_call_id: {"kind", ...}}`` — ``kind`` is ``"approval"``
        (with ``approved``/``reason``) or ``"answer"`` (with ``result``).
    """
    from pydantic_ai.tools import ToolDenied

    calls: dict[str, dict[str, Any]] = {}
    for call_id, decision in (
        getattr(deferred, "approvals", None) or {}
    ).items():
        denied = isinstance(decision, ToolDenied)
        calls[str(call_id)] = {
            "kind": "approval",
            "approved": not denied,
            "reason": getattr(decision, "message", None) if denied else None}
    for call_id, result in (getattr(deferred, "calls", None) or {}).items():
        calls[str(call_id)] = {"kind": "answer", "result": result}
    return calls


def _latest_user_text(body: bytes) -> str:
    """Return the newest user text this request sends, or '' when it sends none."""
    content = _latest_user_content(body)
    if not content:
        return ""
    if isinstance(content, str):
        # A single-text message arrives as a plain string.
        return content
    return "".join(
        part.get("text", "")
        for part in content
        if isinstance(part, dict) and part.get("type") == "text"
    )


def _latest_user_content(body: bytes) -> str | list[dict[str, Any]] | None:
    """Return the user message this request is *sending*, if any.

    A message typed while the agent works is **steering**, and the client
    sends its whole message list with it: the newest message in the list is
    then the assistant turn that is still growing, and the steering text sits
    one user message back. The message being sent is therefore the newest
    user message **not already answered by an assistant turn**: the last
    user message when the list ends on a user turn, otherwise the last user
    message that follows the last assistant turn.

    :param body: Raw request body (Vercel AI protocol).
    :return: Plain string for the usual single-text message, a list of
        content parts when the message carries more than text, or ``None``
        when the body sends no new user message (an approval-only resume, or
        a steer in a run whose model has not answered anything since).
    """
    try:
        import json

        data = json.loads(body)
    except Exception:
        return None
    messages = data.get("messages") if isinstance(data, dict) else None
    if not isinstance(messages, list) or not messages:
        return None
    if isinstance(messages[-1], dict) and messages[-1].get("role") == "user":
        # The list ends on the user's turn: that message is what is sent.
        newest = messages[-1]
    else:
        # The list ends on an assistant turn still in progress: the text
        # being sent is the newest user message before it - the last one
        # the assistant has not answered, i.e. a steering message.
        newest = None
        assistant_at = next(
            (
                index
                for index in range(len(messages) - 1, -1, -1)
                if isinstance(messages[index], dict)
                and messages[index].get("role") == "assistant"
            ),
            None,
        )
        if assistant_at is not None:
            newest = next(
                (
                    message
                    for message in reversed(messages[:assistant_at])
                    if isinstance(message, dict)
                    and message.get("role") == "user"
                ),
                None,
            )
    if not isinstance(newest, dict):
        return None
    parts = newest.get("parts")
    if not isinstance(parts, list):
        return None
    texts = [
        p.get("text", "")
        for p in parts
        if isinstance(p, dict) and p.get("type") == "text"
    ]
    return texts[0] if len(parts) == 1 and texts else parts


def _heal_conversation(conversation: Any) -> None:
    """Close dangling tool calls in a session conversation before a new turn.

    A run that ends between a tool call and its result leaves the history
    with an unanswered call. pydantic-ai refuses a new prompt on that
    history ("unprocessed tool calls"), and because the refusal happens
    before inference the turn produces no output at all - the browser sees
    a run that spins and dies silently. Repairing is deterministic and
    idempotent, so a healthy conversation passes through untouched.

    :param conversation: The session's conversation, mutated in place when
        a repair was needed.
    """
    try:
        history = list(conversation.messages)
    except Exception as exc:
        logger.warning("conversation repair skipped: {}", exc)
        return
    if not history:
        return
    try:
        repaired = repair_messages(history)
    except Exception as exc:
        logger.warning("conversation repair failed: {}", exc)
        return
    if repaired == history:
        return
    conversation.messages[:] = repaired
    logger.warning(
        "Repaired session history: closed {} dangling tool call part(s)",
        sum(len(m.parts) for m in repaired)
        - sum(len(m.parts) for m in history),
    )


def _history_from_body(body: bytes, announce: bool = False) -> list[Any] | None:
    """Load the model history a resume continues from, out of the request body.

    The paused tool call lives in the client's message list - the model's own
    history only holds what it already saw - so a resume is built from the
    body, the same way the adapter's own dispatch built it.

    The final response is deliberately left unrepaired: its tool calls are the
    pending approvals this request is about to answer. ``repair_messages``
    would synthesize a result for them, and the approval payload then collides
    with it ("already executed and its result cannot be overridden").

    :param body: Raw request body (Vercel AI protocol).
    :param announce: Log a line when the history needed repair.
    :return: The model messages, or ``None`` when the body cannot be read.
    """
    try:
        adapter = BergVercelAIAdapter.build_run_input(body)
        messages = BergVercelAIAdapter.load_messages(adapter.messages)
    except Exception as exc:
        logger.warning("resume history skipped: {}", exc)
        return None
    if not messages:
        return messages
    try:
        repaired = repair_messages(messages, repair_last_response=False)
    except Exception as exc:
        logger.warning("resume history repair failed: {}", exc)
        return messages
    if announce and repaired != messages:
        logger.warning("Repaired resume history from the request body")
    return repaired


def _has_pending_tool_call(body: bytes) -> bool:
    """Whether the request's final response still has an unanswered tool call.

    pydantic-ai only accepts deferred results against an unprocessed call. A
    client that resends an already-applied approval is answered here instead
    of failing the whole request.

    :param body: Raw request body (Vercel AI protocol).
    :return: ``True`` when at least one tool call still awaits a result.
    """
    try:
        adapter = BergVercelAIAdapter.build_run_input(body)
        messages = BergVercelAIAdapter.load_messages(adapter.messages)
    except Exception:
        # Unreadable body: let the run decide, its error is the honest one.
        return True
    for message in reversed(messages):
        for part in getattr(message, "parts", ()):
            if isinstance(part, ToolCallPart):
                return True
    return False


def _strip_answered_question_returns(
    messages: list[Any], answered_call_ids: set[str]
) -> list[Any]:
    """Remove the client's copies of answered ``ask_user_question`` results.

    The client answers a deferred question by writing the canonical answer
    payload into the part's output (the AI SDK's ``addToolOutput``), so the
    resume history already carries a ``ToolReturnPart`` for that call - the
    raw payload rather than the rendered result. pydantic-ai refuses a
    deferred result for a call the history already answers ("already
    executed and its result cannot be overridden"), and the deferred result
    is the authoritative one: validated against the question that was
    asked, rendered by the harness, recorded by the framework. The client's
    echo is dropped here; only the answered call ids are touched.

    :param messages: History loaded from the resume body.
    :param answered_call_ids: Call ids the deferred batch answers.
    :return: New history list with those echoes removed.
    """
    stripped: list[Any] = []
    for message in messages:
        parts = getattr(message, "parts", None)
        if isinstance(message, ModelRequest) and isinstance(parts, list):
            kept = [
                part
                for part in parts
                if not (
                    isinstance(part, ToolReturnPart)
                    and part.tool_call_id in answered_call_ids
                    and part.tool_name == ASK_USER_TOOL_NAME
                )
            ]
            if len(kept) != len(parts):
                # dataclasses.replace: ModelRequest is a dataclass, and the
                # list is rebuilt rather than mutated - the caller's history
                # stays untouched either way.
                stripped.append(replace(message, parts=kept))
                continue
        stripped.append(message)
    return stripped


def _deferred_from_body(body: bytes) -> DeferredToolResults | None:
    """Build the resume payload from a request's answered deferred calls.

    Uses the adapter's own parsing so approval semantics (edited args,
    denial reasons) and question answer semantics (validated results)
    stay in one place. The agent is never run from here:
    only the answered parts are read.

    The batch is passed through whole: pydantic-ai requires results for every
    pending call, so filtering individual ids produces a partial batch it
    rejects outright.

    :param body: Raw request body (Vercel AI protocol).
    :return: Deferred results, or ``None`` when the body carries no answers.
    """
    try:
        adapter = BergVercelAIAdapter.build_run_input(body)
        return BergVercelAIAdapter.deferred_tool_results_from(adapter)
    except Exception as exc:
        logger.warning("deferred parse skipped: {}", exc)
        return None


async def _busy_peer_detail(request: Request) -> str | None:
    """The refusal reason when this request targets a peer mid-delegation.

    A peer whose delegation is still running owns its conversation; a new
    turn would race the delegated run for the same record and tool state.
    Answered before any adoption happens, so a refused send changes
    nothing about the session at all.

    An approval or question answer is not a new turn: it resumes the
    peer's parked call through the parent's run, so it passes the gate
    and reaches the routing in ``_durable_step``. A new message carries
    no answered part and is still refused.

    :param request: The inbound chat request.
    :return: The refusal detail, or ``None`` when the target is free.
    """
    try:
        raw = await request.body()
        body = await request.json()
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - an unreadable body falls through to the normal path
        return None
    session = body.get("sessionId") if isinstance(body, dict) else None
    if not isinstance(session, str) or not session.strip():
        return None
    if _deferred_from_body(raw) is not None:
        # The body carries decisions for parked calls: an answer, not a
        # new turn, so it must reach _durable_step to be routed.
        return None
    from berg_agents.coordination.subagents import busy_delegation

    busy = busy_delegation(session.strip())
    if busy is None:
        return None
    return _busy_peer_message(busy)


def _busy_peer_message(busy: Any) -> str:
    """The refusal text shown when a peer is mid-delegation."""
    description = str(getattr(busy, "description", "") or "")[:80]
    detail = f" ({description})" if description else ""
    return (
        f"This peer is still working on its delegated task{detail}. "
        "Wait for it to finish, then send your message."
    )


def _refuse_busy_peer(session_id: str) -> None:
    """Refuse a send whose target is a peer mid-delegation.

    A peer whose delegation is still running owns its conversation; a new
    turn in the same session would race it for the record, so the send is
    refused until the delegation finishes. The user can talk to the peer
    from then on, and the peer keeps its own history.

    :param session_id: The session the send is addressed to.
    :raises StaleAnswerError: When a delegated run still holds it.
    """
    if not session_id:
        return
    from berg_agents.coordination.subagents import busy_delegation

    busy = busy_delegation(session_id)
    if busy is None:
        return
    raise StaleAnswerError(_busy_peer_message(busy))


async def _restore_peer_snapshot(
    session_id: str | None, store: Any, saved: Any, run: Any
) -> None:
    """Fill an empty conversation from the peer's step-persistence snapshot.

    A record that predates the peer writing its own session is empty here;
    the snapshots the peer's run left behind still hold its turns. Writing
    them into the record means this turn continues the peer's real history
    rather than an empty one, and later reads see them too. Does nothing
    when the run already carries a conversation.
    """
    if run.conversation is not None and getattr(
        run.conversation, "messages", None
    ):
        return
    try:
        from berg_agents.coordination.peer_sessions import snapshot_backfill

        if await snapshot_backfill(store, saved):
            run.conversation = await store.conversation(session_id)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a turn must not die over a repair
        logger.warning("snapshot backfill skipped: {}", exc)


def _live_set_response(sessions: SessionManager) -> Response:
    """SSE response streaming the set of sessions with a live run.

    The full payload goes out on connect, on every change, and on a short
    tick, so a reconnecting client resyncs with no cursor to track and a
    park that appears without a live run (one that survived a restart)
    still reaches the sidebar within seconds. Each frame is
    ``{"live": [ids], "waiting": [ids]}``. The stream never ends on its
    own: it ends only when the browser closes it or the server begins
    shutdown (``live_run.sse_shutdown``), so a tab holds one connection
    for its lifetime instead of reconnecting every 30 seconds.
    """
    import json

    from berg_agents.ui import live_run as live_run_module

    root_dir = str(sessions._harness_root_dir())

    async def stream() -> Any:
        queue = live_run_module.subscribe_live()
        try:
            yield "retry: 2000\n\n"
            while not live_run_module.stream_shutdown_requested():
                # A wake is a hint, not the data: the frame is built
                # fresh each tick so the waiting half can never lag the
                # live half.
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(queue.get(), timeout=1.0)
                if live_run_module.stream_shutdown_requested():
                    return
                frame = await live_run_module.live_frame(root_dir)
                yield f"data: {json.dumps(frame)}\n\n"
        except asyncio.CancelledError:
            # Shutdown cancels before the flag above is set (see
            # LiveRun.events_stream); a reconnecting client resyncs
            # from the next frame, so ending here is safe and silent.
            return
        finally:
            live_run_module.unsubscribe_live(queue)

    return _ShutdownQuietStreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no"},
    )


async def _track_chat_session(
    request: Request,
    sessions: SessionManager,
    model_id: str,
    *,
    mint: bool = True,
) -> tuple[str | None, Any]:
    """Track the server-side session for a chat turn.

    With ``mint=False`` a client that sent no id gets none back: a durable
    session's id is its task id, which does not exist until its run does.
    The run's id is adopted through :func:`_adopt_session` the moment it
    is minted.

    Failure-isolated: sessions must never break chat. When the client
    sent an id and tracking fails partway (a transient store hiccup), the
    turn still runs in THAT session with no record context — never in a
    freshly minted one. Silently relocating the message would strand it
    where the user is not looking.
    """
    session_id: str | None = None
    conversation: Any = None
    try:
        from berg_agents.durable_management import conversation_store

        body = await request.json()
        raw_session = body.get("sessionId") if isinstance(body, dict) else None
        if raw_session is None and not mint:
            return None, None
        root_dir = sessions._harness_root_dir()
        # Mint against the resolved project so a new id names it; an id the
        # client already holds (including a legacy bare uuid) passes through.
        session_id = conversation_store.coerce_session_id(
            raw_session, resolve_project(root_dir).id
        )
        await _adopt_session(request, sessions, session_id, model_id)
        # The record carries the running usage and deferred requests, so
        # the session's state comes back from the same store as its
        # messages — no second table to drift from the first.
        conversation = await (
            conversation_store.get_store(root_dir)
        ).conversation(session_id)
    except Exception as exc:
        logger.warning("Session tracking skipped: {}", exc, exc_info=True)
        # A failure must never silently mint a different session: the
        # message belongs to the session the client named, even if this
        # pass cannot read it back. The turn proceeds there (and any
        # downstream failure is visible in that session) instead of
        # appearing to work from a session the user is not looking at.
        return session_id, None
    return session_id, conversation


async def _adopt_session(
    request: Request, sessions: SessionManager, session_id: str, model_id: str
) -> None:
    """Adopt a known session id: its records, its title, as the active one.

    One path for both kinds of id — one the client already holds and one a
    durable run just minted as its task id — so a forked or switched-to
    session is indistinguishable from a resumed one.

    Failure-isolated: a session store problem must never break the turn.
    """
    try:
        from berg_agents.durable_management import conversation_store

        body = await request.json()
        root_dir = sessions._harness_root_dir()
        store = conversation_store.get_store(root_dir)
        # Resolved once and bound to both writes: the session record and
        # its transcript header must name the same model, and resolving
        # twice invites the two halves to disagree.
        default_model = model_id or configured_default_model()
        await conversation_store.ensure_session(
            store,
            session_id,
            workspace=conversation_store.project_name(root_dir),
            subtitle=conversation_store.first_user_text(
                body.get("messages") if isinstance(body, dict) else None
            ),
            model=default_model,
        )
        conversation_store.set_active_session(root_dir, session_id)
        # Durable append-only transcript: create the project record and
        # the session header line (idempotent — created_at is never
        # rewritten, so it survives restarts and renames).
        ensure_transcript(
            session_id, resolve_project(root_dir), model=default_model
        )
        # Refine the generated title with the intent once the first user
        # text is in hand: the session is created before any message
        # exists, so `#N · date` is all it can carry at that point. The
        # id never changes — a session resumed days later keeps it, and
        # a title the user renamed is left alone.
        raw_messages = body.get("messages") if isinstance(body, dict) else None
        await conversation_store.refine_session_title(
            store,
            session_id,
            conversation_store.first_user_text(raw_messages),
            conversation_store.project_name(root_dir),
        )
        await _restore_session_selection(sessions, session_id)
    except Exception as exc:
        logger.warning("Session adoption skipped: {}", exc, exc_info=True)


def _is_guard_pause(call: Any) -> bool:
    """Whether a parked call is a runaway-guard pause, not a decision.

    The guard parks a run and asks the user to step in; it records that
    origin on the call. It is not a decision the user made, so an answer
    cannot resume it, and treating it as one is what handed a fresh run
    approvals for calls that were never decided.

    :param call: A parked ``ToolCallPart``.
    :return: True when the call was parked by the runaway guard.
    """
    origin = (getattr(call, "metadata", None) or {}).get("origin")
    return isinstance(origin, str) and origin.startswith(
        "berg-agents.runaway-guard"
    )


def _approval_results(
    calls: dict[str, dict[str, Any]], origins: dict[str, str] | None = None
) -> dict[str, Any]:
    """The answer set as ``DeferredToolResults.approvals``.

    :param calls: ``{tool_call_id: {"kind", "approved", "reason", ...}}``
        from the request body.
    :param origins: ``{tool_call_id: origin}`` for the parked calls, so a
        declined guard pause is not reported to the model as a rejection.
    :return: The approval half, keyed by call id, for a resume.
    """
    from pydantic_ai.tools import ToolApproved, ToolDenied

    out: dict[str, Any] = {}
    for call_id, answer in calls.items():
        if answer.get("kind") == "answer":
            continue
        reason = answer.get("reason")
        if answer.get("approved"):
            out[call_id] = ToolApproved()
        elif reason:
            out[call_id] = ToolDenied(message=str(reason))
        elif str((origins or {}).get(call_id) or "").startswith(
            "berg-agents.runaway-guard"
        ):
            out[call_id] = ToolDenied(
                message=(
                    "The runaway guard paused this call; the user declined "
                    "to continue it unattended."
                )
            )
        else:
            out[call_id] = ToolDenied(message="The user declined this call.")
    return out


async def _parked_or_stopped_status(
    session_id: str, root_dir: str
) -> dict[str, Any] | None:
    """The durable half of the status answer, before the settled one.

    A conversation parked on deferred calls that no process holds any
    more reports waiting with its parked calls; one whose park an earlier
    process cleared by way of a Stop reports the cancelled outcome a
    live stop leaves. ``None`` when the record has neither.

    :param session_id: The session to report on.
    :param root_dir: Workspace root, for the conversation store.
    :return: The durable status, or ``None`` to fall through.
    """
    parked = await durable_pending_status(session_id, root_dir)
    if parked is not None:
        return parked
    # A recorded stop reads as the cancelled outcome a live stop leaves
    # behind; it can only coexist with an in-process settled outcome in a
    # window this same turn is about to overwrite, so durable first is
    # indistinguishable in practice.
    return await durable_stop_status(session_id, root_dir)


async def _stop_durable_park(session_id: str, root_dir: str) -> bool:
    """Clear a durable park for the session; True when one was cleared.

    The durable half of the Stop button: a park the record still carries
    — typically one that outlived its process — is cleared so a reload
    reports the stop instead of the decision. Failures are logged and
    reported as "not stopped" rather than raised: a stop must not 500.

    :param session_id: The session to stop.
    :param root_dir: Workspace root, for the conversation store.
    :return: Whether a park was cleared.
    """
    try:
        from berg_agents.durable_management import conversation_store

        store = conversation_store.get_store(root_dir)
        cleared = await store.stop_parked(session_id, "stopped by user")
        return cleared is not None
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a stop must not 500
        logger.warning("durable stop for {} skipped: {}", session_id, exc)
        return False


async def _stop_requested_run(
    session_id: str | None, root_dir: str
) -> dict[str, Any]:
    """Stop whatever holds the session, report whether anything did.

    The live half cancels the run this process holds; the durable half
    clears a park the record still carries, so a restart does not bring
    the parked cards back as a stopped session's leftovers.

    :param session_id: The session to stop, or ``None`` for a malformed
        request.
    :param root_dir: Workspace root, for the conversation store.
    :return: ``{"stopped": bool}`` — False when there was nothing to
        stop, which is not an error.
    """
    if not session_id:
        return {"stopped": False}
    run = live_run_for(session_id)
    stopped = False
    if run is not None and run.state in {"running", "waiting"}:
        run.cancel("stopped by user")
        stopped = True
    durable = await _stop_durable_park(session_id, root_dir)
    return {"stopped": stopped or durable}


# One resume per session at a time. The client re-sends an approval
# answer while the first POST is still in flight, and both would
# otherwise rebuild the park from the record and spawn the delegation
# twice — the doubled peers and duplicated work that showed up on a
# restart-then-approve. The lock is held only around the check and the
# rebuild-and-register, not the pass itself.
_resume_locks: dict[str, asyncio.Lock] = {}


def _resume_lock(session_id: str) -> asyncio.Lock:
    """The resume lock for one session, created on first use."""
    lock = _resume_locks.get(session_id)
    if lock is None:
        lock = _resume_locks[session_id] = asyncio.Lock()
    return lock


async def _resume_parked_turn(
    sessions: SessionManager,
    *,
    session_id: str | None,
    deferred: Any,
    agent: str,
    model_id: str,
    build_agent: Any,
    answers: dict[str, dict[str, Any]] | None = None,
) -> tuple[Any, str | None] | None:
    """Resume a turn this process no longer holds (single-flight).

    A run parked on a card survives a restart in one place: the
    conversation's record, which carries the calls it is waiting on. An
    answer that arrives with no live run to give it to starts a run from
    that conversation and hands it the decisions — the same shape a live
    run takes, from the durable half.

    Concurrent answers for the same park share one rebuild: the second
    caller finds the run the first one registered and follows it,
    instead of driving the resume a second time.

    :param sessions: Session manager (active selection + workspace root).
    :param session_id: The session the answer names.
    :param deferred: The parsed answers.
    :param agent: Registry name for the resumed run.
    :param model_id: Model the resumed run continues on.
    :param build_agent: Builds the agent for a turn.
    :return: The run to follow and ``None``, or ``None`` when nothing is
        recorded as parked — which is the caller's signal to 409.
    """
    if not session_id:
        return None
    async with _resume_lock(session_id):
        existing = live_run_for(session_id)
        if existing is not None:
            return existing, None
        return await _resume_parked_turn_locked(
            sessions,
            session_id=session_id,
            deferred=deferred,
            agent=agent,
            model_id=model_id,
            build_agent=build_agent,
            answers=answers,
        )


async def _resume_peer_session(
    sessions: SessionManager,
    store: Any,
    conversation: Any,
    parked: Any,
    session_id: str,
    root_dir: str,
    model_id: str,
    calls: dict[str, dict[str, Any]],
    pending_calls_func: Any,
) -> tuple[Any, str | None] | None:
    """Resume a parked peer session from its record.

    A peer session stores its own spec in the record's metadata and has
    no delegated peers. The parked calls are the peer's own gated calls.
    """
    # The record's metadata carries the peer's rebuild spec. A view that
    # cannot be read falls back the same way a missing record did.
    view = await store.record_view(session_id)
    metadata = view["metadata"] if view else {}
    spec = metadata.get("spec")
    spec = spec if isinstance(spec, dict) and spec else {"name": "peer"}
    # The session this peer was delegated from. The resume runs AS the peer,
    # so it cannot be inferred from the run's own id; the record names it,
    # and the manager holding the delegation handle is the fallback for a
    # record written before it did.
    from berg_agents.coordination.subagents import delegation_parent

    parent_session = str(metadata.get("parent_session") or "") or (
        delegation_parent(session_id)
    )

    # Get the peer's parked calls - these are the peer's own gated calls
    peer_pending = pending_calls_func(parked)
    parked_calls = list(parked.approvals) + list(parked.calls)
    if not set(peer_pending) <= set(calls):
        return None
    if any(_is_guard_pause(call) for call in parked_calls):
        try:
            from berg_agents.durable_management import guard_progress

            await guard_progress.reset(session_id)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged; the resume still proceeds
            logger.warning("guard reset on durable resume skipped: {}", exc)

    # Build the peer's agent from the session's spec
    try:
        from berg_agents.coordination.subagents import berg_agent_factory

        peer_agent = berg_agent_factory(
            spec,
            session_id=session_id,
            root_dir=root_dir,
            parent_session=parent_session,
        )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the answer fails visibly instead of dropping the card
        logger.warning("peer rebuild failed for {}: {}", session_id, exc)
        raise ResumeBlockedError(
            f"the delegated peer could not be rebuilt: {exc}"
        ) from exc

    approvals: dict[str, Any] = {}
    peer_calls: dict[str, Any] = {}
    for call_id, answer in calls.items():
        if answer.get("kind") == "answer":
            peer_calls[call_id] = ToolReturn(answer.get("result"))
            continue
        reason = answer.get("reason")
        if answer.get("approved"):
            approvals[call_id] = ToolApproved()
        elif reason:
            approvals[call_id] = ToolDenied(message=str(reason))
        else:
            approvals[call_id] = ToolDenied(message=_fallback_denial(answer))

    # Resume the peer's turn directly using resume_from_park
    # Pass the peer's parked calls as `rest` so that self.pending is populated correctly
    run = LiveRun(session_id)
    run.root_dir = root_dir
    run.conversation = conversation
    run.deps = await _turn_deps(sessions, session_id, model_id)
    # The delegation's handle is where the parent reads this peer's
    # status. Answering the park here resumes the peer outside that
    # delegation, so this run owns the outcome and settles the handle
    # when it ends - otherwise it stays DEFERRED with the answered calls.
    from berg_agents.coordination.subagents import parked_delegation_handle

    run.peer_handle = parked_delegation_handle(session_id)
    if not run.resume_from_park(
        agent=peer_agent,
        model_id=model_id,
        agent_name="peer",
        peers={},
        rest=peer_pending,  # Pass peer's parked calls as rest so self.pending is populated
        predelivered={},
        answers=calls,
    ):
        return None
    register_live_run(run)
    return run, None


async def _resume_parked_turn_locked(
    sessions: SessionManager,
    *,
    session_id: str | None,
    deferred: Any,
    agent: str,
    model_id: str,
    build_agent: Any,
    answers: dict[str, dict[str, Any]] | None = None,
) -> tuple[Any, str | None] | None:
    """Rebuild a parked run from its record; call under the resume lock.

    See :func:`_resume_parked_turn` for the contract; callers other than
    it must hold ``_resume_lock(session_id)``.

    Handles both parent sessions (with delegated peers) and peer sessions.
    A peer session is detected by the presence of a ``spec`` in the
    record's metadata — peer sessions store their own spec there.
    """
    if not session_id:
        return None
    from berg_agents.durable_management import conversation_store

    root_dir = str(sessions._harness_root_dir())
    store = conversation_store.get_store(root_dir)
    try:
        conversation = await store.conversation(session_id)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("parked turn load skipped: {}", exc)
        return None
    parked = getattr(conversation, "deferred_tool_requests", None)
    if parked is None:
        return None

    # Detect peer session: peer sessions store their own spec in metadata
    # and have a subtitle "peer of {parent}". They have no delegated peers.
    # The adapter exposes the record as a view, never the raw record.
    view = await store.record_view(session_id)
    is_peer_session = (
        view is not None and view["metadata"].get("spec") is not None
    )

    from berg_agents.ui.live_run import match_parked_peers, parked_peer_calls

    parent_pending = pending_calls(parked)
    if not parent_pending:
        return None
    calls = answers if answers is not None else _answers_from_deferred(deferred)

    if is_peer_session:
        return await _resume_peer_session(
            sessions,
            store,
            conversation,
            parked,
            session_id,
            root_dir,
            model_id,
            calls,
            pending_calls,
        )

    # Parent session: match peers and resume
    peer_records = await parked_peer_calls(session_id, root_dir)
    peers, _unmatched = match_parked_peers(parent_pending, peer_records)

    return await _resume_parent_session(
        sessions,
        store,
        conversation,
        parked,
        session_id,
        root_dir,
        model_id,
        agent,
        build_agent,
        calls,
        parent_pending,
        peers,
        peer_records,
        pending_calls,
    )


async def _resume_parent_session(
    sessions: SessionManager,
    store: Any,
    conversation: Any,
    parked: Any,
    session_id: str,
    root_dir: str,
    model_id: str,
    agent: str,
    build_agent: Any,
    calls: dict[str, dict[str, Any]],
    parent_pending: Any,
    peers: list[dict[str, Any]],
    peer_records: list[dict[str, Any]],
    pending_calls_func: Any,
) -> tuple[Any, str | None] | None:
    """Resume a parked parent session with delegated peers."""
    delegated = {pair["delegation_id"] for pair in peers}
    peer_call_ids = {cid for pair in peers for cid in pair["pending"]}
    required = (set(parent_pending) - delegated) | peer_call_ids

    parked_calls = list(parked.approvals) + list(parked.calls)
    if not required <= set(calls):
        return None
    if any(_is_guard_pause(call) for call in parked_calls):
        try:
            from berg_agents.durable_management import guard_progress

            await guard_progress.reset(session_id)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged; the resume still proceeds
            logger.warning("guard reset on durable resume skipped: {}", exc)

    from berg_agents.coordination.peer_sessions import final_message_text
    from berg_agents.coordination.subagents import (
        berg_agent_factory,
        parked_delegation_handle,
    )
    from pydantic_ai.tools import ToolReturn

    # A peer parked on its own calls is rebuilt from the record and
    # resumed first; a peer that already finished delivers its recorded
    # final message as the delegation's ToolReturn, so the parent never
    # re-executes the delegation.
    predelivered: dict[str, Any] = {}
    peer_map: dict[str, dict[str, Any]] = {}
    for pair in peers:
        delegation_id = pair["delegation_id"]
        if pair["finished"]:
            text = pair["final_text"]
            if not text:
                try:
                    peer_conv = await store.conversation(
                        pair["conversation_id"]
                    )
                    text = final_message_text(
                        list(getattr(peer_conv, "messages", None) or [])
                    )
                except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - degrade to the generic line
                    logger.info(
                        "peer final text unreadable for {}: {}",
                        pair["conversation_id"],
                        exc,
                    )
            predelivered[delegation_id] = ToolReturn(
                text or "The peer completed without a final message."
            )
            # The member finished: a handle this process still holds for
            # it must read as finished too, not keep its old park.
            settle_peer_handle(
                parked_delegation_handle(pair["conversation_id"]),
                result=text or "The peer completed without a final message.",
            )
            continue
        metadata = (
            pair["metadata"] if isinstance(pair["metadata"], dict) else {}
        )
        spec = metadata.get("spec")
        spec = (
            spec
            if isinstance(spec, dict) and spec
            else {"name": pair["agent_name"]}
        )
        try:
            from berg_agents.coordination.subagents import berg_agent_factory

            peer_agent = berg_agent_factory(
                spec, session_id=session_id, root_dir=root_dir
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the answer fails visibly instead of dropping the card
            logger.warning(
                "peer rebuild failed for {}: {}", pair["conversation_id"], exc
            )
            raise ResumeBlockedError(
                f"the delegated peer could not be rebuilt: {exc}"
            ) from exc
        try:
            peer_conv = await store.conversation(pair["conversation_id"])
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the answer fails visibly instead of dropping the card
            logger.warning(
                "peer record unreadable for {}: {}",
                pair["conversation_id"],
                exc,
            )
            raise ResumeBlockedError(
                f"the delegated peer's record is unreadable: {exc}"
            ) from exc
        peer_map[delegation_id] = {
            # A live handle for the peer, when this process still holds
            # one: the durable resume settles it exactly as the live path
            # does, instead of leaving the delegation DEFERRED forever.
            "handle": parked_delegation_handle(pair["conversation_id"]),
            "agent": peer_agent,
            "messages": list(getattr(peer_conv, "messages", None) or []),
            "conversation": peer_conv,
            "pending": pair["pending"]}

    run = LiveRun(session_id)
    run.root_dir = root_dir
    run.conversation = conversation
    run.deps = await _turn_deps(sessions, session_id, model_id)
    agent_obj = await build_agent(
        session_id=session_id, agent=agent, model_id=model_id, root_dir=root_dir
    )
    if not run.resume_from_park(
        agent=agent_obj,
        model_id=model_id,
        agent_name=agent or DEFAULT_AGENT,
        peers=peer_map,
        rest={
            cid: dict(call)
            for cid, call in parent_pending.items()
            if cid not in delegated
        },
        predelivered=predelivered,
        answers=calls,
    ):
        return None
    return run, None


async def resume_finished_peer_parks(
    sessions: SessionManager, *, limit: int = 20
) -> list[str]:
    """On startup, deliver peer outputs for parks whose peers finished
    while this process was down — no prompt, exactly `auto-deliver`.

    A peer that finished records its final message on its own record. A
    parent still parked on the delegation call it spawned would, on the
    next restart, be resumable only by re-running the peer or by the
    user answering a card for work already done. Neither is right: the
    decision was already made, so the recorded output is delivered as
    the delegation's ToolReturn and the parent continues.

    Failure-isolated per session; returns the resumed session ids.
    """
    from berg_agents.durable_management import conversation_store

    resumed: list[str] = []
    try:
        root_dir = str(sessions._harness_root_dir())
        store = conversation_store.get_store(root_dir)
        candidates = await store.parked_session_ids(limit)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a sweep must not break boot
        logger.warning("peer park sweep skipped: {}", exc)
        return resumed

    def build_agent(
        *,
        session_id: str,
        agent: str,
        model_id: str,
        root_dir: str | None = None,
    ) -> Any:
        return _build_turn_agent(
            sessions,
            session_id=session_id,
            agent=agent,
            model_id=model_id,
            root_dir=root_dir,
        )

    for sid in candidates:
        try:
            if live_run_for(sid) is not None:
                continue
            done = await _resume_finished_peer_session(
                sessions, root_dir, sid, build_agent
            )
            if done:
                resumed.append(sid)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - one bad session must not stop the sweep
            logger.warning("peer park resume skipped for {}: {}", sid, exc)
    return resumed


async def _resume_finished_peer_session(
    sessions: SessionManager, root_dir: str, sid: str, build_agent: Any
) -> bool:
    """Resume one parked parent whose delegation peers have all finished.

    Returns whether a resume was started. A peer that still owes its own
    decision keeps the session skipped; the user answers it as usual.
    """
    from berg_agents.durable_management import conversation_store
    from berg_agents.ui.live_run import match_parked_peers, parked_peer_calls

    store = conversation_store.get_store(root_dir)
    conversation = await store.conversation(sid)
    parked = getattr(conversation, "deferred_tool_requests", None)
    pending = pending_calls(parked) if parked is not None else {}
    if not pending:
        return False
    peers_list = await parked_peer_calls(sid, root_dir)
    peers, _ = match_parked_peers(pending, peers_list)
    delegated = {pair["delegation_id"] for pair in peers}
    if not delegated:
        return False
    if any(not pair["finished"] for pair in peers):
        # A peer still owes answers — the park is genuinely open;
        # the user answers it as usual.
        return False
    if set(pending) - delegated:
        # The parent is also parked on something of its own —
        # that decision belongs to the user, not the sweep.
        return False
    view = await store.get(conversation_id=sid)
    summary = view.summary
    agent_name = str(getattr(summary, "agent", "") or "")
    model_id = str(getattr(summary, "model", "") or "")
    run = await _resume_parked_turn(
        sessions,
        session_id=sid,
        deferred=None,
        agent=agent_name,
        model_id=model_id,
        build_agent=build_agent,
        answers={},
    )
    if run is None:
        return False
    logger.info("peer park auto-resumed on boot for {}", sid)
    return True


async def _turn_deps(
    sessions: SessionManager, session_id: str, model_id: str
) -> Any:
    """The dependencies one turn's run carries.

    The model this conversation recorded rides them, because the agent's
    ``SelectModel`` answers from the deps rather than from the build: a
    pick made while the run is parked takes effect on the next request.

    :param sessions: Session manager (active selection + workspace root).
    :param session_id: The session this turn belongs to.
    :param model_id: The model this request picked, used until the
        session's record is readable.
    :return: The configured :class:`AgentDeps`.
    """
    from berg_agents.agent_utilities.deps import AgentDeps
    from berg_agents.agents.monitor_queue import shared_message_queue

    chosen = model_id
    try:
        from berg_agents.durable_management import conversation_store

        store = conversation_store.get_store(str(sessions._harness_root_dir()))
        view = await store.get(conversation_id=session_id)
        chosen = getattr(view.summary, "model", "") or model_id
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the request's pick stands
        logger.warning("recorded model read skipped: {}", exc)
    return AgentDeps(
        workspace_root=str(sessions._harness_root_dir()),
        chat_model=chosen,
        # The same queue the built agent drains: monitor events steer
        # through deps.message_queue into that drain (see
        # agents/monitor_queue.py). One queue per session, so steering
        # one session cannot land in another.
        message_queue=shared_message_queue(session_id),
    )


async def _build_turn_agent(
    sessions: SessionManager,
    *,
    session_id: str,
    agent: str,
    model_id: str,
    root_dir: str | None = None,
) -> Any:
    """Build the agent one turn runs under.

    The registry's own builder under the active agent's name, or the chat
    agent for the default — the same builders every other path uses, so
    the chat surface is not a second way to construct one. Plugin tools
    are resolved here, bound to this session's storage, because tool
    membership and session binding are decided in one place.

    StepPersistence rides the agent (see ``durable_management.step_store``):
    it is the observer recording this run's steps, snapshots and
    tool-effect ledger, and it is what a later resume continues from.
    No execution engine is involved.

    :param sessions: Session manager (active selection + workspace root).
    :param session_id: The session this turn belongs to.
    :param agent: Registry name, or "" for the default chat agent.
    :param model_id: Model override for this turn.
    :return: A configured pydantic-ai ``Agent``.
    """
    # The root the turn asks for wins; otherwise resolve it from the
    # session manager. Either way it is explicit before it reaches the
    # assembly, so the run's LocalWorkspace never pins the server's cwd
    # by accident.
    root_dir = str(root_dir or sessions._harness_root_dir())
    from plugin_system.chat_integration import get_plugin_tools_for

    # The plan store is BERG'S OWN now (berg_agents.plans), so it is
    # resolved directly rather than through the plugin registry that used
    # to have to be bypassed for it. Everything else a turn carries still
    # comes from enabled plugins.
    plugin_tools = await get_plugin_tools_for("chat")
    # ONE path to build an agent: the registry card, whatever the selection.
    # The default chat agent used to be built by calling its builder
    # directly, which was a second construction path the card's own
    # capabilities - coordination among them - never saw. The card adds the
    # Peers capability for whichever agent is built, so both halves of the
    # selection reach the same agents and the same foundation.

    def _build() -> Any:
        return (
            _harness()
            .get_agent(agent or DEFAULT_AGENT)
            .build_agent(
                model_id=model_id or None,
                root_dir=root_dir,
                plugin_tools=plugin_tools,
                session_id=session_id,
                # No StepPersistence here: it is a per-RUN observer, and a
                # cached agent would hand the second pass the first pass's
                # observer, recording run 2's steps against run 1's
                # frontier. `LiveRun` supplies it per pass instead.
            )
        )

    # Cached per (session, agent, root, plugin set). The model is NOT in
    # the key: `SelectModel` answers it per request step from the run's
    # deps, so a cached agent honors a model changed mid-conversation.
    from berg_agents.ui.turn_agent_cache import get_or_build

    built = get_or_build(
        session_id=session_id,
        agent=agent or DEFAULT_AGENT,
        root_dir=root_dir,
        build=_build,
    )
    # The gauge's subscriber, attached to whatever agent this turn runs
    # under - cached or fresh. It reads the session from the run, so one
    # subscription covers every session the cached agent serves.
    _track_context_usage(built)
    return built


def _harness() -> Harness:
    """The registry, shared once per process (see ``shared_harness``).

    Inference-free: this registry addresses agents, it never runs a
    model. It is the same object the agent-run tools use, so one toggle
    in one place is one toggle everywhere.
    """
    from berg_agents.core.harness import shared_harness

    return shared_harness()


async def _session_selection(session_id: str) -> dict[str, Any]:
    """The agent and per-agent models this session's turns ran under.

    A session records its selection on its conversation record, so
    re-opening one — from history, a link, a fork — selects the same map
    again rather than whatever the last chat happened to use. A session
    that names nothing leaves the current selection alone.

    :param session_id: The session's id.
    :return: ``{"agent", "agent_models"}`` — empty when unrecorded.
    """
    from berg_agents.durable_management import conversation_store

    try:
        store = conversation_store.get_store()
        view = await store.get(conversation_id=session_id)
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - no record means no selection
        return {"agent": "", "agent_models": {}}
    return {
        "agent": getattr(view.summary, "agent", "") or "",
        "agent_models": dict(getattr(view.summary, "agent_models", {}) or {})}


async def _restore_session_selection(
    sessions: SessionManager, session_id: str
) -> None:
    """Select the agent and per-agent models this session's record names.

    A durable session runs what its record was started with, so opening one
    — from history, a link, a fork — selects the same map again rather than
    whatever the last chat happened to use. A session whose record names
    nothing leaves the current selection alone.

    :param sessions: Session manager holding the active selection.
    :param session_id: The session's task id.
    """
    try:
        from berg_agents.ui.selection import write_active_agent, write_selection

        selection = await _session_selection(session_id)
        picked_models = selection["agent_models"]
        picked_agent = selection["agent"]
        if picked_agent:
            sessions.active_agent = picked_agent
        # The session's rows shadow the project defaults, so they replace
        # the whole map rather than merging into it: a row the session
        # cleared must read as cleared here, not fall back to the project.
        if picked_models:
            sessions.agent_models = dict(picked_models)
            write_selection(
                agents=picked_models, root_dir=sessions._harness_root_dir()
            )
        if picked_agent:
            write_active_agent(
                picked_agent, root_dir=sessions._harness_root_dir()
            )
    except Exception as exc:
        logger.warning("Session selection restore skipped: {}", exc)


def _spec_agent_source(harness: Any, active_agent: str | None) -> str | None:
    """Source file of the active spec agent, or ``None``.

    Feeds the agent fingerprint so editing a spec file changes the
    session's agent identity (and rebuilds it), while a built-in or
    absent agent leaves the fingerprint untouched.

    :param harness: Shared harness (holds the agent registry).
    :param active_agent: Selected agent name, or ``None``.
    :return: The spec's file path, or ``None``.
    """
    if not active_agent:
        return None
    try:
        agent = harness.get_agent(active_agent)
    except KeyError:
        return None
    source = getattr(agent, "source", None)
    return str(source) if source is not None else None


def _spec_agent_builder(harness: Any, active_agent: str | None) -> Any:
    """The spec agent's builder, or ``None`` when the selection is not one.

    :param harness: Shared harness (holds the agent registry).
    :param active_agent: Selected agent name, or ``None``.
    :return: ``build_agent`` of a spec agent, or ``None``.
    """
    if not active_agent:
        return None
    try:
        agent = harness.get_agent(active_agent)
    except KeyError:
        return None
    builder = getattr(agent, "build_agent", None)
    return builder if callable(builder) else None


def _authored_capabilities(app_state: Any) -> list[Any]:
    """Active runtime-authored capabilities, for injection into a run.

    Failure-isolated: an unreadable or half-written authored file must not
    stop the turn, so a store failure yields no capabilities at all (the
    pre-feature behavior) rather than an error.

    :param app_state: The running request's ``app.state``.
    :return: Capability instances to activate for this run; empty when
        there are none or the store cannot be read.
    """
    creation = getattr(app_state, "authored_capabilities", None)
    loader = getattr(creation, "store", None)
    if loader is None:
        return []
    try:
        return list(loader.load_active())
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a broken authored file is not a dead chat
        logger.warning("Authored capabilities not loaded: {}", exc)
        return []


def _resolve_active_agent(
    harness: Harness, sessions: SessionManager
) -> tuple[str | None, str | None]:
    """Resolve the active agent + its description (None when stale/absent)."""
    active_agent = sessions.active_agent
    active_agent_description: str | None = None
    if active_agent:
        try:
            info = harness.get_agent(active_agent).get_info()
            active_agent_description = info.get("description")
        except KeyError:
            sessions.active_agent = None
            active_agent = None
    return active_agent, active_agent_description


def _chat_error_hint(text: str) -> str:
    """Human-readable hint for a failed chat request, or ''."""
    lowered = text.lower()
    if "system message" in lowered or "jinja" in lowered:
        return (
            " This model enforces strict chat-template rules "
            "(system-prompt placement) and rejected the request "
            "shape — try another model."
        )
    if "401" in lowered or "auth" in lowered:
        return " Check the provider API key for this model."
    return ""


def _track_context_usage(agent: Any) -> None:
    """Report the chat agent's context usage into the gauge holder.

    ``ReportContextUsage`` already emits ``ContextUsageMeasuredEvent`` on every
    model request; without a subscriber nothing read it, so the user
    could not see the context filling or compaction arriving - and,
    since the cache settings ride the same request, could not see
    whether caching is working either. This is that subscriber.

    The session is read from the RUN, not closed over: the turn agent is
    cached and serves every session it is asked about, so a subscription
    that named one session recorded every reading under that one name and
    the gauge for the session actually being used stayed empty.

    Failure-isolated: the gauge must never break chat.

    :param agent: The chat agent (carries the capability's event bus).
    """
    if getattr(agent, "_berg_usage_subscribed", False):
        return
    try:
        from berg_agents.ui import context_usage
        from pydantic_ai_harness.compaction import ContextUsageMeasuredEvent

        def _on_usage(ctx: Any, event: Any) -> None:
            # pydantic-ai delivers more than ContextUsageMeasuredEvent to a
            # handler registered by type (PartStartEvent and friends
            # arrive too), so filter on the fields we actually read
            # rather than trusting the subscription's type.
            if not hasattr(event, "used_tokens"):
                return
            context_usage.record(
                str(getattr(ctx, "conversation_id", "") or ""), event
            )

        # NOTE: handler FIRST. `on_event(event_type, handler)` registers
        # the handler as an extra *event type* and silently fires never —
        # which is exactly what happened before this was caught.
        agent.on_event(_on_usage, ContextUsageMeasuredEvent)
        agent._berg_usage_subscribed = True
    except Exception as exc:
        logger.warning(f"Context usage gauge unavailable: {exc}")


def _live_delegation_run(session_id: str | None) -> Any:
    """The session's live run while it can still take a delegation act.

    Liveness comes from the run this process owns: a pass in flight, or
    one parked on a gate whose decision still belongs to this turn. The
    same rule the follow and status endpoints use, so a delegation act
    cannot be accepted for a run that has moved on — and one owned by
    another process is answered 409-stale rather than silently dropped.

    :param session_id: The session's id.
    :return: The live run, or None when there is none to act on.
    """
    run = live_run_for(session_id)
    if run is None or run.state not in {"running", "waiting"}:
        return None
    return run


def register_chat_routes(
    router: APIRouter, *, harness: Harness, sessions: SessionManager
) -> None:
    """Register the streaming chat endpoint.

    :param router: Router to attach endpoints to.
    :param harness: Shared harness (single instance per app).
    :param sessions: Session store (active provider/model + root dir).
    """

    @router.post("/api/chat/stream")
    async def chat_stream(request: Request) -> Response:
        """Agentic streaming chat - native Vercel AI protocol via pydantic_ai.

        The POST no longer *is* the run. It hands the message to the
        session's run - starting one when idle, steering a live one - and
        returns a subscription to that run: the same Vercel AI SSE protocol as
        before, read from a replayable journal the run owns. Closing the
        response stops nothing; stopping is ``POST /api/chat/stop``.

        Three request shapes share this one path:

        * a fresh user message (session idle) - starts a new run;
        * approval answers (the run paused on ``DeferredToolRequests``) -
          resumes the same conversation with that batch's decisions;
        * a mid-run message (run live) - **steering**: queued for the model's
          next request, never an interruption.

        Multi-step requests stay visible: the model plans first
        (``plan_task``), then hands the plan to an agent (``start_agent``), so
        progress, steering points and approvals are streamed rather than
        hidden inside one opaque call.

        The agent, model, and system prompt all come from configuration
        (``.berg-agents/bergagents.jsonc`` and ``.berg-agents/profiles.yaml``) - never
        hardcoded. An optional ``?model=`` query param overrides the model.

        :param request: FastAPI request - VercelAIAdapter inspects the body
            and ``accept`` header to pick the protocol and parse messages.
        :return: StreamingResponse with SSE chunks in Vercel AI protocol.
        """
        # Model resolution, in the order that matters: an explicit
        # `?model=` override, then this session's own record, then the
        # configured default.
        #
        # The middle step is what was missing. The old order read the
        # process-global row first - which holds whatever the newest
        # WebUI pick wrote - so a session that had chosen a model ran
        # whatever the latest settings drawer set, and a fresh session
        # inherited that pick too. The session's record is the bound the
        # whole design promises, so it is read before anything global.
        model_id = (
            request.query_params.get("model")
            or await _recorded_model(sessions, request)
            or configured_default_model()
            or ""
        )

        # A busy peer refuses before anything else happens to the request.
        # Adopting the session here would refine its subtitle from a
        # message that is then refused - a refused send must change
        # nothing about the session at all.
        busy_detail = await _busy_peer_detail(request)
        if busy_detail is not None:
            return JSONResponse(
                status_code=409, content={"detail": busy_detail, "stale": True}
            )

        # A durable session's id is its task id: an id the client holds is
        # one it adopted from an earlier turn's response header, and a
        # fresh chat mints nothing until its run exists to name. Tracking
        # runs after the model is resolved, so the session's own record
        # can be one of the things that resolved it.
        session_id, _conversation = await _track_chat_session(
            request, sessions, model_id, mint=False
        )

        # Active agent selection (set via /api/agents/active): the durable
        # run builds the registry's own agent under that name - the same
        # builder every other path uses, so the chat surface is not a
        # second way to construct one.
        active_agent, _description = _resolve_active_agent(harness, sessions)

        # -- request meaning -------------------------------------------------
        body = await request.body()
        try:
            run, minted = await _durable_step(
                sessions,
                session_id=session_id,
                body=body,
                agent=active_agent or "",
                model_id=model_id,
                # This lambda is the seam `_durable_step` calls with the
                # turn's root as well as its session/agent/model. Leaving
                # `root_dir` out of the signature made every live chat
                # turn fail with TypeError while the unit tests passed -
                # they never came through this lambda.
                build_agent=lambda *, session_id, agent, model_id, root_dir=None: (
                    _build_turn_agent(
                        sessions,
                        session_id=session_id,
                        agent=agent,
                        model_id=model_id,
                        root_dir=root_dir,
                    )
                ),
            )
        except StaleAnswerError as exc:
            # Nothing is parked to answer, or nothing to send: say so
            # plainly instead of failing the request, so the client can
            # expire the card and move on.
            logger.info("stale chat request: {}", exc)
            return JSONResponse(
                status_code=409,
                content={
                    # A fixed message, never the exception's own text: an
                    # exception string can carry internals (ids, paths,
                    # provider detail) and this response goes to the browser.
                    # The client keys on the ``stale`` marker, not the text.
                    "detail": "the card this answer belongs to is no longer "
                    "waiting",
                    "stale": True},
            )
        except ResumeBlockedError as exc:
            # The peer behind this approval cannot be produced: the card
            # says why, instead of the answer re-executing the delegation.
            # The detail is a reason built here, safe to send to the
            # browser; the run stays parked for a denial or a stop.
            logger.warning("resume blocked for the parked peer: {}", exc)
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        if minted is not None:
            # The run's task id is the session's address from here on: the
            # client adopts it from the response header, and the transcript
            # store takes its row under that id.
            session_id = minted
            await _adopt_session(request, sessions, session_id, model_id)
        return _follow_response(run, session_id)

    @router.get("/api/chat/stream")
    async def chat_follow(request: Request) -> Response:
        """Follow the session's live run without sending anything.

        This is how a reload, a tab switch or a second browser rejoins a run
        that is still going: the run replays its journal from the start, so
        the client rebuilds the same turn instead of joining mid-message.

        A finished run is not followed - the transcript is the record then,
        and the client reloads it from ``/api/sessions/{id}``.

        "Nothing to follow" is answered 204, not an error. A client learns a
        run is live from the status endpoint, and the run can end in the
        instant before it subscribes; that race is normal, and 204 is the
        protocol's way of saying so (the client's reconnect returns ``null``
        and simply stops). An error status would surface a failure to the
        user for a turn that actually finished correctly.

        :param request: FastAPI request (``?session=`` names the session).
        :return: SSE stream, or 204 when there is no live run to follow.
        """
        from fastapi import Response as FastAPIResponse

        session_id = request.query_params.get("session")
        run = live_run_for(session_id)
        # A pass in flight, or one parked on a gate whose decision is
        # still part of this turn, is followed. A session waiting on
        # the user's next word is NOT: the pass is over and the
        # transcript is the record, so following it would replay a
        # finished turn on every reconnect.
        if run is not None and run.state in {"running", "waiting"}:
            return _follow_response(run, session_id)
        return FastAPIResponse(status_code=204)

    @router.post("/api/chat/stop")
    async def chat_stop(request: Request) -> dict[str, Any]:
        """Stop the session's run - the explicit interruption.

        This is the only thing that cancels a run. Closing a stream, reloading
        a page or switching tabs does not: those are readers leaving. What the
        run already completed stays in history and is saved, and the user
        gets control back.

        The live half cancels the run this process holds. The durable half
        clears a park the record still carries - a run stopped after its
        process died is the common case - and records the stop on the
        record, so a reload reports the turn as stopped instead of
        re-presenting the decision. Stopping with no live run and no
        parked calls is a no-op and reports ``{"stopped": false}``, as
        before.

        :param request: FastAPI request (``?session=`` names the session).
        :return: Whether a run was stopped, live or durable.
        """
        return await _stop_requested_run(
            request.query_params.get("session"),
            str(sessions._harness_root_dir()),
        )

    @router.get("/api/chat/status")
    async def chat_status(request: Request) -> dict[str, Any]:
        """Report the session's run state, including unread steering.

        The browser uses this on mount so the steering strip means the same
        thing after a reload: "the agent has not read this yet". A
        conversation parked on deferred calls that no process holds any
        longer (a restart severed the run) is reported as waiting with its
        parked calls, so the browser restores the approval cards instead of
        expiring them. A stop recorded on the record is reported as the
        cancelled outcome, matching what a live stop leaves behind.

        :param request: FastAPI request (``?session=`` names the session).
        :return: Run status.
        """
        session_id = request.query_params.get("session")
        if not session_id:
            return {
                "live": False,
                "generation": 0,
                "steering": [],
                "outcome": None}
        run = live_run_for(session_id)
        if run is None:
            # What the record says with no live run in this process:
            # a conversation parked on deferred calls reports them as
            # waiting, so the browser restores the approval cards
            # instead of expiring them; a stop recorded on the record
            # reports the cancelled outcome a live stop leaves behind.
            durable = await _parked_or_stopped_status(
                session_id, str(sessions._harness_root_dir())
            )
            if durable is not None:
                return durable
            # No live run and nothing durable: either none settled in this
            # process, or one did and was released when it ended. A released
            # run leaves its outcome behind, and that is what this answers
            # with, so the client's poll after the stream closed still
            # learns the turn failed - the notice that reads a vanished turn
            # depends on it.
            settled = last_status(session_id)
            if settled is not None:
                return settled
            return {
                "live": False,
                "generation": 0,
                "steering": [],
                "outcome": None}
        return await run.status()

    @router.get("/api/chat/live")
    async def chat_live() -> Response:
        """The live session set, pushed as it changes.

        One subscription for the whole sidebar; each frame carries
        ``{"live": [ids], "waiting": [ids]}``. ``waiting`` adds sessions
        parked durably on a decision, which no live run holds; the frame
        is re-sent every couple of seconds and on every change, so a
        dropped or reconnected client resyncs with no cursor to track.
        The stream lives as long as the browser keeps it open; the server
        ends it only on shutdown.
        """
        return _live_set_response(sessions)
