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

"""Session endpoints.

Extracted from ``create_router`` — one concern per module. Server-side
chat sessions: list, create, current, get (restore), rename, delete.
"""

from __future__ import annotations

from typing import Any, Literal

from berg_agents.agent_utilities.agent_card import DEFAULT_AGENT
from berg_agents.core.harness import Harness
from berg_agents.durable_management.projects import resolve_project
from berg_agents.ui import context_usage
from berg_agents.ui.live_run import get as live_run_for
from berg_agents.ui.schemas import (
    SessionCreateRequest,
    SessionRenameRequest,
    SessionSelectionRequest,
)
from berg_agents.ui.sessions import SessionManager
from fastapi import APIRouter, HTTPException
from loguru import logger

# Registered here as well as at app boot: this is the module that reads
# stored sessions, and the warning fires on deserialization. A class the
# registry does not know falls back to ``UnknownCapabilityPart``, so the
# part is imported by the reader too - it cannot depend on something else
# having been imported first.
from pydantic_ai_harness.peers import PeerMessagePart, read_peer_message  # ruff: ignore[unused-import] - registration, not use


def _unique_ui_message_id(
    msg: Any, role: Literal["system", "user", "assistant"], index: int
) -> str:
    """Message ids for restored sessions (React keys + SDK identity).

    The adapter default restores the original client id per ModelMessage —
    but one ModelRequest carrying both system and user parts dumps to TWO
    UIMessages with that same id, which React rejects as duplicate keys.
    Namespacing by role keeps ids deterministic (stable across reloads)
    and unique.
    """
    # NOTE: Reuses the adapter default, then disambiguates. Same reader
    # the chat path uses, so restored ids stay consistent with live ones.
    from pydantic_ai.ui.vercel_ai._adapter import _generate_message_id  # ruff: ignore[import-private-name]

    return f"{_generate_message_id(msg, role, index)}-{role}-{index}"


def prepare_new_chat(
    sessions: SessionManager, request: SessionCreateRequest | None
) -> dict[str, Any]:
    """Prepare a new chat: its title, and nothing else.

    A durable session's id is its task id, which does not exist until its
    run does. Minting one here created a second id — and, when the client
    sent it back on its first message, a second transcript header — that
    the first turn then orphaned: one conversation, two files. The session
    itself is created the moment its run is adopted, and the id the client
    holds from then on is the task's.

    :param sessions: Session manager (workspace root + active model).
    :param request: Optional explicit title.
    :return: The new chat's title, with no session to name yet.
    """
    from berg_agents.durable_management import conversation_store

    root = sessions._harness_root_dir()
    workspace = conversation_store.project_name(root)
    if request and request.title and request.title.strip():
        title = request.title.strip()[:80]
    else:
        title = conversation_store.fresh_title(workspace)
    # A fresh chat is not the old session: clear the convergence pointer
    # so another window adopting "current" - and this tab's own
    # resume-on-mount - do not reopen the previous conversation.
    conversation_store.set_active_session(root, None)
    return {"title": title}


def context_usage_for(
    sessions: SessionManager, session_id: str | None
) -> dict[str, Any]:
    """Live context-window usage for one session.

    Answers "how full is my context, and is compaction coming?" — which
    the user otherwise only discovers when their history is suddenly
    shorter.

    :param sessions: Session manager (active model names the gauge).
    :param session_id: Session to report on; the active one when omitted.
    :return: The reading, or null usage when this session has made no
        model request yet.
    """
    from berg_agents.durable_management import conversation_store
    from berg_agents.ui import context_usage

    target = session_id or conversation_store.get_active_session(
        sessions._harness_root_dir()
    )
    usage = context_usage.latest(target)
    return {
        "session_id": target,
        "usage": {
            **usage,
            # A session id alone is not usage: report the session's model
            # so the gauge can name what it is measuring.
            "model": sessions.agent_model(DEFAULT_AGENT)}
        if usage
        else None}


async def list_sessions_for(
    sessions: SessionManager, *, q: str, limit: int
) -> dict[str, Any]:
    """List server-side chat sessions (newest first, searchable).

    The authoritative session list for every browser: unlike the
    localStorage snapshots, these survive profile switches.

    :param sessions: Session manager (workspace root).
    :param q: Full-text filter over titles and transcripts.
    :param limit: Max sessions returned.
    :return: Dict with ``sessions`` summaries.
    """
    from berg_agents.durable_management import conversation_store

    store = conversation_store.get_store(sessions._harness_root_dir())
    found = await store.listing(query=q or "", limit=max(1, min(limit, 200)))
    return {"sessions": [conversation_store.summary_to_dict(s) for s in found]}


async def adopt_current_session(
    sessions: SessionManager, request: dict[str, Any]
) -> dict[str, Any]:
    """Point the project at one session (restore / new chat / send).

    :param sessions: Session manager (workspace root).
    :param request: Mapping with the session ``id``.
    :return: Dict with the adopted ``id``.
    :raises HTTPException: 404 for unknown session ids.
    """
    from berg_agents.durable_management import conversation_store

    raw = request.get("id") if isinstance(request, dict) else None
    session_id = conversation_store.coerce_session_id(raw)
    if raw != session_id:
        raise HTTPException(status_code=404, detail=f"Unknown session '{raw}'.")
    root = sessions._harness_root_dir()
    store = conversation_store.get_store(root)
    try:
        await store.get(conversation_id=session_id)
    except LookupError:
        raise HTTPException(
            status_code=404, detail=f"Unknown session '{session_id}'."
        ) from None
    conversation_store.set_active_session(root, session_id)
    return {"id": session_id}


def _read_transcript_messages(
    sessions: SessionManager, session_id: str, root: str
) -> list[Any]:
    """A session's messages from its JSONL transcript, if it has one.

    :param sessions: Session manager (workspace root for the transcript).
    :param session_id: The session to read.
    :param root: Workspace root the transcript is resolved against.
    :return: The recorded messages, or ``[]`` when no transcript holds any.
    """
    from berg_agents.durable_management import transcripts
    from berg_agents.durable_management.conversation_store import (
        split_session_id,
    )

    # A transcript is named either way - some ids carry the project
    # suffix, some are a bare uuid - so the id is tried whole first and
    # its unique part second.
    unique, _project = split_session_id(session_id)
    project = resolve_project(root)
    for name in dict.fromkeys([session_id, unique]):
        found = transcripts.restore_messages(
            transcripts.read_transcript(name, project)
        )
        if found:
            return found
    return []


def _carries_turn_note(message: Any) -> bool:
    """Whether a dumped system message is one of berg's turn records.

    The agent's own system prompt also dumps as a ``system`` message, so
    the role alone cannot tell a record from a prompt. A note is known by
    its text, the same discriminant the client's ``sanitizeHistory`` uses.

    :param message: A dumped ``UIMessage``.
    :return: True when the message carries a failure note.
    """
    for part in getattr(message, "parts", None) or []:
        text = getattr(part, "text", None)
        if isinstance(text, str) and "This turn failed:" in text:
            return True
    return False


def _carries_content(message: Any) -> bool:
    """Whether a dumped UI message has anything to render.

    A message whose parts are all empty text - no words, no tool call, no
    reasoning - is a bubble with nothing in it.

    :param message: A dumped ``UIMessage``.
    :return: True when at least one part carries content.
    """
    for part in getattr(message, "parts", None) or []:
        kind = str(getattr(part, "type", "") or "")
        if kind.startswith("tool-"):
            return True
        text = getattr(part, "text", None)
        if isinstance(text, str) and text.strip():
            return True
        reasoning = getattr(part, "reasoning", None)
        if isinstance(reasoning, str) and reasoning.strip():
            return True
    return False


async def _messages_for_restore(
    sessions: Any, store: Any, session_id: str, saved: Any
) -> list[Any]:
    """A session's restorable messages: its record, else its snapshots.

    A peer whose record is empty but whose run was recorded step by step
    still has its turns in the step-persistence snapshots: this is the
    recovery for a record that predates the peer writing its own session.
    Writing them into the record means later reads see them too.
    """
    messages = await _recover_transcript(sessions, store, session_id, saved)
    if messages:
        return messages
    from berg_agents.coordination.peer_sessions import snapshot_backfill

    backfilled = await snapshot_backfill(store, saved.summary)
    return backfilled if backfilled is not None else []


async def _recover_transcript(
    sessions: SessionManager, store: Any, session_id: str, saved: Any
) -> list[Any]:
    """A session's messages: its record, or the transcript beside it.

    The record is what the conversation reads, and the JSONL is the
    append-only copy. A session whose store write never landed restores
    from there instead of coming back empty, which read as a conversation
    that had lost everything it said. Recovered messages are written back,
    so the next restore reads the record rather than repeating the walk.

    :param sessions: Session manager (workspace root for the transcript).
    :param store: The conversation store.
    :param session_id: The session to read.
    :param saved: Its loaded summary, for the write-back.
    :return: The messages to restore with.
    """
    root = sessions._harness_root_dir()
    # The transcript is the fuller truth when it holds more than the
    # record, and the record is the fallback - measured, not assumed in
    # either direction. It was tried the other way round (record always
    # wins) on the theory that the transcript loses the pairing between a
    # tool call and the request that returns it. It does not: the
    # transcript dumps with MORE paired outputs than the record
    # (352/366 against 229/237), because it holds turns the record never
    # took - the ones whose store write never landed. Preferring the
    # record silently dropped those, which is how a conversation of hours
    # came back with its first twenty messages missing. So: whichever
    # holds more, exactly as the length comparison says.
    transcript = _read_transcript_messages(sessions, session_id, root)
    if len(transcript) > len(saved.messages):
        return transcript
    messages = saved.messages
    if messages:
        return list(messages)
    # The transcript is named by the session's UNIQUE part: the id the
    # client carries also names the project, and a file named with the
    # suffix would never be found.

    recovered = _read_transcript_messages(sessions, session_id, root)
    if not recovered:
        return []
    try:
        await store.save(summary=saved.summary, messages=recovered)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("transcript backfill skipped: {}", exc)
    return recovered


def _attach_peer_pending(
    tree: list[dict[str, Any]], peer_pending: dict[str, list[dict[str, Any]]]
) -> None:
    """Attach each peer's parked calls to its run row, in place."""
    for entry in tree:
        child = str(entry.get("conversation_id") or "")
        rows = peer_pending.get(child)
        if rows:
            entry["pending"] = rows


def _own_pending(
    sessions: Any, session_id: str, durable_own: list[dict[str, Any]] | None
) -> list[dict[str, Any]]:
    """The session's own parked calls: live run first, the record otherwise."""
    own = _pending_calls_for(live_run_for(session_id))
    if not own and durable_own is not None:
        own = durable_own
    return own


def _peer_pending_rows(
    peers: list[dict[str, Any]], delegation_of: dict[str, str]
) -> dict[str, list[dict[str, Any]]]:
    """Shape peer parked-call dicts for the run tree and status API."""
    rows: dict[str, list[dict[str, Any]]] = {}
    for peer in peers:
        if not peer["pending"]:
            continue
        cid = peer["conversation_id"]
        delegation = delegation_of.get(cid)
        rows[cid] = [
            {
                "tool_call_id": call_id,
                **decision,
                **(
                    {"parent_tool_call_id": delegation}
                    if delegation is not None
                    else {}
                )}
            for call_id, decision in peer["pending"].items()
        ]
    return rows


async def _durable_peer_pending(
    sessions: Any, session_id: str
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]] | None]:
    """Peer parks recovered from the records, for the run tree and status.

    Returns ``(peer_pending, durable_own)``: pending entries keyed by the
    peer's conversation id (with ``parent_tool_call_id`` set when the
    parent's own parked delegation call names the peer), and, when the
    parent record parks something, its own pending list with matched peer
    delegations replaced by their peer's calls. Both are empty on any
    read failure — the live path needs them only as a supplement, never
    as a hard requirement.

    A peer's park is only answerable while its parent can still be
    answered: when neither a live run nor the parent's record holds the
    park, the parent is finished (or stopped) and no peer park it left
    behind can ever be answered, so none is reported. A stopped parent's
    transcript still names the unanswered call, which is exactly the
    zombie card this gates out.
    """
    try:
        root_dir = str(sessions._harness_root_dir())
        from berg_agents.durable_management import conversation_store
        from berg_agents.ui.live_run import (
            match_parked_peers,
            merged_pending_calls,
            parked_peer_calls,
            pending_calls,
        )

        store = conversation_store.get_store(root_dir)
        view = await store.record_view(session_id)
        parent_pending = (
            pending_calls(view["deferred"])
            if view is not None and view["deferred"] is not None
            else {}
        )
        if not parent_pending and live_run_for(session_id) is None:
            # No live run and no durable park on the session: the tree is
            # dead. Any peer park still on record is unanswerable.
            return {}, None
        peers = await parked_peer_calls(session_id, root_dir)
        pairs, _ = match_parked_peers(parent_pending, peers)
        delegation_of = {
            pair["conversation_id"]: pair["delegation_id"] for pair in pairs
        }
        peer_pending = _peer_pending_rows(peers, delegation_of)
        durable_own = (
            await merged_pending_calls(session_id, root_dir, parent_pending)
            if parent_pending
            else None
        )
        return peer_pending, durable_own
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a durable read must not break the tree
        logger.info("durable peer tree read skipped: {}", exc)
        return {}, None


async def _session_runs(sessions: Any, session_id: str) -> dict[str, Any]:
    """The runs a session is coordinating, live and durable.

    LIVE comes from this process's task managers: their handles carry a
    child's own ``conversation_id`` and its current status, which is the
    only place a running peer's status exists.

    DURABLE comes from step persistence, NOT from the message bus. A bus
    receiver is ``subagent-{task_id}`` (or ``parent``/``task_manager``) -
    never a conversation - so treating one as a child session invented ids
    the sidebar then tried to open. The real link is the harness's
    ``RunRecord``: the session's own runs share its ``conversation_id``,
    and each child run names its parent in ``parent_run_id``, which the
    peer's recorder makes sure a delegated run actually leaves.

    A session that coordinated nothing answers with an empty list rather
    than an error: no traffic is the common case, not a failure.

    PENDING is read from the one place each decision is actually held,
    because the owner is not always the session that started the chain:
    a peer's own parked call sits on its task handle
    (``handle.deferred_requests``), while a park the library carried up
    into the parent's run sits on the parent's ``LiveRun``. Both are
    listed under the run they belong to, so a UI can render a peer's
    waiting call next to the peer instead of hunting for it.

    :param sessions: Session manager (workspace root the store resolves).
    :param session_id: The session to read from.
    :return: ``{"parent", "runs", "pending"}`` - each run carrying
        ``child_session`` so a UI can open the peer's own session, and
        every pending call in the tree with the run it belongs to.
    """
    from berg_agents.coordination.subagents import (
        live_managers,
        settle_task_handles,
    )
    from berg_agents.durable_management.step_store import step_store

    runs: list[dict[str, Any]] = []
    for manager in live_managers(session_id):
        # The handle is a cache of the delegation's durable state; reading
        # it back through the same reconcile the acting path uses is what
        # keeps the panel from listing a finished member as deferred.
        await settle_task_handles(manager)
        try:
            handles = manager.task_manager.handles
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a manager is optional
            # Logged, not swallowed: a manager that cannot be read is why
            # a run is missing from the tree, and that should be visible
            # rather than looking like no work happened.
            logger.info("session runs read skipped: {}", exc)
            continue
        for handle in (handles or {}).values():
            # A handle learns its conversation id when the run finishes;
            # while it is running the chat trace id - assigned at creation -
            # names the same conversation.
            child = str(
                getattr(handle, "conversation_id", "")
                or getattr(handle, "chat_trace_id", "")
                or ""
            )
            if not child or child == session_id:
                continue
            runs.append({
                "task_id": str(getattr(handle, "task_id", "") or ""),
                "agent": str(getattr(handle, "subagent_name", "") or ""),
                "description": str(getattr(handle, "description", "") or ""),
                "status": str(getattr(handle, "status", "") or ""),
                "conversation_id": child,
                "run_id": str(getattr(handle, "run_id", "") or ""),
                # A peer that parked on its own call keeps them on its
                # handle, so the tree can show what a running peer waits
                # on without polling the peer as if it were a run.
                "pending": _handle_pending(handle)})

    try:
        store = step_store()
        # The session's own passes; each child run points back at one of
        # them. This is the library's own lineage, not a second index.
        parents = await store.list_runs(conversation_id=session_id)
        for parent in parents:
            for child_run in await store.list_runs(parent_run_id=parent.run_id):
                child = str(getattr(child_run, "conversation_id", "") or "")
                if not child or child == session_id:
                    continue
                runs.append({
                    "task_id": "",
                    "agent": str(getattr(child_run, "agent_name", "") or ""),
                    "description": "",
                    "status": "recorded",
                    "conversation_id": child,
                    "run_id": str(getattr(child_run, "run_id", "") or "")})
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a tree outlives its recorder
        # An unavailable pool or table must not make the tree unavailable:
        # live runs are still readable, and the durable half is an
        # addition, not the only source.
        logger.info("session runs durable read skipped: {}", exc)

    # One row per peer, on the key the frontend reads, with the live
    # entry winning over its recorded counterpart.
    deduped: dict[str, dict[str, Any]] = {}
    for run in runs:
        child = str(
            run.get("conversation_id") or run.get("child_session") or ""
        )
        if not child or child == session_id:
            continue
        entry = {**run, "child_session": child}
        prior = deduped.get(child)
        if prior is None or (
            prior.get("status") == "recorded"
            and entry.get("status") != "recorded"
        ):
            deduped[child] = entry
    tree = list(deduped.values())
    # A peer parked before this process started leaves no live handle
    # behind: its pending calls are read from its own record instead, so
    # A peer parked before this process started leaves no live handle
    # behind: its pending calls are read from its own record instead, so
    # the tree can show them. The matcher reuses the live pairing rules
    # (delegation-arg against the parent's parked delegation calls).
    peer_pending, durable_own = await _durable_peer_pending(
        sessions, session_id
    )
    _attach_peer_pending(tree, peer_pending)

    # The parent's own parked calls, which is where a peer's gate lands
    # when the library carries it up: the decision is answered in THIS
    # session, so it is listed against it. A live run answers from its
    # own pending; otherwise the durable record is the source.
    own = _own_pending(sessions, session_id, durable_own)
    # One entry per parked call: a peer's calls are listed under its run
    # above and, while the parent run is parked inside the delegation,
    # also as the parent's own pending.
    pending: list[dict[str, Any]] = []
    seen: set[str] = set()
    for call in own + [c for run in tree for c in run.get("pending", [])]:
        call_id = str(call.get("tool_call_id") or "")
        if call_id and call_id in seen:
            continue
        seen.add(call_id)
        pending.append(call)
    return {"parent": session_id, "runs": tree, "pending": pending}


def _pending_calls_for(run: Any) -> list[dict[str, Any]]:
    """The calls a parked run is waiting on, in the shape a UI answers from.

    :param run: The live run, or None when this session has none.
    :return: One entry per pending call, keyed by its tool call id.
    """
    if run is None:
        return []
    pending = getattr(run, "pending", None) or {}
    return [
        {"tool_call_id": call_id, **decision}
        for call_id, decision in pending.items()
    ]


def _handle_pending(handle: Any) -> list[dict[str, Any]]:
    """The calls a suspended peer is waiting on, if any.

    A peer that parks on its own call ends its run on
    ``DeferredToolRequests`` and the library keeps them on the handle.

    :param handle: The task handle to read.
    :return: One entry per pending call, or an empty list.
    """
    deferred = getattr(handle, "deferred_requests", None)
    approvals = list(getattr(deferred, "approvals", None) or [])
    calls = list(getattr(deferred, "calls", None) or [])
    out: list[dict[str, Any]] = []
    for call, kind in [(c, "approval") for c in approvals] + [
        (c, "answer") for c in calls
    ]:
        out.append({
            "tool_call_id": str(getattr(call, "tool_call_id", "") or ""),
            "tool_name": str(getattr(call, "tool_name", "") or ""),
            "args": _call_args(call),
            "kind": kind})
    return out


def _call_args(call: Any) -> Any:
    """A parked call's arguments, as the model sent them."""
    args = getattr(call, "args", None)
    return {} if args is None else args


async def record_session_selection(
    sessions: SessionManager,
    session_id: str,
    agent: str | None,
    agent_models: dict[str, str] | None,
    discoverable: bool | None = None,
) -> dict[str, Any]:
    """Write the session's own agent and per-agent models onto its record.

    What a conversation runs under is the session's choice, so the pickers
    write it here instead of a process-global file: opening the session
    again - from history, a link, a fork - runs what it ran, and the
    pickers show what was chosen. The model the history already records
    per message stays the record of what ran; this is the choice.

    :param sessions: Session manager (active selection + workspace root).
    :param session_id: The session to record the choice on.
    :param agent: Agent id the session runs as, or None to leave the
        recorded one alone. "" is the default chat agent.
    :param agent_models: Per-agent model choices to merge onto the
        recorded map; an empty value clears that agent's row.
    :param discoverable: Whether other agents may message this session;
        None leaves the recorded consent alone, so changing a model cannot
        re-open or close the session to its peers.
    :return: The updated session summary, as the API returns it.
    :raises HTTPException: 404 for an unknown session.
    """
    from berg_agents.durable_management import conversation_store
    from fastapi import HTTPException

    store = conversation_store.get_store(sessions._harness_root_dir())
    try:
        saved = await store.get(conversation_id=session_id)
    except LookupError:
        raise HTTPException(
            status_code=404, detail=f"Unknown session '{session_id}'."
        ) from None
    updated = await store.select(
        source=saved.summary, agent=agent, agent_models=agent_models
    )
    # The live manager mirrors the record, so the next turn in THIS
    # process runs what the picker just chose rather than what boot read.
    if agent is not None:
        sessions.active_agent = agent or None
    for agent_id, model in (agent_models or {}).items():
        value = str(model).strip()
        if value:
            sessions.agent_models[agent_id] = value
        else:
            sessions.agent_models.pop(agent_id, None)
    if discoverable is not None:
        from berg_agents.coordination.peers import set_peer_consent

        set_peer_consent(
            sessions._harness_root_dir(), session_id, bool(discoverable)
        )
    return conversation_store.summary_to_dict(updated)


def register_coordination_routes(
    router: APIRouter, *, sessions: SessionManager
) -> None:
    """Register the endpoints that read a session's delegated runs.

    Separate from `register_session_routes`, which is already at the
    complexity limit: a route added there is a route the linter refuses.
    One register function per concern, which is also how the URL tree
    reads - `/api/sessions/<id>/runs` belongs to coordination.

    :param router: The router to add to.
    :param sessions: Session manager (workspace root).
    """

    @router.get("/api/sessions/{session_id}/runs")
    async def get_session_runs(session_id: str) -> dict[str, Any]:
        """The delegated runs a session started, as a tree a UI can draw.

        Every child carries its own ``conversation_id`` and its
        ``parent_run_id`` - that link already exists on the task handle -
        and `StepPersistence` records it, so the tree outlives the turn
        that started it. Reading it here is what makes a peer's session
        reachable from its parent's: following a run rather than being
        told about one.

        :param session_id: The session to read from.
        :return: ``{"parent", "runs"}``, each run carrying its own
            ``child_session`` so a UI can link to it.
        """
        return await _session_runs(sessions, session_id)


async def _delete_session(
    sessions: SessionManager, session_id: str
) -> dict[str, Any]:
    """Delete a session record, its transcript, and its gauge reading.

    Split out of :func:`register_session_routes` to keep the route
    registration readable. Idempotent: deleting an already-deleted
    session is a success, and a record that vanished mid-delete is too.
    """
    from berg_agents.durable_management import conversation_store, transcripts

    store = conversation_store.get_store(sessions._harness_root_dir())
    try:
        saved = await store.get(conversation_id=session_id)
    except LookupError:
        # Already deleted (a double-click or a concurrent tab beat
        # this one): the end state is what the caller asked for.
        return {"ok": True}
    from pydantic_ai.conversation_store import ConversationConflict

    try:
        await store.delete(source=saved.summary)
    except ConversationConflict:
        # Lost the race to a writer between the read and the write
        # (a concurrent save or a racing delete moved the revision):
        # if the record is already gone, the delete has happened —
        # report success; otherwise the caller can retry.
        try:
            await store.get(conversation_id=session_id)
        except LookupError:
            return {"ok": True}
        raise HTTPException(
            status_code=409,
            detail=f"Session {session_id} changed while deleting; retry.",
        ) from None
    # The durable JSONL transcript goes with the session: deleting
    # one and leaving the other would be a two-copies problem.
    transcripts.delete_transcript(
        session_id, resolve_project(sessions._harness_root_dir())
    )
    # And the gauge's last reading goes with it, so a reused id
    # cannot inherit a stale number.
    context_usage.forget(session_id)
    return {"ok": True}


def working_history_status(
    view: Any, authoritative: int
) -> dict[str, Any] | None:
    """The honest, stored facts the UI can show about a working view.

    A view is a complete message list, not a diff, so the only derived
    number is its message count against the authoritative record's. There
    is no covered prefix or saved-at timestamp to report.
    """
    if view is None:
        return None
    count = len(view)
    return {
        "present": True,
        "working_messages": count,
        "authoritative_messages": authoritative,
        "compacted": count < authoritative}


def register_session_routes(
    router: APIRouter, *, sessions: SessionManager
) -> None:
    """Register server-side chat session endpoints.

    :param router: Router to attach endpoints to.
    :param sessions: Session store (root dir + per-agent models).
    """

    @router.patch("/api/sessions/{session_id}/selection")
    async def select_session(
        session_id: str, request: SessionSelectionRequest
    ) -> dict[str, Any]:
        """Record which agent and per-agent models this session runs under."""
        return await record_session_selection(
            sessions,
            session_id,
            request.active_agent,
            request.agents,
            request.discoverable,
        )

    @router.get("/api/sessions")
    async def list_sessions(q: str = "", limit: int = 100) -> dict[str, Any]:
        """List server-side chat sessions (newest first, searchable).

        :param q: Full-text filter over titles and transcripts.
        :param limit: Max sessions returned.
        :return: Dict with ``sessions`` summaries.
        """
        return await list_sessions_for(sessions, q=q, limit=limit)

    @router.get("/api/sessions/current")
    async def get_current_session() -> dict[str, Any]:
        """Return the converged-upon active session id (may be null).

        Fresh browsers adopt this instead of minting divergent sessions,
        so every window lands on the same conversation.

        :return: Dict with ``id`` (or null).
        """
        from berg_agents.durable_management import conversation_store

        return {
            "id": conversation_store.get_active_session(
                sessions._harness_root_dir()
            )
        }

    @router.get("/api/context/usage")
    async def get_context_usage(
        session_id: str | None = None,
    ) -> dict[str, Any]:
        """Live context-window usage for a session (the compaction gauge).

        Answers the question "how full is my context, and is compaction
        coming?" — which the user otherwise only discovers when their
        history is suddenly shorter. ``ReportContextUsage`` emits the
        reading; this serves the latest one.

        :param session_id: Session to report on; defaults to the active
            session when omitted.
        :return: Dict with the reading, or ``{"usage": null}`` when this
            session has not made a model request yet.
        """
        from berg_agents.durable_management import conversation_store
        from berg_agents.ui import context_usage

        target = session_id or conversation_store.get_active_session(
            sessions._harness_root_dir()
        )
        usage = context_usage.latest(target)
        return {
            "session_id": target,
            "usage": {
                **usage,
                # A session id alone is not usage: report the session's
                # model so the gauge can name what it is measuring.
                "model": sessions.agent_model(DEFAULT_AGENT)}
            if usage
            else None}

    @router.post("/api/sessions/current")
    async def set_current_session(request: dict[str, Any]) -> dict[str, Any]:
        """Point the project at one session (restore / new chat / send).

        :param request: Mapping with the session ``id``.
        :return: Dict with the adopted ``id``.
        :raises HTTPException: 404 for unknown session ids.
        """
        return await adopt_current_session(sessions, request)

    @router.post("/api/sessions")
    async def create_session(
        request: SessionCreateRequest | None = None,
    ) -> dict[str, Any]:
        """Prepare a new chat: its title, and no session until its run.

        See :func:`prepare_new_chat` for why no id is minted here.

        :param request: Optional explicit title.
        :return: The new chat's title.
        """
        return prepare_new_chat(sessions, request)

    @router.get("/api/sessions/{session_id}")
    async def get_session(session_id: str) -> dict[str, Any]:
        """Load one session with UI messages for restoring in chat.

        Converts the stored framework messages at the edge
        (``dump_messages``) for the hook to consume.

        :param session_id: Session identifier.
        :return: Summary plus ``messages`` in Vercel AI UI shape.
        :raises HTTPException: 404 for unknown sessions.
        """
        from berg_agents.durable_management import conversation_store
        from pydantic_ai.ui.vercel_ai import VercelAIAdapter

        store = conversation_store.get_store(sessions._harness_root_dir())
        try:
            saved = await store.get(conversation_id=session_id)
        except LookupError:
            raise HTTPException(
                status_code=404, detail=f"Unknown session '{session_id}'."
            ) from None
        messages = await _messages_for_restore(
            sessions, store, session_id, saved
        )
        # The derived model view, when present: the UI shows a banner that
        # the model sees a shorter history than the one recorded here. The
        # only stored facts are the view's own message count and the
        # authoritative count; no covered-prefix count is invented.
        status = None
        try:
            status = working_history_status(
                await store.working_history(session_id), len(messages)
            )
        except Exception:  # ruff: ignore[catch-exception-or-base-exception] - a view read must not 500 a restore
            status = None
        from berg_agents.ui.live_run import (
            _strip_tool_result_text,
            _voice_turn_notes,
        )

        # A pass recorded before the toolset's results stopped being
        # folded into the model's prose still holds them: the same 93 KB
        # of file contents sitting in an assistant text part, which is
        # what rendered as the raw-JSON wall. Strip on read as well as on
        # write, so a session recorded before the fix also restores clean.
        ui_messages = VercelAIAdapter.dump_messages(
            _voice_turn_notes(_strip_tool_result_text(list(messages))),
            sdk_version=6,
            generate_message_id=_unique_ui_message_id,
        )
        # A message with no content in it is a badge with nothing under
        # it, and it renders as exactly that. Two shapes do it:
        #
        # * a request holding only tool returns whose calls are not in
        #   this transcript - the return went with the turn that never
        #   persisted, so nothing is left to show;
        # * the agent's own system prompt, which is not the user's to
        #   read and which the backend rebuilds on the next request.
        #
        # Both are dropped here, on the one path a restore takes: the
        # information is either already lost or not the user's, and an
        # empty badge only claims something was said that wasn't.
        ui_messages = [m for m in ui_messages if _carries_content(m)]
        # A system message that is not one of berg's turn records is the
        # agent's own prompt: the backend rebuilds it on every request, it
        # is not the user's to read, and the client already empties its
        # parts on restore - which left a System badge with nothing under
        # it. It is dropped here instead, where the discriminant is the
        # same one the client uses, so the badge never renders empty.
        ui_messages = [
            m
            for m in ui_messages
            if m.role != "system" or _carries_turn_note(m)
        ]
        return {
            "session": conversation_store.summary_to_dict(saved.summary),
            "working_history": status,
            # The live SSE stream serializes these same models with
            # by_alias + exclude_none (the AI SDK wire shape is
            # camelCase: toolCallId, not tool_call_id). A restore that
            # deviated from it left question/approval parts without
            # their ids, so the HITL cards could not render after a
            # reload. Mirror the stream's serialization exactly.
            "messages": [
                m.model_dump(mode="json", by_alias=True, exclude_none=True)
                for m in ui_messages
            ]}

    @router.patch("/api/sessions/{session_id}")
    async def rename_session(
        session_id: str, request: SessionRenameRequest
    ) -> dict[str, Any]:
        """Rename a session (explicit user title, wins over generated).

        :param session_id: Session identifier.
        :param request: New title.
        :return: Updated session summary.
        :raises HTTPException: 404 for unknown sessions.
        """
        from berg_agents.durable_management import conversation_store

        if not request.title.strip():
            raise HTTPException(
                status_code=400, detail="Title must not be blank."
            )
        store = conversation_store.get_store(sessions._harness_root_dir())
        try:
            saved = await store.get(conversation_id=session_id)
        except LookupError:
            raise HTTPException(
                status_code=404, detail=f"Unknown session '{session_id}'."
            ) from None
        await store.name(
            source=saved.summary,
            title=request.title.strip()[:80],
            subtitle=saved.summary.subtitle,
        )
        updated = await store.get(conversation_id=session_id)
        return conversation_store.summary_to_dict(updated.summary)

    @router.delete("/api/sessions/{session_id}")
    async def delete_session(session_id: str) -> dict[str, Any]:
        """Delete a server-side session and its transcript.

        :param session_id: Session identifier.
        :return: Dict with ``ok``.
        :raises HTTPException: 404 for unknown sessions, 409 when busy.
        """
        return await _delete_session(sessions, session_id)


def _peer_discoverable(sessions: SessionManager, session_id: str) -> bool:
    """Whether this session lets other agents message it.

    Reads the same consent marker the peer network reads, so the toggle and
    the network cannot disagree about the answer.

    :param sessions: Session manager (workspace root).
    :param session_id: The session being asked.
    :return: True when peer messages are accepted.
    """
    from berg_agents.coordination.peers import _peer_consent

    return _peer_consent(sessions._harness_root_dir(), session_id)


def _provider_pairs() -> list[dict[str, Any]]:
    """The provider/model catalog, as ``/api/providers`` builds it.

    Read per request rather than from the list the app was built with, so
    a config edit - a new model, a renamed tag - is visible to the drawer
    without a restart.

    :return: ``[{"name", "model"}]`` pairs.
    """
    from berg_agents.config.settings import Settings
    from berg_agents.providers.registry import list_models

    settings = Settings()
    if settings.provider_list:
        return [
            {"name": item.get("name", ""), "model": item.get("model", "")}
            for item in settings.provider_list
        ]
    return [
        {"name": m["provider"], "model": m["model"]}
        for m in list_models(settings.model_dump())
    ]


def register_session_agent_routes(
    router: APIRouter, *, harness: Harness, sessions: SessionManager
) -> None:
    """Register the session agent-settings endpoint the drawer reads.

    Its own registration rather than one more route inside
    ``register_session_routes``, which already owns the session
    lifecycle: the settings drawer is a separate concern.

    :param router: Router to attach endpoints to.
    :param harness: Shared harness (the roster the drawer lists).
    :param sessions: Session store (root dir + per-agent models).
    """

    @router.get("/api/sessions/{session_id}/agents")
    async def get_session_agents(session_id: str) -> dict[str, Any]:
        """A session's agent setting: which agent runs, each one's model.

        ONE read gives the settings drawer everything it draws. ``agents``
        is every agent there is — the built-in roster plus anything
        installed or authored — each with its effective model and where
        that value came from, so a row can show "chosen" against
        "inherited" without a second call. ``models`` is the provider/model
        catalog the dropdown searches.

        The effective model is the session's own row when it has one,
        else the project's persisted default, else the configured tier
        default (empty).

        :param session_id: The session being edited.
        :return: ``{"active_agent", "agents", "models"}``.
        :raises HTTPException: 404 for an unknown session.
        """
        from berg_agents.durable_management import conversation_store

        store = conversation_store.get_store(sessions._harness_root_dir())
        try:
            saved = await store.get(conversation_id=session_id)
        except LookupError:
            raise HTTPException(
                status_code=404, detail=f"Unknown session '{session_id}'."
            ) from None

        # The session's rows shadow the project defaults, so a row the
        # session cleared reads as cleared rather than falling back.
        chosen = dict(getattr(saved.summary, "agent_models", {}) or {})
        active = getattr(saved.summary, "agent", "") or (
            sessions.active_agent or ""
        )
        rows: list[dict[str, Any]] = []
        for info in harness.get_agent_info():
            agent_id = str(info.get("name") or info.get("id") or "")
            if not agent_id:
                continue
            if agent_id in chosen:
                model = chosen[agent_id]
                source = "session"
            elif agent_id in sessions.agent_models:
                model = sessions.agent_models[agent_id]
                source = "config"
            else:
                model = ""
                source = "default"
            rows.append({
                "id": agent_id,
                # The agent's own NAME, and its description beside it.
                # `name` used to carry the description, which left a
                # row labelled by a truncated sentence with no way to
                # tell which agent it was - and the description is the
                # long part, so it belongs in the hover where it can be
                # read whole.
                "name": str(info.get("name") or agent_id),
                "description": str(info.get("description") or ""),
                "model": model,
                "source": source,
                # Where this agent CAME FROM, which is a different
                # question from `source` above (which says where the
                # MODEL value came from): berg's own, or the user's
                # installed file. A list that mixes them has to be able
                # to tell them apart, or a user's agent looks like a
                # shipped one and nobody can find the file to edit.
                "origin": str(info.get("source") or "builtin"),
                # The file a spec agent was read from, so the drawer can
                # point at it. Absent for berg's own agents.
                **(
                    {"spec_path": str(info["spec_path"])}
                    if info.get("spec_path")
                    else {}
                )})
        return {
            "active_agent": active,
            "agents": rows,
            "models": _provider_pairs(),
            # Whether other agents in this project may message this session.
            # The session's own consent, so it rides the session settings the
            # drawer already reads rather than a second endpoint.
            "discoverable": _peer_discoverable(sessions, session_id)}
