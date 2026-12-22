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
import contextlib
import json
from typing import Any

from loguru import logger

#: One entry per session with a run this process owns. A run lives here
#: only while it can be pushed, steered, approved or resumed - that is,
#: while it is running or parked on a gate. Terminal runs are released
#: (see ``LiveRun._settle``), because a finished turn needs nothing here
#: that its conversation record does not already hold.
_runs: dict[str, LiveRun] = {}

#: Subscribers to the set of sessions that currently have a live run. The
#: sidebar used to poll \`/api/chat/status\` once per visible session on an
#: interval; this is the push form of the same question. Each listener holds
#: a queue carrying the full set - a listener that falls behind keeps the
#: freshest snapshot and drops the intermediates, so a slow reader can only
#: ever be momentarily stale, never wedged.
_live_listeners: set[asyncio.Queue[list[str]]] = set()

#: Set when the app begins shutdown; SSE loops exit promptly instead of
#: keeping the lifespan (and uvicorn's stop) waiting on open streams.
_shutdown = asyncio.Event()


def request_live_stream_shutdown() -> None:
    """End every ``/api/chat/live`` stream in this process."""
    _shutdown.set()


def stream_shutdown_requested() -> bool:
    """Whether the process is shutting down (SSE loops should end)."""
    return _shutdown.is_set()


def live_session_ids() -> list[str]:
    """The session ids with a live run registered right now.

    A registered-but-finished run (a stopped one is never released) is
    not live, so a session whose run is over does not light up.
    """
    return sorted(
        sid for sid, run in _runs.items() if run.state in _ACTIVE_RUN_STATES
    )


def waiting_live_session_ids() -> list[str]:
    """The registered runs parked on the user's decision right now."""
    return sorted(sid for sid, run in _runs.items() if run.state == "waiting")


#: Short-lived cache for the durable half of the waiting set: the answer
#: costs a scan of the newest records, and every SSE client wants it.
_durable_waiting_cache: dict[str, Any] = {"at": 0.0, "ids": []}

#: Seconds a durable-waiting answer is reused before rescanning.
_DURABLE_WAITING_TTL = 3.0


async def waiting_session_ids(root_dir: str | None = None) -> list[str]:
    """Every session waiting on a decision, live or durable.

    Live parks cover runs this process holds; durable parks cover the
    same state with no live run, i.e. a restart stranded the park. The
    durable half is cached for a few seconds so N open tabs cost one
    scan, not N.
    """
    waiting = set(waiting_live_session_ids())
    loop = asyncio.get_running_loop()
    now = loop.time()
    if now - float(_durable_waiting_cache["at"]) > _DURABLE_WAITING_TTL:
        try:
            from berg_agents.durable_management import conversation_store

            store = conversation_store.get_store(root_dir)
            ids = await store.parked_session_ids(100)
            _durable_waiting_cache["ids"] = list(ids)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a status read must not break the stream
            logger.info("durable waiting scan skipped: {}", exc)
        _durable_waiting_cache["at"] = now
    waiting.update(_durable_waiting_cache["ids"])
    return sorted(waiting)


async def live_frame(root_dir: str | None = None) -> dict[str, Any]:
    """The full SSE payload: live ids and waiting ids.

    ``waiting`` is a superset of ``live`` for parked-and-held runs and
    additionally carries durably parked sessions with no live run.
    """
    return {
        "live": live_session_ids(),
        "waiting": await waiting_session_ids(root_dir)}


def subscribe_live() -> asyncio.Queue[list[str]]:
    """Register a listener for the live-session set, primed with its current value."""
    queue: asyncio.Queue[list[str]] = asyncio.Queue(maxsize=1)
    queue.put_nowait(live_session_ids())
    _live_listeners.add(queue)
    return queue


def unsubscribe_live(queue: asyncio.Queue[list[str]]) -> None:
    """Detach a live-set listener."""
    _live_listeners.discard(queue)


def _publish_live_set() -> None:
    snapshot = live_session_ids()
    for queue in _live_listeners:
        # Drain first, so the queue always holds the freshest snapshot
        # rather than the oldest one a busy reader has not caught up with.
        with contextlib.suppress(asyncio.QueueEmpty):
            while True:
                queue.get_nowait()
        with contextlib.suppress(asyncio.QueueFull):
            queue.put_nowait(snapshot)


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

#: The states in which a run is actively occupying its session. A parked
#: run is in ``waiting``; a finished or stopped run is not live at all.
_ACTIVE_RUN_STATES = frozenset({"running", "waiting"})

#: Delegation calls whose execution runs a peer. When a peer parks on its
#: own gated call, the library raises the suspension into the parent's run
#: keyed by this call's id - the parent's pending entry is synthesized, and
#: the peer's real calls sit on its task handle instead.
_DELEGATION_TOOLS = frozenset({"task", "delegate", "assign_task"})

#: Origin prefix a runaway-guard pause records on its parked call.
_GUARD_ORIGIN_PREFIX = "berg-agents.runaway-guard"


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
    # noinspection unresolved-references
    """A call's arguments in one short line, for naming it to the model.

    A name plus the key it touched: ``read_file(/path/a.py)``. Enough for
    the model to know WHICH call went unverified and re-run it, without
    echoing a whole argument blob into the prompt.

    :param call: The unanswered ``ToolCallPart``.
    :return: The call's arguments, truncated.
    """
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
        "Closed {} unprocessed tool call(s) on session {} ({} without a "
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
        #: History the last pass built, fed to the next pass. This is the
        #: view the MODEL sees: after a compaction it is the compacted
        #: view, NOT the recorded conversation.
        self.history: list[Any] = []
        #: The recorded conversation: every original message plus every
        #: message the runs have added since. Compaction never rewrites
        #: this; it is what the record and transcript are persisted from.
        self._full_history: list | None = None
        #: Whether the stored working view has been applied to this run's
        #: conversation (or ruled out for this leg of it). Guards a
        #: resume in the same process from applying the view twice.
        self._working_view_applied: bool = False
        #: Messages the user sent mid-turn; the next pass reads them.
        self._steers: list[str] = []
        #: Steers already written into the conversation record at send
        #: time (see chat.py's steer persistence), so the boundary
        #: drain does not prompt them a second time.
        self._persisted_steers: list[str] = []
        #: Steers the relay handed to the library's pending-message
        #: queue, so the boundary drain does not prompt them a second
        #: time either.
        self._relayed_steers: list[str] = []
        #: The live AgentRun of the pass in flight, so a steer reaches
        #: it mid-turn. None between passes and while parked.
        self._active_run: Any = None
        #: The decisions a resume just took, kept until the pass runs.
        self._answers: dict[str, dict[str, Any]] = {}
        #: Peers this run is parked inside, keyed by the parent's
        #: delegation call id. Empty unless the library carried a peer's
        #: own park up into this run (see ``_adopt_deferred_peers``).
        self._parked_peers: dict[str, dict[str, Any]] = {}
        #: The parent's task handle for this peer, set when the run resumes a
        #: peer session on its own. Its park was answered outside the
        #: delegation, so this run is the only place the outcome exists and
        #: it settles the handle when it ends.
        self.peer_handle: Any = None
        #: The parent's own pending calls that no parked peer claims.
        self._parked_rest: dict[str, dict[str, Any]] = {}
        #: Outputs of peers that finished before a durable resume: merged
        #: into the parent's deferred results alongside live-driven ones.
        self._predelivered: dict[str, Any] = {}
        #: Delegation calls whose peer neither the live handles nor the
        #: records can produce, by call id: ``{"reason": str,
        #: "call_ids": frozenset}``. Approving one would re-execute the
        #: delegation, so the answer is refused with the reason instead.
        self._blocked_delegations: dict[str, dict[str, Any]] = {}
        #: Which reader owns this run's feed; one run has one feed.
        self._feed_owner: bool | None = None
        #: The running store write, kept so it is not collected mid-flight.
        self._persist_task: Any = None
        #: The running guard-progress reset, kept so it is not collected.
        self._guard_reset_task: Any = None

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
        # A fresh turn is the user present: the unattended stretch ends.
        self._reset_guard_progress()
        self.task = asyncio.create_task(
            self._run(agent, prompt, model_id, history)
        )

    def _reset_guard_progress(self) -> None:
        """Clear the session's unattended stretch (fire-and-forget).

        The write races nothing load-bearing: a bump landing either side
        of it only shifts the next guard threshold by one call.

        :return: None.
        """
        if not self.session_id:
            return

        async def _reset() -> None:
            try:
                from berg_agents.durable_management import guard_progress

                await guard_progress.reset(self.session_id)
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged; the guard re-derives from the count
                logger.info("guard reset skipped: {}", exc)

        self._guard_reset_task = asyncio.create_task(_reset())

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

    def resume_from_park(
        self,
        *,
        agent: Any,
        model_id: str,
        agent_name: str,
        peers: dict[str, dict[str, Any]],
        rest: dict[str, dict[str, Any]],
        predelivered: dict[str, Any],
        answers: dict[str, dict[str, Any]],
    ) -> bool:
        """Stage a park recovered from the records, then take the answers.

        The park is the parent's deferred call (delegation included); a
        parked peer's own calls replace the delegation's card, exactly as
        they do live. Everything a live park carries — the peer handles,
        the unclaimed parent calls, the delivered-on-arrival returns —
        is staged here, so the rest of the resume flows through the same
        machinery a live run uses: a re-parked peer simply waits for the
        next round of answers.

        :param agent: The rebuilt agent for the parent pass.
        :param model_id: Recorded with the outcome.
        :param agent_name: The logical name recorded on the pass's steps.
        :param peers: ``{delegation call id: parked peer bookkeeping}``.
        :param rest: The parent's own parked calls no peer claims.
        :param predelivered: ToolReturns for peers that finished before a
            restart, keyed by delegation call id.
        :param answers: The user's answers, keyed by call id.
        :return: Whether the answers were taken; the run is left unstaged and
            unregistered otherwise, so the caller can drop it whole.
        """
        self._parked_peers = dict(peers)
        self._parked_rest = dict(rest)
        self._predelivered = dict(predelivered)
        self.state = "waiting"
        self.pending = _park_pending(self)
        if self.pending:
            if not self.answer(answers):
                # Answers incomplete: drop the staged state unregistered and
                # untouched; the durable record still says parked, so the
                # next attempt rebuilds from it.
                self._parked_peers = {}
                self._parked_rest = {}
                self._predelivered = {}
                self.pending = {}
                self.state = "failed"
                return False
        else:
            # Everything the parent was parked on is predelivered or has
            # no decision left: drive the delivery straight away.
            self._answers = {}
            self.resumed.set()
        self.agent_name = agent_name
        register(self)
        self.task = asyncio.create_task(
            self._resume_parked(agent, model_id, agent_name)
        )
        return True

    async def _resume_parked(
        self, agent: Any, model_id: str, agent_name: str
    ) -> None:
        """Drive the parked peers, then the parent's pass.

        The peers resume first: each delivers its final output as the
        delegation call's tool return. A peer still parked when the pass
        would start keeps the whole run parked; the user answers the new
        calls and the same method continues.

        :param agent: The rebuilt parent agent.
        :param model_id: Recorded with the outcome.
        :param agent_name: The logical name recorded on the pass's steps.
        """
        delivered = await self._drive_parked_peers(dict(self._predelivered))
        if delivered is None:
            return
        from pydantic_ai.messages import DeferredToolResults

        approvals, calls = _parent_resume_results(
            self._resume_payload(), set(self._parked_rest), delivered
        )
        self.pending = {}
        await self._resume(
            agent,
            model_id,
            DeferredToolResults(approvals=approvals, calls=calls),
        )

    async def _resume(self, agent: Any, model_id: str, deferred: Any) -> None:
        """Drive the resumed pass to its end, as a live run would.

        :param agent: The built agent.
        :param model_id: Recorded with the outcome.
        :param deferred: The decisions to resume with.
        """
        from pydantic_ai.messages import DeferredToolRequests

        await self._apply_working_history()
        self.state = "running"
        # A steer taken while the run was parked is already in the
        # conversation (the send persisted it) or rides this pass as its
        # prompt: draining here is what stops the strip from showing it
        # forever, and what delivers the one that could not be persisted.
        steer = _steer_text(self)

        kwargs: dict[str, Any] = {
            "output_type": [str, DeferredToolRequests],
            # A resumed pass is the same conversation with the same
            # cumulative usage, so it needs the same unbounded budget.
            "usage_limits": _unbounded_usage(),
            # The decisions this resume exists to deliver; without them
            # the pass simply parks again on the same calls.
            "deferred_tool_results": deferred,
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
        # Bound before the try: a failure can precede the stream, and
        # the failure write below reads it.
        events: Any = None
        try:
            async with agent.run_stream_events(
                steer or None, **kwargs
            ) as events:
                async for event in events:
                    # As in ``_run``: the pass's live run, once the
                    # background run has attached itself to the handle.
                    self._active_run = (
                        self._active_run or _live_run_from_events(events)
                    )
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
                list(self._full_history or self.history or []),
                exc,
                run_partial=self._failed_run_partial(events, exc),
                # The answers were applied to this pass; whatever it
                # reached, the park they belonged to is over.
                clear_park=bool(self._answers),
            )
            self.detail = _failure_detail(exc, model_id, self.session_id)
            # Logged for the same reason the live path logs it: a resumed
            # pass that fails is a failed turn, and the terminal is where
            # the operator looks.
            logger.exception("resumed turn FAILED: {}", self.detail)
            self.outcome = {
                "kind": "run",
                "detail": self.detail,
                "success": False}
            self._record_peer_failure(exc)
            await self._settle()
            self._done.set()
            return
        finally:
            # The pass is over: its run cannot take a steer any more.
            self._active_run = None
        await self._finish_pass(result)
        self._record_peer_outcome(result)
        self.state = "done"
        self.outcome = None
        await self._settle()
        self._done.set()

    def _record_peer_outcome(self, result: Any) -> None:
        """Record a standalone peer resume's outcome on its delegation handle.

        A park answered from the peer's own session resumes the peer
        outside the delegation, so nothing else moves the handle the
        parent's task manager kept: it stayed ``DEFERRED`` with the
        answered calls, the runs panel kept offering a card nothing could
        answer, and ``check_task``/``wait_tasks`` could not report the
        member's result. The resume's own result is where the outcome
        exists, so it is written here. A peer that parks again keeps its
        handle deferred, carrying the new calls the next answer decides.

        :param result: The resumed pass's result.
        """
        handle = self.peer_handle
        if handle is None:
            return
        from berg_agents.coordination.subagents import settle_peer_handle
        from pydantic_ai.messages import DeferredToolRequests

        output = getattr(result, "output", None)
        if isinstance(output, DeferredToolRequests) and (
            output.approvals or output.calls
        ):
            handle.deferred_requests = output
            return
        settle_peer_handle(handle, result=_peer_output_text(output))

    def _record_peer_failure(self, exc: BaseException) -> None:
        """Record a standalone peer resume's failure on its handle.

        :param exc: The failure that ended the pass.
        """
        if self.peer_handle is None:
            return
        from berg_agents.coordination.subagents import settle_peer_handle

        settle_peer_handle(self.peer_handle, error=self.detail, exception=exc)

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
            logger.warning("step recording unavailable this pass: {}", exc)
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
        from pydantic_ai.messages import DeferredToolRequests

        await self._apply_working_history(history)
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
            # Bound before the try: a failure can precede the stream,
            # and the failure write below reads it.
            events: Any = None
            try:
                # The native event stream: every event this pass produces
                # is pushed as it arrives, so the browser follows the turn
                # while it happens instead of waiting for it to finish.
                # The iterator ends with one result event, which is the
                # pass's outcome — the same events and result a recorded
                # run would have produced.
                async with agent.run_stream_events(current, **kwargs) as events:
                    async for event in events:
                        # The pass's live run, once the background run
                        # has started and attached itself to the handle:
                        # the steer relay's target. Re-checked per event
                        # until it resolves.
                        self._active_run = (
                            self._active_run or _live_run_from_events(events)
                        )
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
                # the browser, and losing them is the disappearance. An
                # exception that carries no conversation leaves the
                # partials only in the stream handle, which still holds
                # what the pass streamed before it died.
                await self._persist_failure(
                    _failure_detail(exc, model_id, self.session_id),
                    list(self._full_history or history or []),
                    exc,
                    prompt,
                    run_partial=self._failed_run_partial(events, exc),
                    clear_park=bool(self._answers),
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
                logger.exception("turn FAILED: {}", self.detail)
                self.outcome = {
                    "kind": "run",
                    "detail": self.detail,
                    "success": False}
                break
            finally:
                # The pass is over: its run cannot take a steer any
                # more, and the next pass brings its own handle.
                self._active_run = None
            output = getattr(result, "output", None)
            if isinstance(output, DeferredToolRequests):
                # Park until the user decides (see ``_await_park``).
                if not await self._await_park(
                    agent, result, pending_calls(output), kwargs
                ):
                    break
                # The resume continues the SAME turn: the pass's history
                # travels with it, or the provider is handed tool results
                # for a conversation it cannot see.
                if self.conversation is not None:
                    # The conversation carries its own id; the pass-start
                    # conversation_id would make the pair ambiguous.
                    kwargs.pop("conversation_id", None)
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
            "turn {} narrated {} tool result(s) it never called for "
            "(attempt {})",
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
        await self._persist_failure(
            detail, list(self._full_history or history or []), None, prompt
        )
        self.detail = detail
        logger.error("turn FAILED: {}", detail)
        self.outcome = {"kind": "run", "detail": detail, "success": False}
        return _GATE_FAILED

    async def _apply_working_history(self, history: Any = None) -> None:
        """Give the model the stored working view, keep the originals.

        ``history`` is the explicit message list a caller passed (the
        message_history path); the conversation path reads the loaded
        conversation instead.

        The record is authoritative and holds every original; the working
        history is the derived view the last pass ended on (summary,
        receipts and retained tail). When one is stored, the model gets
        exactly those messages, without re-summarizing the record. When
        it is missing or unreadable, the model sees the full record and
        the next compaction rebuilds the view.

        The originals this run started from are pinned as
        ``_full_history`` either way; that is what gets persisted. A
        park/resume in this process re-enters here, and applying the view
        twice would nest it — so it happens once per run.
        """
        if self._working_view_applied:
            if self._full_history is None and self.conversation is not None:
                self._full_history = list(self.conversation.messages)
            return
        self._working_view_applied = True
        conv = self.conversation
        if conv is None:
            # No conversation to re-view: the plain message list (if
            # any) is the originals, and the model sees it as-is.
            self._full_history = list(history) if history else []
            return
        originals = list(conv.messages)
        self._full_history = list(originals)
        try:
            from berg_agents.durable_management import conversation_store

            store = conversation_store.get_store(self.root_dir)
            view = await store.working_history(self.session_id)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a view read must not break the turn
            logger.info("working history read skipped: {}", exc)
            return
        if view is None:
            return
        from pydantic_ai import Conversation

        self.conversation = Conversation(
            messages=view,
            usage=conv.usage,
            conversation_id=conv.conversation_id,
            deferred_tool_requests=conv.deferred_tool_requests,
        )
        logger.info(
            "working history applied for {}: {} messages replace {} originals",
            self.session_id,
            len(view),
            len(originals),
        )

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
        all_messages_list = list(getattr(result, "all_messages", list)())
        # ``all_messages`` is the post-compaction view: a pass in which
        # compaction fired returns the summary and the kept tail, not the
        # originals. The record and transcript must receive the
        # conversation as it actually happened: everything before this
        # pass, plus this pass's own messages. ``new_messages`` is
        # exactly those, whatever the compaction view looks like.
        new_messages = list(getattr(result, "new_messages", list)() or ())
        prior = (
            self._full_history
            if self._full_history is not None
            else list(self.history)
        )
        self._full_history = [*prior, *new_messages]
        self.history = all_messages_list
        conversation = getattr(result, "conversation", None)
        if conversation is not None:
            self.conversation = conversation
            await self._persist_state(conversation)
        await self._persist()
        # Persist the model's view after every pass, not only on the pass
        # that compacted: the next turn (also after a restart) then starts
        # from exactly these messages, and a pass that only appended turns
        # carries them onto the stored view. The record above stays
        # originals-only. Best effort: losing the view costs a re-summary,
        # never a message.
        try:
            from berg_agents.durable_management import conversation_store

            store = conversation_store.get_store(self.root_dir)
            if await store.save_working_history(
                self.session_id, all_messages_list
            ):
                logger.info(
                    "working history persisted for {}: {} messages",
                    self.session_id,
                    len(all_messages_list),
                )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the view must never break the turn
            logger.warning("working history persist skipped: {}", exc)

    async def _persist_state(self, conversation: Any) -> None:
        """Carry the conversation's usage and parked calls onto the record.

        :param conversation: The pass's conversation.
        """
        try:
            from berg_agents.durable_management import conversation_store

            store = conversation_store.get_store(self.root_dir)
            await store.save_conversation_state(self.session_id, conversation)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
            logger.warning("conversation state skipped: {}", exc)

    async def _persist(self) -> None:
        """Write the pass's messages to the store, so a reload rebuilds it.

        The conversation record is the session; the JSONL transcript is
        the append-only copy beside it. Both are failure-isolated: a
        store hiccup must never end a turn that already ran.
        """
        persist = (
            self._full_history
            if self._full_history is not None
            else self.history
        )
        if not persist:
            return
        try:
            from berg_agents.durable_management import (
                conversation_store,
                transcripts,
            )
            from berg_agents.durable_management.projects import resolve_project

            root = self.root_dir
            transcripts.append_new_messages(
                self.session_id, resolve_project(root), persist
            )
            store = conversation_store.get_store(root)
            await conversation_store.record_turn(
                store, self.session_id, persist
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
            logger.warning("session persist skipped: {}", exc)

    @staticmethod
    def _failed_run_partial(
        events: Any, exc: BaseException
    ) -> list[Any] | None:
        """The messages a failed pass had accumulated, for the failure write.

        An ``AgentRunError`` carries the run's conversation; a
        conversation-less exception (the ``UserError`` class — a
        deferred-output error, an "Unknown model") carries nothing, and
        the pass's streamed text and tool calls would be lost with it.
        The event-stream handle still holds the messages the pass
        produced at the moment it died, even after the failure has
        unwound the stream.

        :param events: The pass's event-stream handle, when the failure
            reached one; ``None`` when it did not.
        :param exc: The exception that ended the pass.
        :return: The pass's new messages, or ``None`` when the exception
            carries a conversation (the conversation is the fuller
            source) or the handle cannot answer.
        """
        if getattr(exc, "conversation", None) is not None:
            return None
        if events is None:
            return None
        try:
            return list(events.new_messages())
        except Exception:  # ruff: ignore[catch-exception-or-base-exception] - no partials beats a second failure
            return None

    async def _persist_failure(
        self,
        detail: str,
        prior: list[Any],
        exc: BaseException | None = None,
        prompt: str = "",
        run_partial: list[Any] | None = None,
        clear_park: bool = False,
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
        is appended to it rather than replacing it.

        An exception that carries no conversation (the ``UserError``
        class) leaves the pass's partials only in the run handle:
        ``run_partial`` — the pass's own accumulated messages — is what
        gets stored instead, so the streamed text and tool calls survive
        the failure rather than existing only in the browser. Only when
        neither source has anything falls back to rebuilding the user's
        message from the prompt and closing with the note.

        Failure-isolated. A store hiccup here must not mask the
        exception that is already being reported.

        :param detail: Why the turn failed, named by ``_failure_detail``.
        :param prior: The messages this turn continued from.
        :param exc: The exception that ended the turn, when it may carry
            the run's conversation.
        :param prompt: The user's message, for the fallback.
        :param run_partial: The pass's own accumulated messages, for an
            exception that carries no conversation (see
            ``_failed_run_partial``).
        :param clear_park: Whether the park this pass was resuming is
            consumed: the answers were applied, so the record must not keep
            offering the card the failed pass already answered.
        """
        from pydantic_ai.messages import ModelRequest, UserPromptPart

        # The run's own conversation: everything it did before the
        # failure, partial response included. When the pass reached a
        # compaction, the partial IS the compacted view - the originals
        # it stands for are not inside it. Persisting it over ``prior``
        # (the recorded originals) would lose them, so the originals
        # always win; the partial only contributes its own tail.
        conversation = getattr(exc, "conversation", None) if exc else None
        partial = list(getattr(conversation, "messages", None) or [])
        if not partial and run_partial:
            # The exception carries no conversation: the pass's own
            # accumulated messages are all that records what it streamed
            # before it died. They are the pass's NEW messages, so they
            # follow ``prior`` directly, as ``_finish_pass`` would write
            # them; the compaction artifacts are not among them, so
            # there is no compacted view to weigh against the originals.
            # When the send-time write put the user's message in the
            # record ahead of this pass, this write diverges there and
            # replaces it with the pass's own copy — the message lands
            # once either way.
            messages = [*prior, *run_partial, _failed_turn_note(detail)]
        else:
            # The partial extends the view the failed pass was seeded
            # with: ``self.history`` once a previous pass built it, the
            # recorded originals on a turn's first pass (where
            # ``history`` is empty, and offsetting the partial by it
            # stored the originals twice). Neither prefix means the
            # view was rewritten — the compaction branch below.
            pre_pass = list(self.history or [])
            if partial and pre_pass and _starts_with(partial, pre_pass):
                messages = [
                    *prior,
                    *partial[len(pre_pass) :],
                    _failed_turn_note(detail)]
            elif partial and _starts_with(partial, prior):
                messages = [
                    *prior,
                    *partial[len(prior) :],
                    _failed_turn_note(detail)]
            elif partial:
                logger.info(
                    "turn failed after a compaction; persisting the "
                    "recorded history plus the failure note, not the "
                    "compacted view"
                )
                messages = list(prior)
                if prompt:
                    messages.append(
                        ModelRequest(parts=[UserPromptPart(content=prompt)])
                    )
                messages.append(_failed_turn_note(detail))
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
                store,
                self.session_id,
                messages,
                deferred=(
                    None if clear_park else conversation_store.KEEP_DEFERRED
                ),
            )
            logger.error(
                "failed turn persisted for the record: {}", self.session_id
            )
        except Exception as store_exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
            # The original failure is the news; this one is secondary,
            # but it is still logged, because a turn that cannot be
            # written at all is a second loss.
            logger.exception(
                "failed turn could NOT be persisted: {} ({})",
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
                    message=_fallback_denial(answer)
                )
        return {"approvals": approvals, "calls": results}

    async def _await_park(
        self,
        agent: Any,
        result: Any,
        parent_pending: dict[str, dict[str, Any]],
        kwargs: dict[str, Any],
    ) -> bool:
        """Hold a deferred pass until the user decides, then arm its resume.

        A delegation call may be carrying a peer's own park: the library
        raises the peer's suspension into this run keyed by the parent's
        task id, and the peer's real calls sit on its task handle. Those
        calls are the pending ones then, and the peer is resumed on the
        answer - approving the parent's synthesized call would only
        re-execute the delegation and re-park it.

        :param agent: The agent this pass ran under.
        :param result: The pass result that ended on the deferred calls.
        :param parent_pending: The pass's pending calls.
        :param kwargs: The pass kwargs; the resume decisions land here.
        :return: Whether the turn continues (False when cancelled).
        """
        from pydantic_ai.messages import DeferredToolResults

        await self._finish_pass(result)
        self._parked_peers = await _adopt_deferred_peers(
            self, agent, result, parent_pending
        )
        self._parked_rest = {
            cid: dec
            for cid, dec in parent_pending.items()
            if cid not in self._parked_peers and cid not in self._predelivered
        }
        self.pending = _park_pending(self)
        self.state = "waiting"
        self.detail = "waiting on approval"
        self.resumed.clear()
        if self.pending:
            await self.resumed.wait()
        else:
            # Every call left is already decided: a peer that finished
            # delivers its recorded output as the delegation's result, so
            # there is nothing to ask and no card to show.
            self.resumed.set()
        if self.cancelled:
            return False
        delivered = await self._drive_parked_peers(self._predelivered)
        self._predelivered = {}
        if delivered is None:
            return False
        approvals, calls = _parent_resume_results(
            self._resume_payload(), set(self._parked_rest), delivered
        )
        kwargs["deferred_tool_results"] = DeferredToolResults(
            approvals=approvals, calls=calls
        )
        return True

    def _drop_parked_pending(self, task_id: str) -> None:
        """Clear the parent's card for a settled delegation.

        The parent's pending carries both a synthesized ``task`` entry for
        the delegation and (while parked) the peer's own calls, each with
        ``parent_tool_call_id``. Once the peer settles, every one of those
        cards is dead; leaving them makes status report an answerable card
        for work that already finished.

        :param task_id: The delegation call id being settled.
        """
        self.pending = {
            cid: dec
            for cid, dec in self.pending.items()
            if dec.get("parent_tool_call_id") != task_id and cid != task_id
        }

    async def _drive_parked_peers(self, initial: Any = None) -> Any:
        delivered: dict[str, Any] = dict(initial or {})
        from berg_agents.coordination.peer_sessions import clear_peer_park
        from berg_agents.coordination.subagents import (
            handle_is_settled,
            settle_peer_handle,
        )

        while self._parked_peers:
            if self.cancelled:
                return None
            for task_id, parked in list(self._parked_peers.items()):
                handle = parked.get("handle")
                if handle is not None and handle_is_settled(handle):
                    # The peer was resumed and settled outside this entry
                    # (another session answered the same park). Its own
                    # outcome is the delivery; resuming it again would
                    # replay an answered run.
                    del self._parked_peers[task_id]
                    self._drop_parked_pending(task_id)
                    from pydantic_ai.tools import ToolReturn

                    delivered[task_id] = ToolReturn(_parked_delivery(parked))
                    continue
                if not parked["pending"]:
                    # Nothing to answer: the peer finished, or its park is
                    # unreadable. Resuming it with no decisions would start
                    # it over, so the delegation gets what is known and the
                    # entry is dropped.
                    del self._parked_peers[task_id]
                    self._drop_parked_pending(task_id)
                    from pydantic_ai.tools import ToolReturn

                    delivered[task_id] = ToolReturn(_parked_delivery(parked))
                    continue
                answers = {
                    cid: self._answers[cid]
                    for cid in parked["pending"]
                    if cid in self._answers
                }
                if len(answers) < len(parked["pending"]):
                    continue
                result, error = await _resume_peer_once(
                    parked["agent"],
                    parked["messages"],
                    _peer_deferred_results(answers),
                    _clone_for_peer(self.deps),
                    parked.get("conversation"),
                )
                if error is not None:
                    # The resume pass itself failed — typically the
                    # parked call no longer validates, so re-answering
                    # would replay the identical failure forever. Hand
                    # the error back to the peer as the calls' results
                    # so the peer model can correct the call and park
                    # again with valid arguments; a second failure
                    # settles the delegation as failed instead.
                    failures = int(parked.get("_resume_failures", 0)) + 1
                    parked["_resume_failures"] = failures
                    if failures > 1:
                        del self._parked_peers[task_id]
                        self._drop_parked_pending(task_id)
                        from pydantic_ai.tools import ToolReturn

                        delivered[task_id] = ToolReturn(
                            f"subagent failed to resume its work: {error}"
                        )
                        settle_peer_handle(
                            parked["handle"],
                            error=f"subagent failed to resume its work: {error}",
                        )
                        # The park was consumed by the resume that failed:
                        # leaving it on the record would offer the same
                        # answered card again, and answering it would
                        # replay the run.
                        await clear_peer_park(
                            self.root_dir, _peer_session_id(parked)
                        )
                        continue
                    from pydantic_ai.messages import DeferredToolResults
                    from pydantic_ai.tools import ToolReturn

                    correction = DeferredToolResults(
                        calls={
                            cid: ToolReturn(
                                "This tool call could not run: "
                                f"{error}. Correct the call (check its "
                                "argument names against the tool schema) "
                                "and try again."
                            )
                            for cid in parked["pending"]
                        }
                    )
                    result, error = await _resume_peer_once(
                        parked["agent"],
                        parked["messages"],
                        correction,
                        _clone_for_peer(self.deps),
                        parked.get("conversation"),
                    )
                    if error is not None:
                        del self._parked_peers[task_id]
                        self._drop_parked_pending(task_id)
                        delivered[task_id] = ToolReturn(
                            f"subagent failed to resume its work: {error}"
                        )
                        settle_peer_handle(
                            parked["handle"],
                            error=f"subagent failed to resume its work: {error}",
                        )
                        await clear_peer_park(
                            self.root_dir, _peer_session_id(parked)
                        )
                        continue
                output = getattr(result, "output", None)
                from pydantic_ai.messages import DeferredToolRequests

                if isinstance(output, DeferredToolRequests) and (
                    output.approvals or output.calls
                ):
                    _repark_peer(parked, output, result)
                    continue
                del self._parked_peers[task_id]
                self._drop_parked_pending(task_id)
                from pydantic_ai.tools import ToolReturn

                delivered[task_id] = ToolReturn(_peer_output_text(output))
                settle_peer_handle(
                    parked["handle"], result=_peer_output_text(output)
                )
            if not self._parked_peers:
                # Every peer settled: clear the remaining parent cards so
                # status never offers an approval for finished work, and
                # hand control back to the parent pass with the deliveries.
                self.pending = {}
                break
            # Something is still parked on a peer: show its current calls
            # and wait for the next answers.
            self.pending = _park_pending(self)
            self.state = "waiting"
            self.detail = "waiting on approval"
            self.resumed.clear()
            await self.resumed.wait()
        return delivered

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
        # A card rendered from the parent's transcript part answers by the
        # parent's delegation id, while the parked peer's calls are what
        # is pending; that answer expands onto the peer's calls.
        #
        # The UI may send answers keyed by either:
        # - the parent's delegation call ID (from parent transcript view)
        # - the peer's own call ID (from peer transcript view)
        # Both must be handled so the peer's pending calls get the answer.
        expanded = dict(calls)
        for task_id, parked in self._parked_peers.items():
            # Case 1: Answer keyed by parent's delegation call ID
            if task_id in expanded:
                if any(cid in expanded for cid in parked["pending"]):
                    continue
                for cid in parked["pending"]:
                    expanded[cid] = expanded[task_id]
            # Case 2: Answer keyed directly by peer's call ID(s)
            elif any(cid in expanded for cid in parked["pending"]):
                # Already have the peer's answer directly; no expansion needed
                continue
        # A partial batch waits for the last card: the run must not resume
        # with the calls still on screen unanswered.
        if not set(self.pending) <= set(expanded):
            return False
        taken = {
            call_id: {**self.pending[call_id], **expanded[call_id]}
            for call_id in self.pending
        }
        self.pending = {}
        self._answers = taken
        # A taken answer resolves the park: whatever the records could
        # not produce stops blocking this run's answer rounds.
        self._blocked_delegations = {}
        # A decision on a guard-paused call is the user stepping in,
        # approve or deny alike: the unattended stretch ends here, so
        # the next call does not re-pause on the stale count.
        if any(
            str(decision.get("origin") or "").startswith(_GUARD_ORIGIN_PREFIX)
            for decision in taken.values()
        ):
            self._reset_guard_progress()
        self.resumed.set()
        return True

    def blocked_approval(self, calls: dict[str, dict[str, Any]]) -> str | None:
        """Why this batch cannot be taken, when it approves an unbuildable
        delegation.

        A delegation call whose peer the records cannot produce would
        re-execute the delegation on approval. The batch is refused with
        the reason instead; a denial of the same call passes through — it
        ends the call without running it.

        :param calls: The answers the client sent, keyed by call id — the
            delegation id or any of the peer's own call ids.
        :return: The refusal reason, or ``None`` when nothing blocked is
            being approved.
        """
        if not self._blocked_delegations:
            return None
        for key, answer in calls.items():
            # A question's result is not a decision; a denial ends the
            # call without executing it. Only approvals re-execute.
            if answer.get("kind") == "answer" or not answer.get("approved"):
                continue
            for task_id, blocked in self._blocked_delegations.items():
                if key != task_id and key not in blocked.get("call_ids", ()):
                    continue
                return str(
                    blocked.get("reason")
                    or "the delegated peer cannot be resumed"
                )
        return None

    def steer(self, text: str) -> bool:
        """Hand a mid-turn message to the model, on its next step.

        Two channels, and both matter. The relay's queue is the one the
        model READS: the steering capability drains it before each model
        request, so the words land between steps instead of waiting for a
        pass boundary - which, one pydantic-ai pass being the entire
        agent loop, meant after the last of the turn's tool calls. The
        run's own list is the one the TRANSCRIPT and the status strip
        show, and it is the fallback delivery: steers the relay could not
        take ride it to the next pass boundary. The two are exclusive -
        a steer the relay delivered is not prompted again at a boundary.

        :param text: The user's words.
        :return: Whether this run can still take them.
        """
        if self.state in {"done", "failed"}:
            return False
        # The user is here: the unattended stretch ends with this message.
        self._reset_guard_progress()
        # Parked on guard pauses alone, the message IS the decision the
        # guard paused for - releasing it here keeps the steer from ever
        # resuming the pass without its parked call decided (which reads
        # to the model as a lost or denied result). A park mixing real
        # user decisions still waits for those answers; the steer queues.
        if self.state == "waiting" and self.pending:
            guard_ids = [
                cid
                for cid, decision in self.pending.items()
                if str(decision.get("origin") or "").startswith(
                    _GUARD_ORIGIN_PREFIX
                )
            ]
            if guard_ids and set(guard_ids) == set(self.pending):
                self.answer({
                    cid: {"approved": True, "kind": "approval"}
                    for cid in guard_ids
                })
        # The library's own pending-message queue: the auto-injected
        # PendingMessageDrainCapability drains it into the NEXT model
        # request, so the model reads the steer between its steps rather
        # than at a pass boundary - which, one pass being the whole agent
        # loop, meant after the last of the turn's tool calls. A steer
        # the relay took is remembered, so the boundary drain does not
        # prompt it a second time; one it could not take (no live run,
        # or one that ended before the steer arrived) stays for the
        # boundary to carry.
        run = self._active_run
        if run is not None and hasattr(run, "enqueue"):
            try:
                if run.enqueue(text) is not None:
                    self._relayed_steers.append(text)
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
                logger.warning("steer not delivered mid-turn: {}", exc)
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
        # The park is over: leaving the calls listed would advertise them
        # as pending in the settled status, exactly what a durable stop
        # already avoids on the record.
        self.pending = {}
        self._parked_rest = {}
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
        try:
            while True:
                if self._done.is_set() and self._queue.empty():
                    return
                if stream_shutdown_requested():
                    return
                try:
                    event = await asyncio.wait_for(
                        self._queue.get(), timeout=0.25
                    )
                except TimeoutError:
                    continue
                self.events.append(event)
                yield event
        except asyncio.CancelledError:
            # Uvicorn cancels stream tasks when its graceful-shutdown
            # timeout expires — before lifespan shutdown sets the flag
            # above. Ending here is correct: the reader rejoins from
            # the durable record, and a cancelled generator that
            # propagates logs as an ASGI exception on every restart.
            return

    def push(self, event: Any) -> None:
        """Record one native event of the live run.

        :param event: The pydantic-ai native event.
        """
        self._queue.put_nowait(event)

    # -- status ------------------------------------------------------------

    async def status(self) -> dict[str, Any]:
        """What the run is doing, in the shape the routes answer with.

        ``steering`` carries the queued steer texts the model has not
        read yet — what the steering strip shows. A steer leaves the
        list when a pass boundary consumes it (``_steer_text``): by
        then a relayed steer has been delivered into a model request
        (or recorded at a pause, for the next request after it), and
        a boundary-drained one lands in the transcript at its real
        position.
        """
        return {
            "live": self.state in {"running", "waiting"},
            "state": self.state,
            "detail": self.detail,
            "outcome": self.outcome,
            "steering": list(self._steers),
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
        _publish_live_set()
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
        "Call the tools you need - read_file, ls, grep, "
        "write_file - and answer only from what they really return. If a "
        "tool reports that a path is not a directory or does not exist, "
        "that is the answer: say so, do not fill the gap."
    )


def _starts_with(seq: list[Any], prefix: list[Any]) -> bool:
    """True when ``seq`` opens with ``prefix``, object-identity first.

    Used to tell a run's untouched message view apart from one a
    compaction rewrote. Identity covers the common case (the same
    message objects flow through), equality covers rebuilt-but-equal
    messages; anything else means the view was rewritten and the prefix
    is not there to build on.
    """
    if not prefix:
        return True
    if len(seq) < len(prefix):
        return False
    try:
        return all(a is b or a == b for a, b in zip(seq[: len(prefix)], prefix))
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - uncomparable messages mean "rewritten"
        return False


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


def _parent_resume_results(
    resume: dict[str, Any], rest_ids: set[str], delivered: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """The parent pass's resume decisions after any parked peers drove.

    Peer answers belong to the peer's resume, not the parent's: the
    parent's own calls resume as before, and each finished peer delivers
    its output as the delegation call's result.

    :param resume: ``_resume_payload``'s approvals and calls, peer-keyed
        answers included.
    :param rest_ids: The parent's own parked call ids.
    :param delivered: ``{delegation_call_id: ToolReturn}`` from the peers.
    :return: ``(approvals, calls)`` for the parent's ``DeferredToolResults``.
    """
    approvals = {
        cid: decision
        for cid, decision in resume["approvals"].items()
        if cid in rest_ids
    }
    calls = {
        cid: decision
        for cid, decision in resume["calls"].items()
        if cid in rest_ids
    }
    calls.update(delivered)
    return approvals, calls


def _park_pending(run: LiveRun) -> dict[str, dict[str, Any]]:
    """The calls the UI answers for the current park.

    A parked peer's own calls replace its parent's delegation call; each
    carries the parent id, so a card rendered from either surface can be
    matched back to the delegation it belongs to.

    :param run: The parked run.
    :return: ``{tool_call_id: decision}`` for every call still waiting.
    """
    pending = dict(run._parked_rest)
    # A delegation call whose peer is now parked on its own gated calls is
    # replaced by those calls: showing both would offer two answers for the
    # same work (the delegation card would re-execute the member).
    delegated_ids = {
        dec.get("parent_tool_call_id")
        for parked in run._parked_peers.values()
        for dec in parked["pending"].values()
    }
    delegated_ids.update(run._parked_peers.keys())
    pending = {
        cid: dec for cid, dec in pending.items() if cid not in delegated_ids
    }
    for task_id, parked in run._parked_peers.items():
        for cid, decision in parked["pending"].items():
            pending[cid] = {**decision, "parent_tool_call_id": task_id}
    return pending


async def _adopt_deferred_peers(
    run: LiveRun, agent: Any, result: Any, parent_pending: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    """The parked peers this pass is carrying, by delegation call id.

    When a peer parks on its own gated call, the library keeps those calls
    on the peer's task handle and raises the suspension into the parent
    run, so the parent's pending entry is the delegation call itself.
    Adopting the peer here makes its calls the pending ones and its
    resume the answer's target, instead of re-executing the delegation.

    The handles are the first source: they carry the peer's live state.
    When they come up short — none found, or a call they cannot match —
    the peer's own record takes over (see ``_adopt_peers_from_records``),
    so the answer still resumes the peer instead of re-executing. A call
    neither source can produce is recorded on the run as blocked: its
    approval is refused with the reason rather than re-executed.

    :param run: The parked run (for its session and deps).
    :param agent: The parent agent this pass ran under.
    :param result: The pass result that ended on the deferred calls.
    :param parent_pending: The pass's pending calls, as ``pending_calls``
        reads them.
    :return: ``{delegation_call_id: parked peer}`` for every delegation
        call whose peer can actually be resumed.
    """
    run._blocked_delegations = {}
    delegation = {
        cid: dec
        for cid, dec in parent_pending.items()
        if dec.get("tool_name") in _DELEGATION_TOOLS
    }
    if not delegation:
        logger.debug(
            "park in session {} carries no delegation calls", run.session_id
        )
        return {}
    run_id = getattr(result, "run_id", None)
    handles = _deferred_peer_handles(run.session_id, run_id)
    if not handles:
        logger.warning(
            "session {} run {}: {} delegation call(s) parked with no "
            "suspended peer handles; falling back to the peers' records",
            run.session_id,
            run_id,
            len(delegation),
        )
    adopted: dict[str, dict[str, Any]] = {}
    used: set[int] = set()
    for cid, decision in delegation.items():
        handle = _match_deferred_handle(handles, decision, used)
        if handle is None:
            continue
        peer_agent = _peer_agent_for(agent, handle)
        messages = _peer_messages(handle)
        if peer_agent is None or messages is None:
            logger.warning(
                "parked peer for call {} cannot be resumed (agent={}, history={})",
                cid,
                peer_agent is not None,
                messages is not None,
            )
            continue
        used.add(id(handle))
        adopted[cid] = {
            "handle": handle,
            "agent": peer_agent,
            "pending": pending_calls(handle.deferred_requests),
            "messages": messages}
    unadopted = {
        cid: dec for cid, dec in delegation.items() if cid not in adopted
    }
    if unadopted:
        try:
            adopted.update(await _adopt_peers_from_records(run, unadopted))
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the park still waits; the calls stay on the parent's pending
            logger.warning(
                "peer record adoption failed for {}: {}", run.session_id, exc
            )
    return adopted


async def _adopt_peers_from_records(
    run: LiveRun, delegation: dict[str, dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Record-based adoption for the delegation calls the handles missed.

    A peer's park lives on its own record: the deferred requests and the
    rebuild spec its recorder wrote. The pairing reuses the durable
    path's own helpers — ``parked_peer_calls`` reads the records,
    ``match_parked_peers`` pairs them with the delegation calls — so a
    peer resumed here continues exactly as a durable resume would.

    A delegation call no record pairs with is checked against the run
    lineage: with no child run of that peer's name, the park is the
    delegation gate itself, from before its peer existed, and approving
    it legitimately runs the delegation. With one present, the peer's
    record is missing or unmatchable — the call is blocked so its
    approval fails visibly instead of re-executing the delegation.

    A peer that already finished is staged on ``run._predelivered``: its
    recorded output is the delegation's result, so the parent resumes
    without a card instead of offering a decision for work already done.

    :param run: The parked run.
    :param delegation: The unadopted delegation calls, by call id.
    :return: ``{delegation_call_id: parked peer}`` for every call whose
        peer the records can produce.
    """
    from berg_agents.durable_management import conversation_store

    try:
        peer_records = await parked_peer_calls(run.session_id, run.root_dir)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - treated as no records; the lineage check below decides
        logger.warning(
            "peer record scan failed for {}: {}", run.session_id, exc
        )
        peer_records = []
    pairs, unmatched = match_parked_peers(delegation, peer_records)
    adopted: dict[str, dict[str, Any]] = {}
    for pair in pairs:
        delegation_id = pair["delegation_id"]
        if pair["finished"]:
            text = str(pair.get("final_text") or "")
            if text:
                # The peer already answered: its recorded output IS the
                # delegation's result. Staged as a delivery, the parent
                # resumes without a card - the same predelivery the
                # durable path makes. Approving the card instead would
                # re-execute the delegation.
                from pydantic_ai.tools import ToolReturn

                run._predelivered[delegation_id] = ToolReturn(text)
                logger.info(
                    "delegated peer for call {} finished; delivering its "
                    "recorded output",
                    delegation_id,
                )
                continue
            # Nothing recorded to deliver: the peer's record is empty or
            # unreadable, so the delegation call stays on the parent's
            # pending rather than being guessed at.
            logger.warning(
                "delegated peer for call {} is not parked; leaving the "
                "delegation call on the parent's pending",
                delegation_id,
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
        store = conversation_store.get_store(run.root_dir)
        try:
            from berg_agents.coordination.subagents import berg_agent_factory

            peer_agent = berg_agent_factory(
                spec, session_id=run.session_id, root_dir=run.root_dir
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the call blocks; the reason reaches the answer
            logger.warning(
                "peer rebuild failed for {}: {}", pair["conversation_id"], exc
            )
            run._blocked_delegations[delegation_id] = {
                "reason": f"the delegated peer could not be rebuilt: {exc}",
                "call_ids": frozenset(pair["pending"]) | {delegation_id}}
            continue
        try:
            peer_conv = await store.conversation(pair["conversation_id"])
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the call blocks; the reason reaches the answer
            logger.warning(
                "peer record unreadable for {}: {}",
                pair["conversation_id"],
                exc,
            )
            run._blocked_delegations[delegation_id] = {
                "reason": f"the delegated peer's record is unreadable: {exc}",
                "call_ids": frozenset(pair["pending"]) | {delegation_id}}
            continue
        adopted[delegation_id] = {
            "handle": None,
            # The peer's own session id: with no handle to read it from,
            # this is what lets an answer arriving at the peer's session
            # find the run holding it (see ``holder_of``).
            "conversation_id": pair["conversation_id"],
            "agent": peer_agent,
            "messages": list(getattr(peer_conv, "messages", None) or []),
            "conversation": peer_conv,
            "pending": pair["pending"]}
    if unmatched:
        children: list[dict[str, str]] = []
        try:
            from berg_agents.durable_management.conversation_store import (
                child_runs,
            )

            children = await child_runs(run.session_id)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - treated as no children; the calls stay answerable
            logger.warning(
                "child run scan failed for {}: {}", run.session_id, exc
            )
        for delegation_id in unmatched:
            # Only the call's OWN peer counts: a child of another name is
            # an earlier delegation of this session, not evidence that
            # this call already spawned one. Treating it as evidence
            # blocked the gate park of a team assignment behind an
            # unrelated peer from a previous turn.
            name = _call_peer_name(delegation[delegation_id])
            mine = [
                child
                for child in children
                if not name
                or str(child.get("agent_name") or "").strip() in {"", name}
            ]
            if mine:
                logger.warning(
                    "delegation call {} has no readable peer record but "
                    "the session spawned peers; the answer will be refused",
                    delegation_id,
                )
                run._blocked_delegations[delegation_id] = {
                    "reason": (
                        "the delegated peer's record is missing or unmatchable"
                    ),
                    "call_ids": frozenset({delegation_id})}
            else:
                logger.debug(
                    "delegation call {} has no peer yet: the gate park is "
                    "on the delegation itself",
                    delegation_id,
                )
    return adopted


def _deferred_peer_handles(session_id: str, parent_run_id: Any) -> list[Any]:
    """The handles suspended on a human decision in this session.

    Read from the session's live task managers: a suspended peer's handle
    is the one place its parked calls and its message history survive.

    :param session_id: The session whose managers to read.
    :param parent_run_id: The parent pass's run id, when known; handles
        from other passes of the session are not this park's peers.
    :return: The deferred handles, oldest first.
    """
    from berg_agents.coordination.subagents import live_managers

    found: list[Any] = []
    for manager in live_managers(session_id):
        try:
            handles = manager.task_manager.handles
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a manager is optional
            logger.info("parked peer read skipped: {}", exc)
            continue
        for handle in (handles or {}).values():
            deferred = getattr(handle, "deferred_requests", None)
            if deferred is None:
                continue
            if not (
                getattr(deferred, "approvals", None)
                or getattr(deferred, "calls", None)
            ):
                continue
            status = getattr(handle, "status", None)
            label = str(getattr(status, "value", status))
            if label not in {"deferred", "TaskStatus.DEFERRED"}:
                continue
            handle_parent = getattr(handle, "parent_run_id", None)
            if (
                parent_run_id
                and handle_parent
                and str(handle_parent) != str(parent_run_id)
            ):
                continue
            found.append(handle)
    return found


def _match_deferred_handle(
    handles: list[Any], decision: dict[str, Any], used: set[int]
) -> Any:
    """The suspended handle a parked delegation call is carrying.

    One suspended handle in the pass is unambiguous. Several need the
    call's own description and peer name to agree with the handle's;
    anything else is left on the parent's pending rather than guessed.

    :param handles: The session's suspended handles.
    :param decision: The delegation call's pending entry.
    :param used: Ids of handles already adopted by an earlier call.
    :return: The handle, or None when none can be matched safely.
    """
    fresh = [h for h in handles if id(h) not in used]
    if not fresh:
        return None
    if len(fresh) == 1:
        return fresh[0]
    args = _decision_args(decision)
    description = str(
        args.get("description") or args.get("task_description") or ""
    )
    peer_name = _call_peer_name(decision)
    matches = [h for h in fresh if _handle_matches(h, description, peer_name)]
    return matches[0] if len(matches) == 1 else None


def _handle_matches(handle: Any, description: str, peer_name: str) -> bool:
    """Whether a handle is the peer a delegation call named.

    :param handle: The task handle to test.
    :param description: The delegation call's description, when it named one.
    :param peer_name: The delegation call's peer name, when it named one.
    :return: True when every named part agrees with the handle.
    """
    if description:
        carried = str(getattr(handle, "description", "") or "")
        if carried and carried != description:
            return False
    if peer_name:
        carried_name = str(getattr(handle, "subagent_name", "") or "")
        if carried_name and carried_name != peer_name:
            return False
    return True


def _decision_args(decision: dict[str, Any]) -> dict[str, Any]:
    """A pending entry's arguments as a dict, when they parse as one.

    :param decision: The pending entry.
    :return: The arguments, or an empty dict when they carry no mapping.
    """
    args = decision.get("args")
    if isinstance(args, dict):
        return args
    if isinstance(args, str):
        try:
            import json

            parsed = json.loads(args)
        except Exception:  # ruff: ignore[catch-exception-or-base-exception] - unparseable args match nothing
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def _call_peer_name(decision: dict[str, Any]) -> str:
    """The peer a delegation call names, when it names one.

    ``task``/``delegate`` calls name their peer ``subagent_type`` (or
    ``name``); a team assignment names its member ``member_name``. All
    three identify the peer that the call's record would carry.

    :param decision: The delegation call's pending entry.
    :return: The named peer, or "" when the call names none.
    """
    args = _decision_args(decision)
    return str(
        args.get("subagent_type")
        or args.get("name")
        or args.get("member_name")
        or ""
    ).strip()


def _peer_agent_for(agent: Any, handle: Any) -> Any:
    """The agent instance a suspended handle's run executed under.

    The handle names the peer; the instance lives in the parent agent's
    compiled subagents, or in the shared registry for a peer created at
    run time.

    :param agent: The parent agent this pass ran under.
    :param handle: The suspended peer's handle.
    :return: The peer agent, or None when neither surface holds it.
    """
    name = str(getattr(handle, "subagent_name", "") or "")
    if not name:
        return None
    try:
        toolsets = agent.toolsets
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the registry is the fallback
        logger.info("peer agent lookup skipped: {}", exc)
        toolsets = None
    for toolset in _walk_toolsets(toolsets):
        compiled = getattr(toolset, "_compiled", None)
        if isinstance(compiled, dict) and name in compiled:
            built = getattr(compiled[name], "agent", None)
            if built is not None:
                return built
    try:
        from berg_agents.coordination.subagents import shared_registry

        compiled_peer = shared_registry().get_compiled(name)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - no peer to resume
        logger.info("peer agent registry read skipped: {}", exc)
        return None
    return getattr(compiled_peer, "agent", None) if compiled_peer else None


def _walk_toolsets(toolsets: Any) -> list[Any]:
    """Every toolset in a nested toolset tree, depth first.

    :param toolsets: The toolsets to walk, or None.
    :return: The toolsets, parents before their children.
    """
    out: list[Any] = []
    seen: set[int] = set()

    def visit(items: Any) -> None:
        for item in items or []:
            if id(item) in seen:
                continue
            seen.add(id(item))
            out.append(item)
            # A leaf toolset has no children to walk.
            with contextlib.suppress(Exception):
                visit(item.toolsets)

    visit(toolsets)
    return out


def _peer_messages(handle: Any) -> list[Any] | None:
    """The suspended peer run's messages, deserialized for its resume.

    The library keeps them as JSON on the handle; a peer resumed without
    them would restart its task instead of continuing it.

    :param handle: The suspended peer's handle.
    :return: The run's messages, or None when the handle carries none
        that parse.
    """
    raw = getattr(handle, "message_history", None)
    if not raw:
        return None
    try:
        from pydantic_ai.messages import ModelMessagesTypeAdapter

        messages = ModelMessagesTypeAdapter.validate_json(
            raw.encode() if isinstance(raw, str) else raw
        )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - an unresumable peer stays on the parent pending
        logger.info("parked peer history unreadable: {}", exc)
        return None
    return list(messages) or None


def _clone_for_peer(deps: Any) -> Any:
    """The deps a resumed peer runs with: its parent deps, cloned.

    :param deps: The parent run's deps.
    :return: The peer's deps, or the parent's when it cannot clone.
    """
    clone = getattr(deps, "clone_for_subagent", None)
    if callable(clone):
        try:
            return clone(0)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the parent deps still run the peer
            logger.info("peer deps clone skipped: {}", exc)
    return deps


def _peer_deferred_results(answers: dict[str, dict[str, Any]]) -> Any:
    """A peer resume's decisions, from the user's answers for its calls.

    :param answers: ``{tool_call_id: answer}`` for the peer's parked calls.
    :return: The ``DeferredToolResults`` the peer's next pass runs with.
    """
    from pydantic_ai.messages import DeferredToolResults
    from pydantic_ai.tools import ToolApproved, ToolDenied, ToolReturn

    approvals: dict[str, Any] = {}
    calls: dict[str, Any] = {}
    for call_id, answer in answers.items():
        if answer.get("kind") == "answer":
            calls[call_id] = ToolReturn(answer.get("result"))
            continue
        reason = answer.get("reason")
        if answer.get("approved"):
            approvals[call_id] = ToolApproved()
        elif reason:
            approvals[call_id] = ToolDenied(message=str(reason))
        else:
            approvals[call_id] = ToolDenied(message=_fallback_denial(answer))
    return DeferredToolResults(approvals=approvals, calls=calls)


async def _resume_peer_once(
    agent: Any,
    messages: list[Any],
    results: Any,
    deps: Any,
    conversation: Any = None,
) -> Any:
    """Run one suspended peer pass to its next answer or its park.

    The peer's events stream through its own delegation handler, exactly
    as they did when the library ran it inside the delegation. When the
    peer comes back from its own record, its stored conversation is
    passed through, so the resumed run keeps the same conversation id and
    its turns land on the same record instead of forking a fresh one.

    :param agent: The peer agent.
    :param messages: The suspended run's messages.
    :param results: The decisions for its parked calls.
    :param deps: The peer's deps for this pass.
    :param conversation: The peer's stored Conversation, when available.
    :return: ``(result, error)`` — the pass result, or None plus the
        failure text when the pass itself failed, so the caller can
        hand the error back to the peer instead of re-parking the
        identical call forever.
    """
    from pydantic_ai.messages import DeferredToolRequests

    run_kwargs: dict[str, Any] = {
        "message_history": list(messages),
        "deferred_tool_results": results,
        "deps": deps,
        "output_type": [str, DeferredToolRequests],
        "usage_limits": _unbounded_usage()}
    if conversation is not None:
        # Passing the conversation keeps id, usage and any deferred
        # requests it carries; message_history becomes redundant then.
        run_kwargs.pop("message_history")
        run_kwargs["conversation"] = conversation
    result = None
    try:
        async with agent.run_stream_events(None, **run_kwargs) as events:
            async for event in events:
                result = getattr(event, "result", None)
                if result is not None:
                    break
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - reported to the caller as the pass failure
        logger.exception("parked peer resume FAILED")
        return None, f"{type(exc).__name__}: {exc}"
    return result, None


def _repark_peer(parked: dict[str, Any], output: Any, result: Any) -> None:
    """Point a parked peer at its new calls, keeping its run resumable.

    :param parked: The parked peer entry being updated.
    :param output: The resumed pass's deferred output.
    :param result: The resumed pass result, whose messages the next
        resume continues from.
    """
    parked["pending"] = pending_calls(output)
    parked["messages"] = list(getattr(result, "all_messages", list)())
    # The re-park's conversation is the one the next answers belong to:
    # keeping the old one would resume the peer against calls it has
    # already left behind.
    conversation = getattr(result, "conversation", None)
    if conversation is not None:
        parked["conversation"] = conversation
    handle = parked["handle"]
    if handle is None:
        # Rebuilt from the record by a durable resume: the re-park is
        # persisted by the peer's own after_run, so there is no live
        # handle to update.
        return
    handle.deferred_requests = output
    try:
        handle.message_history = result.all_messages_json().decode()
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - telemetry must not lose the park
        logger.info("parked peer history refresh skipped: {}", exc)
    conversation_id = getattr(result, "conversation_id", None)
    if conversation_id:
        handle.conversation_id = conversation_id


def _parked_delivery(parked: dict[str, Any]) -> str:
    """What the parent is told when a parked peer has nothing left to answer.

    The handle's own outcome first, then whatever final text the entry
    carries, so a finished peer never reads as a failure and a park nobody
    can resume is not silently reported as done.

    :param parked: One entry of ``LiveRun._parked_peers``.
    :return: The text delivered as the delegation call's result.
    """
    handle = parked.get("handle")
    if handle is not None:
        text = getattr(handle, "result", None) or getattr(handle, "error", None)
        if text:
            return str(text)
    return str(parked.get("final_text") or "") or (
        "The subagent finished without a result."
    )


def _peer_session_id(parked: dict[str, Any]) -> str:
    """The conversation a parked peer entry belongs to.

    The handle names it while one is held; an entry rebuilt from the record
    carries the id itself.

    :param parked: One entry of ``LiveRun._parked_peers``.
    :return: The peer's conversation id, or "" when the entry names none.
    """
    handle = parked.get("handle")
    if handle is not None:
        from berg_agents.coordination.subagents import handle_child_id

        child = handle_child_id(handle)
        if child:
            return child
    return str(parked.get("conversation_id") or "")


def _peer_output_text(output: Any) -> str:
    """A finished peer's output as the text its parent reads.

    :param output: The peer run's output.
    :return: The output rendered as text.
    """
    if isinstance(output, str):
        return output
    dump = getattr(output, "model_dump_json", None)
    if callable(dump):
        return str(dump())
    import dataclasses

    if dataclasses.is_dataclass(output) and not isinstance(output, type):
        return json.dumps(dataclasses.asdict(output), default=str)
    return str(output)


def _fallback_denial(answer: dict[str, Any]) -> str:
    """The denial text for a decision with no reason of its own.

    A guard pause the user declines is not a rejection of the call's
    merits: the model reads that it must check in with the user instead
    of being told its work was refused.

    :param answer: The merged answer (pending entry plus the decision).
    :return: The message the denied call returns to the model.
    """
    if str(answer.get("origin") or "").startswith(_GUARD_ORIGIN_PREFIX):
        return (
            "The runaway guard paused this call; the user declined to "
            "continue it unattended."
        )
    return "The user declined this call."


def pending_calls(deferred: Any) -> dict[str, dict[str, Any]]:
    """The calls a parked pass holds, as plain dicts.

    Two kinds park: one that wants a decision (``approvals``) and one that
    wants an answer — an ``ask_user`` question (``calls``). Both wait on
    the user, so both are listed; the kind decides how the answer travels.
    A call's origin and reason ride along when the park recorded them, so
    a guard pause is distinguishable from a user decision downstream.

    :param deferred: The pass's ``DeferredToolRequests``.
    :return: ``{tool_call_id: {"tool_name", "args", "kind"}}`` with kind
        ``"approval"`` or ``"answer"``, plus ``origin``/``reason`` when
        the park recorded them.
    """
    requests_meta = getattr(deferred, "metadata", None) or {}
    out: dict[str, dict[str, Any]] = {}
    groups = [
        (list(getattr(deferred, "approvals", None) or []), "approval"),
        (list(getattr(deferred, "calls", None) or []), "answer")]
    for calls, kind in groups:
        for call in calls:
            call_id = str(getattr(call, "tool_call_id", ""))
            entry: dict[str, Any] = {
                "tool_name": getattr(call, "tool_name", ""),
                "args": _call_args(call),
                "kind": kind}
            metadata: dict[str, Any] = {}
            from_requests = (
                requests_meta.get(call_id)
                if isinstance(requests_meta, dict)
                else None
            )
            if isinstance(from_requests, dict):
                metadata.update(from_requests)
            call_meta = getattr(call, "metadata", None)
            if isinstance(call_meta, dict):
                metadata.update(call_meta)
            if metadata.get("origin"):
                entry["origin"] = metadata["origin"]
            if metadata.get("reason"):
                entry["reason"] = metadata["reason"]
            out[call_id] = entry
    return out


def scan_peer_messages(messages: list[Any]) -> dict[str, dict[str, Any]]:
    """Unanswered tool calls left in a transcript.

    Peers written before their deferred requests were stamped carry the
    park only in their message history: a tool call with no matching
    tool return is a call the user still owes a decision.

    :param messages: The peer's stored messages.
    :return: Pending entries shaped like ``pending_calls``.
    """
    from pydantic_ai.messages import ToolCallPart, ToolReturnPart

    calls: dict[str, ToolCallPart] = {}
    returned: set[str] = set()
    for message in messages:
        for part in getattr(message, "parts", None) or []:
            if isinstance(part, ToolCallPart):
                call_id = str(getattr(part, "tool_call_id", "") or "")
                if call_id:
                    calls[call_id] = part
            elif isinstance(part, ToolReturnPart):
                returned.add(str(getattr(part, "tool_call_id", "") or ""))
    pending: dict[str, dict[str, Any]] = {}
    for call_id, part in calls.items():
        if call_id in returned:
            continue
        pending[call_id] = {
            "tool_name": str(getattr(part, "tool_name", "") or ""),
            "args": getattr(part, "args", {}) or {},
            "kind": "approval"}
    return pending


def _call_args(call: Any) -> Any:
    """A parked call's arguments, as the model sent them."""
    args = getattr(call, "args", None)
    if args is None:
        return {}
    return args


def _live_run_from_events(events: Any) -> Any | None:
    """The live ``AgentRun`` behind an event-stream handle, or ``None``.

    The handle starts its run lazily, and the run attaches itself to the
    handle's binding when it starts; the binding is the library's only
    route to the live run — there is no public accessor, and no ``run``
    attribute. Before the run starts there is nothing to hand back, and
    the steer relay falls back to the pass-boundary drain.
    """
    binding = getattr(events, "_binding", None)
    return getattr(binding, "agent_run", None)


def _steer_text(run: LiveRun) -> str:
    """Drain the queued steers into the next pass's prompt.

    Steers already persisted into the conversation record at send
    time are skipped: they are in the history the next pass continues
    from, and prompting them again would show the model (and the
    transcript) the same words twice. So are steers the relay handed
    to the library's queue: the model reads them from there, at its
    next step inside the pass that was running when they arrived.
    """
    if not run._steers:
        return ""
    fresh: list[str] = []
    for text in run._steers:
        if run._persisted_steers and run._persisted_steers[0] == text:
            run._persisted_steers.pop(0)
            continue
        if run._relayed_steers and run._relayed_steers[0] == text:
            run._relayed_steers.pop(0)
            continue
        fresh.append(text)
    run._steers.clear()
    return "\n\n".join(fresh)


async def parked_peer_calls(
    session_id: str, root_dir: str
) -> list[dict[str, Any]]:
    """The parked peer runs under a session, oldest first.

    A peer's park lives on its own record: its deferred requests and the
    rebuild spec its recorder wrote. A peer that already finished carries
    no deferred requests and is reported with ``finished`` set, so a
    restart can deliver its recorded output instead of running it again.

    :param session_id: The session to scan.
    :param root_dir: Workspace root, for the conversation store.
    :return: Peer entries, oldest first.
    """
    from berg_agents.coordination.peer_sessions import final_message_text
    from berg_agents.durable_management import conversation_store
    from berg_agents.durable_management.conversation_store import child_runs

    try:
        children = await child_runs(session_id)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - lineage is advisory
        logger.info("parked peer scan skipped for {}: {}", session_id, exc)
        return []
    store = conversation_store.get_store(root_dir)
    peers: list[dict[str, Any]] = []
    for child in children:
        cid = child["conversation_id"]
        view = await store.record_view(cid)
        if view is None:
            continue
        metadata = view["metadata"]
        if metadata.get("stop"):
            # A stopped tree's parks are dead letters, not pending
            # decisions; a stop tombstones every peer it clears.
            continue
        deferred = view["deferred"]
        deferred_pending = (
            pending_calls(deferred) if deferred is not None else {}
        )
        try:
            conv = await store.conversation(cid)
            messages = list(getattr(conv, "messages", None) or [])
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - unreadable parks are skipped, not guessed
            logger.info("peer transcript unreadable for {}: {}", cid, exc)
            continue
        scanned_pending = scan_peer_messages(messages)
        pending = deferred_pending or scanned_pending
        peers.append({
            **child,
            "pending": pending,
            "finished": not pending,
            "final_text": (
                str(metadata.get("last_output") or "")
                or final_message_text(messages)
                if not pending
                else ""
            ),
            "metadata": metadata})
    return peers


def match_parked_peers(
    parent_pending: dict[str, dict[str, Any]], peers: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Pair parked parent delegation calls with their peers.

    The peer's park is what parks the parent's delegation call, but no
    id is shared between the two records, so the pairing is by name and
    creation order: a delegation that names a peer (``subagent_type``,
    ``name`` or a team assignment's ``member_name``) takes the oldest
    unmatched parked peer of that name; anything else takes the oldest —
    which is the order the delegations were issued in, so identical
    simultaneous peers pair the same way. A call left without a peer is
    one the user can act on directly (a gate park from before its peer
    existed).

    :param parent_pending: ``pending_calls`` of the parent's deferred.
    :param peers: ``parked_peer_calls`` output, oldest first.
    :return: ``(pairs, unmatched)`` — each pair carries the parent call
        id, the peer's conversation id, agent name, pending calls and
        finish state; unmatched is the leftover delegation call ids.
    """
    pairs: list[dict[str, Any]] = []
    unmatched: list[str] = []
    remaining = list(peers)
    for call_id, call in parent_pending.items():
        if (call.get("tool_name") or "") not in _DELEGATION_TOOLS:
            continue
        name = _call_peer_name(call)
        index = None
        if name:
            for i, peer in enumerate(remaining):
                if str(peer.get("agent_name") or "").strip() == name:
                    index = i
                    break
        elif remaining:
            index = 0
        if index is None:
            unmatched.append(call_id)
            continue
        pairs.append({"delegation_id": call_id, **remaining.pop(index)})
    return pairs, unmatched


async def merged_pending_calls(
    session_id: str, root_dir: str, parent_pending: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """Parent's parked calls with peer parked calls substituted in.

    Delegation calls whose peer is itself parked are replaced by the
    peer's own calls, each carrying ``parent_tool_call_id`` — exactly
    what a live park shows. Anything that fails to pair is left as the
    parent's own card, never hidden.
    """
    try:
        peers = await parked_peer_calls(session_id, root_dir)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - status must not 500
        logger.info("peer merge skipped for {}: {}", session_id, exc)
        return [
            {"tool_call_id": cid, **decision}
            for cid, decision in parent_pending.items()
        ]
    pairs, _ = match_parked_peers(parent_pending, peers)
    merged = dict(parent_pending)
    for pair in pairs:
        # A finished peer's delegation is no longer parked; keeping the
        # parent's card would leave a stale approval that re-executes the
        # delegation if answered.
        merged.pop(pair["delegation_id"], None)
        if pair["finished"]:
            continue
        for cid, decision in pair["pending"].items():
            merged[cid] = {
                **decision,
                "parent_tool_call_id": pair["delegation_id"]}
    return [
        {"tool_call_id": cid, **decision} for cid, decision in merged.items()
    ]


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
    _publish_live_set()
    return run


def holder_of(peer_session_id: str | None) -> LiveRun | None:
    """The live run parked on a peer's own session, when this holds one.

    A peer's run is owned by its delegation: while the delegation lives,
    the parent's run carries the parked peer - its handle, its agent and
    its pending calls - in ``_parked_peers``. An answer arriving at the
    peer's OWN session therefore belongs to that parent run: taking it
    there resumes the peer through the delegation, so the peer's gated
    call executes and the parent's delegation resolves with it. The
    standalone record rebuild is the durable case's path, for a parent
    run this process no longer holds.

    :param peer_session_id: The peer's conversation id.
    :return: The waiting parent run, or ``None`` when no live run holds it.
    """
    if not peer_session_id:
        return None
    for run in _runs.values():
        if run.state != "waiting":
            continue
        for parked in run._parked_peers.values():
            handle = parked.get("handle")
            if handle is not None:
                # The same id the busy check reads: a handle that has not
                # finished names its conversation by chat trace id.
                child = str(
                    getattr(handle, "conversation_id", "")
                    or getattr(handle, "chat_trace_id", "")
                    or ""
                )
            else:
                # A record-adopted peer carries its conversation id.
                child = str(parked.get("conversation_id") or "")
            if child == peer_session_id:
                return run
    return None


def last_status(session_id: str | None) -> dict[str, Any] | None:
    """The outcome a finished run left behind, if this process kept it.

    :param session_id: The conversation's id.
    :return: The status the run ended with, or ``None`` when this
        process never owned a run for it, or has since evicted it.
    """
    if not session_id:
        return None
    return _outcomes.get(session_id)


async def durable_pending_status(
    session_id: str | None, root_dir: str
) -> dict[str, Any] | None:
    """The waiting status for a conversation parked with no live run.

    A run parked on a decision survives a restart only in its record:
    the parked calls ride the conversation, not the process. The status
    answers with the same shape a live parked run reports — ``live``,
    ``state: "waiting"``, and the pending calls — so the browser's
    restore rebuilds its approval cards as answerable rather than
    expiring them. ``None`` when the record carries no parked calls.

    :param session_id: The conversation's id.
    :param root_dir: Workspace root, for the conversation store.
    :return: The waiting status, or ``None`` when nothing is parked.
    """
    if not session_id:
        return None
    try:
        from berg_agents.durable_management import conversation_store

        store = conversation_store.get_store(root_dir)
        conversation = await store.conversation(session_id)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a status read must not 500
        logger.warning(
            "durable pending read skipped for {}: {}", session_id, exc
        )
        return None
    parked = getattr(conversation, "deferred_tool_requests", None)
    if parked is None:
        return None
    pending = pending_calls(parked)
    if not pending:
        return None
    merged = await merged_pending_calls(session_id, root_dir, pending)
    if not merged:
        # Nothing the user can answer: a delegation whose peer finished
        # before the crash owns no card, and deliveries are the resume's
        # job. Report the park as waiting with no pending so a following
        # status poll is honest about there being nothing to click.
        merged = []
    return {
        "live": True,
        "state": "waiting",
        "detail": "waiting on approval",
        "outcome": None,
        "generation": 0,
        "steering": [],
        "pending": list(merged)}


async def durable_stop_status(
    session_id: str | None, root_dir: str
) -> dict[str, Any] | None:
    """The cancelled status for a session whose park a restart stranded.

    Stopping a durably parked run records the stop on the conversation
    record (see ``SessionStore.stop_parked``); this reads it back so the
    browser reports the same cancelled outcome a live stop leaves
    behind, instead of nothing (or re-presenting the decision). The
    marker is dropped by the session's next save, so a session that has
    turned since the stop reports its next state, not this one.

    :param session_id: The conversation's id.
    :param root_dir: Workspace root, for the conversation store.
    :return: The cancelled status, or ``None`` when no stop is recorded.
    """
    if not session_id:
        return None
    try:
        from berg_agents.durable_management import conversation_store

        store = conversation_store.get_store(root_dir)
        marker = await store.stop_marker(session_id)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a status read must not 500
        logger.warning("durable stop read skipped for {}: {}", session_id, exc)
        return None
    if marker is None:
        return None
    detail = str(marker.get("detail") or "stopped by user")
    return {
        "live": False,
        "state": "cancelled",
        "detail": detail,
        "outcome": {"kind": "run", "detail": detail, "success": False},
        "generation": 0,
        "steering": []}
