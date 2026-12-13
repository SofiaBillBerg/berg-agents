"""The one step-persistence store: StepPersistence's Postgres backend.

StepPersistence is an observer. It snapshots every settled step, keeps an
append-only step-event trail and a tool-effect ledger, so a run can be
resumed, forked or inspected later, and after a crash you can tell which
tool calls completed. It recovers nothing by itself: handing the newest
snapshot to a fresh ``Agent.run(message_history=...)`` is the caller's
move, in any process.

That is a different job from the durable execution engine, which replays
a run after a restart and retries the call that was in flight. This module
is the former only: it builds a store and hands it to the capability.
It never starts a task, a worker, a lease or a signal.
"""

from __future__ import annotations

from typing import Any

from berg_agents.durable_management.postgres import pool

#: The one store, keyed so a restart rebuilds it on the new pool.
_state: dict[str, Any] = {}


def step_store() -> Any:
    """The one store, over the shared pool.

    Snapshots are bounded: each settled tool-call step writes a
    full-history snapshot, so an unbound run keeps growing storage. The
    retained set is always the newest snapshot plus the newest complete
    one, which is what the read path serves.

    One instance on purpose: the recording capability writes through it
    and conversation search reads it, so a search answers from the same
    tables the turn wrote, with no second store to drift.

    :return: The shared :class:`PostgresStepStore`.
    """
    store = _state.get("store")
    if store is None:
        from pydantic_ai_harness.step_persistence import PostgresStepStore

        store = PostgresStepStore(pool(), max_snapshots_per_run=16)
        _state["store"] = store
    return store


def forget_store() -> None:
    """Drop the cached store, so the next read builds one on the new pool.

    A restart must not serve a store still bound to a closed pool.
    """
    _state.pop("store", None)


async def latest_snapshot_messages(conversation_id: str) -> list[Any]:
    """The newest complete snapshot for a conversation, if one exists.

    A run recorded by StepPersistence carries its full message history at
    every settled step, keyed by the run's conversation id - for a delegated
    peer that is the id its session record uses. The record may lag (or, from
    before the peer session was written at all, never arrive), so the
    snapshots are the fallback that still holds the peer's turns.

    :param conversation_id: The conversation to look up.
    :return: The messages from the newest complete snapshot, or an empty
        list when the store has none.
    """
    if not conversation_id:
        return []
    store = step_store()
    runs = await store.list_runs(conversation_id=conversation_id)
    for run in reversed(runs):
        snapshot = await store.latest_snapshot(run_id=run.run_id)
        if snapshot is not None and snapshot.messages:
            return list(snapshot.messages)
    return []


def persistence_capability(agent_name: str) -> Any:
    """The StepPersistence capability one agent carries.

    :param agent_name: The logical name recorded on the run, its events
        and its snapshots.
    :return: A configured :class:`StepPersistence`.
    """
    from pydantic_ai_harness.step_persistence import StepPersistence

    return StepPersistence(
        store=step_store(), agent_name=agent_name, capture_frontier=True
    )
