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
import os
from typing import Any

import asyncpg
from pgtask import Client, Task, TaskRegistry, Worker


def host_dsn() -> str:
    """Where the host's own database lives.

    Default points at berg's Postgres, the ``agents`` database the host owns.
    """
    return os.getenv(
        "BERG_PGTASK_DSN", "postgres://world:world@127.0.0.1:5434/agents"
    )


#: The started host's state: the pool the step store writes through.
_host: dict[str, Any] = {}


async def start_host() -> asyncio.Task[None]:
    """Start the host: its connection pool and its worker on berg's loop.

    :return: The worker's task, so the lifespan can cancel it on shutdown.
    """
    _host["pool"] = await asyncpg.create_pool(host_dsn())
    return asyncio.create_task(
        Worker(host_dsn(), TURNS, retention_enabled=False).run(),
        name="pgtask.worker",
    )


async def stop_host(worker: asyncio.Task[None]) -> None:
    """Stop the worker and close the pool, in that order."""
    worker.cancel()
    pool = _host.get("pool")
    if pool is not None:
        await pool.close()


def _step_store() -> Any:
    """The step-persistence store over the host's pool.

    Snapshots are bounded: each settled tool-call step writes a full-history
    snapshot, so an unbound run keeps growing storage. The retained set is
    always the newest snapshot plus the newest complete one, which is what
    the read path serves.
    """
    from pydantic_ai_harness.step_persistence import PostgresStepStore

    pool = _host.get("pool")
    assert pool is not None, "the host is not started"
    return PostgresStepStore(pool, max_snapshots_per_run=16)


def _capabilities(agent_name: str) -> list[Any]:
    """The two capabilities a durable turn runs with.

    ``capture_frontier=True`` keeps a parked gate's proposed calls in the
    durable record — the state surface reads a parked turn from the step
    store, since no complete snapshot exists while a gate is open.

    :param agent_name: The registry agent's name, which names the step
        store's run records.
    :return: The checkpointing capability and the step-persistence
        capability over the shared pool.
    """
    from pydantic_ai_harness.pgtask import PGTaskDurability
    from pydantic_ai_harness.step_persistence import StepPersistence

    return [
        PGTaskDurability(),
        StepPersistence(
            store=_step_store(), agent_name=agent_name, capture_frontier=True
        )]


#: One registry per process; the worker and the enqueuing route share it.
TURNS = TaskRegistry(queue_name="agents")


@TURNS.task("turn")
async def run_turn(task: Task, payload: dict[str, Any]) -> dict[str, Any]:
    """Run one agent turn durably: checkpointed, recorded, gate-resumable.

    Passes run until one ends complete. A pass that ends at the gate parks
    the task on its ``gate`` signal — the task stays alive, under the same
    task id — and the decision payload resumes it into the next pass. A
    replay re-walks the recorded passes and finds the signal already
    delivered, so a restart mid-gate parks again rather than re-running.

    :param task: The pgtask task this run lives in.
    :param payload: ``agent``, ``prompt``, optional ``model_id``.
    :return: The agent's answer and which agent produced it.
    """
    from berg_agents.core.harness import Harness
    from berg_agents.workflow.gate import (
        approvals_for,
        pending_calls,
        turn_history,
    )
    from pydantic_ai.messages import DeferredToolRequests, DeferredToolResults

    agent_name = str(payload["agent"])
    entry = Harness(enable_inference=False).get_agent(agent_name)
    agent = entry.build_agent(
        model_id=str(payload.get("model_id") or "") or None,
        capabilities=_capabilities(agent_name),
    )
    # The deps this agent's tools read, built the one way berg builds them.
    from berg_agents.a2a.serve import _deps_for

    deps = _deps_for(agent_name, None)

    prompt = str(payload["prompt"])
    history: list[Any] = []
    outcome: Any = None
    decisions: dict[str, Any] | None = None
    park = 0
    while True:
        kwargs: dict[str, Any] = {"conversation_id": str(task.id)}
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
        history = turn_history(result.messages)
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
    return {
        "agent": agent_name,
        "output": str(getattr(outcome, "output", outcome)),
        "parked_calls": pending_calls(deferred)
        if park and outcome is None
        else []}


async def enqueue_turn(
    *, agent: str, prompt: str, model_id: str | None = None
) -> str:
    """Start one durable turn.

    :param agent: Registry name of the agent to run.
    :param prompt: The user's message.
    :param model_id: Model override; the agent's default when ``None``.
    :return: The task id, which is the turn's address from here on.
    """
    client = await Client.connect(host_dsn())
    handle = await client.enqueue(
        run_turn.request({
            "agent": agent,
            "prompt": prompt,
            "model_id": model_id or ""})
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
