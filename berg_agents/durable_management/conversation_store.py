# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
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

"""Server-side chat sessions: the ``SessionStore`` adapter.

One store — the harness's ``PostgresConversationStore`` on berg's own
Postgres — behind berg's session API (``listing``/``get``/``save``/
``name``/``delete``); this module is the only place that knows both
shapes. A save walks the recorded chain's longest common prefix and
writes the tail, so a replayed pass appends nothing.

Sessions are global, not per-project. Identity is stable; only the
title evolves.
"""

from __future__ import annotations

import asyncio
import dataclasses
from datetime import UTC, datetime
import json
from pathlib import Path
import re
from typing import Any
from uuid import uuid4

from berg_agents.agent_utilities.agent_card import DEFAULT_AGENT
from berg_agents.config.paths import project_name as paths_project_name
from berg_agents.config.paths import resolve_config_dir
from berg_agents.durable_management import postgres
from loguru import logger
from pydantic_ai.conversation_store import (
    ConversationConflict,
    ConversationEntry,
    ConversationRecord,
)
from pydantic_ai_harness.conversation_store import PostgresConversationStore

#: How many times ``record_turn`` tries to land its write before treating
#: the loss as a failure. The first attempt is the optimistic one; the
#: rest exist because a cross-process writer (a durable task host is its
#: own process) can move the revision between Berg's read and its write.
#: Three covers that race without a retry storm on the record.
_SAVE_ATTEMPTS = 3

#: Seconds to wait before each retry, scaled by attempt number. Linear
#: backoff: the competing writer is mid-flight, and hammering the same
#: revision just conflicts again.
_SAVE_BACKOFF_SECONDS = 0.05

#: Sentinel for "leave the recorded deferred state alone" on a record
#: write. A parked run passes its own requests instead, and a resume that
#: consumed a park passes ``None``, so the park and the messages it
#: belongs to are written together.
KEEP_DEFERRED: Any = object()

#: Session ids must stay narrow (they become filenames/keys). The cap is
#: sized for a id that names its project: a 32-character unique part, the
#: ``__`` separator, and a project id (itself capped at 64) — 128 keeps the
#: suffix from ever being the reason an otherwise valid id is rejected.
_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_:-]{0,127}")

#: Cache keyed by the global dir (one cache entry, by design).
_stores: dict[str, Any] = {}


def _active_file(root_dir: str | Path) -> Path:
    """Path of the active-session pointer inside the config dir."""
    return resolve_config_dir(root_dir) / "active_session"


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
            "Active session pointer unwritable: {}", exc, exc_info=True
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
    pool = postgres.pool()
    if pool is None:
        raise RuntimeError(
            "the durable host is not started in this process; "
            "await attach_pool() (or start the host) before the store"
        )
    return pool


async def attach_pool() -> Any:
    """Give this standalone process a pool for the conversation store.

    For scripts and proofs that are not the server: one pool against
    berg's own database, started the same way the app's lifespan starts
    it. Closing it is the caller's business.

    :return: The attached pool.
    """
    return await postgres.start()


def _store_key() -> str:
    """Cache key for the one conversation store.

    The store is per-process and per-pool: a restarted host gets a fresh
    pool, so a cached store bound to the closed one must not survive it.
    """
    return f"postgres:{id(postgres.pool())}"


def _conversation_state(record: Any) -> dict[str, Any]:
    """The berg fields a record's metadata carries beside its messages.

    ``ConversationRecord`` has no berg summary of its own — title and
    metadata are its details — so the fields the sessions API reads back
    (subtitle, workspace, model, agent, outcome, message count) live here.
    """
    metadata = record.metadata if isinstance(record.metadata, dict) else {}
    return {
        "subtitle": str(metadata.get("subtitle") or ""),
        "workspace": str(metadata.get("workspace") or ""),
        "model": str(metadata.get("model") or ""),
        "agent": str(metadata.get("agent") or ""),
        "agent_models": {
            str(agent): str(model).strip()
            for agent, model in (metadata.get("agent_models") or {}).items()
            if str(agent).strip() and str(model).strip()
        }
        if isinstance(metadata.get("agent_models"), dict)
        else {},
        "outcome": str(metadata.get("outcome") or ""),
        "parent": str(metadata.get("parent") or ""),
        "message_count": int(metadata.get("message_count") or 0)}


@dataclasses.dataclass
class SessionSummary:
    """One session as the sessions API reads it.

    Deliberately NOT the harness's own summary type: berg's fields
    (subtitle, workspace, model, agent, outcome) ride the record's
    metadata, and this is the shape the routes and the UI already
    consume.
    """

    id: str
    title: str
    subtitle: str
    workspace: str
    updated_at: datetime
    message_count: int
    model: str
    #: The agent this session's turns run under, so re-opening it selects
    #: the same one instead of whatever the last chat used.
    agent: str = ""
    #: Per-agent MODEL choices this session made, keyed by agent id. An
    #: absent agent falls back to the project's persisted default, so only
    #: what DIFFERS is stored — an empty value is never written.
    agent_models: dict[str, str] = dataclasses.field(default_factory=dict)
    outcome: str = ""
    #: The session that spawned this one, when it is a delegated peer's
    #: own conversation. The sidebar nests a peer under its lead with it;
    #: an empty value is a root session.
    parent: str = ""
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


def conversation_has_unsettled_calls(messages: list[Any]) -> bool:
    """True when any tool call in the history has no matching return.

    The store's ``deferred_tool_requests`` slot only knows about parks the
    current build stamped; a peer parked by an older build is invisible
    there. Scanning the transcript itself lets the restore path treat the
    two the same.
    """
    from pydantic_ai.messages import ToolCallPart, ToolReturnPart

    called: set[str] = set()
    returned: set[str] = set()
    for message in messages:
        for part in getattr(message, "parts", None) or []:
            if isinstance(part, ToolCallPart):
                call_id = str(getattr(part, "tool_call_id", "") or "")
                if call_id:
                    called.add(call_id)
            elif isinstance(part, ToolReturnPart):
                returned.add(str(getattr(part, "tool_call_id", "") or ""))
    return bool(called - returned)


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
        agent=state["agent"],
        agent_models=state["agent_models"],
        outcome=state["outcome"],
        parent=state["parent"],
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

        The protocol store returns records only, so the search is over the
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
                    "History scan skipped {}: {}", record.conversation_id, exc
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
        self,
        *,
        summary: SessionSummary,
        messages: list[Any],
        deferred: Any = KEEP_DEFERRED,
    ) -> SessionSummary:
        """Commit a session's full message list (one CAS retry).

        Replace-semantics for the tail only: the list IS the recorded
        conversation, and the longest prefix it shares with the recorded
        chain is kept; the rest is appended. Compaction never rewrites
        this store — the record holds the originals plus what the turns
        added, and a shorter list is appended to the recorded chain,
        never substituted for it.

        :param summary: The session summary to persist.
        :param messages: The conversation, as model messages.
        :param deferred: The calls the conversation is waiting on, when the
            caller has them: a run that ends parked writes its messages and
            its park in this ONE record write, so no reader ever sees the
            messages without the decision they belong to. ``KEEP_DEFERRED``
            leaves the recorded state alone and ``None`` clears it.
        :raises ConversationConflict: When another writer moved the record
            first — the caller retries from a fresh read.
        """
        record = await self._store.read_record(summary.id)
        existing = (
            await self._store.read_history(record.head_id)
            if record is not None and record.head_id
            else []
        )
        if len(messages) < len(existing):
            # A turn that started from nothing would otherwise commit
            # only its own fresh messages and erase the recorded chain:
            # keep the record, append what the turn produced.
            messages = [entry.message for entry in existing] + list(messages)
        now = datetime.now(UTC)
        preserved = _extra_metadata(record)
        if record is None:
            record = ConversationRecord(
                conversation_id=summary.id,
                head_id=None,
                title=summary.title,
                metadata=_metadata_for(
                    summary, len(messages), now, preserve=preserved
                ),
                updated_at=now,
            )
            expected = None
        else:
            record = dataclasses.replace(
                record,
                title=summary.title,
                metadata=_metadata_for(
                    summary, len(messages), now, preserve=preserved
                ),
                updated_at=now,
            )
            expected = str(record.revision)
        if deferred is not KEEP_DEFERRED:
            # The park rides the same write as the messages it belongs to:
            # a reader (or a restart) never sees one without the other.
            record = dataclasses.replace(
                record, deferred_tool_requests=deferred
            )
        tail = _tail_entries(existing, messages)
        record.head_id = (
            tail[-1].id if tail else (existing[-1].id if existing else None)
        )
        await self._store.write_record(
            record, new_entries=tail, expected_revision=expected
        )
        # The record's own JSON carries the metadata, but a reader gets it
        # back from the metadata COLUMN, which the record write only fills
        # at insert time. Writing the details through the store's own
        # channel keeps the two in step, so a saved session's message count
        # survives the reload instead of reading as the count it was
        # created with.
        details = {
            "title": summary.title,
            "metadata": _metadata_for(
                summary, len(messages), now, preserve=preserved
            )}
        record = await self._store.write_details(
            summary.id, details, expected_revision=str(record.revision)
        )
        return _summary_from_record(record)

    async def name(
        self, *, source: SessionSummary, title: str, subtitle: str
    ) -> SessionSummary:
        """Rename a session (and set its subtitle), CAS-guarded.

        ``write_details``, not ``write_record``: the store's UPDATE branch
        writes revision, head, scope and the record blob but not the
        ``title`` column the reader answers from - so a rename through
        ``write_record`` returned the new title and then read back the old
        one. That is the rename button saving and then losing the title.
        """
        record = await self._store.read_record(source.id)
        if record is None:
            raise LookupError(source.id)
        metadata = _metadata_for(
            source,
            record.metadata.get("message_count", 0)
            if isinstance(record.metadata, dict)
            else 0,
            record.updated_at,
            subtitle=subtitle,
            preserve=_extra_metadata(record),
        )
        written = await self._store.write_details(
            source.id,
            {"title": title, "metadata": metadata},
            expected_revision=str(record.revision),
        )
        return _summary_from_record(written)

    async def select(
        self,
        *,
        source: SessionSummary,
        agent: str | None = None,
        agent_models: dict[str, str] | None = None,
    ) -> SessionSummary:
        """Record which agent and per-agent models this session runs under.

        What a conversation runs under is the session's own choice, so it
        rides the record rather than a process-global picker: opening the
        session again - from history, a link, a fork - runs what it ran,
        and the pickers show what was chosen.

        The model is also recorded per message by the run itself
        (``ModelResponse.model_id``), so this is the choice, not the
        history of what ran; the two agree unless the user changed it
        after the last turn, which is exactly what the picker should show.

        :param source: The session's current summary.
        :param agent: Agent id the session runs as, or None to leave the
            recorded one untouched. "" is the default chat agent.
        :param agent_models: Per-agent model choices to MERGE onto the
            recorded map. An empty value clears that agent's row back to
            the project default rather than pinning it to the blank; None
            leaves the map untouched.
        :return: The updated summary.
        """
        record = await self._store.read_record(source.id)
        if record is None:
            raise LookupError(source.id)
        count = (
            record.metadata.get("message_count", 0)
            if isinstance(record.metadata, dict)
            else 0
        )
        # A half that is not sent keeps what the record already holds: the
        # record is the truth, so a picker that changes only the model
        # cannot clear the agent.
        # Merge, not replace: the drawer sends only the rows it changed, and a
        # half that is not sent keeps what the record already holds. An
        # empty value clears that row - "not chosen" is the ABSENCE of a
        # row, so a cleared choice is a row removed.
        merged_models = dict(source.agent_models)
        for agent_id, model in (agent_models or {}).items():
            name = str(agent_id).strip()
            if not name:
                continue
            value = str(model).strip()
            if value:
                merged_models[name] = value
            else:
                merged_models.pop(name, None)
        updated = dataclasses.replace(
            source,
            agent=source.agent if agent is None else agent,
            # The DEFAULT agent's row is what the single-model field answers,
            # so the two can never disagree. The key is the CONSTANT, not a
            # literal: when the default agent was renamed from "chat" to
            # "general" this literal kept reading a key nothing writes any
            # more, so every pick fell through to the old model - the chat
            # ran the model it was built with, and the header showed
            # "Select provider", no matter how often the drawer saved.
            model=merged_models.get(DEFAULT_AGENT, source.model),
            agent_models=merged_models,
        )
        record = dataclasses.replace(
            record,
            title=updated.title,
            metadata=_metadata_for(
                updated,
                count,
                record.updated_at,
                subtitle=updated.subtitle,
                preserve=_extra_metadata(record),
            ),
            updated_at=datetime.now(UTC),
        )
        await self._store.write_record(
            record, new_entries=(), expected_revision=str(record.revision)
        )
        # The metadata COLUMN is what a reader gets back, and the record
        # write only fills it at insert time - so the details go through
        # the store's own channel, as save() does.
        record = await self._store.write_details(
            source.id,
            {
                "title": updated.title,
                "metadata": _metadata_for(
                    updated,
                    count,
                    record.updated_at,
                    subtitle=updated.subtitle,
                    preserve=_extra_metadata(record),
                )},
            expected_revision=str(record.revision),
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
                "Conversation state save conflicted: {}", conversation_id
            )

    async def save_working_history(
        self, conversation_id: str, messages: list[Any]
    ) -> bool:
        """Carry the model's working view on the record's metadata.

        The view is derived state: the recorded originals stay the
        history. Written through the same CAS path as the rest of the
        record's sidecar state; a lost race keeps the older view, which
        only costs the next turn one extra compaction.

        :param conversation_id: Session owning the view.
        :param messages: The pass's post-compaction messages.
        :return: True when the view was written.
        """
        from berg_agents.durable_management.working_history import (
            WORKING_HISTORY_KEY,
            dump,
        )

        record = await self._store.read_record(conversation_id)
        if record is None:
            return False
        metadata = (
            dict(record.metadata) if isinstance(record.metadata, dict) else {}
        )
        metadata[WORKING_HISTORY_KEY] = dump(messages)
        record = dataclasses.replace(
            record, metadata=metadata, updated_at=datetime.now(UTC)
        )
        try:
            await self._store.write_record(
                record, new_entries=(), expected_revision=str(record.revision)
            )
        except ConversationConflict:
            logger.warning(
                "Working history save conflicted: {}", conversation_id
            )
            return False
        return True

    async def working_history(self, conversation_id: str) -> list[Any] | None:
        """Read the model's working view, or ``None`` to use the record.

        :param conversation_id: Session whose view is wanted.
        :return: Validated messages, or ``None`` when absent/unreadable.
        """
        from berg_agents.durable_management.working_history import (
            WORKING_HISTORY_KEY,
            load,
        )

        record = await self._store.read_record(conversation_id)
        if record is None:
            return None
        metadata = record.metadata if isinstance(record.metadata, dict) else {}
        return load(metadata.get(WORKING_HISTORY_KEY))

    async def stop_parked(
        self, conversation_id: str, detail: str
    ) -> dict[str, str | int] | None:
        """Clear a durable park and record the stop on the record.

        A run stopped after its process died leaves its deferred calls on
        the record, and the status endpoint reports them as waiting - a
        reload brings the cards back even though the user pressed Stop.
        This is the durable half of the Stop button: it clears the calls
        the conversation is parked on, clears any peer parks under it the
        same way, and writes a ``stop`` marker next to the record's other
        metadata, which the status route reports as the cancelled outcome.
        The marker is not rebuilt by the next save (turn writes
        reconstruct the metadata from its known keys), so it never
        outlives the turn that follows the stop. Peer records get the
        same marker, which does outlive the stop: a stopped peer's
        transcript still names its unanswered call, and the durable
        peer-park scan must not read that as a card waiting for the user.

        Two writes, park first: the calls live in the record blob and the
        marker in the metadata column, and no single call writes both. A
        lost marker costs the "stopped" notice, never the cleared park; a
        marker outliving its park is impossible because clearing the park
        is step one.

        :param conversation_id: The session to stop.
        :param detail: Why the run was stopped; carried to the status.
        :return: The recorded stop marker, or ``None`` when nothing is
            parked (or the stop could not be recorded).
        """
        # "peers" is a count, so the marker's values are not all strings.
        stop_marker: dict[str, str | int] = {
            "detail": detail,
            "at": datetime.now(UTC).isoformat()}
        marker = None
        for attempt in range(_SAVE_ATTEMPTS):
            record = await self._store.read_record(conversation_id)
            if record is None:
                break
            if getattr(record, "deferred_tool_requests", None) is None:
                # The parent is not parked itself; peer parks can still
                # be cleared below.
                break
            try:
                cleared = dataclasses.replace(
                    record,
                    deferred_tool_requests=None,
                    updated_at=datetime.now(UTC),
                )
                await self._store.write_record(
                    cleared,
                    new_entries=(),
                    expected_revision=str(record.revision),
                )
            except ConversationConflict:
                if attempt == _SAVE_ATTEMPTS - 1:
                    raise
                await asyncio.sleep(_SAVE_BACKOFF_SECONDS * (attempt + 1))
                continue
            marker = dict(stop_marker)
            metadata = (
                dict(record.metadata)
                if isinstance(record.metadata, dict)
                else {}
            )
            metadata["stop"] = json.dumps(marker, sort_keys=True)
            try:
                await self._store.write_details(
                    conversation_id,
                    {"metadata": metadata},
                    expected_revision=str(record.revision),
                )
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the park is already clear; only the marker is lost
                logger.warning(
                    "stop marker for {} not written: {}", conversation_id, exc
                )
            break
        # Peers of a parked parent park on their own calls; a stop means
        # none of them gets answered, so clear their parks too, and leave a
        # stop marker on each record: a peer's transcript still names its
        # unanswered call, and the durable scan must not read that as a
        # park waiting for the user after the tree was explicitly stopped.
        peers_cleared = 0
        child_marker = json.dumps(stop_marker, sort_keys=True)
        try:
            for child in await child_runs(conversation_id):
                child_id = child["conversation_id"]
                try:
                    await self.merge_metadata(child_id, {"stop": child_marker})
                except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - one peer must not block the rest
                    logger.warning(
                        "peer stop marker skipped for {}: {}", child_id, exc
                    )
                try:
                    if await self.clear_parked(child_id):
                        peers_cleared += 1
                except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - one peer must not block the rest
                    logger.warning(
                        "peer park clear skipped for {}: {}", child_id, exc
                    )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - advisory scan; the parent's own clear stands
            logger.warning(
                "peer park scan skipped for {}: {}", conversation_id, exc
            )
        if marker is None:
            if peers_cleared:
                return {
                    "detail": detail,
                    "at": datetime.now(UTC).isoformat(),
                    "peers": peers_cleared}
            return None
        marker["peers"] = peers_cleared
        return marker

    async def merge_metadata(
        self, conversation_id: str, mapping: dict[str, Any]
    ) -> bool:
        """Merge keys into the record's metadata, leaving the rest alone.

        Shallow merge under one CAS: only the named keys are written, the
        rest of the metadata survives. A peer's rebuild spec rides here
        rather than in a new table.

        :param conversation_id: The session to update.
        :param mapping: Keys to set (or overwrite) in the metadata.
        :return: Whether the write landed (False on repeated conflicts).
        """
        for attempt in range(_SAVE_ATTEMPTS):
            record = await self._store.read_record(conversation_id)
            if record is None:
                return False
            metadata = (
                dict(record.metadata)
                if isinstance(record.metadata, dict)
                else {}
            )
            if all(
                metadata.get(key) == value for key, value in mapping.items()
            ):
                return True
            metadata.update(mapping)
            try:
                await self._store.write_details(
                    conversation_id,
                    {"metadata": metadata},
                    expected_revision=str(record.revision),
                )
            except ConversationConflict:
                if attempt == _SAVE_ATTEMPTS - 1:
                    raise
                await asyncio.sleep(_SAVE_BACKOFF_SECONDS * (attempt + 1))
                continue
            return True
        return False

    async def record_view(self, conversation_id: str) -> dict[str, Any] | None:
        """A cheap view of a record's durable state, without its messages.

        The status path reads this on every poll: the deferred requests and
        the metadata (agent, rebuild spec, parked-peer linkage) are all it
        needs, and a full transcript load would bury it.

        :param conversation_id: The session to inspect.
        :return: ``{"deferred": ..., "metadata": {...}}``, or ``None`` when
            the record cannot be read.
        """
        try:
            record = await self._store.read_record(conversation_id)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a status read must not 500
            logger.warning(
                "record view skipped for {}: {}", conversation_id, exc
            )
            return None
        if record is None:
            return None
        from berg_agents.durable_management.working_history import (
            WORKING_HISTORY_KEY,
        )

        metadata = (
            dict(record.metadata) if isinstance(record.metadata, dict) else {}
        )
        # The working view is a full message list: status polling must not
        # copy it on every request. It has its own read path.
        metadata.pop(WORKING_HISTORY_KEY, None)
        return {
            "deferred": getattr(record, "deferred_tool_requests", None),
            "metadata": metadata}

    async def clear_parked(self, conversation_id: str) -> bool:
        """Clear one conversation's parked calls, leaving the rest alone.

        The delegated peer of a stopped session parks on the same gate
        the parent does; clearing only the parent would leave the peer
        waiting on a decision nobody will come back to, so the stop
        walks the tree and clears these too.

        :param conversation_id: The session to unpark.
        :return: Whether a park was cleared.
        """
        for attempt in range(_SAVE_ATTEMPTS):
            record = await self._store.read_record(conversation_id)
            if record is None or record.deferred_tool_requests is None:
                return False
            try:
                cleared = dataclasses.replace(
                    record,
                    deferred_tool_requests=None,
                    updated_at=datetime.now(UTC),
                )
                await self._store.write_record(
                    cleared,
                    new_entries=(),
                    expected_revision=str(record.revision),
                )
            except ConversationConflict:
                if attempt == _SAVE_ATTEMPTS - 1:
                    raise
                await asyncio.sleep(_SAVE_BACKOFF_SECONDS * (attempt + 1))
                continue
            return True
        return False

    async def parked_session_ids(self, limit: int = 20) -> list[str]:
        """Sessions whose record still carries parked deferred calls.

        Newest first, bounded by ``limit`` — the boot-time sweep looks at
        recent parks, not the whole history.

        :param limit: How many recent records to inspect.
        :return: The session ids whose record holds parked calls.
        """
        try:
            records = await self._store.read_records(limit=limit)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the sweep is advisory
            logger.warning("parked session scan skipped: {}", exc)
            return []
        parked: list[str] = []
        for record in records:
            deferred = getattr(record, "deferred_tool_requests", None)
            if deferred is None:
                continue
            calls = getattr(deferred, "approvals", None) or []
            calls = list(calls) + list(getattr(deferred, "calls", None) or [])
            if calls:
                parked.append(str(record.conversation_id))
        return parked

    async def stop_marker(self, conversation_id: str) -> dict[str, str] | None:
        """The stop marker recorded for a session, or ``None``.

        Read-only counterpart to :meth:`stop_parked`; the status route
        reports the marker as the cancelled outcome, matching what a
        live stop leaves behind.

        :param conversation_id: The session to inspect.
        :return: ``{"detail": ...}`` when a stop was recorded, else
            ``None``. A record that cannot be read yields ``None``.
        """
        try:
            record = await self._store.read_record(conversation_id)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a status read must not 500
            logger.warning(
                "stop marker read skipped for {}: {}", conversation_id, exc
            )
            return None
        metadata = getattr(record, "metadata", None) if record else None
        if not isinstance(metadata, dict):
            return None
        raw = metadata.get("stop")
        if not isinstance(raw, str) or not raw:
            return None
        try:
            marker = json.loads(raw)
        except ValueError:
            return None
        if not isinstance(marker, dict):
            return None
        return {"detail": str(marker.get("detail") or "stopped by user")}


def _extra_metadata(record: Any) -> dict[str, Any]:
    """The metadata keys berg's summary does not own, preserved on save.

    Peers survive a rewrite: rebuild spec, final output. The stop marker
    is the one deliberate exception — it is a one-turn notice, cleared by
    the next save so the cancelled outcome does not outlive the turn that
    follows the stop.
    """
    if record is None or not isinstance(record.metadata, dict):
        return {}
    owned = {
        "subtitle",
        "workspace",
        "model",
        "agent",
        "agent_models",
        "outcome",
        "parent",
        "message_count",
        "stop"}
    return {k: v for k, v in record.metadata.items() if k not in owned}


def _metadata_for(
    summary: SessionSummary,
    message_count: int,
    updated_at: datetime,
    *,
    subtitle: str | None = None,
    preserve: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The record metadata berg's summary fields live in."""
    merged = dict(preserve) if preserve else {}
    merged.update({
        "subtitle": summary.subtitle if subtitle is None else subtitle,
        "workspace": summary.workspace,
        "model": summary.model,
        "agent": summary.agent,
        "agent_models": dict(getattr(summary, "agent_models", {}) or {}),
        "outcome": summary.outcome,
        "parent": str(getattr(summary, "parent", "") or ""),
        "message_count": message_count})
    return merged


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
    """Display name for a project root - paths.py owns the rule."""
    return paths_project_name(root_dir or None)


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
        # The conversation's own agent: what its turns run under, so a
        # resume runs what it ran rather than whatever the last chat
        # happened to select.
        "agent": summary.agent,
        # The per-agent model choices this session made. An agent absent
        # from the map keeps the tier default, so only what DIFFERS is
        # here — and the settings drawer reads what it saved back from
        # the PATCH answer rather than needing a second GET.
        "agent_models": dict(getattr(summary, "agent_models", {}) or {}),
        "outcome": summary.outcome,
        # The sidebar nests a delegated peer under the session that spawned
        # it; a root session carries an empty value.
        "parent": str(getattr(summary, "parent", "") or "")}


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
        logger.warning("Session title refine skipped: {}", exc, exc_info=True)
        return None
    return new_subtitle


async def ensure_session(
    store: Any,
    session_id: str,
    *,
    workspace: str,
    subtitle: str = "",
    model: str | None = None,
    agent: str = "",
    parent: str = "",
) -> Any:
    """Fetch a session, creating it (numbered per project) when missing.

    :param store: Conversation store.
    :param session_id: Stable session identifier.
    :param workspace: Project display name recorded on the session.
    :param subtitle: First user text recorded as subtitle.
    :param model: Active model recorded on the session.
    :param agent: Agent the session runs under, recorded at creation. Only
        applied when the session is created; a record that exists keeps its
        own (possibly user-chosen) agent.
    :param parent: The session that spawned this one, when this is a
        delegated peer's own session. Recorded at creation so the sidebar
        can nest it under its lead.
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
        agent=agent or "",
        outcome="",
        parent=parent or "",
    )
    # Seeded with no messages: the record exists from here on, and the
    # first completed turn appends its tail to it.
    await store.save(summary=summary, messages=[])
    logger.info("Session created: {} ({})", session_id, summary.title)
    return summary


async def child_runs(session_id: str) -> list[dict[str, str]]:
    """Every run spawned (transitively) inside a session, oldest first.

    Used to find parked peer runs under a session: the parent's pass
    names its children through ``parent_run_id``. Depth-capped so a
    pathological chain cannot walk the whole table.

    :return: ``[{"conversation_id", "agent_name", "run_id", "parent_run_id"}]``
    """
    from berg_agents.durable_management import step_store

    children: list[dict[str, str]] = []
    seen: set[str] = set()
    frontier = [session_id]
    for _ in range(4):
        next_frontier: list[str] = []
        for current in frontier:
            try:
                own = await step_store.step_store().list_runs(
                    conversation_id=current
                )
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - lineage is advisory
                logger.info("child run scan skipped for {}: {}", current, exc)
                continue
            for run in own or []:
                run_id = str(getattr(run, "run_id", "") or "")
                if not run_id:
                    continue
                try:
                    delegated = await step_store.step_store().list_runs(
                        parent_run_id=run_id
                    )
                except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - lineage is advisory
                    logger.info(
                        "child run scan skipped for {}: {}", run_id, exc
                    )
                    continue
                for child_run in delegated or []:
                    child_id = str(getattr(child_run, "run_id", "") or "")
                    conversation = str(
                        getattr(child_run, "conversation_id", "") or ""
                    )
                    if not child_id or not conversation or child_id in seen:
                        continue
                    seen.add(child_id)
                    children.append({
                        "conversation_id": conversation,
                        "agent_name": str(
                            getattr(child_run, "agent_name", "") or ""
                        ),
                        "run_id": child_id,
                        "parent_run_id": str(
                            getattr(child_run, "parent_run_id", "") or ""
                        ),
                        "started_at": str(
                            getattr(child_run, "started_at", "") or ""
                        )})
                    next_frontier.append(conversation)
        frontier = next_frontier
        if not frontier:
            break
    children.sort(key=lambda c: (c["started_at"], c["run_id"]))
    return children


async def record_turn(
    store: Any, session_id: str, messages: Any, *, deferred: Any = KEEP_DEFERRED
) -> Any | None:
    """Persist a completed turn's messages, retrying a write conflict.

    A lost write is a data-loss event, so it can never be silent: a
    session whose turn fails to persist loses that turn's messages the
    moment the client reloads, and the user sees their conversation
    simply end. Returning ``None`` did exactly that — ``None`` is not an
    exception, so the caller's ``except`` never fired and the pass
    continued as if it had saved.

    NOTE: this is NOT what made the turns disappear. The turns that
    vanished died on a provider error before a pass ever finished, so
    nothing reached this function at all (see the run's failure in
    ``step_persistence_events.error``). The write path was a real
    defect found while looking; it was not the reported bug.

    :param store: Conversation store.
    :param session_id: Session identifier.
    :param messages: ``ModelMessage`` list (e.g. ``result.all_messages()``).
    :param deferred: The park the messages end on, when the caller knows
        it: written with them in one record write (see
        :meth:`SessionStore.save`). ``KEEP_DEFERRED`` leaves the recorded
        park alone; ``None`` clears it.
    :return: Updated summary.
    :raises RuntimeError: When the write cannot be made to land after
        every attempt, naming the session and the attempts spent.
    """
    try:
        saved = await store.get(conversation_id=session_id)
    except LookupError:
        # A session that no longer exists cannot be written to, and that
        # is a deletion rather than a loss: it is the one case where
        # there is nothing to report.
        logger.warning("Session vanished, skipping save: {}", session_id)
        return None

    # Serialize THIS process's writes to this session. Everything here
    # runs in the one backend process: the live run persists after each
    # pass, the usage/state save rides the same record, and a restore
    # can backfill it while a pass is streaming. The lock removes that
    # race at its source instead of recovering from it. It is per-process
    # only, which is why the CAS retry below stays.
    from berg_agents.durable_management.session_write_lock import (
        session_write_lock,
    )

    async with session_write_lock(session_id):
        # Re-read inside the lock: a write made while this coroutine
        # waited for it changed the revision, and saving against a
        # stale one is the conflict being avoided.
        saved = await store.get(conversation_id=session_id)
        attempts = _SAVE_ATTEMPTS
        for attempt in range(attempts):
            try:
                return await store.save(
                    summary=saved.summary, messages=messages, deferred=deferred
                )
            except ConversationConflict:
                if attempt == attempts - 1:
                    break
                # Back off before re-reading: the competing writer is
                # mid-flight, and retrying into it just conflicts again.
                await asyncio.sleep(_SAVE_BACKOFF_SECONDS * (attempt + 1))
                logger.warning(
                    "Session write conflict (attempt {}/{}): {}",
                    attempt + 1,
                    attempts,
                    session_id,
                )
                try:
                    saved = await store.get(conversation_id=session_id)
                except LookupError:
                    logger.warning("Session vanished mid-save: {}", session_id)
                    return None
    # Unreachable in the common case; the only way here is a conflict on
    # every attempt.
    raise RuntimeError(
        f"Session {session_id} could not be written after {attempts} "
        f"attempts (write conflict); this turn's messages were NOT saved"
    )


async def compact_session(
    store: Any, session_id: str, *, model: str, focus: str | None = None
) -> dict[str, Any]:
    """Estimate what compaction would do; never rewrite the stored history.

    Compaction is per model request: each request is sent compacted
    against the model's window, and the recorded conversation keeps the
    originals plus whatever turns added. The stored record is therefore
    never rewritten by this function — the command only reports how far
    past the target the session sits and how much a compaction would
    reclaim, so the estimate is visible without mutating anything.

    :param store: Conversation store holding the session.
    :param session_id: Session to compact.
    :param model: Model id whose context window and tokenizer the
        strategy resolves against.
    :param focus: Optional instruction steering the summarizer.
    :return: Dict with ``before``/``after`` message counts, the token
        estimates, and a ``note`` saying the history was left untouched.
    :raises LookupError: When the session does not exist.
    """
    saved = await store.get(conversation_id=session_id)  # LookupError → 404
    messages = list(saved.messages)
    if not messages:
        return {
            "before": 0,
            "after": 0,
            "summary": saved.summary,
            "tokens_before": 0,
            "tokens_after": 0,
            "persisted": False,
            "note": "nothing to compact"}

    from berg_agents.capabilities.context_capabilities import build_compaction
    from pydantic_ai_harness.compaction import compact_now

    strategy = build_compaction()
    if strategy is None:
        raise RuntimeError("compaction strategy unavailable")
    tokens_before = _estimate_tokens(messages, model)
    compacted = await compact_now(strategy, messages, model=model, focus=focus)
    tokens_after = _estimate_tokens(list(compacted), model)
    logger.info(
        "Session {} compaction estimate {} → {} messages (~{} → ~{} tokens); "
        "history left untouched",
        session_id,
        len(messages),
        len(compacted),
        tokens_before,
        tokens_after,
    )
    return {
        "before": len(messages),
        "after": len(compacted),
        "summary": saved.summary,
        "tokens_before": tokens_before,
        "tokens_after": tokens_after,
        "persisted": False,
        "note": (
            "history is never rewritten; compaction is applied to each "
            "model request, not to the record"
        )}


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
