"""Live turns: one run per session, run in this process, streamed as it happens.

The run is the request — ``agent.run(...)`` on the event loop, its native
events pushed to a queue the SSE encoder reads. StepPersistence rides
along as the observer (snapshots, step trail, tool-effect ledger) and the
ConversationStore carries the session, so a reload rebuilds the same
transcript and a crash mid-turn leaves a resumable snapshot.

"""

from __future__ import annotations

import asyncio
from collections import OrderedDict
import logging
from typing import Any

logger = logging.getLogger(__name__)

#: One entry per session with a run this process owns. A run lives here
#: only while it can be pushed, steered, approved or resumed - that is,
#: while it is running or parked on a gate. Terminal runs are released
#: (see ``LiveRun._settle``), because a finished turn needs nothing here
#: that its conversation record does not already hold.
_runs: dict[str, LiveRun] = {}

#: The last outcome of one session's run, kept after the run itself is
#: released. ``/api/chat/status`` reads this, so a client that polls
#: after the turn ended still learns whether it failed and why - which
#: is what raises the failure notice. Bounded, oldest first: a failed
#: turn is also written to the conversation record, so a dropped
#: outcome costs the notice, never the turn.
_outcomes: OrderedDict[str, dict[str, Any]] = OrderedDict()

#: How many terminal outcomes to keep. Sized for the sessions a person
#: has open, not for every session ever.
_OUTCOME_HISTORY = 128

#: The states a run cannot leave: it is over, and nothing is coming.
_TERMINAL_STATES = frozenset({"done", "failed"})


#: What the fabrication gate decided: the corrected prompt to retry with,
#: this sentinel when the turn must fail, or None when there is nothing to
#: correct.
class _GateFailed:
    """A turn that must fail, distinguished from a corrected prompt."""

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "<gate: failed>"


_GATE_FAILED = _GateFailed()


#: How many times one turn is corrected for narrating tool results it
#: never called for, before the turn fails. Two corrections is a model
#: that heard the instruction and ignored it twice; more is a loop.
_FABRICATION_RETRIES = 2

#: How much of the invented tool-result text is quoted back to the
#: model. Enough to recognise its own words, not so much that the
#: correction is another wall of JSON.
_FABRICATION_QUOTE_CHARS = 400


def _voice_turn_notes(messages: list[Any]) -> list[Any]:
    """Move berg's failure notes from the model's voice into berg's.

    A note before today was written as a ``ModelResponse`` with a
    ``TextPart``, which is the MODEL's voice: the transcript read as the
    agent explaining its own failure. It is a statement berg makes ABOUT
    the turn, and it belongs in the application's voice as a system prompt
    part - which is also what makes the UI render it as a System bubble
    rather than an answer.

    Read-side rather than write-side, because the notes already stored are
    in the wrong voice and rewriting the record to fix a display would be
    a data change for a cosmetic one. Applied beside the tool-result strip,
    on the same one path a restore takes.

    :param messages: The pass's messages.
    :return: The same messages with every note re-voiced.
    """
    from pydantic_ai.messages import ModelRequest, SystemPromptPart

    voiced: list[Any] = []
    for message in messages:
        if getattr(message, "kind", None) != "response":
            voiced.append(message)
            continue
        parts = list(getattr(message, "parts", None) or [])
        if not parts or not all(_is_turn_note_part(part) for part in parts):
            voiced.append(message)
            continue
        voiced.append(
            ModelRequest(
                parts=[
                    SystemPromptPart(content=str(getattr(part, "content", "")))
                    for part in parts
                ]
            )
        )
    return voiced


def _is_turn_note_part(part: Any) -> bool:
    """Whether a part is one of berg's failure notes.

    :param part: One message part.
    :return: True when it is a note, by the text only notes carry.
    """
    return type(part).__name__ == "TextPart" and "This turn failed:" in str(
        getattr(part, "content", "") or ""
    )


def _strip_tool_result_text(messages: list[Any]) -> list[Any]:
    """Drop prose parts that are really tool output, before recording.

    A replayed pass - a parked run resumed from its record - hands the
    model the calls it already made, and the toolset's results come back
    folded into the response's own text: one assistant message carrying
    93 KB of file contents next to the 25 tool calls that produced them.
    Recorded that way, a restore renders it as agent prose, which is the
    raw-JSON wall the transcript showed. Those results belong to the
    request message answering the calls, never to the model's words, so
    the part is not written.

    :param messages: The pass's messages.
    :return: The same messages with tool-result prose removed.
    """
    marker = "<function_results>"
    for message in messages:
        parts = getattr(message, "parts", None)
        if not parts or getattr(message, "kind", None) != "response":
            continue
        kept = [
            part for part in parts if not _is_tool_result_text(part, marker)
        ]
        if len(kept) != len(parts):
            message.parts = kept
    return messages


def _is_tool_result_text(part: Any, marker: str) -> bool:
    """Whether a part is tool output folded into a message's prose.

    :param part: One message part.
    :param marker: The toolset's own result-wrapper opening tag.
    :return: True when the part is text and its content is tool output.
    """
    if type(part).__name__ != "TextPart":
        return False
    content = getattr(part, "content", None)
    return isinstance(content, str) and marker in content


#: How long a named call's arguments may run in the operator's note.
_MAX_NAMED_ARGS_CHARS = 80


def _short_args(call: Any) -> str:
    """A call's arguments in one short line, for naming it to the model.

    A name plus the key it touched: ``read_file(/path/a.py)``. Enough for
    the model to know WHICH call went unverified and re-run it, without
    echoing a whole argument blob into the prompt.

    :param call: The unanswered ``ToolCallPart``.
    :return: The call's arguments, truncated.
    """
    import json

    try:
        raw = json.dumps(getattr(call, "args", None) or {}, default=str)
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - naming only
        raw = "{...}"
    if len(raw) > _MAX_NAMED_ARGS_CHARS:
        return f"{raw[: _MAX_NAMED_ARGS_CHARS - 3]}..."
    return raw


def close_unprocessed_tool_calls(
    conversation: Any, known_returns: Any
) -> list[str]:
    """Close out tool calls a crashed pass left unanswered.

    A turn interrupted between "the model called these tools" and "their
    results came back" leaves calls with no answer in the history, and
    pydantic-ai then REFUSES every later turn: "Cannot provide a new user
    prompt when the message history contains unprocessed tool calls."
    That is not a rare state - it is what a reloaded dev server, a crash
    or a stopped run leaves behind - and it blocked every send from then
    on, which reads to the user as the chat dying silently.

    The remedy is the one the error itself names, taken in the order that
    preserves work: a call whose result was already RECORDED is closed
    with that result, so the model keeps what it read. A call whose
    result was never recorded is closed with a note saying so.

    The return value is the part that matters more than the repair. Making
    the history consistent makes the turn LEGAL; it does not make the
    model acknowledge the gap. Observed: 25 calls closed, 22 with real
    results and 3 without, and the next pass reported the work finished
    without re-running anything - the 22 real results outweighed the 3
    notes in the model's reading. So the names of the calls closed WITHOUT
    a recorded result are returned, and the caller names them to the model
    expressly: tool-return prose is one voice among many, an operator
    instruction is the one the model will not argue with.

    :param conversation: The session's conversation, mutated in place.
    :param known_returns: ``{tool_call_id: ToolReturnPart}`` recovered
        from the transcript and any earlier pass.
    :return: Human-readable names of the calls closed without a recorded
        result; empty when every closed call had one.
    """
    from pydantic_ai.messages import ModelRequest, ToolCallPart, ToolReturnPart

    messages = list(getattr(conversation, "messages", None) or [])
    if not messages:
        return []
    answered: set[str] = set()
    for message in messages:
        if getattr(message, "kind", "") != "request":
            continue
        for part in getattr(message, "parts", None) or []:
            call_id = getattr(part, "tool_call_id", None)
            if isinstance(part, ToolReturnPart) and call_id:
                answered.add(call_id)
    # Only the LAST assistant message can hold unprocessed calls: an
    # earlier one is always followed by the request that answered it.
    open_calls: list[ToolCallPart] = []
    for message in reversed(messages):
        if getattr(message, "kind", "") != "response":
            continue
        for part in getattr(message, "parts", None) or []:
            if not isinstance(part, ToolCallPart):
                continue
            if getattr(part, "tool_call_id", None) in answered:
                continue
            open_calls.append(part)
        break
    if not open_calls:
        return []
    returns: list[ToolReturnPart] = []
    unverified: list[str] = []
    for call in open_calls:
        call_id = str(getattr(call, "tool_call_id", ""))
        recorded = known_returns.get(call_id) if known_returns else None
        if recorded is not None:
            returns.append(recorded)
            continue
        unverified.append(
            f"{getattr(call, 'tool_name', 'tool')}({_short_args(call)})"
        )
        # The result was never recorded: say so DIRECTIVELY, not as an
        # aside. The wording here is the whole fix. A soft note ("re-run
        # it if you still need it") reads as optional next to the pass's
        # own prose claiming the work was done - which is exactly what
        # happened: the model reported a file as written on the strength
        # of prose it had written before the call was ever answered. The
        # note has to name the work UNVERIFIED and forbid reporting it.
        returns.append(
            ToolReturnPart(
                tool_name=getattr(call, "tool_name", "tool"),
                content=(
                    "[berg] TOOL RESULT LOST - the previous turn was "
                    "interrupted before this call returned, so its output "
                    "was never recorded. Its result is UNKNOWN and the work "
                    "it performed is UNVERIFIED: do NOT assume this call "
                    "succeeded, and do NOT report it as done. Re-run the "
                    "call (or the work it stood for) and confirm the "
                    "outcome before telling the user anything about it."
                ),
                tool_call_id=call_id,
            )
        )
    conversation.messages = [*messages, ModelRequest(parts=[*returns])]
    logger.info(
        "Closed %d unprocessed tool call(s) on session %s (%d without a "
        "recorded result)",
        len(returns),
        conversation.conversation_id,
        len(unverified),
    )
    return unverified


def _unbounded_usage() -> Any:
    """No request limit for a turn - the session's whole history counts.

    pydantic-ai's default is ``request_limit=50``, and berg carries usage
    CUMULATIVELY on the conversation (it is what a resumed turn reports
    from), so that default is not "50 calls this turn" - it is "50 calls
    EVER, and then this session is dead". A session that has done real
    work dies with

        "The next request would exceed the request_limit of 50"

    and every later send in it fails the same way, permanently. There is
    no model error to fix and nothing the user can do but start over,
    which is a session deleted for arithmetic rather than for a reason.

    A limit that kills the conversation is worse than no limit: the
    runaway and wall-clock guards are what bound a loop, and the user
    holding Stop is what bounds everything else.

    :return: ``UsageLimits`` with no request cap.
    """
    from pydantic_ai.usage import UsageLimits

    return UsageLimits(request_limit=None)


def _describe_model(model_id: str) -> str:
    """Name the model a turn ran on, with where its endpoint is.

    A bare "Connection error." tells the user nothing they can act on.
    The questions that matter are which model, under which provider, at
    which URL — and each of those fails differently: an unset env var
    leaves the literal ``{env:VAR}`` as the URL, a typo names a provider
    that does not exist, a local model that is not loaded refuses the
    connection. The detail names all three so the answer does not have
    to be guessed from a log nobody can open.

    :param model_id: The model id this turn resolved, or "" for none.
    :return: A short human-readable clause, or "" when nothing resolved.
    """
    if not model_id:
        return ""
    try:
        from berg_agents.providers.registry import resolve_model

        resolved = resolve_model(model_id)
        base_url = str(resolved.get("base_url") or "")
        # An unresolved placeholder is its own failure and reads as one:
        # the endpoint was never substituted, usually an unset env var
        # or a config typo in the ${env:VAR} syntax.
        suspicious = "{env:" in base_url or not base_url
        location = f" at {base_url}" if base_url else ""
        if suspicious:
            location += (
                " <- this is an UNRESOLVED placeholder, not an endpoint: "
                "check the ${env:VAR} spelling and that the variable is set"
            )
        return f'model "{model_id}" via provider "{resolved.get("_provider") or resolved.get("provider") or "openai"}"{location}'
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - naming only
        # An unresolvable model is the most useful failure of all: it
        # means no provider declares this id.
        return (
            f'model "{model_id}" (not resolvable: {type(exc).__name__}: {exc})'
        )


def _failure_detail(exc: Exception, model_id: str, session_id: str) -> str:
    """A failure a developer can act on, not a one-word message.

    Keeps the original error verbatim — it is the primary fact — and
    appends what was being attempted when it happened, so the same
    "Connection error." is distinguishable from "this model is not
    declared", "this endpoint is unset" and "the key was refused".

    A provider error also names the RETRIES berg already spent. Without
    that, a transient 500 exhausts its attempts with backoff and the user
    finally sees the provider's own text, which reads as one failure -
    so nobody can tell "the provider hiccuped" from "the provider is
    gone" without timing it themselves.

    :param exc: The exception the pass raised.
    :param model_id: The model the turn ran on.
    :param session_id: The session, so the failure can be found again.
    :return: The detail to record and to show.
    """
    raw = str(exc) or type(exc).__name__
    described = _describe_model(model_id)
    scope = [
        part
        for part in (
            described,
            f"session {session_id}" if session_id else "",
            _retry_note(exc),
            f"{type(exc).__name__}",
        )
        if part
    ]
    return f"{raw} [{'; '.join(scope)}]"


def _retry_note(exc: Exception) -> str:
    """How many retries a provider error already consumed, if it is one.

    Only a model/transport error is retried, and only berg knows how many
    attempts it spent - the provider's own text says nothing about it.

    :param exc: The exception the pass raised.
    :return: A clause naming the attempts and the budget, or "" when the
        error is not one berg retries.
    """
    if not _is_provider_error(exc):
        return ""
    try:
        from berg_agents.agents.build import _retry_attempts, _retry_max_delay
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - naming only
        return ""
    attempts = _retry_attempts()
    return (
        f"retried {attempts} times, waiting up to {_retry_max_delay():.0f}s, "
        f"before giving up; raise BERG_AGENT_RETRY_ATTEMPTS or "
        f"BERG_AGENT_RETRY_MAX_DELAY for a flakier provider"
    )


def _is_provider_error(exc: Exception) -> bool:
    """Whether this is a model/transport failure berg retries.

    :param exc: The exception the pass raised.
    :return: True for the transient-provider family, False otherwise.
    """
    transient = (
        "ModelRateLimit",
        "ModelUnavailable",
        "ModelServer",
        "ModelConnection",
        "ModelAPIError",
    )
    return any(name in type(exc).__name__ for name in transient)


class LiveRun:
    """One session's live turn: start, answer, steer, cancel, follow."""

    def __init__(self, session_id: str) -> None:
        """Bind the run to its session.

        :param session_id: The conversation's id, which is the run's
            address for every later request.
        """
        self.session_id = session_id
        #: Workspace root the turn's file tools and transcripts bind to.
        self.root_dir: str = "."
        #: The conversation this turn continues, carrying usage and the
        #: calls it is parked on, so a restart resumes rather than loses.
        self.conversation: Any = None
        #: The run's dependencies. ``chat_model`` on them is what the
        #: agent's ``SelectModel`` answers with, so the model this
        #: conversation recorded is read per request step and a change
        #: made mid-run takes effect on the next one.
        self.deps: Any = None
        self.task: asyncio.Task[None] | None = None
        #: Every native event this turn produced, in order. A late
        #: subscriber replays it, then follows the queue.
        self.events: list[Any] = []
        self._queue: asyncio.Queue[Any] = asyncio.Queue()
        self._done = asyncio.Event()
        #: Decisions the run is parked on: {tool_call_id: {...}}.
        self.pending: dict[str, dict[str, Any]] = {}
        self.resumed = asyncio.Event()
        #: The logical agent name the recording capability is built for,
        #: set when a pass starts. Empty until then.
        self.agent_name = ""
        self.state = "idle"
        self.detail = ""
        self.outcome: dict[str, Any] | None = None
        self.cancelled = False
        #: History the last pass built, fed to the next pass.
        self.history: list[Any] = []
        #: Messages the user sent mid-turn; the next pass reads them.
        self._steers: list[str] = []
        #: The live AgentRun, so a steer reaches it mid-turn.
        self._active_run: Any = None
        #: The decisions a resume just took, kept until the pass runs.
        self._answers: dict[str, dict[str, Any]] = {}
        #: Which reader owns this run's feed; one run has one feed.
        self._feed_owner: bool | None = None
        #: The running store write, kept so it is not collected mid-flight.
        self._persist_task: Any = None

    # -- lifecycle ---------------------------------------------------------

    def start(
        self,
        *,
        agent: Any,
        prompt: str,
        model_id: str = "",
        history: Any = None,
        agent_name: str = "",
    ) -> None:
        """Run one turn in the background.

        :param agent: The built agent. It carries no StepPersistence:
            the observer is supplied per pass from `agent_name`, because
            a cached agent must not hand the second pass the first
            pass's observer.
        :param prompt: The user's message.
        :param model_id: Recorded with the outcome.
        :param history: Messages this turn continues from.
        :param agent_name: The logical name recorded on the run's steps.
        """
        self.state = "running"
        self.agent_name = agent_name
        self.task = asyncio.create_task(
            self._run(agent, prompt, model_id, history)
        )

    def resume(
        self,
        *,
        agent: Any,
        model_id: str = "",
        deferred: Any,
        agent_name: str = "",
    ) -> None:
        """Continue a parked turn from the decisions the user just made.

        For a run this process no longer holds: the conversation carries
        the calls it was parked on, and the answers resume it — the same
        pass a live run would have taken, started from the durable half.

        :param agent: The built agent. Carries no StepPersistence; the
            observer is supplied per pass from `agent_name`.
        :param model_id: Recorded with the outcome.
        :param deferred: ``DeferredToolResults`` for the parked calls.
        :param agent_name: The logical name recorded on the run's steps.
        """
        self.pending = {}
        self._answers = {}
        self.resumed.set()
        self.state = "running"
        self.agent_name = agent_name
        self.task = asyncio.create_task(self._resume(agent, model_id, deferred))

    async def _resume(self, agent: Any, model_id: str, deferred: Any) -> None:
        """Drive the resumed pass to its end, as a live run would.

        :param agent: The built agent.
        :param model_id: Recorded with the outcome.
        :param deferred: The decisions to resume with.
        """
        from pydantic_ai.messages import DeferredToolRequests

        kwargs: dict[str, Any] = {
            "output_type": [str, DeferredToolRequests],
            # A resumed pass is the same conversation with the same
            # cumulative usage, so it needs the same unbounded budget.
            "usage_limits": _unbounded_usage(),
            # The per-pass observer, not the cached agent's.
            "capabilities": self._run_capabilities()}
        if self.conversation is not None:
            # A conversation carries its own id; naming one as well is
            # ambiguous.
            kwargs["conversation"] = self.conversation
        else:
            kwargs["conversation_id"] = self.session_id
        if self.deps is not None:
            kwargs["deps"] = self.deps
        try:
            async with agent.run_stream_events(**kwargs) as events:
                self._active_run = getattr(events, "run", None)
                async for event in events:
                    result = getattr(event, "result", None)
                    if result is not None:
                        break
                    self.push(event)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - recorded
            self.state = "failed"
            await self._persist_failure(
                _failure_detail(exc, model_id, self.session_id),
                list(self.history or []),
                exc,
            )
            self.detail = _failure_detail(exc, model_id, self.session_id)
            # Logged for the same reason the live path logs it: a resumed
            # pass that fails is a failed turn, and the terminal is where
            # the operator looks.
            logger.exception("resumed turn FAILED: %s", self.detail)
            self.outcome = {
                "kind": "run",
                "detail": self.detail,
                "success": False}
            await self._settle()
            self._done.set()
            return
        await self._finish_pass(result)
        self.state = "done"
        self.outcome = None
        await self._settle()
        self._done.set()

    def _run_capabilities(self) -> list[Any]:
        """The capabilities ONE pass runs with.

        StepPersistence is a per-run observer: it holds the run's frontier
        and snapshots each settled step. The agent is now built once per
        session and cached, so carrying the observer on it would hand the
        second pass the first pass's observer — run 2's steps recorded
        against run 1's frontier. Building one here makes its lifetime
        the pass.

        The store is shared process-wide (`step_store()` caches it), so
        this is one small object per pass, not one database handle.

        An unavailable observer returns empty rather than raising: the
        pool is started by the server's lifespan and absent in a bare
        process, and a turn must not be lost to its own recorder.

        :return: The recording capability, or empty when it cannot build.
        """
        try:
            from berg_agents.durable_management import step_store

            recording = step_store.persistence_capability(
                self.agent_name or "general"
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a turn outlives its recorder
            logger.warning("step recording unavailable this pass: %s", exc)
            return []
        return [recording] if recording is not None else []

    async def _run(
        self, agent: Any, prompt: str, model_id: str, history: Any
    ) -> None:
        """Drive the turn: run until it completes or parks on a gate.

        A pass that ends on ``DeferredToolRequests`` parks the run — the
        pending calls are kept, and the next request's decisions resume
        it into another pass, exactly as the client answers one card at
        a time.
        """
        from pydantic_ai.messages import (
            DeferredToolRequests,
            DeferredToolResults,
        )

        kwargs: dict[str, Any] = {
            "output_type": [str, DeferredToolRequests],
            # The session's usage is cumulative, so the library default
            # would become a per-session death (see _unbounded_usage).
            "usage_limits": _unbounded_usage(),
            # The per-pass observer, not the cached agent's.
            "capabilities": self._run_capabilities()}
        if self.conversation is not None:
            # Continue the session's own conversation - its usage and any
            # calls it is parked on travel with it, which a rebuilt
            # message list cannot carry. The conversation carries its own
            # conversation_id, so passing one here too is ambiguous.
            kwargs["conversation"] = self.conversation
        else:
            kwargs["conversation_id"] = self.session_id
            if history:
                kwargs["message_history"] = list(history)
        if self.deps is not None:
            kwargs["deps"] = self.deps
        current = prompt
        # How many times this turn has been caught narrating tool results
        # it never called for. Bounded, so a model that will not stop is
        # failed with a named reason rather than looping.
        fabrications = 0
        while not self.cancelled:
            # Read the choice again before each pass: the user may have
            # picked another model while this run was parked or working.
            await self._refresh_recorded_model()
            try:
                # The native event stream: every event this pass produces
                # is pushed as it arrives, so the browser follows the turn
                # while it happens instead of waiting for it to finish.
                # The iterator ends with one result event, which is the
                # pass's outcome — the same events and result a recorded
                # run would have produced.
                async with agent.run_stream_events(current, **kwargs) as events:
                    self._active_run = getattr(events, "run", None)
                    async for event in events:
                        result = getattr(event, "result", None)
                        if result is not None:
                            break
                        self.push(event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - recorded
                self.state = "failed"
                # The turn that just died is written before anything else:
                # this is the only moment its messages exist anywhere but
                # the browser, and losing them is the disappearance.
                await self._persist_failure(
                    _failure_detail(exc, model_id, self.session_id),
                    list(history or []),
                    exc,
                    prompt,
                )
                # Named, not bare: see _failure_detail. The exception's
                # own text is kept verbatim and what was being attempted
                # rides with it, so "Connection error." is readable as a
                # specific cause instead of a generic one.
                self.detail = _failure_detail(exc, model_id, self.session_id)
                # LOGGED, not just carried. This is the line that makes a
                # failed turn visible in the terminal at the moment it
                # fails. Without it the failure lives only on this
                # in-process object, which `forget` drops at the end of
                # the turn, so the operator's log holds nothing but 200
                # OKs while the user's messages disappear. Observed: a
                # provider 500 on a live turn, recorded in
                # step_persistence_events.error and nowhere else.
                logger.exception("turn FAILED: %s", self.detail)
                self.outcome = {
                    "kind": "run",
                    "detail": self.detail,
                    "success": False}
                break
            output = getattr(result, "output", None)
            if isinstance(output, DeferredToolRequests):
                # Park: the run holds these calls until the user decides.
                self.pending = _pending_calls(output)
                self.state = "waiting"
                self.detail = "waiting on approval"
                await self._finish_pass(result)
                self.resumed.clear()
                await self.resumed.wait()
                if self.cancelled:
                    break
                resume = self._resume_payload()
                kwargs["deferred_tool_results"] = DeferredToolResults(
                    approvals=resume["approvals"], calls=resume["calls"]
                )
                # The resume continues the SAME turn: the pass's history
                # travels with it, or the provider is handed tool results
                # for a conversation it cannot see.
                if self.conversation is not None:
                    kwargs["conversation"] = self.conversation
                else:
                    kwargs["message_history"] = list(self.history)
                self.state = "running"
                current = _steer_text(self)
                continue
            # A pass that reports tool results for calls it never made is
            # not a turn berg accepts. It is caught here rather than
            # trusted, because the cost of trusting it is a conversation
            # about files that do not exist and a write the user is told
            # happened. The model is told what it did and asked to use
            # its tools; if it will not, the turn fails rather than
            # fabricating again.
            # A pass that reports tool results for calls it never made is
            # not a turn berg accepts, so it is checked here rather than
            # trusted: see _guard_against_fabrication.
            gate = await self._guard_against_fabrication(
                result,
                attempt=fabrications,
                kwargs=kwargs,
                model_id=model_id,
                history=history,
                prompt=prompt,
            )
            if gate is _GATE_FAILED:
                fabrications += 1
                break
            if gate is not None:
                fabrications += 1
                current = gate
                continue
            # A message sent while this pass ran is steering, and it is
            # not an interruption: it waits for the boundary and the work
            # continues. It used to be drained only at a park, so a
            # message sent mid-pass was dropped outright when the turn
            # ended normally - the user's words simply not happening,
            # which reads as the run having ignored them.
            steered = _steer_text(self)
            if steered:
                self._carry_into_next_pass(kwargs)
                current = steered
                continue
            await self._finish_pass(result)
            self.state = "done"
            self.outcome = None
            break
        await self._settle()
        self._done.set()

    async def _guard_against_fabrication(
        self,
        result: Any,
        *,
        attempt: int,
        kwargs: dict[str, Any],
        model_id: str,
        history: Any,
        prompt: str,
    ) -> Any:
        """Reject a pass that narrates tool results it never called for.

        The cost of accepting one is a conversation about files that do
        not exist and a write the user is told happened - the failure mode
        the observed turn showed. So the pass is logged, the model is told
        what it did and asked to use its tools, and if it will not, the
        turn fails rather than fabricating again.

        The fabricated pass is kept in the conversation so the model sees
        its own words; the correction is the prompt for the next pass.

        :param result: The pass that just ran.
        :param attempt: How many times this turn has already been caught.
        :param kwargs: The run's keyword arguments, re-pointed in place.
        :param model_id: Recorded with the failure.
        :param history: The turn's prior messages, for the failure write.
        :param prompt: The turn's user message, for the failure write.
        :return: The corrected prompt to retry with, ``_GATE_FAILED`` when
            the turn must fail, or ``None`` when there is nothing to
            correct.
        """
        invented = _fabricated_tool_results(result)
        if not invented:
            return None
        caught = attempt + 1
        logger.error(
            "turn %s narrated %d tool result(s) it never called for "
            "(attempt %d)",
            self.session_id,
            len(invented),
            caught,
        )
        if caught <= _FABRICATION_RETRIES:
            conversation = getattr(result, "conversation", None)
            if conversation is not None:
                self.conversation = conversation
                kwargs["conversation"] = conversation
            else:
                self.history = list(result.all_messages())
                kwargs["message_history"] = list(self.history)
            self.state = "running"
            return _fabrication_feedback(invented)
        detail = (
            "the model described tool results for tool calls it never "
            f"made, {caught} times, after being told to use its tools "
            f"[model {model_id or 'unknown'}; session {self.session_id}]"
        )
        self.state = "failed"
        await self._persist_failure(detail, list(history or []), None, prompt)
        self.detail = detail
        logger.error("turn FAILED: %s", detail)
        self.outcome = {"kind": "run", "detail": detail, "success": False}
        return _GATE_FAILED

    def _carry_into_next_pass(self, kwargs: dict[str, Any]) -> None:
        """Close the finished pass and carry it into the next one.

        A message sent while a pass ran is steering, and it is not an
        interruption: it waits for the boundary and the work continues.
        It used to be drained only at a park, so a message sent mid-pass
        was dropped outright when the turn ended normally - the user's
        words simply not happening, which reads as the run having ignored
        them. The pass is finished (so its messages and conversation are
        current) and the run kwargs are re-pointed at what it produced,
        exactly as the resume path does.

        :param kwargs: The run's keyword arguments, updated in place.
        """
        if self.conversation is not None:
            kwargs["conversation"] = self.conversation
        else:
            kwargs["message_history"] = list(self.history)
        self.state = "running"

    async def _finish_pass(self, result: Any) -> None:
        """Take the pass's conversation, persist it, and keep the run resumable.

        The conversation is what a later pass - or another process after a
        restart - continues from, so the pass's usage and the calls it is
        parked on ride the record, not just this object's memory. Without
        them a restart leaves a parked run with no record that it was
        waiting, and the card is gone.

        :param result: The agent result whose messages end this pass.
        """
        self.history = list(getattr(result, "all_messages", list)())
        conversation = getattr(result, "conversation", None)
        if conversation is not None:
            self.conversation = conversation
            await self._persist_state(conversation)
        await self._persist()

    async def _persist_state(self, conversation: Any) -> None:
        """Carry the conversation's usage and parked calls onto the record.

        :param conversation: The pass's conversation.
        """
        try:
            from berg_agents.durable_management import conversation_store

            store = conversation_store.get_store(self.root_dir)
            await store.save_conversation_state(self.session_id, conversation)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
            logger.warning("conversation state skipped: %s", exc)

    async def _persist(self) -> None:
        """Write the pass's messages to the store, so a reload rebuilds it.

        The conversation record is the session; the JSONL transcript is
        the append-only copy beside it. Both are failure-isolated: a
        store hiccup must never end a turn that already ran.
        """
        if not self.history:
            return
        try:
            from berg_agents.durable_management import (
                conversation_store,
                transcripts,
            )
            from berg_agents.durable_management.projects import resolve_project

            root = self.root_dir
            transcripts.append_new_messages(
                self.session_id, resolve_project(root), self.history
            )
            store = conversation_store.get_store(root)
            await conversation_store.record_turn(
                store, self.session_id, self.history
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
            logger.warning("session persist skipped: %s", exc)

    async def _persist_failure(
        self,
        detail: str,
        prior: list[Any],
        exc: BaseException | None = None,
        prompt: str = "",
    ) -> None:
        """Write the turn that failed, so a reload still shows it.

        A pass that dies mid-stream writes nothing: ``_finish_pass`` is
        never reached, so the store holds only the turns before it and
        the user's message and the partial answer exist nowhere but the
        browser. Reloading then shows a conversation that skips the turn
        - the disappearance this fixes.

        The library's own record of the run comes first: an
        ``AgentRunError`` - a model API error, a usage limit - carries the
        run's ``conversation``, including the response it was cut off in
        the middle of with ``state='interrupted'``. That is the turn as it
        actually happened, so it is what gets stored, and the failure note
        is appended to it rather than replacing it. Only an exception that
        carries no conversation falls back to rebuilding the user's
        message from the prompt and closing with the note.

        Failure-isolated. A store hiccup here must not mask the
        exception that is already being reported.

        :param detail: Why the turn failed, named by ``_failure_detail``.
        :param prior: The messages this turn continued from.
        :param exc: The exception that ended the turn, when it may carry
            the run's conversation.
        :param prompt: The user's message, for the fallback.
        """
        from pydantic_ai.messages import ModelRequest, UserPromptPart

        # The run's own conversation: everything it did before the
        # failure, partial response included.
        conversation = getattr(exc, "conversation", None) if exc else None
        partial = list(getattr(conversation, "messages", None) or [])
        if partial:
            messages = [*partial, _failed_turn_note(detail)]
        else:
            messages = list(prior)
            if prompt:
                messages.append(
                    ModelRequest(parts=[UserPromptPart(content=prompt)])
                )
            messages.append(_failed_turn_note(detail))
        try:
            from berg_agents.durable_management import (
                conversation_store,
                transcripts,
            )
            from berg_agents.durable_management.projects import resolve_project

            root = self.root_dir
            transcripts.append_new_messages(
                self.session_id, resolve_project(root), messages
            )
            store = conversation_store.get_store(root)
            await conversation_store.record_turn(
                store, self.session_id, messages
            )
            logger.error(
                "failed turn persisted for the record: %s", self.session_id
            )
        except Exception as store_exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
            # The original failure is the news; this one is secondary,
            # but it is still logged, because a turn that cannot be
            # written at all is a second loss.
            logger.exception(
                "failed turn could NOT be persisted: %s (%s)",
                self.session_id,
                store_exc,
            )

    def _resume_payload(self) -> dict[str, Any]:
        """What the resume carries: approvals, and results for questions.

        Read from the answers the run took, not from the parked map:
        taking them clears it, and the resume must still carry them.

        :return: ``{"approvals": {...}, "calls": {...}}`` — each keyed by
            tool call id, ready for ``DeferredToolResults``.
        """
        from pydantic_ai.tools import ToolApproved, ToolDenied

        approvals: dict[str, Any] = {}
        results: dict[str, Any] = {}
        for call_id, answer in self._answers.items():
            if answer.get("kind") == "answer":
                # A question's answer is the tool's result, not a decision.
                results[call_id] = answer.get("result")
                continue
            reason = answer.get("reason")
            if answer.get("approved"):
                approvals[call_id] = ToolApproved()
            elif reason:
                approvals[call_id] = ToolDenied(message=str(reason))
            else:
                approvals[call_id] = ToolDenied(
                    message="The user rejected this call."
                )
        return {"approvals": approvals, "calls": results}

    async def _refresh_recorded_model(self) -> None:
        """Carry this conversation's recorded model onto the run's deps.

        The record is the choice; the deps are what the agent's
        ``SelectModel`` answers from. Reading it each pass is what lets a
        pick made while the run is parked - or while it works - apply to
        the next request instead of the build-time one.

        Failure-isolated: an unreadable record leaves the run with the
        model it already had, because a turn must not die over a read.
        """
        if self.deps is None:
            return
        try:
            from berg_agents.durable_management import conversation_store

            store = conversation_store.get_store(self.root_dir)
            view = await store.get(conversation_id=self.session_id)
            self.deps.chat_model = getattr(view.summary, "model", "") or ""
        except Exception:  # ruff: ignore[catch-exception-or-base-exception] - a read blip keeps the current model
            return

    # -- the run's acts ----------------------------------------------------

    def answer(self, calls: dict[str, dict[str, Any]]) -> bool:
        """Take the user's answers for the parked calls.

        :param calls: ``{tool_call_id: {"approved", "reason", "kind",
            "result"}}`` — a decision for an approval, a rendered result
            for a question.
        :return: Whether this run is parked and took them.
        """
        if self.state != "waiting" or not self.pending:
            return False
        # A partial batch waits for the last card: the run must not resume
        # with the calls still on screen unanswered.
        if not set(self.pending) <= set(calls):
            return False
        taken = {
            call_id: {**self.pending[call_id], **calls[call_id]}
            for call_id in calls
        }
        self.pending = {}
        self._answers = taken
        self.resumed.set()
        return True

    def steer(self, text: str) -> bool:
        """Hand a mid-turn message to the model, on its next step.

        Two channels, and both matter. The relay's queue is the one the
        model READS: the steering capability drains it before each model
        request, so the words land between steps instead of waiting for a
        pass boundary - which, one pydantic-ai pass being the entire
        agent loop, meant after the last of the turn's tool calls. The
        run's own list is the one the TRANSCRIPT shows, drained at the
        next boundary, so the conversation records what was said.

        :param text: The user's words.
        :return: Whether this run can still take them.
        """
        if self.state in {"done", "failed"}:
            return False
        # The library's own pending-message queue: the auto-injected
        # PendingMessageDrainCapability drains it into the NEXT model
        # request, so the model reads the steer between its steps rather
        # than at a pass boundary - which, one pass being the whole agent
        # loop, meant after the last of the turn's tool calls.
        run = self._active_run
        if run is not None and hasattr(run, "enqueue"):
            try:
                run.enqueue(text)
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
                logger.warning("steer not delivered mid-turn: %s", exc)
        self._steers.append(text)
        return True

    def cancel(self, reason: str = "stopped by user") -> None:
        """Stop the run: the user's explicit Stop.

        :param reason: Recorded as the outcome's detail.
        """
        self.cancelled = True
        self.state = "cancelled"
        self.detail = reason
        self.outcome = {"kind": "run", "detail": reason, "success": False}
        if self.task is not None and not self.task.done():
            self.task.cancel()
        # A run parked on a gate is not executing: release the wait so the
        # loop observes the cancel and exits instead of hanging.
        self.resumed.set()

    # -- the feed ----------------------------------------------------------

    async def subscribe(self) -> Any:
        """The turn's wire frames: encoded, so a reader gets SSE either way.

        One run, one feed. A second reader — the answer POST that
        resumes the run, a reconnect, a second tab — gets an empty
        stream: the events already belong to the reader holding the
        turn, and two feeds of the same events collide on the wire,
        which the client's message builder rejects.

        :return: Async iterator of ``data: {...}`` frames, or nothing
            when another reader already owns this run's feed.
        """
        from berg_agents.ui.route_handlers.chat import encode_run_stream

        if not self._claim_feed():
            return
        try:
            async for frame in encode_run_stream(self.events_stream()):
                yield frame
        finally:
            self._release_feed()

    def _claim_feed(self) -> bool:
        """Take the run's feed, or report that a reader already holds it."""
        if self._feed_owner is not None:
            return False
        self._feed_owner = True
        return True

    def _release_feed(self) -> None:
        """Hand the feed back, when the holding reader goes away."""
        self._feed_owner = None

    async def events_stream(self) -> Any:
        """The turn's live events, joined where the run is now.

        A reconnecting reader joins rather than replays: the encoder
        consumes the event objects as it writes them, so a second pass
        over the same objects emits ends without starts and the reader's
        message builder rejects the stream. The step store holds the
        durable copy of this turn, and the sessions API replays a finished
        turn from there - which is what a durable record is for.

        :return: Async iterator of pydantic-ai native events, from now on.
        """
        while True:
            if self._done.is_set() and self._queue.empty():
                return
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=0.25)
            except TimeoutError:
                continue
            self.events.append(event)
            yield event

    def push(self, event: Any) -> None:
        """Record one native event of the live run.

        :param event: The pydantic-ai native event.
        """
        self._queue.put_nowait(event)

    # -- status ------------------------------------------------------------

    async def status(self) -> dict[str, Any]:
        """What the run is doing, in the shape the routes answer with."""
        return {
            "live": self.state in {"running", "waiting"},
            "state": self.state,
            "detail": self.detail,
            "outcome": self.outcome,
            "pending": [
                {"tool_call_id": call_id, **decision}
                for call_id, decision in self.pending.items()
            ]}

    async def _settle(self) -> None:
        """Release a finished run from the registry, keeping its outcome.

        A run is registered while something can still be sent to it: a
        push, a steer, an approval, a resume. Once it is over there is
        none of that left, and what it holds - the whole event journal of
        every pass - is memory nothing reads again: a reload rebuilds the
        turn from the conversation record, and the step store keeps the
        durable copy of the run.

        What must survive the release is the OUTCOME, because it is what
        the client's poll after the stream closed reads: whether the turn
        failed, and why. So the status is stored, bounded, oldest first.

        A parked run is not terminal and is left alone: it is waiting for
        a decision, not finished.
        """
        if self.state not in _TERMINAL_STATES:
            return
        payload = await self.status()
        payload.setdefault("generation", 0)
        payload.setdefault("steering", [])
        _runs.pop(self.session_id, None)
        _outcomes.pop(self.session_id, None)
        _outcomes[self.session_id] = payload
        while len(_outcomes) > _OUTCOME_HISTORY:
            _outcomes.popitem(last=False)


def _fabricated_tool_results(result: Any) -> list[str]:
    """The tool-result text a pass wrote for calls it never made.

    A real tool result always travels with the call that produced it: the
    response carries the ``ToolCallPart``, and the request after it carries
    the return. A response carrying result text with NO call of its own is
    not a turn that used its tools - it is a model narrating work it did
    not do, and everything it "got back" is invented. That is what the
    observed turn did: it described reading a directory that does not
    exist, after the tool had answered ``Not a directory``, and quoted a
    sha256 for a write that never happened.

    Only the NEW messages of the pass are examined: history the client
    resent holds the returns of turns that really ran.

    :param result: The pass's result.
    :return: The invented result text, quoted back so the model is told
        what it did.
    """
    marker = "<function_results>"
    messages: list[Any] = []
    for attribute in ("new_messages", "all_messages"):
        getter = getattr(result, attribute, None)
        if callable(getter):
            try:
                messages = list(getter())
            except Exception:  # ruff: ignore[catch-exception-or-base-exception] - guarded
                messages = []
            break
    invented: list[str] = []
    for message in messages:
        parts = list(getattr(message, "parts", None) or [])
        if any(type(part).__name__ == "ToolCallPart" for part in parts):
            continue
        for part in parts:
            if _is_tool_result_text(part, marker):
                invented.append(str(getattr(part, "content", "") or ""))
    return invented


def _fabrication_feedback(invented: list[str]) -> str:
    """What the model is told when it narrates tool results it never got.

    The correction names the failure, quotes a slice of the invented text
    so the model can see its own words, and states the rule: a result may
    only be described once the tool that produced it has been called.

    :param invented: The tool-result text the pass wrote with no calls.
    :return: The prompt to send back as the next pass.
    """
    sample = (invented[0] if invented else "").strip()
    if len(sample) > _FABRICATION_QUOTE_CHARS:
        sample = f"{sample[:_FABRICATION_QUOTE_CHARS]}..."
    return (
        "Your answer is not acceptable and was not used. It reports tool "
        "results for tool calls you never made:\n\n"
        f"{sample or '(tool-result text with no corresponding tool call)'}\n\n"
        "You did not call any tool. Those results are invented, and any "
        "file, directory or hash you named may not exist. Do not describe "
        "what a tool returned unless you actually called it in this turn. "
        "Call the tools you need - read_file, list_directory, grep, "
        "write_file - and answer only from what they really return. If a "
        "tool reports that a path is not a directory or does not exist, "
        "that is the answer: say so, do not fill the gap."
    )


def _failed_turn_note(detail: str) -> Any:
    """The message that closes a turn which failed: why it has no answer.

    One implementation, because a failed turn is stored from more than
    one place and two copies of this text would drift apart - the note
    is what the user reads, and what a later reader of the transcript
    reasons from.

    It is berg's statement ABOUT the turn, written in the application's
    voice as a system prompt part, not an answer the model gave: a
    ``ModelResponse`` reads on the transcript as the agent having
    explained its own failure, which is both false and harder to tell
    apart from what the model actually said. A system part is what the
    UI already renders as a System bubble, so it reads as what it is
    and both the user and a later model request see it.

    :param detail: Why the turn failed, named by ``_failure_detail``.
    :return: The closing message, in the application's voice.
    """
    from pydantic_ai.messages import ModelRequest, SystemPromptPart

    return ModelRequest(
        parts=[SystemPromptPart(content=f"\u274c This turn failed: {detail}")]
    )


def _pending_calls(deferred: Any) -> dict[str, dict[str, Any]]:
    """The calls a parked pass holds, as plain dicts.

    Two kinds park: one that wants a decision (``approvals``) and one that
    wants an answer — an ``ask_user`` question (``calls``). Both wait on
    the user, so both are listed; the kind decides how the answer travels.

    :param deferred: The pass's ``DeferredToolRequests``.
    :return: ``{tool_call_id: {"tool_name", "args", "kind"}}`` with kind
        ``"approval"`` or ``"answer"``.
    """
    out: dict[str, dict[str, Any]] = {}
    for call in list(getattr(deferred, "approvals", None) or []):
        out[str(getattr(call, "tool_call_id", ""))] = {
            "tool_name": getattr(call, "tool_name", ""),
            "args": _call_args(call),
            "kind": "approval"}
    for call in list(getattr(deferred, "calls", None) or []):
        out[str(getattr(call, "tool_call_id", ""))] = {
            "tool_name": getattr(call, "tool_name", ""),
            "args": _call_args(call),
            "kind": "answer"}
    return out


def _call_args(call: Any) -> Any:
    """A parked call's arguments, as the model sent them."""
    args = getattr(call, "args", None)
    if args is None:
        return {}
    return args


def _steer_text(run: LiveRun) -> str:
    """Drain the queued steers into the next pass's prompt."""
    if not run._steers:
        return ""
    text = "\n\n".join(run._steers)
    run._steers.clear()
    return text


def get(session_id: str | None) -> LiveRun | None:
    """The session's live run, when this process owns one.

    :param session_id: The conversation's id.
    :return: The run, or ``None`` — which includes a run that finished
        before this process started, because a reload rebuilds the
        transcript from the store instead.
    """
    if not session_id:
        return None
    return _runs.get(session_id)


def register(run: LiveRun) -> LiveRun:
    """Remember a session's run so later requests reach it."""
    _runs[run.session_id] = run
    return run


def last_status(session_id: str | None) -> dict[str, Any] | None:
    """The outcome a finished run left behind, if this process kept it.

    :param session_id: The conversation's id.
    :return: The status the run ended with, or ``None`` when this
        process never owned a run for it, or has since evicted it.
    """
    if not session_id:
        return None
    return _outcomes.get(session_id)
