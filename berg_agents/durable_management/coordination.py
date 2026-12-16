"""Coordination traffic in Postgres — the message bus's durable half.

The message bus is ``subagents_pydantic_ai``'s own in-memory one: a
delegated run and its parent are asyncio tasks in one loop, so a queue per
registered agent delivers immediately and a question's answer resolves
without a network hop. Delivery is process-local by nature, and nothing
here changes that.

What has to outlive the process is what was SAID between runs: the
steering a parent released into a peer, the questions a peer asked and the
answers it got. This is that record - one row per message, in the same
Postgres, over the same shared pool, as the conversation store, the step
store and the guard-progress table. It is not a second storage mechanism:
:mod:`berg_agents.durable_management.postgres` owns the one pool, and this
module is one more store reading it, exactly as
:mod:`berg_agents.durable_management.outcomes` is.

The row shape is a projection of the library's own ``AgentMessage``,
built by :func:`berg_agents.coordination.bus._encode`. ``AgentMessage``
is a plain dataclass with no pydantic-ai adapter, so this is deliberately
a set of recorded fields rather than a second type pretending to be one.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from berg_agents.durable_management import postgres

logger = logging.getLogger(__name__)

#: The one coordination-traffic table.
TABLE = "durable_coordination_messages"

_DDL = (
    f"CREATE TABLE IF NOT EXISTS {TABLE} ("
    " id BIGSERIAL PRIMARY KEY,"
    " project_id TEXT NOT NULL,"
    " ts TIMESTAMPTZ NOT NULL DEFAULT now(),"
    " data JSONB NOT NULL"
    ")"
)

_INDEX = (
    f"CREATE INDEX IF NOT EXISTS {TABLE}_project"
    f" ON {TABLE} (project_id, id DESC)"
)

#: Per-process state, held the way the stores hold their singletons: a
#: module dict, so a restart mints a fresh one rather than rebinding a
#: global to a closed pool.
_state: dict[str, Any] = {}


def project_id(root_dir: str | Any) -> str:
    """The project a workspace root's coordination traffic belongs to.

    ONE rule, owned by ``config.paths.project_id_of``: this is a thin
    alias so callers here keep the short name, and the second copy of
    the two-step (name then id, re-derived per store) is gone. A second
    derivation is how two stores quietly disagree about what "this
    project" means, and a row then lands under a project nobody chose.

    :param root_dir: Workspace root the project resolves from; None
        resolves from the process's working directory.
    :return: Folder-safe project id.
    """
    from berg_agents.config.paths import project_id_of

    return project_id_of(root_dir)


def _pool() -> Any:
    """The pool coordination traffic is written through: the host's own.

    :return: The shared pool.
    :raises RuntimeError: When no host has started one in this process.
    """
    pool = postgres.pool()
    if pool is None:
        raise RuntimeError(
            "the durable host is not started in this process; "
            "await attach_pool() (or start the host) before the store"
        )
    return pool


async def attach_pool() -> Any:
    """Give this standalone process a pool for the coordination store.

    :return: The attached pool.
    """
    return await postgres.start()


async def ensure() -> None:
    """Create the coordination table and its index when missing.

    Idempotent, and remembered for the process: a table that exists is not
    re-created on every message, and a restart forgets the memory so the
    DDL is offered again.

    One transaction under one advisory lock, mirroring
    ``checkpoints.ensure`` and the harness's own schema guard:
    ``CREATE TABLE IF NOT EXISTS`` is not race-free in Postgres, and a
    losing first-touch would fail the message recording that triggered
    it. The memo is per-process while the database is shared, so the lock
    is the cross-process half of the guard.

    :return: None.
    """
    if _state.get("ready"):
        return
    pool = _pool()
    async with pool.acquire() as conn, conn.transaction():
        await conn.fetchval("SELECT pg_advisory_xact_lock(hashtext($1))", TABLE)
        await conn.execute(_DDL)
        await conn.execute(_INDEX)
    _state["ready"] = True


async def record(project_id: str, message: dict[str, Any]) -> None:
    """Append one coordination message.

    Failure-isolated by the caller, not here: a store that cannot be
    written must not fail the delivery it is recording, because a message
    lost from the tree is why a run looks like it never happened - but the
    exception has to reach that caller to be logged, not be swallowed into
    a silent success.

    :param project_id: Project the message belongs to.
    :param message: The library's ``AgentMessage``, encoded.
    """
    pool = _pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"INSERT INTO {TABLE} (project_id, data) VALUES ($1, $2)",
            project_id,
            json.dumps(message, default=str),
        )


async def recent(project_id: str, limit: int = 200) -> list[dict[str, Any]]:
    """One project's recorded coordination traffic, oldest first.

    :param project_id: Project to read.
    :param limit: Maximum messages to read.
    :return: The messages as dicts, oldest first so a tree reads
        top-down.
    """
    # A read may be the FIRST touch of this store in a fresh project -
    # the write path calls ``ensure``, but nothing guarantees it ran
    # before the runs endpoint asks what happened.
    await ensure()
    pool = _pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"SELECT ts, data FROM {TABLE}"
            " WHERE project_id = $1"
            " ORDER BY id DESC LIMIT $2",
            project_id,
            int(limit),
        )
    out: list[dict[str, Any]] = []
    for row in reversed(rows):
        payload = row["data"]
        try:
            entry = (
                json.loads(payload)
                if isinstance(payload, str)
                else dict(payload)
            )
        except (TypeError, ValueError) as exc:
            # An unreadable row is not a reason to lose the rest, but it
            # must not be silent either: "skipped" and "absent" look
            # identical from outside, and this module exists to make
            # coordination traffic legible.
            logger.warning("coordination row %s skipped: %s", row["id"], exc)
            continue
        entry["ts"] = row["ts"].isoformat()
        out.append(entry)
    return out
