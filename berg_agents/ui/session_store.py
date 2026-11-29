# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
#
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

"""Server-side chat sessions, in the one durable database.

Sessions are conversations, and a conversation is a chained, content-
addressed list of messages with a record beside it — which is exactly
what the harness's ``PostgresConversationStore`` keeps in berg's own
Postgres (the ``agents`` database on :5434, the same one the durable
run record and the step store live in). So there is one store and no
second copy: the messages, the record's title and metadata, and the
running usage and deferred tool requests all ride the same tables.

**The adapter is this module's job.** The protocol store is records and
entries; the routes want berg's session API — ``listing``, ``get``,
``save``, ``name``, ``delete``. :class:`SessionStore` is that
translation, and it is the only place that knows both shapes. A save
walks the recorded chain to its longest prefix the new list still
begins with and writes only the tail after it, which is what makes a
replayed pass (the same full conversation again) cost nothing.

**Global, not per-project.** Sessions are user-owned, not repo-owned: a
conversation started while working on one project must still open
after the user switches projects.

Session identity is a stable id that never changes — a session resumed
days later keeps its id. Only the *title* evolves: ``project · date``
at creation, with the first user text as its subtitle. Renames are
explicit user titles and always win.
"""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime
import logging
from pathlib import Path
import re
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

#: The one session database, always under the **global** config dir.
SESSION_DB_NAME = "sessions.db"

try:
    # The conversation store is Postgres — berg's own database on :5434,
    # the same one the durable run record and the step store live in. The
    # harness store is the protocol level (records + chained entries), so
    # the adapter below translates berg's session API onto it: the six
    # methods the routes call, the entry-chain append, and the metadata
    # that carries title, subtitle, workspace, model and outcome.
    from pydantic_ai.conversation_store import (
        ConversationConflict,
        ConversationDetails,
        ConversationEntry,
        ConversationRecord,
    )
    from pydantic_ai_harness.conversation_store import PostgresConversationStore
except ImportError:  # pragma: no cover - harness optional at import time
    ConversationConflict = None  # type: ignore[assignment,misc]
    ConversationDetails = None  # type: ignore[assignment,misc]
    ConversationEntry = None  # type: ignore[assignment,misc]
    ConversationRecord = None  # type: ignore[assignment,misc]
    PostgresConversationStore = None  # type: ignore[assignment,misc]

#: Session ids must stay narrow (they become filenames/keys). The cap is
#: sized for a id that names its project: a 32-character unique part, the
#: ``__`` separator, and a project id (itself capped at 64) — 128 keeps the
#: suffix from ever being the reason an otherwise valid id is rejected.
_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_:-]{0,127}")

#: Cache keyed by the global dir (one cache entry, by design).
_stores: dict[str, Any] = {}


def _global_session_dir() -> Path:
    """The global config dir — sessions live here, once, for every project.

    Deliberately NOT :func:`resolve_config_dir`: resolving would pick a
    project's ``.berg-agents/`` when one exists, which put a copy of the
    user's sessions inside each repo and hid conversations from every
    other project. ``BERG_AGENTS_CONFIG_DIR`` still overrides the
    location when set (a deployment running with its own root).
    """
    from berg_agents.config.paths import global_config_dir

    return global_config_dir()


def _session_database() -> Path:
    """Path of the one global session database (created by callers)."""
    return _global_session_dir() / SESSION_DB_NAME


def _config_dir(root_dir: str | Path) -> Path:
    """Deprecated alias kept only for project-scoped non-session state.

    Sessions must use :func:`_global_session_dir` instead — see the
    module docstring. This resolver is for other per-project config.
    """
    from berg_agents.config.paths import resolve_config_dir

    return resolve_config_dir(Path(root_dir).expanduser().resolve())


def _active_file(root_dir: str | Path) -> Path:
    """Path of the active-session pointer inside the config dir."""
    return _config_dir(root_dir) / "active_session"


def get_active_session(root_dir: str | Path) -> str | None:
    """Read the converged-upon active session id (any browser lands here).

    :param root_dir: Project root.
    :return: Active session id, or None when never set.
    """
    try:
        text = _active_file(root_dir).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text or None


def set_active_session(root_dir: str | Path, session_id: str | None) -> None:
    """Point the project at the most recently used session.

    ``None`` clears the pointer, which is what a fresh chat does: no
    session is active until its run is adopted, and another window
    converging on "current" must not reopen the previous conversation.

    Best-effort: a lost pointer only costs convergence, never chat.

    :param root_dir: Project root.
    :param session_id: Session identifier to mark active, or ``None``.
    """
    try:
        target = _active_file(root_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(session_id or "", encoding="utf-8")
    except OSError as exc:
        logger.warning(
            "Active session pointer unwritable: %s", exc, exc_info=True
        )


def fresh_title(workspace: str) -> str:
    """The title a session carries before any message exists.

    One definition, shared by the route that prepares a new chat and the
    store that adopts a durable run's task id, so both name the same shape.

    :param workspace: Project display name recorded on the session.
    :return: ``"<workspace> · <date>"``.
    """
    return f"{workspace} · {datetime.now().date().isoformat()}"


def available() -> bool:
    """Whether the harness conversation store imports cleanly."""
    return PostgresConversationStore is not None


# ---------------------------------------------------------------------------
# Conversation persistence (pydantic side, converted at the edge)
#
# The harness store above carries the *messages*, which is enough to
# display and search a session but not to continue one: a Conversation
# also carries the running usage and the conversation_id. Continuing
# from messages alone makes every turn's UsageLimits budget start over
# from zero, so the authoritative record is kept here as JSON and fed
# back through dispatch_request(usage=..., conversation_id=...).
# ---------------------------------------------------------------------------


def _record_pool() -> Any:
    """The pool the conversation store writes through: the host's own.

    The server and the durable task both run with the host started (its
    lifespan), so the pool always exists there. A standalone process —
    a script, a proof — attaches one with :func:`attach_pool` first;
    creating a pool inside a sync accessor is not possible (asyncpg's
    constructor is a coroutine), and the store must never hold a
    connection the host does not know about.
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
    """Give this standalone process a pool for the conversation store.

    For scripts and proofs that are not the server: one pool against
    berg's own database, held the way the host holds its own. Closing it
    is the caller's business.

    :return: The attached pool.
    """
    import asyncpg
    from berg_agents.durable_layer import pgtask_host

    if pgtask_host.host_pool() is None:
        pgtask_host._host["pool"] = await asyncpg.create_pool(
            pgtask_host.host_dsn()
        )
    return pgtask_host.host_pool()


def _store_key() -> str:
    """Cache key for the one conversation store.

    The store is per-process and per-pool: a restarted host gets a fresh
    pool, so a cached store bound to the closed one must not survive it.
    """
    from berg_agents.durable_layer.pgtask_host import host_pool

    return f"postgres:{id(host_pool())}"


def _conversation_state(record: Any) -> dict[str, Any]:
    """The berg fields a record's metadata carries beside its messages.

    ``ConversationRecord`` has no berg summary of its own — title and
    metadata are its details — so the fields the sessions API reads back
    (subtitle, workspace, model, outcome, message count) live here.
    """
    metadata = record.metadata if isinstance(record.metadata, dict) else {}
    return {
        "subtitle": str(metadata.get("subtitle") or ""),
        "workspace": str(metadata.get("workspace") or ""),
        "model": str(metadata.get("model") or ""),
        "outcome": str(metadata.get("outcome") or ""),
        "message_count": int(metadata.get("message_count") or 0)}


@dataclasses.dataclass
class SessionSummary:
    """One session as the sessions API reads it.

    Deliberately NOT the harness's own summary type: berg's fields
    (subtitle, workspace, model, outcome) ride the record's metadata,
    and this is the shape the routes and the UI already consume.
    """

    id: str
    title: str
    subtitle: str
    workspace: str
    updated_at: datetime
    message_count: int
    model: str
    outcome: str
    #: The record's revision, carried so a save can CAS against it.
    revision: str = ""


@dataclasses.dataclass
class SessionView:
    """One session's messages plus its summary (what a restore needs)."""

    summary: SessionSummary
    messages: list[Any]


#: How many of the newest records a message-text search walks. Bounded:
# a history search must not read the whole database to answer.
_TEXT_SCAN_RECORDS = 25


def _message_text(message: Any) -> str:
    """One message's text, lowercased, for the history search.

    Tool calls and returns are part of the conversation, so their names
    and arguments count too — searching for a tool the model ran, or a
    path it wrote, finds the turn that did it.

    :param message: A ``ModelMessage``.
    :return: Its searchable text.
    """
    parts: list[str] = []
    for part in getattr(message, "parts", []) or []:
        for attribute in ("content", "tool_name", "args"):
            value = getattr(part, attribute, None)
            if isinstance(value, str):
                parts.append(value)
            elif isinstance(value, dict):
                import json

                parts.append(json.dumps(value, default=str))
    return " ".join(parts).lower()


def _summary_from_record(record: Any) -> SessionSummary:
    """A record as berg's summary."""
    state = _conversation_state(record)
    return SessionSummary(
        id=record.conversation_id,
        title=str(record.title or ""),
        subtitle=state["subtitle"],
        workspace=state["workspace"],
        updated_at=record.updated_at,
        message_count=state["message_count"],
        model=state["model"],
        outcome=state["outcome"],
        revision=str(record.revision),
    )


class SessionStore:
    """berg's session API over the harness's Postgres conversation store.

    The six methods the routes and the module's own helpers call:
    ``listing``, ``get``, ``save``, ``name``, ``delete`` and
    ``conversation``. Each maps onto the protocol store's calls; the
    mapping is the whole point of this class, so no call site ever sees
    an entry or a revision.
    """

    def __init__(self, store: Any) -> None:
        """Wrap the protocol store.

        :param store: The harness's Postgres conversation store.
        """
        self._store = store

    async def listing(
        self, *, query: str = "", limit: int = 100
    ) -> list[SessionSummary]:
        """Sessions, newest first, filtered by text over title/subtitle.

        The sqlite store full-text searched the transcripts too; the
        protocol store returns records only, so the search is over the
        details berg itself wrote. A query that matches nothing in the
        details falls back to the newest records' message text, bounded,
        so a history search still finds the conversation it names.
        """
        found = list(await self._store.read_records(limit=max(limit * 3, 60)))
        found.sort(key=lambda record: record.updated_at, reverse=True)
        summaries = [_summary_from_record(record) for record in found]
        needle = (query or "").strip().lower()
        if not needle:
            return summaries[:limit]
        titled = [
            summary
            for summary in summaries
            if needle in f"{summary.title} {summary.subtitle}".lower()
        ]
        if titled:
            return titled[:limit]
        return await self._text_matches(needle, found, limit)

    async def _text_matches(
        self, needle: str, found: list[Any], limit: int
    ) -> list[SessionSummary]:
        """The newest records whose MESSAGES carry the text.

        Bounded on purpose: walking every record's history would make a
        history search read the whole database, so the scan takes the
        newest records only and stops at the first page of matches.

        :param needle: Lowercased search text.
        :param found: The records, newest first.
        :param limit: Max sessions to return.
        :return: The matching summaries, newest first.
        """
        for record in found[:_TEXT_SCAN_RECORDS]:
            if not record.head_id:
                continue
            try:
                entries = await self._store.read_history(record.head_id)
            except (
                Exception
            ) as exc:  # one unreadable history must not fail the search
                logger.warning(
                    "History scan skipped %s: %s", record.conversation_id, exc
                )
                continue
            if any(needle in _message_text(entry.message) for entry in entries):
                return [_summary_from_record(record)]
        return []

    async def get(self, *, conversation_id: str) -> SessionView:
        """One session's messages and summary.

        :raises LookupError: When no such session exists.
        """
        record = await self._store.read_record(conversation_id)
        if record is None:
            raise LookupError(conversation_id)
        entries = (
            await self._store.read_history(record.head_id)
            if record.head_id
            else []
        )
        return SessionView(
            summary=_summary_from_record(record),
            messages=[entry.message for entry in entries],
        )

    async def save(
        self, *, summary: SessionSummary, messages: list[Any]
    ) -> SessionSummary:
        """Commit a session's full message list (one CAS retry).

        Replace-semantics: the list IS the conversation, and only the
        tail it adds to the recorded chain is written.

        :raises ConversationConflict: When another writer moved the record
            first — the caller retries from a fresh read.
            first — the caller retries from a fresh read.
        """
        record = await self._store.read_record(summary.id)
        now = datetime.now(UTC)
        if record is None:
            record = ConversationRecord(
                conversation_id=summary.id,
                head_id=None,
                title=summary.title,
                metadata=_metadata_for(summary, len(messages), now),
                updated_at=now,
            )
            expected = None
        else:
            record = dataclasses.replace(
                record,
                title=summary.title,
                metadata=_metadata_for(summary, len(messages), now),
                updated_at=now,
            )
            expected = str(record.revision)
        existing = (
            await self._store.read_history(record.head_id)
            if record.head_id
            else []
        )
        tail = _tail_entries(existing, messages)
        record.head_id = (
            tail[-1].id if tail else (existing[-1].id if existing else None)
        )
        await self._store.write_record(
            record, new_entries=tail, expected_revision=expected
        )
        return _summary_from_record(record)

    async def name(
        self, *, source: SessionSummary, title: str, subtitle: str
    ) -> SessionSummary:
        """Rename a session (and set its subtitle), CAS-guarded."""
        record = await self._store.read_record(source.id)
        if record is None:
            raise LookupError(source.id)
        record = dataclasses.replace(
            record,
            title=title,
            metadata=_metadata_for(
                source,
                record.metadata.get("message_count", 0)
                if isinstance(record.metadata, dict)
                else 0,
                record.updated_at,
                subtitle=subtitle,
            ),
            updated_at=datetime.now(UTC),
        )
        await self._store.write_record(
            record, new_entries=(), expected_revision=str(record.revision)
        )
        return _summary_from_record(record)

    async def delete(self, *, source: SessionSummary) -> None:
        """Delete one session, CAS-guarded against a concurrent write."""
        record = await self._store.read_record(source.id)
        if record is None:
            return
        await self._store.delete_record(
            source.id, expected_revision=str(record.revision)
        )

    async def conversation(self, conversation_id: str) -> Any:
        """One session as a pydantic-ai ``Conversation``, or None.

        The record carries usage and deferred tool requests natively —
        the reason the old separate conversation-JSON table is gone.
        """
        record = await self._store.read_record(conversation_id)
        if record is None:
            return None
        entries = (
            await self._store.read_history(record.head_id)
            if record.head_id
            else []
        )
        from pydantic_ai import Conversation

        return Conversation(
            messages=[entry.message for entry in entries],
            usage=record.usage,
            conversation_id=record.conversation_id,
            deferred_tool_requests=record.deferred_tool_requests,
        )

    async def save_conversation_state(
        self, conversation_id: str, conversation: Any
    ) -> None:
        """Carry a Conversation's usage and deferred requests onto the record.

        Continuing a session from messages alone restarts its usage
        budget every turn, so the running total rides the record itself.
        """
        record = await self._store.read_record(conversation_id)
        if record is None:
            return
        record = dataclasses.replace(
            record,
            usage=getattr(conversation, "usage", record.usage),
            deferred_tool_requests=getattr(
                conversation,
                "deferred_tool_requests",
                record.deferred_tool_requests,
            ),
            updated_at=datetime.now(UTC),
        )
        try:
            await self._store.write_record(
                record, new_entries=(), expected_revision=str(record.revision)
            )
        except ConversationConflict:
            logger.warning(
                "Conversation state save conflicted: %s", conversation_id
            )


def _metadata_for(
    summary: SessionSummary,
    message_count: int,
    updated_at: datetime,
    *,
    subtitle: str | None = None,
) -> dict[str, Any]:
    """The record metadata berg's summary fields live in."""
    return {
        "subtitle": summary.subtitle if subtitle is None else subtitle,
        "workspace": summary.workspace,
        "model": summary.model,
        "outcome": summary.outcome,
        "message_count": message_count}


def _tail_entries(existing: list[Any], messages: list[Any]) -> list[Any]:
    """The entries to insert for a message list, chained from the record.

    The longest prefix of the recorded chain the new list still begins
    with stays; the tail after it is what this save writes. A shorter or
    diverging list (compaction) rebuilds from its first divergence.
    """
    parent_id: str | None = None
    kept = 0
    for entry, message in zip(existing, messages, strict=False):
        if entry.message != message:
            break
        parent_id = entry.id
        kept += 1
    tail: list[Any] = []
    for message in messages[kept:]:
        entry = ConversationEntry(parent_id=parent_id, message=message)
        tail.append(entry)
        parent_id = entry.id
    return tail


# ---------------------------------------------------------------------------
# Runaway-guard progress (tool calls since the user last intervened)
#
# The guard counts tool calls the agent executes without the user getting a
# say. The count must outlive the agent object, which is rebuilt per request,
# so it lives here beside the conversation record. It is reset when the agent
# *yields control* (turn finished, run paused, HITL decision, Stop) and not
# when the user merely types while the agent is still working.
# ---------------------------------------------------------------------------


def _guard_connection() -> Any:
    """Short-lived connection for runaway-guard progress rows.

    Opened per operation for the same reason as
    :func:`_conversation_connection`: the callers run under
    ``asyncio.to_thread`` and a sqlite3 connection is thread-affine.

    :return: Context manager yielding an open connection.
    """
    import sqlite3

    database = _session_database()
    database.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(database, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS guard_progress ("
        "session_id TEXT PRIMARY KEY, "
        "tool_calls INTEGER NOT NULL DEFAULT 0, "
        "nudged INTEGER NOT NULL DEFAULT 0, "
        "updated_at TEXT NOT NULL)"
    )
    return conn


def read_guard_progress(session_id: str) -> tuple[int, bool]:
    """Read how far a session has run without user intervention.

    :param session_id: Session identifier.
    :return: ``(tool_calls, nudged)`` - the current count and whether the
        advisory reminder has already fired for this stretch. ``(0, False)``
        when the session has no row yet or the store is unreadable.
    """
    conn = None
    try:
        conn = _guard_connection()
        row = conn.execute(
            "SELECT tool_calls, nudged FROM guard_progress WHERE session_id=?",
            (session_id,),
        ).fetchone()
        if not row:
            return 0, False
        return int(row[0]), bool(row[1])
    except Exception as exc:
        # Best-effort: a lost count only weakens the guard, never chat.
        logger.warning("Guard progress read skipped: %s", exc, exc_info=True)
        return 0, False
    finally:
        if conn is not None:
            conn.close()


def write_guard_progress(
    session_id: str, *, tool_calls: int, nudged: bool
) -> None:
    """Persist a session's guard progress (upsert, best-effort).

    :param session_id: Session identifier.
    :param tool_calls: Tool calls executed since the user last intervened.
    :param nudged: Whether the advisory reminder has fired for this stretch.
    :return: None.
    """
    conn = None
    try:
        conn = _guard_connection()
        conn.execute(
            "INSERT INTO guard_progress "
            "(session_id, tool_calls, nudged, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(session_id) DO UPDATE SET "
            "tool_calls=excluded.tool_calls, nudged=excluded.nudged, "
            "updated_at=excluded.updated_at",
            (
                session_id,
                tool_calls,
                int(nudged),
                datetime.now(UTC).isoformat(),
            ),
        )
        conn.commit()
    except Exception as exc:
        logger.warning("Guard progress write skipped: %s", exc, exc_info=True)
    finally:
        if conn is not None:
            conn.close()


def reset_guard_progress(session_id: str) -> None:
    """Reset a session's count - called when the agent yields control.

    :param session_id: Session identifier.
    :return: None.
    """
    conn = None
    try:
        conn = _guard_connection()
        conn.execute(
            "DELETE FROM guard_progress WHERE session_id=?", (session_id,)
        )
        conn.commit()
    except Exception as exc:
        logger.warning("Guard progress reset skipped: %s", exc, exc_info=True)
    finally:
        if conn is not None:
            conn.close()


def get_store(root_dir: str | Path | None = None) -> Any:
    """Return the one conversation store: Postgres, on the durable host.

    Sessions are global, not per-project — see the module docstring — and
    they live in the same database as the durable run record and the step
    store, so one pool serves all three.

    :param root_dir: Ignored for placement (kept for signature
        compatibility).
    :return: The shared :class:`SessionStore` adapter.
    :raises ImportError: When the harness store is unavailable.
    """
    if not available():
        raise ImportError("pydantic_ai_harness conversation_store unavailable")
    key = _store_key()
    store = _stores.get(key)
    if store is None:
        store = SessionStore(
            PostgresConversationStore(
                pool=_record_pool(),
                # One prefix with the step store: conversations, runs,
                # snapshots and media are one database's tables.
                table="step_persistence",
            )
        )
        _stores[key] = store
    return store


def project_name(root_dir: str | Path) -> str:
    """Display name for a project root (its directory name)."""
    return Path(root_dir).expanduser().resolve().name or "project"


def summary_to_dict(summary: Any) -> dict[str, Any]:
    """Serialize a conversation summary for the sessions API."""
    return {
        "id": summary.id,
        "title": summary.title,
        "subtitle": summary.subtitle,
        "workspace": summary.workspace,
        "updated_at": summary.updated_at.isoformat(),
        "message_count": summary.message_count,
        "model": summary.model,
        "outcome": summary.outcome}


#: Separator between the unique part of a session id and its project suffix.
#: Safe in a filename and in ``_ID_RE``, and it cannot occur in either half.
SESSION_ID_SEPARATOR = "__"


def mint_session_id(project_id: str) -> str:
    """Mint a new session id that names its project.

    ``<uuid-hex>__<project-id>``, for example
    ``7ebcc3c2eb2844a2ad53b4d7a8136656__berg-agents``. The transcript file
    already lives in the project's folder, so the suffix is not what files
    it - it is what keeps the id readable when it travels without that
    context (a database row, a log line, a URL).

    :param project_id: Folder-safe project id (``projects.project_id_for``).
    :return: A fresh, unique session id.
    """
    return f"{uuid4().hex}{SESSION_ID_SEPARATOR}{project_id}"


def split_session_id(session_id: str) -> tuple[str, str | None]:
    """Split a session id into its unique part and project suffix.

    :param session_id: Any session id, suffixed or not.
    :return: ``(unique_part, project_id)``, with ``None`` for a legacy
        bare id that carries no project.
    """
    head, separator, tail = session_id.partition(SESSION_ID_SEPARATOR)
    return (head, tail) if separator and tail else (session_id, None)


def coerce_session_id(raw: Any, project_id: str | None = None) -> str:
    """Validate a client session id, minting one when unusable.

    This is the ONE place a session id comes into existence. A caller that
    knows the project passes it, so a minted id names that project; an
    existing id is returned untouched, which is what lets old bare-uuid
    sessions keep working.

    :param raw: Client-supplied id (any type; only a string can be valid).
    :param project_id: Project the new session belongs to, when known.
    :return: The accepted id, or a newly minted one.
    """
    if isinstance(raw, str) and _ID_RE.fullmatch(raw):
        return raw
    return mint_session_id(project_id or "unknown-project")


#: Utterances that say nothing about intent — never used as a slug.
_GREETINGS = frozenset({
    "hi",
    "hii",
    "hiii",
    "hiya",
    "hey",
    "heyy",
    "hello",
    "helloo",
    "yo",
    "sup",
    "test",
    "testing",
    "ok",
    "okay",
    "yes",
    "no",
    "thanks",
    "thank you",
    "please",
    "?"})

#: Words that carry no topic and only pad a slug.
_FILLER = frozenset({
    "the",
    "a",
    "an",
    "and",
    "or",
    "but",
    "if",
    "then",
    "else",
    "please",
    "can",
    "you",
    "your",
    "could",
    "would",
    "should",
    "just",
    "with",
    "for",
    "from",
    "that",
    "this",
    "these",
    "those",
    "it",
    "its",
    "of",
    "to",
    "in",
    "on",
    "at",
    "by",
    "as",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "do",
    "does",
    "did",
    "i",
    "me",
    "my",
    "mine",
    "we",
    "us",
    "our",
    "let's",
    "lets",
    "want",
    "need",
    "like",
    "some",
    "any",
    "all",
    "not"})


def first_user_text(ui_messages: Any) -> str:
    """First user text in a Vercel AI message list (for subtitles)."""
    if not isinstance(ui_messages, list):
        return ""
    for msg in ui_messages:
        if not isinstance(msg, dict) or msg.get("role") != "user":
            continue
        for part in msg.get("parts") or []:
            if (
                isinstance(part, dict)
                and part.get("type") == "text"
                and isinstance(part.get("text"), str)
                and part["text"].strip()
            ):
                return part["text"].strip()[:80]
    return ""


async def refine_session_title(
    store: Any, session_id: str, subtitle: str, workspace: str
) -> str | None:
    """Record the first user text as the subtitle; never touch the title.

    The title is ``project · date`` — the honest thing a session can carry
    before it has any content — so this sets the SUBTITLE to the user's own
    words instead. That is where the topic belongs: the actual first message
    is more informative than any summary of it, and it cannot be wrong the way
    a mangled slug was.

    A title the user renamed is left alone, and so is the subtitle once set,
    so a resumed session keeps what it already shows.

    :param store: Conversation store.
    :param session_id: Session to refine.
    :param subtitle: First user text (the topic to show).
    :param workspace: Project display name (guard for the right session).
    :return: The new subtitle, or None when nothing needed refining.
    """
    text = (subtitle or "").strip()
    if not text:
        return None
    try:
        saved = await store.get(conversation_id=session_id)
    except LookupError:
        return None
    summary = saved.summary
    if summary.workspace != workspace:
        return None
    # Already carrying this topic: a re-render must not churn the row.
    if summary.subtitle.strip() == text:
        return None
    new_subtitle = text[:80]
    try:
        await store.name(
            source=summary, title=summary.title, subtitle=new_subtitle
        )
    except Exception as exc:
        logger.warning("Session title refine skipped: %s", exc, exc_info=True)
        return None
    return new_subtitle


async def ensure_session(
    store: Any,
    session_id: str,
    *,
    workspace: str,
    subtitle: str = "",
    model: str | None = None,
) -> Any:
    """Fetch a session, creating it (numbered per project) when missing.

    :param store: Conversation store.
    :param session_id: Stable session identifier.
    :param workspace: Project display name recorded on the session.
    :param subtitle: First user text recorded as subtitle.
    :param model: Active model recorded on the session.
    :return: The existing or new :class:`SessionSummary`.
    """
    try:
        saved = await store.get(conversation_id=session_id)
        return saved.summary
    except LookupError:
        pass
    # "project · date" and nothing else. A sequence number told the user
    # nothing and a slug derived from the first four words of an opening
    # sentence was worse than nothing ("out features look how" was the
    # literal front of a request about packaging). The topic lives in the
    # subtitle, set by refine_session_title from the message itself, and a
    # title the user renames always wins.
    summary = SessionSummary(
        id=session_id,
        title=fresh_title(workspace),
        subtitle=subtitle,
        workspace=workspace,
        updated_at=datetime.now(UTC),
        message_count=0,
        model=model or "",
        outcome="",
    )
    # Seeded with no messages: the record exists from here on, and the
    # first completed turn appends its tail to it.
    await store.save(summary=summary, messages=[])
    logger.info("Session created: %s (%s)", session_id, summary.title)
    return summary


async def record_turn(store: Any, session_id: str, messages: Any) -> Any | None:
    """Persist a completed turn's messages (one CAS retry on conflict).

    :param store: Conversation store.
    :param session_id: Session identifier.
    :param messages: ``ModelMessage`` list (e.g. ``result.all_messages()``).
    :return: Updated summary, or None when the session is gone/failing.
    """
    try:
        saved = await store.get(conversation_id=session_id)
    except LookupError:
        logger.warning("Session vanished, skipping save: %s", session_id)
        return None
    for _ in range(2):
        try:
            return await store.save(summary=saved.summary, messages=messages)
        except ConversationConflict:
            # NOTE: Another tab/process wrote first — reload fresh
            # revision and retry once, then give up loudly in logs.
            logger.warning("Session write conflict, retrying: %s", session_id)
            try:
                saved = await store.get(conversation_id=session_id)
            except LookupError:
                return None
    return None


async def compact_session(
    store: Any, session_id: str, *, model: str, focus: str | None = None
) -> dict[str, Any]:
    """Compact one session's stored history in place.

    The backend is stateless and the client re-sends the whole
    transcript every turn, so shrinking the *stored* messages is what
    actually carries: the adapter rebuilds context from the messages
    this writes, not from a Conversation object. The caller must then
    make the client reload the session, or the next turn re-sends the
    long version and the compaction is undone.

    :param store: Conversation store holding the session.
    :param session_id: Session to compact.
    :param model: Model id whose context window and tokenizer the
        strategy resolves against.
    :param focus: Optional instruction steering the summarizer.
    :return: Dict with ``before``/``after`` message counts and the
        compacted ``summary`` (None when there was nothing to do).
    :raises LookupError: When the session does not exist.
    """
    saved = await store.get(conversation_id=session_id)  # LookupError → 404
    messages = list(saved.messages)
    if not messages:
        return {"before": 0, "after": 0, "summary": saved.summary}

    from berg_agents.capabilities.context_capabilities import build_compaction
    from pydantic_ai_harness.compaction import compact_now

    strategy = build_compaction()
    if strategy is None:
        raise RuntimeError("compaction strategy unavailable")
    tokens_before = _estimate_tokens(messages, model)
    compacted = await compact_now(strategy, messages, model=model, focus=focus)
    if list(compacted) == messages:
        # The strategy declined (history already under target): report
        # honestly rather than claiming a compaction that did nothing.
        return {
            "before": len(messages),
            "after": len(messages),
            "summary": saved.summary,
            "tokens_before": tokens_before,
            "tokens_after": tokens_before}

    for _ in range(2):
        try:
            await store.save(summary=saved.summary, messages=compacted)
            break
        except ConversationConflict:
            logger.warning("Compact write conflict, retrying: %s", session_id)
            try:
                saved = await store.get(conversation_id=session_id)
            except LookupError:
                return {"before": len(messages), "after": len(messages)}
    else:  # pragma: no cover - conflict twice is a busy writer
        logger.warning("Compact gave up after conflict: %s", session_id)
        return {"before": len(messages), "after": len(messages)}

    # `store.save` returns the summary, not the stored record, so read
    # the persisted messages back rather than trusting a local value.
    after = len(list((await store.get(conversation_id=session_id)).messages))
    tokens_after = _estimate_tokens(compacted, model)
    logger.info(
        "Session %s compacted %d → %d messages (~%s → ~%s tokens)",
        session_id,
        len(messages),
        after,
        tokens_before,
        tokens_after,
    )
    return {
        "before": len(messages),
        "after": after,
        "summary": saved.summary,
        "tokens_before": tokens_before,
        "tokens_after": tokens_after}


def _estimate_tokens(messages: Any, model: str = "") -> int:
    """Rough token estimate for a message list (~4 chars per token).

    Deliberately approximate: it exists so a compaction can report
    how much it saved, not to gate one. The strategy's own trigger
    is the authority on whether compaction was needed.
    """
    total = 0
    for message in messages:
        parts = getattr(message, "parts", None) or []
        for part in parts:
            content = getattr(part, "content", None)
            if isinstance(content, str):
                total += len(content)
            elif content is not None:
                total += len(str(content))
            args = getattr(part, "args", None)
            if args:
                total += len(str(args))
    return total // 4
