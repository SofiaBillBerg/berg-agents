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

"""Runaway-guard progress in Postgres — the last sqlite table retired.

One row per session: how many tool calls the run has made without the
user stepping in, and whether the check-in nudge has already been given.
It lived in ``sessions.db`` beside sessions; with the conversation store
on Postgres there was no reason for this one table to keep a second
database alive.

Every caller is inside an async capability hook, so the accessors here
are async and awaited rather than handed to a background task — a guard
count that arrives late decides the wrong thing.
"""

from __future__ import annotations

import logging
from typing import Any

from berg_agents.durable_management import postgres

logger = logging.getLogger(__name__)

#: The one guard table.
TABLE = "durable_guard_progress"

_DDL = (
    f"CREATE TABLE IF NOT EXISTS {TABLE} ("
    " session_id TEXT PRIMARY KEY,"
    " tool_calls INTEGER NOT NULL DEFAULT 0,"
    " nudged BOOLEAN NOT NULL DEFAULT FALSE,"
    " updated_at TIMESTAMPTZ NOT NULL DEFAULT now()"
    ")"
)


def _pool() -> Any:
    """The pool guard progress is written through: the host's own.

    The server and a durable task both run with the host started, so the
    pool exists there. A standalone process attaches one with
    :func:`attach_pool` first — a pool cannot be created inside a sync
    accessor, and the store must never hold a connection the host does
    not know about.
    """
    pool = postgres.pool()
    if pool is None:
        raise RuntimeError(
            "the durable host is not started in this process; "
            "await attach_pool() (or start the host) before the store"
        )
    return pool


async def attach_pool() -> Any:
    """Give this standalone process a pool for the guard store.

    :return: The attached pool.
    """
    return await postgres.start()


async def ensure() -> None:
    """Create the guard table when missing. Idempotent."""
    pool = _pool()
    async with pool.acquire() as conn:
        await conn.execute(_DDL)


async def read(session_id: str) -> tuple[int, bool]:
    """Read one session's guard state.

    :param session_id: Session the run belongs to.
    :return: ``(tool_calls, nudged)``; ``(0, False)`` for a session this
        table has never seen, which is the correct starting state rather
        than an error.
    """
    pool = _pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT tool_calls, nudged FROM {TABLE} WHERE session_id = $1",
            session_id,
        )
    if row is None:
        return (0, False)
    return (int(row["tool_calls"]), bool(row["nudged"]))


async def write(
    session_id: str, *, tool_calls: int, nudged: bool = False
) -> None:
    """Record one session's guard state.

    :param session_id: Session the run belongs to.
    :param tool_calls: Tool calls made so far without the user stepping in.
    :param nudged: Whether the check-in reminder has already been given.
    """
    pool = _pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"INSERT INTO {TABLE} (session_id, tool_calls, nudged)"
            " VALUES ($1, $2, $3)"
            " ON CONFLICT (session_id) DO UPDATE SET"
            " tool_calls = EXCLUDED.tool_calls,"
            " nudged = EXCLUDED.nudged,"
            " updated_at = now()",
            session_id,
            int(tool_calls),
            bool(nudged),
        )


async def reset(session_id: str) -> None:
    """Clear one session's unattended stretch.

    The user stepped in (a fresh message, a steering note, or a decision
    on a guard-paused call): the stretch restarts from zero, nudge and
    all, so the next pause needs a whole new stretch of unattended work.

    :param session_id: Session whose guard state clears.
    """
    await write(session_id, tool_calls=0, nudged=False)


async def bump(session_id: str) -> int:
    """Count one more tool call and return the new total.

    One statement rather than read-then-write, so two concurrent hooks
    cannot both read the same count and lose one increment.

    :param session_id: Session the run belongs to.
    :return: The total after this call is counted.
    """
    pool = _pool()
    async with pool.acquire() as conn:
        await conn.execute(_DDL)
        total = await conn.fetchval(
            f"INSERT INTO {TABLE} (session_id, tool_calls)"
            " VALUES ($1, 1)"
            " ON CONFLICT (session_id) DO UPDATE SET"
            " tool_calls = {table}.tool_calls + 1,"
            " updated_at = now()"
            " RETURNING tool_calls".format(table=TABLE),
            session_id,
        )
    return int(total)
