"""Live turns: one run per session, run in this process, streamed as it happens.

The run is the request — ``agent.run(...)`` on the event loop, its native
events pushed to a queue the SSE encoder reads. StepPersistence rides
along as the observer (snapshots, step trail, tool-effect ledger) and the
ConversationStore carries the session, so a reload rebuilds the same
transcript and a crash mid-turn leaves a resumable snapshot.

"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)

#: One entry per session with a run this process owns.
_runs: dict[str, LiveRun] = {}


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
        self.task: asyncio.Task[None] | None = None
        #: Every native event this turn produced, in order. A late
        #: subscriber replays it, then follows the queue.
        self.events: list[Any] = []
        self._queue: asyncio.Queue[Any] = asyncio.Queue()
        self._done = asyncio.Event()
        #: Decisions the run is parked on: {tool_call_id: {...}}.
        self.pending: dict[str, dict[str, Any]] = {}
        self.resumed = asyncio.Event()
        self.state = "idle"
        self.detail = ""
        self.outcome: dict[str, Any] | None = None
        self.cancelled = False
        #: History the last pass built, fed to the next pass.
        self.history: list[Any] = []
        #: Messages the user sent mid-turn; the next pass reads them.
        self._steers: list[str] = []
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
    ) -> None:
        """Run one turn in the background.

        :param agent: The built agent (StepPersistence rides it).
        :param prompt: The user's message.
        :param model_id: Recorded with the outcome.
        :param history: Messages this turn continues from.
        """
        self.state = "running"
        self.task = asyncio.create_task(
            self._run(agent, prompt, model_id, history)
        )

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
            "conversation_id": self.session_id,
            "output_type": [str, DeferredToolRequests]}
        if history:
            kwargs["message_history"] = list(history)
        current = prompt
        while not self.cancelled:
            try:
                # The native event stream: every event this pass produces
                # is pushed as it arrives, so the browser follows the turn
                # while it happens instead of waiting for it to finish.
                # The iterator ends with one result event, which is the
                # pass's outcome — the same events and result a recorded
                # run would have produced.
                async with agent.run_stream_events(current, **kwargs) as events:
                    async for event in events:
                        result = getattr(event, "result", None)
                        if result is not None:
                            break
                        self.push(event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # ruff: ignore[blind-except] - recorded
                self.state = "failed"
                self.detail = str(exc) or type(exc).__name__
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
                kwargs["message_history"] = list(self.history)
                self.state = "running"
                current = _steer_text(self)
                continue
            await self._finish_pass(result)
            self.state = "done"
            self.outcome = None
            break
        self._done.set()

    async def _finish_pass(self, result: Any) -> None:
        """Emit the pass's events, remember its history, and persist it.

        :param result: The agent result whose messages end this pass.
        """
        messages = getattr(result, "all_messages", None)
        self.history = list(messages()) if messages is not None else []
        await self._persist()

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
        except Exception as exc:  # ruff: ignore[blind-except] - logged
            logger.warning("session persist skipped: %s", exc)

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
        """Queue a mid-turn message for the next pass.

        :param text: The user's words.
        :return: Whether this run can still take them.
        """
        if self.state in {"done", "failed"}:
            return False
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
        over the same objects emits ends without starts, and the reader's
        message builder rejects the stream. A reload asks the store for
        the transcript instead — that is what it is for.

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


def forget(session_id: str | None) -> None:
    """Drop a session's run, at the end of a turn or a process restart.

    :param session_id: The conversation's id.
    """
    if session_id:
        _runs.pop(session_id, None)
