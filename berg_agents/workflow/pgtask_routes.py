"""The durable host's HTTP surface: start, state, gate, report, stop.

One registration beside the old workflow routes, keyed by the pgtask task
id, which is the turn's only address. While a run is parked, the pending
calls come from the step store's frontier snapshot and the gate's
occurrence from pgtask's checkpoints — the durable record answers
"what is it waiting for, and which answer wakes it".
"""

from __future__ import annotations

from typing import Any

from berg_agents.workflow.pgtask_host import enqueue_turn, host_dsn
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pgtask import Client


async def _client() -> Any:
    """A pgtask client over the host's database."""
    return await Client.connect(host_dsn())


def _host_pool() -> Any:
    """The host's pool, from the started host."""
    from berg_agents.workflow import pgtask_host

    pool = pgtask_host._host.get("pool")
    assert pool is not None, "the host is not started"
    return pool


async def _count(task_id: str, where: str) -> int:
    """One count over the task's gate checkpoints."""
    rows = await _host_pool().fetch(
        f"SELECT count(*) FROM pgtask.checkpoints "
        f"WHERE task_id=$1 AND step_name='gate'{where}",
        task_id,
    )
    return int(rows[0][0]) if rows else 0


async def _pending_calls(task_id: str) -> list[dict[str, Any]]:
    """The calls the parked pass proposed, from its durable snapshot.

    A parked pass wrote a frontier snapshot (``capture_frontier=True``)
    holding the proposed tool calls; the ones with no matching tool return
    in it are what the gate holds.
    """
    from pydantic_ai.messages import ToolCallPart, ToolReturnPart
    from pydantic_ai_harness.step_persistence import PostgresStepStore

    store = PostgresStepStore(_host_pool())
    runs = await store.list_runs(conversation_id=task_id)
    if not runs:
        return []
    # The parked pass has no COMPLETE snapshot — its settled points are
    # interrupted — so the frontier is read with interrupted included.
    snapshot = await store.latest_snapshot(
        run_id=runs[-1].run_id, include_interrupted=True
    )
    if snapshot is None:
        return []
    answered = {
        part.tool_call_id
        for message in snapshot.messages
        for part in getattr(message, "parts", [])
        if isinstance(part, ToolReturnPart)
    }
    return [
        {
            "tool_call_id": part.tool_call_id,
            "tool_name": part.tool_name,
            "args": part.args}
        for message in snapshot.messages
        for part in getattr(message, "parts", [])
        if isinstance(part, ToolCallPart) and part.tool_call_id not in answered
    ]


async def turn_state(task_id: str) -> dict[str, Any]:
    """What one durable turn is doing, for a caller deciding what to do.

    pgtask states the six positions directly: ``waiting`` is the run parked
    on its gate signal, ``pending``/``running`` in flight, and the rest
    settled. ``occurrence`` is the gate a decision must emit for.

    :param task_id: The turn's task id.
    :return: ``state`` (waiting/working/pending/done), ``status``, the
        ``pending`` calls while parked, the ``occurrence`` to answer, and
        the settled record's result and error once done.
    """
    try:
        return await _turn_state(task_id)
    except ValueError:
        # Not a task id pgtask can parse — a stale bookmark or a typo.
        return {
            "state": "unknown",
            "status": "unknown",
            "pending": [],
            "occurrence": 0}


async def _turn_state(task_id: str) -> dict[str, Any]:
    """The worked state of one known turn."""
    record = await (await _client()).task_result(task_id)
    answered = await _count(task_id, "")
    if record is not None and record.state == "waiting":
        pending = await _pending_calls(task_id)
        # A session parked between passes has no pending calls: the pass
        # completed and the task waits on the user's next word.
        waiting_on = "gate" if pending else "input"
        return {
            "state": "waiting",
            "status": record.state,
            "waiting_on": waiting_on,
            "pending": pending,
            # The next occurrence of whichever gate holds the run: a
            # checkpoint row is written when its signal arrives, so while
            # parked there is one per answered signal so far.
            "occurrence": answered}
    if record is None or record.state in {"pending", "running"}:
        return {
            "state": "pending" if record is None else "working",
            "status": record.state if record else "pending",
            "pending": [],
            "occurrence": answered}
    return {
        "state": "done",
        "status": record.state,
        "pending": [],
        "occurrence": answered,
        "result": record.result,
        "error": record.error}


async def answer_gate(task_id: str, body: dict[str, Any]) -> None:
    """Deliver one gate decision to the parked run.

    The occurrence comes from the caller's own last state read, so a
    decision answers the gate that was advertised — never a later one.

    :param task_id: The turn's task id.
    :param body: ``decision`` ("approved" | "rejected"), optional
        ``reason``, ``steer`` and ``occurrence``.
    """
    await (await _client()).emit_signal(
        task_id,
        "gate",
        {
            "approved": str(body.get("decision", "rejected")) == "approved",
            "reason": body.get("reason"),
            "steer": str(body.get("steer") or "").strip() or None},
        int(body.get("occurrence") or 0),
    )


async def specialist_sessions(limit: int = 25) -> list[dict[str, Any]]:
    """Every turn the durable host has a record of, newest first.

    One entry per turn — a conversation is a sequence of runs, and the
    page lists turns, not passes.

    :param limit: How many turns to report.
    :return: One entry per turn: its id, agent, status, age and task.
    """
    from pydantic_ai_harness.step_persistence import PostgresStepStore

    store = PostgresStepStore(_host_pool())
    turns: dict[str, Any] = {}
    for run in await store.list_runs():
        if run.parent_run_id:
            continue
        turns.setdefault(run.conversation_id or run.run_id, run)
    entries = []
    for run in sorted(turns.values(), key=lambda r: r.started_at, reverse=True)[
        :limit
    ]:
        task_id = run.conversation_id or run.run_id
        entries.append({
            "runId": task_id,
            "agent": run.agent_name,
            "status": (await turn_state(task_id))["status"],
            "createdAt": str(run.started_at),
            "task": _first_prompt(
                await store.latest_snapshot(
                    run_id=run.run_id, include_interrupted=True
                )
            )})
    return entries


def _first_prompt(snapshot: Any) -> str:
    """The task a turn was given, from its record's first user words."""
    from pydantic_ai.messages import UserPromptPart

    for message in getattr(snapshot, "messages", []) or []:
        for part in getattr(message, "parts", []):
            if isinstance(part, UserPromptPart):
                text = str(getattr(part, "content", ""))[:200]
                if text.strip():
                    return text
    return ""


def register_pgtask_routes(router: APIRouter) -> None:
    """Mount the durable host's routes.

    :param router: Router to attach the routes to.
    """
    from pydantic_ai_harness.step_persistence import PostgresStepStore

    @router.get("/api/specialists")
    async def pgtask_specialists() -> JSONResponse:
        """The durable turns, newest first."""
        return JSONResponse(await specialist_sessions())

    @router.post("/api/workflow/chat")
    async def pgtask_start(request: Request) -> JSONResponse:
        """Start one durable turn. Same body as the old route; the answer
        carries the task id the rest of this route set is keyed on.
        """
        body = await request.json()
        # The session's state is where the per-specialist model choices
        # live; a mounted-without-sessions app simply answers the caller's
        # explicit choice, defaulting to the agent's own.
        sessions = getattr(request.app.state, "sessions", None)
        agent = str(body.get("agent") or "")
        model_id = (
            request.query_params.get("model")
            or body.get("model")
            or getattr(sessions, "specialist_models", {}).get(agent, "")
            or ""
        )
        task_id = await enqueue_turn(
            agent=agent,
            prompt=str(body.get("prompt") or ""),
            model_id=str(model_id) or None,
        )
        return JSONResponse({"run_id": task_id, "model": str(model_id)})

    @router.get("/api/workflow/chat/{run_id}/state")
    async def pgtask_state(run_id: str) -> JSONResponse:
        """What the turn is doing, and what its gate holds."""
        return JSONResponse(await turn_state(run_id))

    @router.post("/api/workflow/chat/{run_id}/approval")
    async def pgtask_approval(run_id: str, request: Request) -> JSONResponse:
        """Answer the gate the turn is parked on."""
        body = await request.json()
        await answer_gate(run_id, body)
        return JSONResponse({
            "run_id": run_id,
            "decision": body.get("decision")})

    @router.get("/api/workflow/chat/{run_id}/report")
    async def pgtask_report(run_id: str) -> JSONResponse:
        """What the turn said and did, from its durable record."""
        store = PostgresStepStore(_host_pool())
        runs = await store.list_runs(conversation_id=run_id)
        report: dict[str, Any] = {"run_id": run_id}
        if runs:
            snapshot = await store.latest_snapshot(run_id=runs[-1].run_id)
            from pydantic_ai.messages import TextPart, ToolCallPart

            texts = [
                part.content
                for message in (snapshot.messages if snapshot else [])
                for part in getattr(message, "parts", [])
                if isinstance(part, TextPart)
            ]
            report["said"] = "\n".join(texts).strip()
            report["did"] = [
                {"tool_name": part.tool_name, "args": part.args}
                for message in (snapshot.messages if snapshot else [])
                for part in getattr(message, "parts", [])
                if isinstance(part, ToolCallPart)
            ]
        return JSONResponse({**report, **await turn_state(run_id)})

    @router.post("/api/workflow/chat/{run_id}/stop")
    async def pgtask_stop(run_id: str, request: Request) -> JSONResponse:
        """Stop a turn on its durable record."""
        try:
            await (await _client()).cancel(run_id)
        except Exception as exc:  # ruff: ignore[blind-except] - reported
            return JSONResponse({"stopped": False, "how": f"cancelled: {exc}"})
        return JSONResponse({"stopped": True, "how": "cancelled"})

    @router.post("/api/workflow/chat/{run_id}/steer")
    async def pgtask_steer(run_id: str, request: Request) -> JSONResponse:
        """Send the user's instruction to a live turn.

        A parked run is answered, not steered: the instruction rides the
        decision, so the model re-plans with it. A working run stores it
        for the next pass to pick up.
        """
        body = await request.json()
        text = str(body.get("text") or "").strip()
        if not text:
            return JSONResponse({"detail": "text is required"}, status_code=400)
        state = await turn_state(run_id)
        if state["state"] == "waiting":
            await answer_gate(
                run_id,
                {
                    "decision": "approved",
                    "steer": text,
                    "occurrence": state["occurrence"]},
            )
            return JSONResponse({
                "run_id": run_id,
                "queued": True,
                "state": "waiting"})
        from berg_agents.workflow.steering import append_steer

        append_steer(run_id, text)
        return JSONResponse({
            "run_id": run_id,
            "queued": True,
            "state": state["state"],
            "delivered": False})
