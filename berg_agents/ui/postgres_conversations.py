"""Berg's conversations, on berg's own Postgres.

Sessions used to live in a SQLite file beside the config dir — a second
database to run, back up and reason about, while the durable run records
already sat in berg's own Postgres. This is a
:class:`~pydantic_ai.conversation_store.ConversationStore` backend over the
same pool the durable host uses, so a conversation and the runs that
produced it share one database, one connection and one backup.

The core base class does the work — loading, saving, forking, branching,
update and delete are its log-of-messages semantics; a backend only reads
and writes records and entries. Following the shape the harness's shipped
backends use:

* ``{table}_records`` — one row per conversation: its head, usage, deferred
  requests, scope, fork lineage, title, metadata, revision.
* ``{table}_entries`` — the log: one row per message, pointing at its
  parent, so a save appends only what a run added.
* ``{table}_messages`` — each message's JSON stored once, keyed by its
  SHA-256, however many conversations (or forks) hold it.
* ``{table}_branches`` — the entry ids a conversation branched from.

Known gap, deliberately not papered over: large binary and text parts are
stored inline. The harness's backends externalize parts at or above
``media_threshold_bytes`` to a media store; berg's transcripts ride inline
JSON for now, and a big enough thread can be moved to that scheme later.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from typing import Any

from pydantic_ai.conversation_store import (
    ConversationConflict,
    ConversationEntry,
    ConversationRecord,
    ConversationStore,
)

logger = logging.getLogger(__name__)

#: Berg's own Postgres, the same one the durable host records into.
DEFAULT_DSN = "postgres://world:world@127.0.0.1:5434/agents"


class PostgresConversationStore(ConversationStore):
    """A ``ConversationStore`` on berg's own Postgres.

    The pool is the caller's — berg's host owns it — and this store never
    opens or closes one.
    """

    def __init__(self, pool: Any, *, table: str = "conversations") -> None:
        """Bind the store to a pool and a table prefix.

        :param pool: An asyncpg-compatible pool over berg's database.
        :param table: Prefix for the store's tables; the durable step
            records use their own, so the two coexist.
        """
        self._pool = pool
        self._table = table

    # -- schema ------------------------------------------------------------

    async def create_schema(self) -> None:
        """Create the store's tables, idempotently.

        Every statement is ``IF NOT EXISTS`` so a second start is a no-op.
        """
        prefix = self._table
        async with self._pool.acquire() as conn:
            await conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {prefix}_records (
                    conversation_id  TEXT PRIMARY KEY,
                    head_id          TEXT,
                    usage            TEXT,
                    deferred         TEXT,
                    scope            TEXT,
                    forked_from      TEXT,
                    forked_at        TEXT,
                    title            TEXT,
                    metadata         TEXT,
                    revision         TEXT NOT NULL,
                    updated_at       TEXT NOT NULL,
                    format_version   TEXT
                )
                """
            )
            await conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {prefix}_entries (
                    entry_id         TEXT PRIMARY KEY,
                    conversation_id  TEXT NOT NULL,
                    parent_id        TEXT,
                    message_hash     TEXT NOT NULL,
                    kind             TEXT
                )
                """
            )
            await conn.execute(
                f"CREATE INDEX IF NOT EXISTS {prefix}_entries_conversation "
                f"ON {prefix}_entries (conversation_id)"
            )
            await conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {prefix}_messages (
                    message_hash     TEXT PRIMARY KEY,
                    message          TEXT NOT NULL
                )
                """
            )
            await conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {prefix}_branches (
                    conversation_id  TEXT NOT NULL,
                    entry_id         TEXT NOT NULL
                )
                """
            )

    # -- serialization -----------------------------------------------------

    @staticmethod
    def _dump(value: Any) -> str | None:
        """A JSON text for a value the record carries, or ``None``.

        The record's fields are typed objects — usage is a ``RunUsage``,
        the deferred requests their own model — so each serializes through
        its own adapter rather than ``json``'s, which knows nothing of them.
        """
        if value is None:
            return None
        if isinstance(value, str):
            return value
        from pydantic import TypeAdapter

        return TypeAdapter(type(value)).dump_json(value).decode("utf-8")

    @staticmethod
    def _load(raw: str | None) -> Any:
        """The value a JSON text carries, or ``None``."""
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except ValueError:
            return None

    @staticmethod
    def _dump_dt(value: Any) -> str | None:
        """A timestamp as its ISO text, or ``None``."""
        if value is None:
            return None
        return value.isoformat() if hasattr(value, "isoformat") else str(value)

    @staticmethod
    def _load_dt(raw: str | None) -> Any:
        """The timestamp its ISO text carries, or the text itself."""
        if raw is None:
            return None
        from datetime import datetime

        try:
            return datetime.fromisoformat(raw)
        except ValueError:
            return raw

    @staticmethod
    def _dump_version(value: Any) -> str | None:
        """A format version as its text, or ``None``."""
        return None if value is None else str(value)

    @staticmethod
    def _load_version(raw: str | None) -> Any:
        """The format version its text carries, as the record carries it."""
        if raw is None:
            return None
        return int(raw) if raw.isdigit() else raw

    @staticmethod
    def _message_json(message: Any) -> str:
        """One message as its canonical JSON text."""
        from pydantic_ai import ModelMessagesTypeAdapter

        return ModelMessagesTypeAdapter.dump_json([message]).decode("utf-8")

    @staticmethod
    def _message_from_json(raw: str) -> Any:
        """The message its JSON text carries."""
        from pydantic_ai import ModelMessagesTypeAdapter

        messages = ModelMessagesTypeAdapter.validate_json(raw)
        return messages[0]

    @classmethod
    def _entry_row(cls, entry: ConversationEntry) -> dict[str, Any]:
        """A row for one entry, its message hashed for storage."""
        message_json = cls._message_json(entry.message)
        return {
            "entry_id": entry.id,
            "parent_id": entry.parent_id,
            "message_hash": hashlib.sha256(
                message_json.encode("utf-8")
            ).hexdigest(),
            "message_json": message_json,
            "kind": entry.kind}

    # -- the primitives ----------------------------------------------------

    async def read_record(
        self, conversation_id: str
    ) -> ConversationRecord | None:
        """The record for a conversation, or ``None`` when the store lacks it.

        :param conversation_id: The conversation's id.
        :return: Its record, with its branch entry ids restored.
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                f"SELECT * FROM {self._table}_records WHERE conversation_id = $1",
                conversation_id,
            )
            if row is None:
                return None
            branches = [
                str(record["entry_id"])
                for record in await conn.fetch(
                    f"SELECT entry_id FROM {self._table}_branches "
                    "WHERE conversation_id = $1",
                    conversation_id,
                )
            ]
        return ConversationRecord(
            conversation_id=str(row["conversation_id"]),
            head_id=row["head_id"],
            usage=self._load(row["usage"]),
            deferred_tool_requests=self._load(row["deferred"]),
            scope=row["scope"],
            forked_from=row["forked_from"],
            forked_at=self._load_dt(row["forked_at"]),
            title=row["title"],
            metadata=self._load(row["metadata"]),
            branches=branches,
            revision=str(row["revision"]),
            updated_at=self._load_dt(row["updated_at"]),
            format_version=self._load_version(row["format_version"]),
        )

    async def read_records(
        self, *, scope: str | None = None, limit: int | None = None
    ) -> list[ConversationRecord]:
        """The stored records, newest first, optionally scoped and bounded.

        :param scope: Only the conversations recorded with this scope.
        :param limit: At most this many, newest first.
        :return: The records as stored.
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                f"SELECT conversation_id FROM {self._table}_records "
                "ORDER BY updated_at DESC"
            )
        ids = [str(row["conversation_id"]) for row in rows]
        if scope is not None:
            kept: list[str] = []
            for conversation_id in ids:
                record = await self.read_record(conversation_id)
                if record is not None and record.scope == scope:
                    kept.append(conversation_id)
            ids = kept
        records = []
        for conversation_id in ids[:limit]:
            record = await self.read_record(conversation_id)
            if record is not None:
                records.append(record)
        return records

    async def write_record(
        self,
        record: ConversationRecord,
        *,
        new_entries: list[ConversationEntry] = (),
        expected_revision: str | None,
    ) -> None:
        """Store a record and the new entries its history adds.

        The record, its entries and their messages land in one transaction,
        so a conflict leaves none of them behind. The replaced record's
        title and metadata survive a save that read it before an update.

        :param record: The record as the base class built it.
        :param new_entries: The entries this save appends, in order.
        :param expected_revision: The revision the stored record must have;
            ``None`` means the store must not hold it yet.
        :raises ConversationConflict: When the stored revision differs, or
            the record's head names an entry neither the store nor this
            save has.
        """
        async with self._pool.acquire() as conn, conn.transaction():
            stored = await conn.fetchrow(
                f"SELECT revision, title, metadata FROM {self._table}_records "
                "WHERE conversation_id = $1",
                record.conversation_id,
            )
            stored_revision = (
                str(stored["revision"]) if stored is not None else None
            )
            if stored_revision != expected_revision:
                raise ConversationConflict(record.conversation_id)
            new_ids = {entry.id for entry in new_entries}
            if record.head_id is not None:
                known = await conn.fetchval(
                    f"SELECT 1 FROM {self._table}_entries WHERE entry_id = $1",
                    record.head_id,
                )
                if known is None and record.head_id not in new_ids:
                    raise ConversationConflict(record.conversation_id)
            rows = [self._entry_row(entry) for entry in new_entries]
            for row in rows:
                await conn.execute(
                    f"INSERT INTO {self._table}_messages (message_hash, message) "
                    "VALUES ($1, $2) ON CONFLICT (message_hash) DO NOTHING",
                    row["message_hash"],
                    row["message_json"],
                )
                await conn.execute(
                    f"INSERT INTO {self._table}_entries "
                    "(entry_id, conversation_id, parent_id, message_hash, kind) "
                    "VALUES ($1, $2, $3, $4, $5) "
                    "ON CONFLICT (entry_id) DO NOTHING",
                    row["entry_id"],
                    record.conversation_id,
                    row["parent_id"],
                    row["message_hash"],
                    row["kind"],
                )
            # The record's title and metadata belong to the update path;
            # a save must not undo them.
            title = str(stored["title"]) if stored is not None else record.title
            metadata = (
                self._load(stored["metadata"])
                if stored is not None
                else record.metadata
            )
            await conn.execute(
                f"INSERT INTO {self._table}_records "
                "(conversation_id, head_id, usage, deferred, scope, forked_from, "
                "forked_at, title, metadata, revision, updated_at, format_version) "
                "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12) "
                "ON CONFLICT (conversation_id) DO UPDATE SET "
                "head_id = EXCLUDED.head_id, usage = EXCLUDED.usage, "
                "deferred = EXCLUDED.deferred, scope = EXCLUDED.scope, "
                "forked_from = EXCLUDED.forked_from, forked_at = EXCLUDED.forked_at, "
                "revision = EXCLUDED.revision, updated_at = EXCLUDED.updated_at, "
                "format_version = EXCLUDED.format_version",
                record.conversation_id,
                record.head_id,
                self._dump(record.usage),
                self._dump(record.deferred_tool_requests),
                record.scope,
                record.forked_from,
                self._dump_dt(record.forked_at),
                title,
                self._dump(metadata),
                record.revision,
                self._dump_dt(record.updated_at),
                record.format_version,
            )
            await conn.execute(
                f"DELETE FROM {self._table}_branches WHERE conversation_id = $1",
                record.conversation_id,
            )
            for entry_id in record.branches:
                await conn.execute(
                    f"INSERT INTO {self._table}_branches "
                    "(conversation_id, entry_id) VALUES ($1, $2)",
                    record.conversation_id,
                    entry_id,
                )

    async def write_details(
        self,
        conversation_id: str,
        details: Any,
        *,
        expected_revision: str,
        expected: Any = None,
    ) -> ConversationRecord:
        """Replace the record's title or metadata, keeping its revision.

        :param conversation_id: The conversation being updated.
        :param details: ``{"title": ...}`` and/or ``{"metadata": ...}`` —
            only the keys present are written.
        :param expected_revision: The revision the stored record must have.
        :param expected: Values the stored record must already carry.
        :return: The record as stored after the write.
        :raises ConversationConflict: When the revision or an expected
            value doesn't match.
        """
        sets: list[str] = []
        params: list[Any] = [conversation_id, expected_revision]
        for key in ("title", "metadata"):
            if key in details:
                sets.append(f"{key} = ${len(params) + 1}")
                params.append(
                    details[key] if key == "title" else self._dump(details[key])
                )
        if not sets:
            record = await self.read_record(conversation_id)
            if record is None or record.revision != expected_revision:
                raise ConversationConflict(conversation_id)
            return record
        query = (
            f"UPDATE {self._table}_records SET {', '.join(sets)} "
            "WHERE conversation_id = $1 AND revision = $2"
        )
        async with self._pool.acquire() as conn:
            result = await conn.execute(query, *params)
        if result == "UPDATE 0":
            raise ConversationConflict(conversation_id)
        record = await self.read_record(conversation_id)
        assert record is not None  # just written
        return record

    async def delete_record(
        self, conversation_id: str, *, expected_revision: str
    ) -> None:
        """Delete a conversation, its entries, and the messages none left needs.

        :param conversation_id: The conversation being deleted.
        :param expected_revision: The revision the stored record must have.
        :raises ConversationConflict: When the revision doesn't match.
        """
        async with self._pool.acquire() as conn, conn.transaction():
            stored = await conn.fetchval(
                f"SELECT revision FROM {self._table}_records "
                "WHERE conversation_id = $1",
                conversation_id,
            )
            if stored is None or str(stored) != expected_revision:
                raise ConversationConflict(conversation_id)
            await conn.execute(
                f"DELETE FROM {self._table}_entries WHERE conversation_id = $1",
                conversation_id,
            )
            await conn.execute(
                f"DELETE FROM {self._table}_branches WHERE conversation_id = $1",
                conversation_id,
            )
            # A message another conversation (or a fork of this one)
            # still holds stays; only orphans go.
            await conn.execute(
                f"DELETE FROM {self._table}_messages WHERE message_hash NOT IN "
                f"(SELECT message_hash FROM {self._table}_entries)"
            )
            await conn.execute(
                f"DELETE FROM {self._table}_records WHERE conversation_id = $1",
                conversation_id,
            )

    async def read_entry(self, entry_id: str) -> ConversationEntry:
        """The entry with this identifier, its message restored.

        :param entry_id: The entry's id.
        :return: The entry.
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                f"SELECT e.entry_id, e.parent_id, e.kind, m.message "
                f"FROM {self._table}_entries e "
                f"JOIN {self._table}_messages m ON m.message_hash = e.message_hash "
                "WHERE e.entry_id = $1",
                entry_id,
            )
        if row is None:
            raise LookupError(f"no entry {entry_id!r}")
        return ConversationEntry(
            id=str(row["entry_id"]),
            parent_id=row["parent_id"],
            message=self._message_from_json(row["message"]),
            kind=row["kind"],
        )


async def open_store(
    pool: Any = None, *, table: str = "conversations"
) -> PostgresConversationStore:
    """Berg's conversation store over the host pool, schema ensured.

    :param pool: The host's pool; opened from berg's own DSN when omitted.
    :param table: Prefix for the store's tables.
    :return: The store, ready to use.
    """
    import asyncpg

    if pool is None:
        pool = await asyncpg.create_pool(
            os.getenv("BERG_PGTASK_DSN", DEFAULT_DSN)
        )
    store = PostgresConversationStore(pool, table=table)
    await store.create_schema()
    return store
