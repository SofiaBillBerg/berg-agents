"""Berg's durable turn host on pgtask.

One task per turn. The agent runs inside a pgtask task, so every model
request and tool call is checkpointed in Postgres and a crashed worker
resumes from the last step instead of paying for the same work twice.
Step Persistence rides alongside, so every turn also leaves a continuable
snapshot, an append-only step trail and a tool-effect ledger: a run can be
continued or forked later, in this process or another one.

The host is one path: the agent is the registry's own agent, built through
the same builders every other caller uses, with the two capabilities added
for the run that needs them.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import os
from typing import Any

import asyncpg
from pgtask import Client, Task, TaskRegistry, TaskSuspended, Worker


def host_dsn() -> str:
    """Where the host's own database lives.

    Default points at berg's Postgres, the ``agents`` database the host owns.
    """
    return os.getenv(
        "BERG_PGTASK_DSN", "postgres://world:world@127.0.0.1:5434/agents"
    )


#: The started host's state: the pool the step store writes through.
_host: dict[str, Any] = {}


#: How long a task's lease lasts. The default (30s) lapses mid-unit on
#: this workload: one model request against a local model, or one MCP
#: handshake (a stdio spawn plus protocol init), can outrun it — and a
#: lapsed lease mid-unit fails the unit with "task lease is no longer
#: active", which the resilient MCP wrapper then swallows into a hidden
#: server whose tools the model was already promised. Five minutes
#: bounds a dead worker's detection at a delay we can accept; a lapsed
#: lease on healthy work is a correctness bug.
TASK_LEASE_SECONDS = 300.0


async def start_host() -> asyncio.Task[None]:
    """Start the host: its connection pool and its worker on berg's loop.

    :return: The worker's task, so the lifespan can cancel it on shutdown.
    """
    _host["pool"] = await asyncpg.create_pool(host_dsn())
    return asyncio.create_task(
        Worker(
            host_dsn(),
            TURNS,
            retention_enabled=False,
            lease_duration=TASK_LEASE_SECONDS,
        ).run(),
        name="pgtask.worker",
    )


async def stop_host(worker: asyncio.Task[None]) -> None:
    """Stop the worker and close the pool, in that order."""
    worker.cancel()
    pool = _host.get("pool")
    if pool is not None:
        await pool.close()
    # The step store holds the pool it was built over, so a restart must
    # not serve the store bound to the closed one.
    _host.pop("step_store", None)


def host_pool() -> Any:
    """The started host's pool, or ``None`` before the host starts.

    Reads that serve a live UI go through the host's own pool; the host owns
    it, so nothing else may create one against the same database.
    """
    return _host.get("pool")


def _task_uuid(run_id: str) -> Any:
    """The run id as the record's own uuid, or ``None`` when it is not one.

    Task ids are uuids; a caller holding anything else is asking about a run
    that does not exist, which the readers answer as ``unknown`` rather than
    letting the database reject the bind.
    """
    from uuid import UUID

    try:
        return UUID(str(run_id))
    except ValueError:
        return None


@asynccontextmanager
async def read_pool() -> AsyncGenerator[Any]:
    """A pool to read the step store through.

    The host's own when the host runs; a short-lived one otherwise, so a
    state or report read works from any process, not only the server's.
    """
    pool = _host.get("pool")
    if pool is not None:
        yield pool
        return
    pool = await asyncpg.create_pool(host_dsn())
    try:
        yield pool
    finally:
        await pool.close()


@asynccontextmanager
async def _record() -> AsyncGenerator[Any]:
    """A connection to the durable record.

    The host's pool when the host runs (the server case), a short-lived
    connection otherwise (a script reading a settled task), so a state read
    never depends on a worker being up.
    """
    pool = _host.get("pool")
    if pool is not None:
        async with pool.acquire() as conn:
            yield conn
        return
    conn = await asyncpg.connect(host_dsn())
    try:
        yield conn
    finally:
        await conn.close()


async def turn_state(run_id: str) -> dict[str, Any]:
    """What a run is doing, read from its durable record.

    One row answers it: the task's own state, its single unresolved wait
    (``waiting_on``: ``gate`` for a parked tool decision, ``input`` for a
    session waiting on the user's next word), and how many signals of that
    name have been delivered — which is the occurrence the next answer must
    carry. A parked gate also names the calls it holds open, read from the
    durable frontier the step store captured.

    :param run_id: The task id, which is the run's only address.
    :return: ``run_id``, ``state``, ``waiting_on``, ``occurrence`` and the
        ``pending`` calls while a gate is open.
    """
    task_uuid = _task_uuid(run_id)
    if task_uuid is None:
        return {
            "run_id": run_id,
            "state": "unknown",
            "waiting_on": None,
            "occurrence": 0,
            "error": None,
            "pending": []}
    async with _record() as conn:
        row = await conn.fetchrow(
            """
            SELECT t.state,
                   t.error,
                   w.step_name AS waiting_on,
                   (SELECT count(*)
                      FROM pgtask.signals s
                     WHERE s.task_id = t.id
                       AND s.signal_name = w.signal_name
                   ) AS delivered
              FROM pgtask.tasks t
              LEFT JOIN pgtask.waits w
                ON w.task_id = t.id AND w.resolved_at IS NULL
             WHERE t.id = $1
            """,
            task_uuid,
        )
    state: dict[str, Any] = {
        "run_id": run_id,
        "state": str(row["state"]) if row else "unknown",
        "waiting_on": str(row["waiting_on"]) if row else None,
        "occurrence": int(row["delivered"] or 0) if row else 0,
        "error": row["error"] if row else None,
        "pending": []}
    if state["waiting_on"] == "gate":
        state["pending"] = await _pending_calls(run_id)
    return state


async def session_selection(run_id: str) -> dict[str, Any]:
    """The agent and model a session's durable run was started with.

    The selection is a property of the session — its task's own payload —
    so opening that session anywhere restores exactly what it runs with,
    rather than the last global choice.

    :param run_id: The session's task id.
    :return: ``{"agent": str, "model": str|None}``, both empty for a run
        that does not exist or a one-off turn without an agent.
    """
    task_uuid = _task_uuid(run_id)
    if task_uuid is None:
        return {"agent": "", "model": None}
    async with _record() as conn:
        row = await conn.fetchrow(
            "SELECT payload FROM pgtask.tasks WHERE id = $1", task_uuid
        )
    if row is None:
        return {"agent": "", "model": None}
    import json as _json

    raw = row["payload"]
    payload = _json.loads(raw) if isinstance(raw, str) else (raw or {})
    return {
        "agent": str(payload.get("agent") or ""),
        "model": str(payload.get("model_id") or "") or None}


async def answer_wait(run_id: str, value: dict[str, Any]) -> dict[str, Any]:
    """Answer a parked run's active wait with one decision.

    The occurrence is the signal's delivery index — the count of that
    signal's rows, because the next delivery is the next occurrence — read in
    the same connection as the wait, so two answers can never race onto the
    same occurrence.

    A re-send of the answer this wait has ALREADY taken is dropped. The
    chat client re-POSTs its body on every stream reconnect, and without
    this the same decision was delivered once per reconnect: eight
    deliveries of one message ran eight passes against one signal's worth
    of intent. An answer is identified by its payload, which is what the
    client re-sends verbatim.

    :param run_id: The parked task's id.
    :param value: The decision payload, built by ``gate``'s contract.
    :return: Whether it was delivered, the signal it rode and its occurrence.
    """
    import json

    task_uuid = _task_uuid(run_id)
    if task_uuid is None:
        return {"answered": False, "why": "no such run"}
    async with _record() as conn:
        row = await conn.fetchrow(
            """
            SELECT w.signal_name,
                   (SELECT count(*)
                      FROM pgtask.signals s
                     WHERE s.task_id = $1
                       AND s.signal_name = w.signal_name
                   ) AS delivered,
                   (SELECT s.value
                      FROM pgtask.signals s
                     WHERE s.task_id = $1
                       AND s.signal_name = w.signal_name
                     ORDER BY s.occurrence DESC
                     LIMIT 1
                   ) AS last_value
              FROM pgtask.waits w
             WHERE w.task_id = $1 AND w.resolved_at IS NULL
            """,
            task_uuid,
        )
    if row is None:
        return {"answered": False, "why": "the run is not parked"}
    signal_name = str(row["signal_name"])
    occurrence = int(row["delivered"] or 0)
    if occurrence and row["last_value"] is not None:
        last = row["last_value"]
        if isinstance(last, str):
            try:
                last = json.loads(last)
            except ValueError:
                last = None
        if last == value:
            return {
                "answered": False,
                "why": "already delivered",
                "signal": signal_name,
                "occurrence": occurrence - 1}
    client = await Client.connect(host_dsn())
    await client.emit_signal(run_id, signal_name, value, occurrence)
    return {"answered": True, "signal": signal_name, "occurrence": occurrence}


async def _pending_calls(run_id: str) -> list[dict[str, Any]]:
    """The tool calls a parked gate holds open, from the durable frontier.

    The frontier capture keeps a parked gate's proposed calls in the record
    even though no complete snapshot exists while the gate is open, so this
    reads the newest snapshot and keeps the calls nothing has answered.

    :param run_id: The parked task's id.
    :return: One ``{"tool_call_id", "tool_name", "args"}`` per open call.
    """
    from pydantic_ai.messages import ToolCallPart, ToolReturnPart
    from pydantic_ai_harness.step_persistence import PostgresStepStore

    async with read_pool() as pool:
        store = PostgresStepStore(pool)
        runs = await store.list_runs(conversation_id=run_id)
        if not runs:
            return []
        snapshot = await store.latest_snapshot(
            run_id=runs[-1].run_id, include_interrupted=True
        )
        messages = list(getattr(snapshot, "messages", []) or [])
        answered = {
            part.tool_call_id
            for message in messages
            for part in getattr(message, "parts", [])
            if isinstance(part, ToolReturnPart)
        }
        return [
            {
                "tool_call_id": part.tool_call_id,
                "tool_name": part.tool_name,
                "args": part.args_as_dict()}
            for message in messages
            for part in getattr(message, "parts", [])
            if isinstance(part, ToolCallPart)
            and part.tool_call_id not in answered
        ]


#: The one step store, shared by the recording capability and every reader.
_step_store_instance: Any = None


def step_store() -> Any:
    """The one step-persistence store over the host's pool.

    Snapshots are bounded: each settled tool-call step writes a full-history
    snapshot, so an unbound run keeps growing storage. The retained set is
    always the newest snapshot plus the newest complete one, which is what
    the read path serves.

    One instance on purpose: the durable host records through it and
    conversation search reads it, so a search answers from the same tables
    the turn wrote, with no second store to drift.

    Held in ``_host`` like the pool itself, so a restart mints a fresh one
    against the new pool instead of serving a store bound to a dead one.
    """
    pool = _host.get("pool")
    assert pool is not None, "the host is not started"
    store = _host.get("step_store")
    if store is None:
        from pydantic_ai_harness.step_persistence import PostgresStepStore

        store = PostgresStepStore(pool, max_snapshots_per_run=16)
        _host["step_store"] = store
    return store


async def _plugin_tools(payload: dict[str, Any], task_id: str) -> list[Any]:
    """Plugin tools for the workspace role, bound to this turn's storage the
    same way the chat path binds them.

    Re-fetched on every replay, which is safe: the tools are pure
    descriptors over the session store.
    """
    try:
        from plugin_system import (
            ensure_plugin_system_ready,
            get_plugin_tools_for,
        )

        # Warm first: the durable task may build its agent before anything
        # else has touched the plugin manager, and an unwarmed one answers
        # with no tools at all.
        await ensure_plugin_system_ready()
        return list(
            await get_plugin_tools_for(
                "chat",
                root_dir=str(payload.get("root_dir") or "") or None,
                session_id=task_id,
            )
        )
    except Exception:  # ruff: ignore[blind-except] - a plugin-free turn runs on
        return []


def _capabilities(agent_name: str) -> list[Any]:
    """The capabilities a durable turn runs with.

    ``capture_frontier=True`` keeps a parked gate's proposed calls in the
    durable record — the state surface reads a parked turn from the step
    store, since no complete snapshot exists while a gate is open.

    :param agent_name: The registry agent's name, which names the step
        store's run records.
    :return: The named infrastructure capability, the checkpointing
        capability and the step-persistence capability over the shared pool.
    """
    # Private module: the public ``capabilities`` package does not export the
    # infrastructure capability pydantic-ai auto-injects with no id, and an
    # id-less durable capability cannot be recorded. The auto-injection only
    # fills a type the agent does not already hold, so a named instance
    # here is what keeps a durable run bindable.
    from pydantic_ai.capabilities._pending_messages import (  # ruff: ignore[import-private-name]
        PendingMessageDrainCapability,
    )
    from pydantic_ai_harness.pgtask import PGTaskDurability
    from pydantic_ai_harness.step_persistence import StepPersistence

    # The drain capability is a plain dataclass with no constructor, so its
    # durable id is set on the instance before the agent binds with it.
    drain = PendingMessageDrainCapability()
    drain.id = f"{agent_name or 'chat'}-pending_message_drain"
    return [
        # pydantic-ai auto-injects this infrastructure capability with no
        # id, and an id-less durable capability cannot be recorded. A named
        # instance here takes its place — the injection only fills a type
        # the agent does not already hold.
        drain,
        # The durable steps are keyed on the agent's identity, so the
        # default chat agent — which no registry entry names — carries the
        # name its durable record is filed under.
        PGTaskDurability(name=agent_name or "chat"),
        StepPersistence(
            store=step_store(),
            agent_name=agent_name or "chat",
            capture_frontier=True,
        )]


def _snake(name: str) -> str:
    """A capability class name as its durable id's stem."""
    return "".join(f"_{c.lower()}" if c.isupper() else c for c in name).lstrip(
        "_"
    )


def _assign_durable_ids(agent: Any, prefix: str) -> None:
    """Give every durable-contributing capability a stable id.

    PGTaskDurability persists operation identity per capability, so a
    capability that contributes durable operations with no explicit id
    cannot be recorded. The registry's builders name theirs; berg's chat
    agent assembles a capability list built for in-memory runs, where an id
    is meaningless. This walks the built agent's capability tree once and
    names the unnamed ones, derived from the class and the agent — a replay
    after a restart must match the same operations.

    :param agent: The built agent.
    :param prefix: The run's agent name, which scopes the derived ids.
    """
    used: set[str] = set()

    def _visit(capability: Any) -> None:
        capability_id = getattr(capability, "id", None)
        if capability_id is None and getattr(
            capability, "_durable_operations_need_id", False
        ):
            stem = _snake(type(capability).__name__)
            candidate = f"{prefix}-{stem}" if prefix else stem
            while candidate in used:
                candidate = f"{candidate}-2"
            capability.id = candidate
            capability_id = candidate
        if capability_id:
            used.add(str(capability_id))
        for child in getattr(capability, "capabilities", []) or []:
            _visit(child)

    root = getattr(agent, "root_capability", None)
    if root is not None:
        _visit(root)


async def _build_agent(
    agent_name: str, payload: dict[str, Any], task_id: str
) -> tuple[Any, Any]:
    """The run's agent, and the deps its tools read.

    A registry name resolves through the harness's own entry. An empty name
    is berg's default chat agent — what the browser's surface runs when no
    specialist is selected — built through the same builder the chat route
    has always used, so the durable host is not a second way to construct
    an agent. Plugin tools are fetched per call and bound to this turn's
    own storage; re-fetching on a replay is safe, because the tools are
    pure descriptors over the session store.

    :param agent_name: Registry name, or "" for the default chat agent.
    :param payload: The task's payload (model, root dir, plugin scope).
    :param task_id: This turn's task id, which scopes the plugin store.
    :return: ``(agent, deps)`` — the built agent and its deps.
    """
    from berg_agents.a2a_surface.serve import _deps_for
    from berg_agents.core.harness import Harness

    model_id = str(payload.get("model_id") or "") or None
    root_dir = str(payload.get("root_dir") or "") or None
    plugin_tools = await _plugin_tools(payload, task_id)
    if agent_name:
        entry = Harness(enable_inference=False).get_agent(agent_name)
        agent = entry.build_agent(
            model_id=model_id,
            root_dir=root_dir,
            capabilities=_capabilities(agent_name),
            plugin_tools=plugin_tools,
        )
    else:
        from berg_agents.agents.chat_agent import build_chat_agent
        from berg_agents.agents.deps import AgentDeps
        from berg_agents.config.settings import get_settings

        agent = build_chat_agent(
            model_id,
            root_dir=root_dir or ".",
            plugin_tools=plugin_tools,
            session_id=task_id,
            capabilities=_capabilities("chat"),
            durable=True,
        )
    if agent_name:
        deps = _deps_for(agent_name, None)
    else:
        # The chat agent's tools read the workspace root from their deps,
        # so it is always supplied here, exactly as the chat route did.
        from berg_agents.agents.deps import AgentDeps
        from berg_agents.config.settings import get_settings

        deps = AgentDeps(
            workspace_root=root_dir or str(get_settings().root_dir)
        )
    _assign_durable_ids(agent, agent_name or "chat")
    return agent, deps


#: One registry per process; the worker and the enqueuing route share it.
TURNS = TaskRegistry(queue_name="agents")


# Retries are OFF for both tasks on purpose: a durable task replays from
# its record, so retrying a DETERMINISTIC failure (a model that will not
# produce valid output, a bug) re-runs the same doomed model call at 1s
# intervals — the failure storm observed live, five replays of one
# UnexpectedModelBehavior. A killed worker is recovered by pgtask's lease
# machinery, not by this policy, and a transient failure costs one re-send.
@TURNS.task("turn", retry_delay=None)
async def run_turn(task: Task, payload: dict[str, Any]) -> dict[str, Any]:
    """Run one agent turn durably: checkpointed, recorded, gate-resumable.

    Passes run until one ends complete. A pass that ends at the gate parks
    the task on its ``gate`` signal — the task stays alive, under the same
    task id — and the decision payload resumes it into the next pass. A
    replay re-walks the recorded passes and finds the signal already
    delivered, so a restart mid-gate parks again rather than re-running.

    :param task: The pgtask task this run lives in.
    :param payload: ``agent``, ``prompt``, optional ``model_id`` and
        ``root_dir``.
    :return: The agent's answer and which agent produced it.
    """
    from berg_agents.durable_layer.gate import (
        approvals_for,
        turn_history,
        user_turn,
    )
    from pydantic_ai.messages import DeferredToolRequests, DeferredToolResults

    agent_name = str(payload.get("agent") or "")
    agent, deps = await _build_agent(agent_name, payload, str(task.id))

    prompt = str(payload["prompt"])
    history: list[Any] = []
    outcome: Any = None
    decisions: dict[str, Any] | None = None
    park = 0
    detail = ""
    try:  # ruff: ignore[too-many-statements-in-try-clause] - the turn loop
        while True:
            # Steers are a DURABLE read: taken-and-cleared, recorded as this
            # task's own step, so a replay delivers each one exactly once and
            # a live turn sees what arrived since the last pass.
            async def _read_steers() -> list[str]:
                from berg_agents.durable_layer.steering import (
                    clear_steers,
                    read_steers,
                )

                texts = await asyncio.to_thread(read_steers, str(task.id))
                if texts:
                    await asyncio.to_thread(clear_steers, str(task.id))
                return texts

            steers = await task.step("steers", _read_steers)
            if steers:
                history = [*history, user_turn("\n\n".join(steers))]
            kwargs: dict[str, Any] = {
                "conversation_id": str(task.id),
                # A gated tool ends the pass parked; the output types must
                # say so or the run refuses the deferred call outright.
                "output_type": [str, DeferredToolRequests]}
            if deps is not None:
                kwargs["deps"] = deps
            if history:
                kwargs["message_history"] = history
            if decisions:
                kwargs["deferred_tool_results"] = DeferredToolResults(
                    approvals=decisions
                )
            result = await agent.run(prompt, **kwargs)
            decisions = None
            history = turn_history(result.all_messages())
            deferred = getattr(result, "output", None)
            if not isinstance(deferred, DeferredToolRequests):
                outcome = deferred
                break
            # Park: the task holds the gate open until the decision arrives.
            answer = await task.wait_for_signal(
                step_name="gate", signal_name="gate", occurrence=park
            )
            park += 1
            decisions = approvals_for(deferred, answer)
    except TaskSuspended:
        # A park is the task holding its gate open, not a failure - see
        # run_session. A single-turn task parked on its gate writes
        # nothing: the pass is unfinished and the durable record holds it.
        raise
    except BaseException as exc:  # ruff: ignore[blind-except] - recorded, then re-raised
        # The task's own record takes the failure; the transcript takes the
        # same note the in-memory engine journaled, so a reload shows why
        # the turn died instead of a message hanging unanswered.
        detail = str(exc) or type(exc).__name__
        raise
    finally:
        # Persisted from inside the task: a durable turn with no browser
        # attached still lands in its session's transcript. A gate park
        # writes nothing - the pass is unfinished and the durable record
        # holds it - so only a finished pass or a real failure lands.
        if detail or outcome is not None:
            from berg_agents.ui.durable_persist import persist_durable_turn

            await persist_durable_turn(
                str(task.id),
                history,
                kind="completed" if outcome is not None else "failed",
                detail=detail,
                root_dir=str(payload.get("root_dir") or "") or None,
                model_id=str(payload.get("model_id") or ""),
            )
    return {
        "agent": agent_name,
        "output": str(getattr(outcome, "output", outcome))}


#: How many passes one conversation may run before the session returns.
MAX_SESSION_TURNS = 100


@TURNS.task("session", retry_delay=None)
async def run_session(task: Task, payload: dict[str, Any]) -> dict[str, Any]:
    """One conversation on the durable host: passes until it is closed.

    Passes run while a user speaks and gates are answered. Between passes
    the task parks on its ``input`` signal — the same durable wait the
    tool gate uses — so a message closes a pass's work and opens the next,
    under the one task id. A tool gate answers on its ``gate`` signal and
    the pass continues; a mid-pass steer is read as this task's durable
    step, so each is delivered exactly once across replays.

    :param task: The pgtask task this conversation lives in.
    :param payload: ``agent``, ``prompt``, optional ``model_id`` and
        ``root_dir``.
    :return: The last pass's answer and which agent produced it.
    """
    from berg_agents.durable_layer.gate import approvals_for, turn_history
    from pydantic_ai.messages import DeferredToolRequests, DeferredToolResults

    agent_name = str(payload.get("agent") or "")
    agent, deps = await _build_agent(agent_name, payload, str(task.id))

    async def _read_steers() -> list[str]:
        from berg_agents.durable_layer.steering import clear_steers, read_steers

        texts = await asyncio.to_thread(read_steers, str(task.id))
        if texts:
            await asyncio.to_thread(clear_steers, str(task.id))
        return texts

    prompt = str(payload["prompt"])
    history: list[Any] = []
    current_input = prompt
    decisions: dict[str, Any] | None = None
    gate_park = 0
    input_park = 0
    outcome: Any = None

    detail = ""
    try:  # ruff: ignore[too-many-statements-in-try-clause] - the session loop
        for turn in range(MAX_SESSION_TURNS):
            steers = await task.step("steers", _read_steers)
            if steers:
                delivered = "\n\n".join(steers)
                current_input = (
                    f"{current_input}\n\n{delivered}"
                    if turn == 0
                    else delivered
                )
            kwargs: dict[str, Any] = {
                "conversation_id": str(task.id),
                "output_type": [str, DeferredToolRequests]}
            if deps is not None:
                kwargs["deps"] = deps
            if history:
                kwargs["message_history"] = history
            if decisions:
                kwargs["deferred_tool_results"] = DeferredToolResults(
                    approvals=decisions
                )
            result = await agent.run(current_input, **kwargs)
            decisions = None
            history = turn_history(result.all_messages())
            deferred = getattr(result, "output", None)
            if isinstance(deferred, DeferredToolRequests):
                # Park: the task holds the tool gate open until the decision.
                answer = await task.wait_for_signal(
                    step_name="gate", signal_name="gate", occurrence=gate_park
                )
                gate_park += 1
                decisions = approvals_for(deferred, answer)
                continue
            outcome = deferred
            # Persisted per pass, not only when the task finally closes: a
            # live session's transcript and store row exist between passes,
            # so a reload mid-conversation shows every turn that already
            # finished.
            from berg_agents.ui.durable_persist import persist_durable_turn

            await persist_durable_turn(
                str(task.id),
                history,
                kind="completed",
                root_dir=str(payload.get("root_dir") or "") or None,
                model_id=str(payload.get("model_id") or ""),
            )
            # Pass complete: wait for the user's next word, unless the session
            # is closing on its bound.
            if turn == MAX_SESSION_TURNS - 1:
                break
            spoke = await task.wait_for_signal(
                step_name="input", signal_name="input", occurrence=input_park
            )
            input_park += 1
            # The input signal carries a mapping — the session's contract
            # — and the JSON union is narrowed once, here.
            spoke_payload = spoke if isinstance(spoke, dict) else {}
            if spoke_payload.get("kind") == "done":
                break
            current_input = str(spoke_payload.get("text") or "")
    except TaskSuspended:
        # A park is the task holding its signals open - the gate or the
        # input wait - not a failure: the worker resumes it when the
        # answer arrives. Recording it as a failed turn would brand every
        # healthy session parked between passes.
        raise
    except BaseException as exc:  # ruff: ignore[blind-except] - recorded, then re-raised
        # The task's record takes the failure; the transcript takes the note
        # the wire journaled, so a reload shows it rather than a hanging one.
        detail = str(exc) or type(exc).__name__
        raise
    finally:
        # The happy path persists per pass above; this covers a pass that
        # died mid-flight (or a task cancelled while one ran) — the
        # transcript still lands, with why it stopped as the closing note.
        if detail:
            from berg_agents.ui.durable_persist import persist_durable_turn

            await persist_durable_turn(
                str(task.id),
                history,
                kind="failed",
                detail=detail,
                root_dir=str(payload.get("root_dir") or "") or None,
                model_id=str(payload.get("model_id") or ""),
            )
    return {
        "agent": agent_name,
        "output": str(getattr(outcome, "output", outcome))}


async def enqueue_turn(
    *,
    agent: str,
    prompt: str,
    model_id: str | None = None,
    root_dir: str | None = None,
) -> str:
    """Start one durable turn.

    :param agent: Registry name of the agent to run.
    :param prompt: The user's message.
    :param model_id: Model override; the agent's default when ``None``.
    :param root_dir: Workspace root the agent's file tools bind to; the
        session's own when ``None``.
    :return: The task id, which is the turn's address from here on.
    """
    client = await Client.connect(host_dsn())
    handle = await client.enqueue(
        run_turn.request({
            "agent": agent,
            "prompt": prompt,
            "model_id": model_id or "",
            "root_dir": root_dir or ""})
    )
    return handle.id


async def enqueue_session(
    *,
    agent: str,
    prompt: str,
    model_id: str | None = None,
    root_dir: str | None = None,
) -> str:
    """Start one durable conversation.

    :param agent: Registry name of the agent to run.
    :param prompt: The user's first message.
    :param model_id: Model override; the agent's default when ``None``.
    :param root_dir: Workspace root the agent's file tools bind to.
    :return: The task id, which is the conversation's only address.
    """
    client = await Client.connect(host_dsn())
    handle = await client.enqueue(
        run_session.request({
            "agent": agent,
            "prompt": prompt,
            "model_id": model_id or "",
            "root_dir": root_dir or ""})
    )
    return handle.id


async def turn_result(task_id: str, timeout: float | None = None) -> Any:
    """One turn's durable record, or ``None`` while it still runs.

    :param task_id: The turn's task id.
    :param timeout: The caller's own bound; ``None`` waits as long as the
        turn takes.
    :return: The task's result record once it settles.
    """
    client = await Client.connect(host_dsn())
    return await client.wait_result(task_id, timeout=timeout)
