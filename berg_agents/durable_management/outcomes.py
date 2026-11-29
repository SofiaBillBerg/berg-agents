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

"""Router-outcome persistence in Postgres, beside the step store.

One table, ``durable_outcomes``, holding the router dashboard's evidence:
an append-only log where each row is one recorded outcome and its derived
router-stats entry, told apart by ``kind``. It replaces the sqlite file
``core.outcome_db`` used to own — one store for one concern, in the same
database the conversation store and step persistence already use.

Access is async and the caller is not. ``record`` therefore hands a row
to a background task and never blocks the turn it is recording; a row
that cannot be written is logged and dropped, because an analytics row
is not worth failing a turn over. Rehydration is explicit:
:func:`rehydrate` is awaited once at startup, after which the
in-memory dashboard serves both this process's rows and history.
"""

from __future__ import annotations

from datetime import datetime
import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

#: The one outcomes table. ``kind`` separates the two payload shapes the
#: dashboard reads back (a raw outcome and the entry derived from it).
TABLE = "durable_outcomes"

#: Payload kinds, in the order they are written and read.
OUTCOMES = "outcomes"
ROUTER_STATS = "router_stats"
ROUTER_INSIGHTS = "router_insights"
ROUTER_ADJUSTMENTS = "router_adjustments"
KINDS: tuple[str, ...] = (
    OUTCOMES,
    ROUTER_STATS,
    ROUTER_INSIGHTS,
    ROUTER_ADJUSTMENTS,
)

#: History depth per kind when rehydrating — the same depths the sqlite
#: store read with, so the dashboard aggregates over the same window it
#: always did (raw evidence is deep; insight and adjustment lists were
#: deliberately short).
LIMITS: dict[str, int] = {
    OUTCOMES: 500,
    ROUTER_STATS: 500,
    ROUTER_INSIGHTS: 100,
    ROUTER_ADJUSTMENTS: 20}

_DDL = (
    f"CREATE TABLE IF NOT EXISTS {TABLE} ("
    " id BIGSERIAL PRIMARY KEY,"
    " kind TEXT NOT NULL,"
    " ts TIMESTAMPTZ NOT NULL DEFAULT now(),"
    " data JSONB NOT NULL"
    ")"
)
_INDEX = (
    f"CREATE INDEX IF NOT EXISTS {TABLE}_kind_id ON {TABLE} (kind, id DESC)"
)


def _pool() -> Any:
    """The pool outcomes are written through: the durable host's own.

    The server and a durable task both run with the host started, so the
    pool exists there. A standalone process attaches one with
    :func:`attach_pool` first — a pool cannot be created inside a sync
    accessor, and the store must never hold a connection the host does
    not know about.
    """
    from berg_agents.durable_layer.pgtask_host import host_pool

    pool = host_pool()
    if pool is None:
        raise RuntimeError(
            "the durable host is not started in this process; "
            "await attach_pool() (or start the host) before the store"
        )
    return pool


async def attach_pool() -> Any:
    """Give this standalone process a pool for the outcomes store.

    :return: The attached pool.
    """
    import asyncpg
    from berg_agents.durable_layer import pgtask_host

    if pgtask_host.host_pool() is None:
        pgtask_host._host["pool"] = await asyncpg.create_pool(
            pgtask_host.host_dsn()
        )
    return pgtask_host.host_pool()


async def ensure() -> None:
    """Create the outcomes table when missing. Idempotent."""
    pool = _pool()
    async with pool.acquire() as conn:
        await conn.execute(_DDL)
        await conn.execute(_INDEX)


async def record(kind: str, payload: dict[str, Any]) -> None:
    """Append one payload row.

    :param kind: ``outcomes`` or ``router_stats``.
    :param payload: The row's data, stored as JSONB.
    """
    pool = _pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"INSERT INTO {TABLE} (kind, data) VALUES ($1, $2)",
            kind,
            json.dumps(payload, default=str),
        )


async def record_at(
    kind: str, payload: dict[str, Any], *, ts: datetime
) -> None:
    """Append one payload row stamped with the time it was recorded.

    Live writes use :func:`record` and take the clock; a migration uses
    this so the rows it copies keep the history's original timestamps and
    order rather than all landing on the migration's own second.

    :param kind: ``outcomes`` or ``router_stats``.
    :param payload: The row's data, stored as JSONB.
    :param ts: When the row was recorded, from the source.
    """
    pool = _pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"INSERT INTO {TABLE} (kind, data, ts) VALUES ($1, $2, $3)",
            kind,
            json.dumps(payload, default=str),
            ts,
        )


async def count(kind: str) -> int:
    """How many rows of one kind are stored.

    :param kind: ``outcomes``, ``router_stats``, ``router_insights`` or
        ``router_adjustments``.
    :return: The row count.
    """
    pool = _pool()
    async with pool.acquire() as conn:
        return int(
            await conn.fetchval(
                f"SELECT COUNT(*) FROM {TABLE} WHERE kind = $1", kind
            )
        )


async def load(kind: str, limit: int | None = None) -> list[dict[str, Any]]:
    """Load one kind's rows oldest-first.

    :param kind: ``outcomes`` or ``router_stats``.
    :param limit: Maximum rows to return; defaults to this kind's
        :data:`LIMITS` depth.
    :return: Payloads in arrival order.
    """
    depth = LIMITS[kind] if limit is None else limit
    pool = _pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"SELECT data FROM {TABLE} WHERE kind = $1"
            " ORDER BY id DESC LIMIT $2",
            kind,
            depth,
        )
    return [
        payload for row in reversed(rows) if (payload := _decode(row["data"]))
    ]


def _decode(data: Any) -> dict[str, Any] | None:
    """One stored row as a payload dict, or None when it cannot be read.

    asyncpg decodes ``JSONB`` into Python already, so a row usually
    arrives as a dict; a str from an older writer is decoded here. A
    corrupt evidence row must not stop the dashboard from loading the
    rest, so it is skipped rather than raised on.
    """
    if isinstance(data, dict):
        return data
    if isinstance(data, str):
        try:
            parsed = json.loads(data)
        except ValueError:
            return None
        return parsed if isinstance(parsed, dict) else None
    return None


async def rehydrate() -> dict[str, list[dict[str, Any]]]:
    """Load the per-kind history the dashboard starts from.

    Creates the table first so a fresh machine starts empty rather than
    erroring, and never raises: without Postgres the dashboard runs on
    this process's rows alone.

    :return: ``{kind: [payload, ...]}`` for every kind, oldest-first.
    """
    history: dict[str, list[dict[str, Any]]] = {kind: [] for kind in KINDS}
    try:
        await ensure()
        for kind in KINDS:
            history[kind] = await load(kind)
    except Exception as exc:  # ruff: ignore[blind-except] - dashboard must start
        logger.warning("outcome history not loaded: %s", exc)
    return history
