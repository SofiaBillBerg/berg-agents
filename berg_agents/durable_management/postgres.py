"""Berg's one Postgres connection: a driver resource, nothing more.

This module exists so no other module has to reach a capability or an
execution engine to get a database handle. It owns the DSN and the pool
the stores share — the conversation store, the step store, the outcomes
and guard-progress tables — and it knows nothing about tasks, workers,
leases, signals or replay.

The durable execution engine is parked. Nothing here imports it, and
nothing live imports it in turn: its module stays for when a run has to
survive a crash mid-step, which is not the path a turn a human is
sitting through takes.
"""

from __future__ import annotations

import os
from typing import Any

import asyncpg

#: The one pool, held the way the stores hold their singletons: a module
#: dict, so a restart mints a fresh one instead of rebinding a global.
_state: dict[str, Any] = {}


def dsn() -> str:
    """Where berg's Postgres lives.

    Default points at the ``agents`` database the workspace owns.
    """
    return os.getenv(
        "BERG_PGTASK_DSN", "postgres://world:world@127.0.0.1:5434/agents"
    )


def pool() -> Any:
    """The started pool.

    :return: The shared pool.
    :raises AssertionError: When the app has not started one yet — a
        caller reading before lifespan cannot be served silently.
    """
    assert _state.get("pool") is not None, "the Postgres pool is not started"
    return _state["pool"]


def started() -> bool:
    """Whether a pool exists yet."""
    return _state.get("pool") is not None


async def start() -> Any:
    """Start the one pool, or return it when it is already up.

    Called once from the app's lifespan. The stores then read it through
    :func:`pool`; no store creates its own connection against the same
    database.

    :return: The pool.
    """
    if _state.get("pool") is None:
        _state["pool"] = await asyncpg.create_pool(dsn())
    return _state["pool"]


async def stop() -> None:
    """Close the pool. Callers holding a store bound to it must rebuild."""
    pool = _state.pop("pool", None)
    if pool is not None:
        await pool.close()
