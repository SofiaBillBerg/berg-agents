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

"""Chat streaming endpoint.

Extracted from ``create_router`` — one concern per module. The streaming
chat endpoint uses :class:`~pydantic_ai.ui.vercel_ai.VercelAIAdapter`
for native Vercel AI SSE protocol.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace
from functools import cached_property
import logging
from typing import Any

from berg_agents.agents.chat_agent import build_chat_agent
from berg_agents.agents.deps import AgentDeps
from berg_agents.agents.implementation import resolve_write_approval
from berg_agents.capabilities.ask_user_repair import repair_questions
from berg_agents.config.settings import get_settings
from berg_agents.core.harness import Harness
from berg_agents.core.turn import record_turn_outcome
from berg_agents.ui.delegation_stream import build_delegation_event_stream
from berg_agents.ui.durable_feed import LIVE_TASK_STATES, DurableRun
from berg_agents.ui.projects import resolve_project
from berg_agents.ui.run_registry import (
    LiveRun,
    SessionRuntime,
    StaleAnswerError,
)
from berg_agents.ui.sessions import SessionManager
from berg_agents.ui.transcripts import append_new_messages, ensure_transcript
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from pydantic_ai import DeferredToolRequests, DeferredToolResults, ToolReturn
from pydantic_ai.messages import (
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
    repair_messages,
)
from pydantic_ai.tools import ToolApproved, ToolDenied
from pydantic_ai.ui.vercel_ai import VercelAIAdapter
from pydantic_ai.ui.vercel_ai.request_types import (
    DynamicToolOutputAvailablePart,
    ToolApprovalResponded,
    ToolApprovalRespondedPart,
    ToolOutputAvailablePart,
)
from pydantic_ai.usage import UsageLimits
from pydantic_ai_harness.ask_user import TOOL_NAME as ASK_USER_TOOL_NAME
from pydantic_ai_harness.ask_user import (
    AskUserAnswer,
    AskUserRequest,
    AskUserResponse,
    ask_user_result,
)

logger = logging.getLogger(__name__)

_MAX_EMPTY_STREAM_ATTEMPTS = 2

#: Usage limits for one chat pass.
#:
#: A pass is one user turn, not the whole conversation: the session
#: resumes as a NEW pass under the same task id, so this cap bounds one
#: pass's model requests and never the session. The unbounded setting it
#: replaces is how a model that re-plans identically each tool cycle ran
#: until the user hit Stop — the loop was the model's, the missing bound
#: was ours.
#:
#: HITL approval complements this and does not replace it: an approval
#: card only appears when the model proposes a gated call, and a looping
#: model that never proposes one has nothing for the user to approve.
_CHAT_USAGE_LIMITS = UsageLimits(request_limit=25)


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

    @cached_property
    def deferred_tool_results(self) -> DeferredToolResults | None:
        """Build the "resume" payload from the answered approval parts or question answers.

        :return: Deferred results for every answered approval or question in the
            incoming request, or ``None`` when it carries no answers.
        """
        approvals: dict[str, ToolApproved | ToolDenied | bool] = {}
        calls: dict[str, Any] = {}

        for msg in self.run_input.messages:
            if msg.role != "assistant":
                continue
            for part in msg.parts:
                # 1. Handle Approvals (Type: ToolApprovalRespondedPart)
                if isinstance(part, ToolApprovalRespondedPart):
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
        logger.warning("question answer skipped for %s: %s", tool_call_id, exc)
        return None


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
    from berg_agents.core.loop import MAX_TOOL_RESULT_CHARS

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
                "tool %s returned %d chars; capped to %d before streaming",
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
    from berg_agents.core.loop import MAX_TOOL_RESULT_CHARS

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

    The run owns the graph (see :mod:`berg_agents.ui.run_registry`); this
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

    # The encoder is the delegation-aware one: the harness's `sub_agents`
    # events (a delegated task's own stream, bracketed by its start and
    # end) fall through a plain VercelAIEventStream's `handle_event`
    # match silently, so without this a delegated run shows an empty
    # delegate_task card. Reading them here also means the subagent's
    # frames come from one encoder in run order - no side channel.
    stream = build_delegation_event_stream(sdk_version=6)
    async for frame in stream.encode_stream(
        stream.transform_stream(cap_tool_results(events), on_cancel=_on_cancel)
    ):
        yield frame


async def _persist_turn(
    request: Request,
    sessions: SessionManager,
    *,
    session_id: str | None,
    model_id: str,
    run: Any,
    outcome: Any,
) -> None:
    """Save a finished run: transcript, JSONL log, conversation, guard.

    The run's own messages are the record of the turn - they survive a Stop
    (first-party cancellation keeps completed work), so a stopped or paused
    turn is saved rather than lost.

    :param request: The originating request (for the harness).
    :param sessions: Session store (root dir).
    :param session_id: Session the turn belongs to.
    :param model_id: Model used, for the outcome record.
    :param run: The finished ``LiveRun``.
    :param outcome: How it ended.
    """
    _record_chat_outcome(
        request,
        sessions,
        success=outcome.kind == "completed",
        model_id=model_id,
    )
    # The run has yielded control back to the user: the turn finished, or it
    # paused on a deferred approval (the runaway guard's hard stop, or any
    # requires_approval tool), or it was stopped. All end unattended work, so
    # the runaway guard's count restarts either way.
    _reset_runaway_guard(session_id)

    agent_run = run.agent_run
    if not session_id or agent_run is None:
        return
    try:
        from berg_agents.ui import session_store

        root = sessions._harness_root_dir()
        store = session_store.get_store(root)
        # A steer the run ended before reading is still a real user turn:
        # it joins the turn's record as a user prompt, so the transcript
        # keeps text that never reached the model.
        unread = [
            ModelRequest(parts=[UserPromptPart(content=text)])
            for text in run.unread_steering
        ]
        # A failed turn leaves no assistant message in the run's history -
        # the model never answered. Persist the same failure text the wire
        # journaled (see LiveRun._drive_graph) as the turn's closing note,
        # so a reload shows why the turn died instead of a message hanging
        # unanswered forever.
        failure_note = (
            [
                ModelResponse(
                    parts=[
                        TextPart(
                            content=f"❌ This turn failed: {outcome.detail}"
                        )
                    ]
                )
            ]
            if outcome.kind == "failed"
            else []
        )
        await session_store.record_turn(
            store,
            session_id,
            [*agent_run.all_messages(), *unread, *failure_note],
        )
        # The durable JSONL log takes only what THIS run produced.
        # `all_messages()` re-sends the whole conversation every turn (the
        # model needs the history), so appending it grew the transcript
        # quadratically and stored each turn's copy of every earlier turn.
        # `new_messages()` is exactly the turn's own messages - the input
        # history and older runs are excluded - which is what an append-only
        # log wants. `append_new_messages` still dedupes, because the memory
        # snapshot legitimately reappears each turn.
        append_new_messages(
            session_id,
            resolve_project(root),
            [*agent_run.new_messages(), *unread, *failure_note],
        )
        # The run's own Conversation is the state the next turn carries on
        # from: messages, running usage, the conversation id, and — critical
        # for paused runs — the deferred tool requests an approval resume
        # answers. Persisting it (not a re-dump of what the store already
        # held) is what makes a session's *first* save possible: loading the
        # store and writing it back unchanged could never create the row,
        # which stranded every session's history in the transcript only.
        run_result = agent_run.result
        if run_result is not None:
            conversation_obj = run_result.conversation
            # The conversation's usage and deferred requests ride the
            # record itself, so the next turn's budget carries over from
            # the same write that stored its messages.
            await (
                session_store.get_store(sessions._harness_root_dir())
            ).save_conversation_state(session_id, conversation_obj)
    except Exception as exc:
        logger.warning("Session save skipped: %s", exc)


def _record_chat_outcome(
    request: Request, sessions: SessionManager, *, success: bool, model_id: str
) -> None:
    """Feed one chat turn into the shared outcome store.

    Chat is the main surface, so its turns must reach the same outcome store
    as harness tasks - otherwise router stats never fires. Failure-isolated.

    :param request: The originating request (for the harness).
    :param sessions: Session store (for the fallback active model).
    :param success: Whether the turn completed.
    :param model_id: Model used.
    """
    try:
        harness = request.app.state.harness
        if harness is None:
            return
        record_turn_outcome(
            harness,
            task_type="chat",
            complexity="standard",
            description="chat turn",
            inference_attempted=True,
            model_used=model_id or sessions.active_model or "unknown",
            success=success,
        )
    except Exception as exc:
        logger.warning("router stats record skipped: %s", exc)


def _reset_runaway_guard(session_id: str | None) -> None:
    """Restart the runaway guard's count when the agent yields control.

    The guard counts tool calls since the user last had a say. It resets when
    the agent YIELDS control - the turn finished, the run paused for approval,
    or the user stopped it. It does not reset because the user typed: a message
    sent while the agent keeps working is steering, not an intervention.

    :param session_id: Session whose count restarts.
    """
    if not session_id:
        return
    try:
        from berg_agents.ui import session_store

        session_store.reset_guard_progress(session_id)
    except Exception as exc:
        logger.warning("runaway guard reset skipped: %s", exc)


def _steer_live_run(
    registry: Any, session_id: str | None, body: bytes
) -> Any | None:
    """Queue this request's text on a live run, if there is one.

    A message typed while the agent works is **steering**, not an
    interruption: it joins the run and reaches the model at its next request.
    Nothing in flight is aborted.

    A steer that cannot land (the run ended meanwhile) is not an error to the
    user: it returns ``None`` so the same request starts a fresh run instead,
    and the message is answered rather than swallowed.

    :param registry: The process-wide ``RunRegistry``.
    :param session_id: Session the request belongs to.
    :param body: Raw request body.
    :return: The live run to follow, or ``None`` when this request must start
        a run instead (no live run, no text to steer with, or a run that
        ended before the message could join it).
    """
    run = registry.live_run(session_id) if session_id else None
    if run is None:
        return None
    text = _latest_user_text(body)
    if not text:
        return None
    enqueue_id = run.steer(text)
    return run if enqueue_id else None


async def _start_run(
    registry: Any,
    *,
    session_id: str | None,
    body: bytes,
    agent: Any,
    conversation: Any,
    root_dir: str,
    on_finish: Callable[[Any, Any], Awaitable[None]],
    app_state: Any = None,
) -> Any:
    """Start the session's next run and return it.

    The run is created under the session's lock so two messages can never
    start two runs, and it starts in its own task - the HTTP response that
    follows is only a reader.

    :param registry: The process-wide ``RunRegistry``.
    :param session_id: Session the run belongs to.
    :param body: Raw request body (its approvals decide resume vs fresh).
    :param agent: The session's agent.
    :param conversation: The session's ``Conversation`` (usage + id carry).
    :param root_dir: Workspace root the agent's tools are bound to. It is
        part of the run's shared deps, so a delegated sub-agent works in
        the same workspace as the chat.
    :param on_finish: Persistence hook, called once when the run ends.
    :return: The started ``LiveRun``, or the live run this text was steered
        into when one appeared while this request was resolving its session.
    """
    async with registry.lock(session_id or ""):
        # Re-check under the lock: a run may have started while this request
        # was resolving its session. Text then joins that run (steering).
        run = registry.live_run(session_id) if session_id else None
        if run is not None:
            text = _latest_user_text(body)
            if text and run.steer(text):
                return run

        if run is not None and _deferred_from_body(body) is not None:
            # An answer for a run that already ended: the decision is for
            # nothing, so answer it here instead of failing the request. The
            # client's own expired-card handling keeps the card honest.
            raise StaleAnswerError("the run this answer belongs to has ended")

        runtime = registry.get(session_id) if session_id else None
        generation = (runtime.generation if runtime else 0) + 1
        if runtime is not None:
            runtime.generation = generation

        # A deferred resume (approval decisions or question answers) carries
        # no user text: the model continues from the deferred batch.
        # Anything else is a fresh turn with a prompt.
        deferred = _deferred_from_body(body)
        # A resume whose history has no unfinished call has nothing to answer:
        # the client re-sent an answer the server already applied. Sending it
        # makes pydantic-ai reject the whole request, so drop it and report the
        # answer as spent instead of starting a doomed run.
        if deferred is not None and not _has_pending_tool_call(body):
            raise StaleAnswerError(
                "this answer was already applied; nothing is left to answer"
            )
        prompt = None if deferred is not None else _latest_user_content(body)

        # A resume continues from the client's own message list: that is where
        # the paused tool call lives (the run's history holds only what the
        # model already saw), and it is what the answered call ids point into.
        # A fresh turn uses the session's conversation, so usage and the
        # conversation id carry across turns.
        start_args: dict[str, Any] = (
            {"message_history": _history_from_body(body, announce=True)}
            if deferred is not None
            else {"conversation": conversation}
        )
        if deferred is not None and deferred.calls:
            # An answered question rides in the client's part output (the AI
            # SDK's addToolOutput), so the loaded history already carries a
            # ToolReturnPart for that call - the raw payload, not the rendered
            # result. pydantic-ai refuses to resume a call that has both
            # ("already executed and its result cannot be overridden"), and
            # the deferred result is the authoritative answer, so the client's
            # copy is removed here. Only the answered call ids are touched.
            start_args["message_history"] = _strip_answered_question_returns(
                start_args["message_history"], set(deferred.calls)
            )
        if "message_history" not in start_args and conversation is not None:
            _heal_conversation(conversation)

        def _request() -> Any:
            """Create the graph run inside the run's own task."""
            return agent.iter(
                prompt,
                output_type=[str, DeferredToolRequests],
                usage_limits=_CHAT_USAGE_LIMITS,
                deferred_tool_results=deferred,
                # The workspace root is part of the shared run context: a
                # delegated sub-agent runs with the parent's deps, so this
                # is what puts it in the same workspace as the chat. The
                # agent itself was built against this same root.
                deps=AgentDeps(workspace_root=str(root_dir)),
                # Runtime-authored capabilities activate on the run AFTER
                # they were written and approved, never the one that wrote
                # them - pydantic-ai fixes the capability set when a run
                # starts. Reading the store per run is what makes them live
                # without a restart.
                capabilities=_authored_capabilities(app_state),
                **start_args,
            )

        live = LiveRun(
            agent=agent,
            request=_request,
            generation=generation,
            max_duration=get_settings().run_max_duration_minutes * 60,
            on_finish=on_finish,
        )
        if runtime is not None:
            runtime.run = live
        live.start()
        return live


def _run_status(registry: Any, session_id: str | None) -> dict[str, Any]:
    """Describe the session's current run, or ``None`` when it has none.

    :param registry: The process-wide ``RunRegistry``.
    :param session_id: Session to describe.
    :return: Run status dict, or ``{"live": False}`` when idle.
    """
    # Identity of the server process that produced this status. Settled-run
    # fingerprints on the client include it: ``generation`` restarts with
    # every process, so without the boot id a fresh process's first run
    # could collide with an already-handled run of the previous one.
    boot = getattr(registry, "boot_id", "")
    runtime = registry.get(session_id) if session_id else None
    if runtime is None or runtime.run is None:
        return {
            "live": False,
            "boot": boot,
            "generation": 0,
            "steering": [],
            "outcome": None}
    status = runtime.run.status()
    status["boot"] = boot
    # A failed run's status carries the actionable hint so the client's
    # failure dialog never duplicates the provider-failure matching
    # rules - this is _chat_error_hint's single live caller.
    if status.get("outcome") == "failed":
        status["hint"] = _chat_error_hint(str(status.get("detail") or ""))
    return status


def _follow_response(run: Any, session_id: str | None = None) -> Response:
    """Return the run's journal as an SSE response.

    The response is a *reader*. When the browser goes away the generator is
    closed and nothing else happens - the run keeps going, and a later
    request replays the journal from the start.

    :param run: The ``LiveRun`` to read.
    :param session_id: Session the run belongs to, echoed as a header. A
        client that sent no id had one minted for it, and this is how it
        learns which conversation it is now in - without it, Stop and
        follow would address nothing until a reload.
    :return: StreamingResponse in the Vercel AI SSE protocol.
    """
    from starlette.responses import StreamingResponse

    headers = {
        # SSE must not be buffered by a proxy: the browser sees chunks as the
        # run produces them, not after the run ends.
        "Cache-Control": "no-cache, no-transform",
        "X-Accel-Buffering": "no",
        "x-vercel-ai-ui-message-stream": "v1"}
    if session_id:
        headers["x-berg-session-id"] = session_id
    return StreamingResponse(
        run.subscribe(), media_type="text/event-stream", headers=headers
    )


async def _durable_step(
    sessions: SessionManager,
    *,
    session_id: str | None,
    body: bytes,
    agent: str,
    model_id: str,
) -> tuple[Any, str | None]:
    """Advance the session's durable run: answer, steer, or start.

    Three request shapes share this one path, exactly as they did on the
    in-memory engine:

    * approval answers — delivered to the parked gate, one decision per
      card the body carries;
    * text while a run is live — steering, never an interruption;
    * text with no run to join — a fresh durable session, whose task id is
      the session's new address.

    :param sessions: Session manager (active selection + workspace root).
    :param session_id: The session's task id, or ``None`` for a fresh chat.
    :param body: Raw request body (Vercel AI protocol).
    :param agent: Registry name of the selected agent, or "" for the
        default chat agent.
    :param model_id: Model override for this turn.
    :return: The run to follow and the minted task id when this step
        started a fresh session, else ``None``.
    :raises StaleAnswerError: When the body answers a gate that is no
        longer open, or carries nothing to send.
    """
    from berg_agents.durable_layer.pgtask_host import (
        enqueue_session,
        turn_state,
    )

    deferred = _deferred_from_body(body)
    state = await turn_state(session_id) if session_id else None
    parked = (
        state is not None
        and state["state"] == "waiting"
        and state["waiting_on"] == "gate"
    )

    if deferred is not None:
        if not parked or session_id is None:
            # Nothing is parked to answer: say so plainly instead of
            # failing the request, so the client can expire the card.
            raise StaleAnswerError("the run this answer belongs to has ended")
        run = DurableRun(session_id)
        calls = _approvals_from_deferred(deferred)
        # The client answers one card at a time and re-sends the answers it
        # has so far, so the gate waits for the LAST card: a partial batch
        # must not resume the pass and deny the calls still on screen.
        pending_ids = {
            str(call.get("tool_call_id") or "")
            for call in (state["pending"] if state else [])
        }
        if pending_ids and not pending_ids <= set(calls):
            return run, None
        await run.answer(calls)
        return run, None

    text = _latest_user_text(body)
    if not text:
        if state is not None and state["state"] in LIVE_TASK_STATES:
            # No text, no answers: follow the run that is already going.
            return DurableRun(session_id or ""), None
        raise StaleAnswerError("nothing to send")

    if session_id is not None:
        run = DurableRun(session_id)
        if await run.steer(text) is not None:
            return run, None

    root_dir = str(sessions._harness_root_dir())
    task_id = await enqueue_session(
        agent=agent,
        prompt=text,
        model_id=model_id or None,
        root_dir=root_dir or None,
    )
    return DurableRun(task_id), task_id


def _approvals_from_deferred(deferred: Any) -> dict[str, dict[str, Any]]:
    """The body's approval answers, per call id.

    :param deferred: The parsed ``DeferredToolResults``.
    :return: ``{tool_call_id: {"approved": bool, "reason": str|None}}`` —
        the shape the durable gate's contract carries.
    """
    from pydantic_ai.tools import ToolDenied

    calls: dict[str, dict[str, Any]] = {}
    for call_id, decision in (
        getattr(deferred, "approvals", None) or {}
    ).items():
        denied = isinstance(decision, ToolDenied)
        calls[str(call_id)] = {
            "approved": not denied,
            "reason": getattr(decision, "message", None) if denied else None}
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
        logger.warning("conversation repair skipped: %s", exc)
        return
    if not history:
        return
    try:
        repaired = repair_messages(history)
    except Exception as exc:
        logger.warning("conversation repair failed: %s", exc)
        return
    if repaired == history:
        return
    conversation.messages[:] = repaired
    logger.warning(
        "Repaired session history: closed %d dangling tool call part(s)",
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
        messages = BergVercelAIAdapter(agent=None, run_input=adapter).messages
    except Exception as exc:
        logger.warning("resume history skipped: %s", exc)
        return None
    if not messages:
        return messages
    try:
        repaired = repair_messages(messages, repair_last_response=False)
    except Exception as exc:
        logger.warning("resume history repair failed: %s", exc)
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
        messages = BergVercelAIAdapter(agent=None, run_input=adapter).messages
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
        answered = BergVercelAIAdapter(agent=None, run_input=adapter)
        return answered.deferred_tool_results
    except Exception as exc:
        logger.warning("deferred parse skipped: %s", exc)
        return None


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

    Failure-isolated: sessions must never break chat, so any error
    logs and returns ``(None, None)``.
    """
    session_id: str | None = None
    conversation: Any = None
    try:
        from berg_agents.ui import session_store

        body = await request.json()
        raw_session = body.get("sessionId") if isinstance(body, dict) else None
        if raw_session is None and not mint:
            return None, None
        root_dir = sessions._harness_root_dir()
        # Mint against the resolved project so a new id names it; an id the
        # client already holds (including a legacy bare uuid) passes through.
        session_id = session_store.coerce_session_id(
            raw_session, resolve_project(root_dir).id
        )
        await _adopt_session(request, sessions, session_id, model_id)
        # The record carries the running usage and deferred requests, so
        # the session's state comes back from the same store as its
        # messages — no second table to drift from the first.
        conversation = await (session_store.get_store(root_dir)).conversation(
            session_id
        )
    except Exception as exc:
        logger.warning("Session tracking skipped: %s", exc, exc_info=True)
        session_id = None
        conversation = None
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
        from berg_agents.ui import session_store

        body = await request.json()
        root_dir = sessions._harness_root_dir()
        store = session_store.get_store(root_dir)
        await session_store.ensure_session(
            store,
            session_id,
            workspace=session_store.project_name(root_dir),
            subtitle=session_store.first_user_text(
                body.get("messages") if isinstance(body, dict) else None
            ),
            model=model_id or sessions.active_model,
        )
        session_store.set_active_session(root_dir, session_id)
        # Durable append-only transcript: create the project record and
        # the session header line (idempotent — created_at is never
        # rewritten, so it survives restarts and renames).
        ensure_transcript(
            session_id,
            resolve_project(root_dir),
            model=model_id or sessions.active_model,
        )
        # Refine the generated title with the intent once the first user
        # text is in hand: the session is created before any message
        # exists, so `#N · date` is all it can carry at that point. The
        # id never changes — a session resumed days later keeps it, and
        # a title the user renamed is left alone.
        raw_messages = body.get("messages") if isinstance(body, dict) else None
        await session_store.refine_session_title(
            store,
            session_id,
            session_store.first_user_text(raw_messages),
            session_store.project_name(root_dir),
        )
        await _restore_session_selection(sessions, session_id)
    except Exception as exc:
        logger.warning("Session adoption skipped: %s", exc, exc_info=True)


async def _restore_session_selection(
    sessions: SessionManager, session_id: str
) -> None:
    """Select the agent and model this session's durable run names.

    A durable session runs what its record was started with, so opening one
    — from history, a link, a fork — selects the same pair again rather than
    whatever the last chat happened to use. A session whose record names
    neither leaves the current selection alone.

    :param sessions: Session manager holding the active selection.
    :param session_id: The session's task id.
    """
    try:
        from berg_agents.durable_layer.pgtask_host import session_selection
        from berg_agents.ui.selection import write_selection

        selection = await session_selection(session_id)
        if selection["agent"] or selection["model"]:
            sessions.active_agent = selection["agent"] or None
            if selection["model"]:
                sessions.active_model = selection["model"]
            write_selection(
                agent=selection["agent"] or None, model=selection["model"]
            )
    except Exception as exc:
        logger.warning("Session selection restore skipped: %s", exc)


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
    except Exception as exc:  # ruff: ignore[blind-except] - a broken authored file is not a dead chat
        logger.warning("Authored capabilities not loaded: %s", exc)
        return []


def _resolve_session_agent(
    *,
    harness: Any,
    sessions: SessionManager,
    session_id: str | None,
    registry: Any,
    fingerprint: tuple[Any, ...],
    model_id: str,
    plugin_tools: Any,
    disabled_mcp: Any,
    disabled_skills: Any,
    active_agent: str | None,
    active_agent_description: str | None,
) -> Any:
    """Return the agent this session runs, spec-defined or built-in.

    One decision point for the whole chat path: a spec agent
    (``.berg-agents/agents/*.yaml``) is assembled from its spec, and
    everything else from the built-in builder. Both keep the same
    toolset, plan store and capabilities - the spec only swaps the model
    and the instructions.

    :param harness: Shared harness (holds the agent registry).
    :param sessions: Session store (workspace root).
    :param session_id: Session the agent belongs to.
    :param registry: Process-wide run registry (holds session runtimes).
    :param fingerprint: Identity of this agent for the session.
    :param model_id: Active model id, for the built-in builder.
    :param plugin_tools: Plugin-contributed tools for the chat role.
    :param disabled_mcp: MCP server keys withheld this turn.
    :param disabled_skills: Skill ids withheld this turn.
    :param active_agent: Persona/spec agent selected via the API.
    :param active_agent_description: That selection's description.
    :return: The built agent, cached in the session's runtime.
    """
    spec_builder = _spec_agent_builder(harness, active_agent)
    if spec_builder is not None:
        agent = spec_builder(
            root_dir=sessions._harness_root_dir(),
            plugin_tools=plugin_tools,
            disabled_mcp=disabled_mcp,
            disabled_skills=disabled_skills,
            session_id=session_id,
        )
        logger.info(
            "spec agent %r built for %s",
            active_agent,
            session_id or "(no session)",
        )
    else:
        agent = build_chat_agent(
            model_id,
            root_dir=sessions._harness_root_dir(),
            plugin_tools=plugin_tools,
            disabled_mcp=disabled_mcp,
            disabled_skills=disabled_skills,
            active_agent=active_agent,
            active_agent_description=active_agent_description,
            session_id=session_id,
            delegate_model=getattr(sessions, "delegate_model", "") or None,
        )
    _track_context_usage(agent, session_id)
    if session_id:
        registry.put(
            SessionRuntime(
                session_id=session_id, agent=agent, fingerprint=fingerprint
            )
        )
    return agent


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


def _track_context_usage(agent: Any, session_id: str | None) -> None:
    """Report the chat agent's context usage into the gauge holder.

    ``ReportContextUsage`` already emits ``ContextUsageEvent`` on every
    model request; without a subscriber nothing read it, so the user
    could not see the context filling or compaction arriving. This is
    that subscriber. Failure-isolated: the gauge must never break chat.

    :param agent: The chat agent (carries the capability's event bus).
    :param session_id: Session the readings are attributed to.
    """
    if not session_id:
        return
    try:
        from berg_agents.ui import context_usage
        from pydantic_ai_harness.compaction import ContextUsageEvent

        def _on_usage(ctx: Any, event: Any) -> None:
            # pydantic-ai delivers more than ContextUsageEvent to a
            # handler registered by type (PartStartEvent and friends
            # arrive too), so filter on the fields we actually read
            # rather than trusting the subscription's type.
            if not hasattr(event, "used_tokens"):
                return
            context_usage.record(session_id, event)

        # NOTE: handler FIRST. `on_event(event_type, handler)` registers
        # the handler as an extra *event type* and silently fires never —
        # which is exactly what happened before this was caught.
        agent.on_event(_on_usage, ContextUsageEvent)
    except Exception as exc:
        logger.warning(f"Context usage gauge unavailable: {exc}")


async def _answer_delegated_approval(request: Request) -> Response:
    """Answer a delegated child's gated write from the user's decision.

    The approval card renders through berg's ordinary approval surface,
    but it is answered here rather than in the deferred batch: the
    pending call belongs to a *child* run the parent's batch cannot
    reach, which is why the click previously left the write pending
    forever. The decision travels to the resolver awaiting it inside
    the child's run, and the write then executes normally.

    :param request: FastAPI request; body is
        ``{"call_id": str, "approved": bool}``. No ``?session=``: the
        pending write is keyed on the call id, which is unique across
        the process.
    :return: Success dict, or a JSON error response.
    """
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"detail": "Body must be JSON: {call_id, approved}"},
        )
    call_id = str((body or {}).get("call_id", "") or "")
    approved = bool((body or {}).get("approved", False))
    if not call_id:
        return JSONResponse(
            status_code=400, content={"detail": "call_id is required"}
        )
    if resolve_write_approval(call_id, approved=approved):
        return JSONResponse(content={"resolved": True, "callId": call_id})
    # Nothing waiting means the decision is spent: the run ended, the
    # call was answered already, or the task was stopped underneath
    # the card. Say so rather than reporting a success that changes
    # nothing.
    return JSONResponse(
        status_code=409,
        content={
            "detail": "No delegated task is waiting on that call",
            "stale": True},
    )


async def _answer_delegated_question(request: Request) -> Response:
    """Answer the question a delegated task is waiting on, or say why not.

    A delegated task that calls ``ask_parent`` blocks and is backgrounded;
    the harness's own ``answer_task`` tool is the model-facing route to
    answering it. This is the user-facing one, so the answer does not
    depend on the chat model choosing to forward it - the question is
    already on the wire as a ``data-delegation-question`` chunk, and this
    is what the card it renders calls.

    It is a separate request rather than a deferred-resume on
    ``/api/chat/stream`` on purpose: the parent run is still LIVE and
    streaming while the task waits, so a resume body would be read as
    steering instead. Stale is a 409, not a silent success: the run may
    have ended between the card being drawn and the user answering, and
    the client then expires the card.

    :param request: FastAPI request; body is
        ``{"task_id": str, "answer": str}`` and ``?session=`` names the
        session.
    :return: Success dict, or a JSON error response.
    """
    session_id = request.query_params.get("session")
    run = (
        request.app.state.run_registry.live_run(session_id)
        if session_id
        else None
    )
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"detail": "Body must be JSON: {task_id, answer}"},
        )
    task_id = str((body or {}).get("task_id", "") or "")
    answer = str((body or {}).get("answer", "") or "")
    if not task_id:
        return JSONResponse(
            status_code=400, content={"detail": "task_id is required"}
        )
    if run is None:
        return JSONResponse(
            status_code=409,
            content={
                "detail": "No live run is holding that question",
                "stale": True},
        )
    if not run.answer_delegated_question(task_id, answer):
        return JSONResponse(
            status_code=409,
            content={
                "detail": "That task is no longer waiting for an answer",
                "stale": True},
        )
    # A Response on every branch, so the route needs no response_model and
    # FastAPI never tries to build one from a union of a Response and a dict.
    return JSONResponse(content={"answered": True, "taskId": task_id})


async def _delegated_task_action(request: Request, action: str) -> Response:
    """Steer or stop a delegated task, or say why not.

    The shared body of the two delegated-task endpoints, because both do
    the same three things: read the live run, find the task, act. They
    differ only in the action, and a separate route each is what keeps
    the two verbs honest on the wire.

    Both act on the owner directly rather than through the chat model, for
    the same reason the answer endpoint does: the parent run is live and
    streaming while the task works, so anything routed through the model
    would arrive a step late or not at all.

    :param request: FastAPI request; body is ``{"task_id": str}`` plus
        ``message`` for steering, and ``?session=`` names the session.
    :param action: ``"message"`` or ``"cancel"``.
    :return: Success or a JSON error response.
    """
    session_id = request.query_params.get("session")
    run = (
        request.app.state.run_registry.live_run(session_id)
        if session_id
        else None
    )
    try:
        body = await request.json()
    except Exception:
        expected = "message" if action == "message" else "force"
        return JSONResponse(
            status_code=400,
            content={"detail": f"Body must be JSON: {{task_id, {expected}}}"},
        )
    task_id = str((body or {}).get("task_id", "") or "")
    if not task_id:
        return JSONResponse(
            status_code=400, content={"detail": "task_id is required"}
        )
    if run is None:
        return JSONResponse(
            status_code=409,
            content={"detail": "No live run holds that task", "stale": True},
        )

    if action == "message":
        message = str((body or {}).get("message", "") or "")
        if not message.strip():
            return JSONResponse(
                status_code=400, content={"detail": "message is required"}
            )
        if not run.message_delegated_task(task_id, message):
            return JSONResponse(
                status_code=409,
                content={
                    "detail": "That task is not running, so it cannot be steered",
                    "stale": True},
            )
        return JSONResponse(content={"steered": True, "taskId": task_id})

    # A graceful stop lets the current step finish; force interrupts it.
    # The force flag is opt-in so a mis-click does not tear a half-written
    # file.
    force = bool((body or {}).get("force", False))
    if not await run.cancel_delegated_task(task_id, force=force):
        return JSONResponse(
            status_code=409,
            content={
                "detail": "That task is not running, so there is nothing to stop",
                "stale": True},
        )
    return JSONResponse(
        content={"cancelled": True, "taskId": task_id, "force": force}
    )


def register_delegation_routes(router: APIRouter) -> None:
    """Register the routes that act on a delegated task, not on the run.

    A delegated task outlives the tool call that started it, so these
    three verbs - answer its question, steer it, stop it - are separate
    requests rather than part of a resume body. Each body lives in
    :func:`_answer_delegated_question` or :func:`_delegated_task_action`,
    so this is a routing table and nothing else.

    :param router: Router to attach endpoints to.
    """

    @router.post("/api/chat/delegation-answer")
    async def chat_delegation_answer(request: Request) -> Response:
        """Answer a delegated task's question from the user's card."""
        return await _answer_delegated_question(request)

    @router.post("/api/chat/delegation-message")
    async def chat_delegation_message(request: Request) -> Response:
        """Steer a running delegated task with a message from the user."""
        return await _delegated_task_action(request, "message")

    @router.post("/api/chat/delegation-cancel")
    async def chat_delegation_cancel(request: Request) -> Response:
        """Stop a running delegated task (``force`` interrupts its step)."""
        return await _delegated_task_action(request, "cancel")


def register_chat_routes(
    router: APIRouter, *, harness: Harness, sessions: SessionManager
) -> None:
    """Register the streaming chat endpoint.

    :param router: Router to attach endpoints to.
    :param harness: Shared harness (single instance per app).
    :param sessions: Session store (active provider/model + root dir).
    """
    # The delegated-task routes are their own registration: they act on a
    # task rather than on the run, and keeping them together is what keeps
    # this function under the complexity ceiling.
    register_delegation_routes(router)

    def _session_agent(
        request: Request,
        *,
        session_id: str | None,
        model_id: str,
        plugin_tools: Any,
        disabled_mcp: Any,
        disabled_skills: Any,
        active_agent: str | None,
        active_agent_description: str | None,
    ) -> Any:
        """Return the session's agent, building it only when it must change.

        Resolving a model, loading skills, connecting MCP toolsets and reading
        Shared Context are the expensive parts of a turn, and none of them
        depend on the message. So they happen once per session and repeat only
        when the configuration they were built from actually changes.

        :param request: The running request (carries the run registry).
        :param session_id: Session the agent belongs to.
        :param model_id: Active provider/model id.
        :param plugin_tools: Plugin-contributed tools.
        :param disabled_mcp: MCP servers the user withheld this turn.
        :param disabled_skills: Skills the user withheld this turn.
        :param active_agent: Persona selected via ``/api/agents/active``.
        :param active_agent_description: That persona's description.
        :return: The session's live agent, reused across turns.
        """
        registry = request.app.state.run_registry
        fingerprint = (
            model_id,
            sessions._harness_root_dir(),
            tuple(getattr(t, "name", repr(t)) for t in plugin_tools),
            frozenset(disabled_mcp),
            frozenset(disabled_skills),
            active_agent,
            active_agent_description or "",
            # A spec agent is rebuilt when its file changes: the source
            # path is part of its identity, so editing the YAML is a
            # different agent and the session picks the new one up.
            _spec_agent_source(harness, active_agent),
        )
        runtime = registry.get(session_id) if session_id else None
        if runtime is not None and runtime.fingerprint == fingerprint:
            return runtime.agent

        # A spec agent (.berg-agents/agents/*.yaml) is assembled from its
        # spec, not from the built-in chat builder: same toolset, same
        # plan store, same capabilities, but the model and instructions
        # the spec declares.
        return _resolve_session_agent(
            harness=harness,
            sessions=sessions,
            session_id=session_id,
            registry=registry,
            fingerprint=fingerprint,
            model_id=model_id,
            plugin_tools=plugin_tools,
            disabled_mcp=disabled_mcp,
            disabled_skills=disabled_skills,
            active_agent=active_agent,
            active_agent_description=active_agent_description,
        )

        logger.info("chat agent built for %s", session_id or "(no session)")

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
        (``plan_task``), then delegates the plan (``delegate_task``), so
        progress, steering points and approvals are streamed rather than
        hidden inside one opaque call.

        The agent, model, and system prompt all come from configuration
        (``.berg-agents/bergagents.jsonc`` and ``.berg-agents/profiles.yaml``) - never
        hardcoded. An optional ``?model=`` query param overrides the model.

        :param request: FastAPI request - VercelAIAdapter inspects the body
            and ``accept`` header to pick the protocol and parse messages.
        :return: StreamingResponse with SSE chunks in Vercel AI protocol.
        """
        # Model override via query param (the body is consumed by the adapter).
        model_id = (
            request.query_params.get("model") or sessions.active_model or ""
        )

        # A durable session's id is its task id: an id the client holds is
        # one it adopted from an earlier turn's response header, and a
        # fresh chat mints nothing until its run exists to name.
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
            )
        except StaleAnswerError as exc:
            # Nothing is parked to answer, or nothing to send: say so
            # plainly instead of failing the request, so the client can
            # expire the card and move on.
            logger.info("stale chat request: %s", exc)
            return JSONResponse(
                status_code=409, content={"detail": str(exc), "stale": True}
            )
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
        if session_id:
            from berg_agents.durable_layer.pgtask_host import turn_state
            from berg_agents.ui.durable_feed import DurableRun

            state = await turn_state(session_id)
            # A pass in flight, or one parked on a gate whose decision is
            # still part of this turn, is followed. A session waiting on
            # the user's next word is NOT: the pass is over and the
            # transcript is the record, so following it would replay a
            # finished turn on every reconnect.
            if state["state"] in {"pending", "running"} or (
                state["state"] == "waiting" and state["waiting_on"] == "gate"
            ):
                return _follow_response(DurableRun(session_id), session_id)
        return FastAPIResponse(status_code=204)

    @router.post("/api/chat/stop")
    async def chat_stop(request: Request) -> dict[str, Any]:
        """Stop the session's live run - the explicit interruption.

        This is the only thing that cancels a run. Closing a stream, reloading
        a page or switching tabs does not: those are readers leaving. What the
        run already completed stays in history and is saved, and the user
        gets control back.

        :param request: FastAPI request (``?session=`` names the session).
        :return: Whether a run was stopped.
        """
        from berg_agents.durable_layer.pgtask_host import turn_state

        session_id = request.query_params.get("session")
        if not session_id:
            return {"stopped": False}
        state = await turn_state(session_id)
        if state["state"] not in LIVE_TASK_STATES:
            return {"stopped": False}
        await DurableRun(session_id).cancel("stopped by user")
        return {"stopped": True}

    @router.post("/api/chat/delegation-approval")
    async def chat_delegation_approval(request: Request) -> Response:
        """Answer a delegated child's gated write from the user's card."""
        return await _answer_delegated_approval(request)

    @router.get("/api/chat/status")
    async def chat_status(request: Request) -> dict[str, Any]:
        """Report the session's run state, including unread steering.

        The browser uses this on mount so the steering strip means the same
        thing after a reload: "the agent has not read this yet".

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
        return await DurableRun(session_id).status()
