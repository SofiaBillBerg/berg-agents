"""Conversation checkpoints in Postgres — pydantic-deep's durable store.

``pydantic_deep.features.checkpointing`` defines ``CheckpointStore`` as a
Protocol precisely so a host can put the snapshots somewhere else: the
default is ``InMemoryCheckpointStore``, the file one is
``FileCheckpointStore(directory)``, and the docs say so directly - "Need a
different store — Redis, a database — implement the CheckpointStore
protocol and pass it the same way". Berg's durable state is Postgres, over
the one pool every other store shares (see
:mod:`berg_agents.durable_management.postgres`), so this is that
implementation: a checkpoint is a conversation a user can rewind to, and
it belongs beside the conversations and the runs it came from.

The payload is the library's own ``Checkpoint`` serialised the way its
file store serialises it - messages through pydantic-ai's
``ModelMessagesTypeAdapter`` - so a row written here reads back as the
same value either way, and a second shape is never invented.

Conversation TRANSCRIPTS stay in their jsonl autosave, which the user
reads and manages by hand. A checkpoint is not a transcript: it is a
restorable snapshot, and it lives with the rest of berg's durable state.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from berg_agents.durable_management import postgres

logger = logging.getLogger(__name__)

#: The one checkpoint table.
TABLE = "durable_checkpoints"

_DDL = (
    f"CREATE TABLE IF NOT EXISTS {TABLE} ("
    " project_id TEXT NOT NULL,"
    " id TEXT NOT NULL,"
    " created_at TIMESTAMPTZ NOT NULL DEFAULT now(),"
    " data JSONB NOT NULL,"
    f" PRIMARY KEY (project_id, id)"
    ")"
)

_INDEX = (
    f"CREATE INDEX IF NOT EXISTS {TABLE}_project"
    f" ON {TABLE} (project_id, created_at ASC)"
)

#: Per-process state, held the way the stores hold their singletons.
_state: dict[str, Any] = {}


def project_id(root_dir: str | Any) -> str:
    """The project a workspace root's checkpoints belong to.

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
    """The pool checkpoints are written through: the host's own.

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
    """Give this standalone process a pool for the checkpoint store.

    :return: The attached pool.
    """
    return await postgres.start()


async def ensure() -> None:
    """Create the checkpoint table and its index when missing.

    Idempotent, and remembered for the process.

    Idempotent, and remembered for the process.

    One transaction: the migration drops the original ``id``-only primary
    key to install the composite one, and as separate autocommit
    statements a crash between them left the table with no primary key at
    all, after which every ``save()`` failed permanently.

    :return: None.
    """
    if _state.get("ready"):
        return
    pool = _pool()
    async with pool.acquire() as conn, conn.transaction():
        # ``CREATE TABLE IF NOT EXISTS`` is not race-free in Postgres:
        # two first-touches can collide in ``pg_type``, and the loser's
        # whole ``ensure`` - and the save that triggered it - fails.
        # ``step_persistence/_postgres.py`` guards this with an advisory
        # lock, so this store does the same.
        await conn.fetchval("SELECT pg_advisory_xact_lock(hashtext($1))", TABLE)
        await conn.execute(_DDL)
        # The first shape keyed on ``id`` alone. ``CREATE TABLE IF NOT
        # EXISTS`` leaves it in place, and the composite ``ON CONFLICT``
        # then has no matching constraint - so replace the constraint, not
        # the rows.
        composite = await conn.fetchval(
            "SELECT count(*) > 0 FROM pg_index"
            " WHERE indrelid = $1::regclass"
            " AND indisprimary AND indnkeyatts = 2",
            TABLE,
        )
        if not composite:
            await conn.execute(
                f"ALTER TABLE {TABLE} DROP CONSTRAINT IF EXISTS {TABLE}_pkey"
            )
            await conn.execute(
                f"ALTER TABLE {TABLE} ADD PRIMARY KEY (project_id, id)"
            )
        await conn.execute(_INDEX)
    _state["ready"] = True


def _serialize(checkpoint: Any) -> dict[str, Any]:
    """One checkpoint as a JSON-safe dict, in the library's own shape.

    Messages go through pydantic-ai's ``ModelMessagesTypeAdapter`` - the
    adapter ``FileCheckpointStore`` uses - so this and the file store write
    byte-compatible payloads and neither has to know the other's format.

    :param checkpoint: The library's ``Checkpoint``.
    :return: Its fields, normalised.
    """
    from pydantic_ai.messages import ModelMessagesTypeAdapter

    return {
        "id": str(checkpoint.id),
        "label": str(checkpoint.label),
        "turn": int(checkpoint.turn),
        "message_count": int(checkpoint.message_count),
        "created_at": checkpoint.created_at.isoformat(),
        "metadata": dict(getattr(checkpoint, "metadata", {}) or {}),
        "messages": json.loads(
            ModelMessagesTypeAdapter.dump_json(checkpoint.messages)
        )}


def _deserialize(payload: Any) -> Any:
    """One stored row back into the library's ``Checkpoint``.

    :param payload: The row's JSON payload.
    :return: The checkpoint.
    """
    from datetime import datetime

    from pydantic_ai.messages import ModelMessagesTypeAdapter
    from pydantic_deep.features.checkpointing import Checkpoint

    data = json.loads(payload) if isinstance(payload, str) else dict(payload)
    return Checkpoint(
        id=str(data["id"]),
        label=str(data["label"]),
        turn=int(data["turn"]),
        messages=ModelMessagesTypeAdapter.validate_json(
            json.dumps(data["messages"])
        ),
        message_count=int(data["message_count"]),
        created_at=datetime.fromisoformat(data["created_at"]),
        metadata=dict(data.get("metadata") or {}),
    )


class PostgresCheckpointStore:
    """``CheckpointStore`` over berg's Postgres.

    Every method the Protocol names is implemented here rather than
    inherited, because the Protocol has no base class to inherit from.
    That means nothing checks this class conforms to it - so
    :func:`checkpoint_capability` asserts the surface at the moment a
    run uses the store, which is the earliest a conformance break can be
    turned into a clear error instead of an AttributeError inside a
    capability hook at tool-execution time.

    Ordering is by ``created_at``, with ``id`` as a tie-breaker - the
    contract ``CheckpointStore.list_all`` states ("ordered by creation
    time") and both library stores implement. ``remove_oldest`` has to
    evict the SAME checkpoint they would, so a divergent order here would
    leave the two backends disagreeing about what "oldest" means. The
    primary key includes ``project_id`` so a colliding id in another
    project cannot overwrite this one's row.
    """

    def __init__(self, root_dir: str | Any = None) -> None:
        """Build the store for one project.

        :param root_dir: Workspace root the project resolves from.
        """
        self.root_dir = root_dir
        self.project_id = project_id(root_dir)

    async def save(self, checkpoint: Any) -> None:
        """Save or overwrite one checkpoint.

        :param checkpoint: The library's ``Checkpoint``.
        """
        # The first auto-save of a fresh project must not fail on a table
        # that does not exist yet. ``guard_progress.bump`` does the same
        # inline DDL before its insert; a checkpoint store cannot rely on
        # a caller having called ``ensure`` first.
        await ensure()
        pool = _pool()
        async with pool.acquire() as conn:
            await conn.execute(
                f"INSERT INTO {TABLE} (id, project_id, data)"
                " VALUES ($1, $2, $3)"
                # ``created_at`` is not refreshed: the library stores
                # order by the checkpoint's own timestamp inside ``data``,
                # so bumping the column moved a re-saved row to the end of
                # ``list_all`` order and made ``remove_oldest`` evict a
                # different checkpoint than they would.
                " ON CONFLICT (project_id, id) DO UPDATE SET"
                " data = EXCLUDED.data",
                str(checkpoint.id),
                self.project_id,
                json.dumps(_serialize(checkpoint), default=str),
            )

    async def get(self, checkpoint_id: str) -> Any:
        """One checkpoint by id, or None.

        :param checkpoint_id: The checkpoint to read.
        :return: The checkpoint, or None when it is not stored.
        """
        await ensure()
        pool = _pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"SELECT data FROM {TABLE} WHERE id = $1 AND project_id = $2",
                str(checkpoint_id),
                self.project_id,
            )
        return _deserialize(row["data"]) if row is not None else None

    async def get_by_label(self, label: str) -> Any:
        """The first checkpoint carrying one label, or None.

        :param label: The label to look up.
        :return: The oldest checkpoint with that label, or None.
        """
        await ensure()
        pool = _pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"SELECT data FROM {TABLE}"
                " WHERE project_id = $1 AND data->>'label' = $2"
                " ORDER BY created_at ASC, id ASC LIMIT 1",
                self.project_id,
                str(label),
            )
        return _deserialize(row["data"]) if row is not None else None

    async def list_all(self) -> list[Any]:
        """Every stored checkpoint, oldest first.

        :return: The checkpoints in creation order.
        """
        await ensure()
        pool = _pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                f"SELECT data FROM {TABLE}"
                " WHERE project_id = $1 ORDER BY created_at ASC, id ASC",
                self.project_id,
            )
        return [_deserialize(row["data"]) for row in rows]

    async def remove(self, checkpoint_id: str) -> bool:
        """Remove one checkpoint.

        :param checkpoint_id: The checkpoint to remove.
        :return: Whether it existed.
        """
        await ensure()
        pool = _pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                f"DELETE FROM {TABLE} WHERE id = $1 AND project_id = $2",
                str(checkpoint_id),
                self.project_id,
            )
        # Compare the tag exactly: a suffix match would report success
        # for "DELETE 0" (nothing removed) and for a future "DELETE 10".
        return result.strip().upper() == "DELETE 1"

    async def remove_oldest(self) -> bool:
        """Remove the oldest stored checkpoint.

        :return: Whether one was removed.
        """
        await ensure()
        pool = _pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                f"DELETE FROM {TABLE} WHERE (project_id, id) IN ("
                " SELECT project_id, id FROM {table}"
                " WHERE project_id = $1"
                " ORDER BY created_at ASC, id ASC LIMIT 1"
                ")".format(table=TABLE),
                self.project_id,
            )
        # Compare the command tag exactly rather than suffix-matching
        # it: "DELETE 0" means nothing was removed, and an endswith
        # check would report success for it (and for a future
        # "DELETE 10").
        return result.strip().upper() == "DELETE 1"

    async def count(self) -> int:
        """How many checkpoints are stored.

        :return: The count.
        """
        await ensure()
        pool = _pool()
        async with pool.acquire() as conn:
            total = await conn.fetchval(
                f"SELECT count(*) FROM {TABLE} WHERE project_id = $1",
                self.project_id,
            )
        return int(total or 0)

    async def clear(self) -> None:
        """Remove every stored checkpoint for this project."""
        await ensure()
        pool = _pool()
        async with pool.acquire() as conn:
            await conn.execute(
                f"DELETE FROM {TABLE} WHERE project_id = $1", self.project_id
            )


def checkpoint_capability(
    root_dir: str | Any = None,
    *,
    frequency: str = "every_tool",
    max_checkpoints: int = 20,
) -> Any:
    """The ``CheckpointMiddleware`` capability, over berg's Postgres.

    An ``AbstractCapability``, so it rides berg's own capability list
    rather than needing ``create_deep_agent`` - which is the point: the
    checkpointer's durable half is a store, and the store is berg's.

    :param root_dir: Workspace root the project resolves from.
    :param frequency: ``every_turn``, ``every_tool`` or ``manual_only``.
    :param max_checkpoints: How many to keep before pruning.
    :return: The configured capability.
    :raises TypeError: When the store no longer satisfies the library's
        ``CheckpointStore`` Protocol - checked here, where the failure is
        a clear error, rather than inside a capability hook where it
        would surface as an AttributeError mid-turn.
    """
    from pydantic_deep.features.checkpointing import (
        CheckpointMiddleware,
        CheckpointStore,
    )

    if frequency not in {"every_turn", "every_tool", "manual_only"}:
        # A typo in the config used to raise inside the library at the
        # worst time; fall back loudly instead.
        logger.warning(
            "unknown checkpoint frequency %r, using 'every_tool'", frequency
        )
        frequency = "every_tool"

    store = PostgresCheckpointStore(root_dir)
    # The Protocol is runtime_checkable, so this is a real structural
    # check and not a comment: a method the library adds must be
    # implemented here, and this is where that becomes obvious.
    assert isinstance(store, CheckpointStore), (
        "PostgresCheckpointStore no longer satisfies pydantic-deep's "
        "CheckpointStore Protocol; update it before wiring it to a run"
    )
    return CheckpointMiddleware(
        store=store, frequency=frequency, max_checkpoints=max_checkpoints
    )


__all__ = ["PostgresCheckpointStore", "checkpoint_capability", "ensure"]
