"""A peer's own session record, written by the peer's own run.

A peer built for a delegation runs with the library-minted chat trace id as
its ``conversation_id`` (``subagents_pydantic_ai._execution`` passes it into
``run_kwargs``), so the peer's turns are a real conversation - just one that
nothing in berg recorded. The sessions surface reads the Postgres conversation
store, so the peer's record never came into being: the peer's row existed
only as an empty shell created after the fact by the runs endpoint, and the
peer's own turns sat in no session at all.

This module is that missing writer. The capability rides the peer's build, so
the record is written by the peer itself, under the peer's own conversation
id - the same id the parent's run tree reads as the child session. It does
not re-implement persistence for anyone else: a ``LiveRun`` writes its own
session the same way from the chat path.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from pydantic_ai import RunContext
from pydantic_ai.capabilities import AbstractCapability

logger = logging.getLogger(__name__)


def _conversation_id(ctx: RunContext[Any]) -> str:
    return str(getattr(ctx, "conversation_id", "") or "")


async def snapshot_backfill(store: Any, summary: Any) -> list[Any] | None:
    """Backfill an empty session record from its step-persistence snapshot.

    A peer's run is recorded step by step under its own conversation id, but
    the conversation record is written by the peer's own run afterwards - and
    was never written at all before that existed. This is the recovery for
    both: the newest complete snapshot for the session's runs is written into
    the record, the same repair the transcript reader does for a session
    whose store write never landed.

    A no-op when the record holds messages or the run left no snapshot.

    :param store: The conversation store holding the record.
    :param summary: The session's summary (the record to repair).
    :return: The messages written into the record, or ``None`` when there
        was nothing to backfill. The list is what the caller should serve.
    """
    if int(getattr(summary, "message_count", 0) or 0):
        return None
    try:
        from berg_agents.durable_management.step_store import (
            latest_snapshot_messages,
        )

        messages = await latest_snapshot_messages(summary.id)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a snapshot read must not break the session
        logger.info(
            "snapshot backfill read skipped for %s: %s", summary.id, exc
        )
        return None
    if not messages:
        return None
    try:
        await store.save(summary=summary, messages=messages)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the read below still serves the caller
        logger.warning(
            "snapshot backfill not written for %s: %s", summary.id, exc
        )
    return list(messages)


def resolvable_agent(name: str) -> str:
    """The agent name to record on the peer's session, or "" when unknown.

    A session's ``agent`` is what a later turn in that session builds. A name
    berg's harness cannot resolve would be recorded as the session's agent
    and then fail to build on the next turn, so only resolvable names are
    recorded; anything else leaves the default agent, which is what the
    session would build anyway.
    """
    if not name:
        return ""
    try:
        from berg_agents.core.harness import shared_harness

        shared_harness().get_agent(name)
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - unknown is not a build target
        return ""
    return name


def _peer_subtitle(parent_session: str) -> str:
    """The sidebar line for a peer: which session spawned it."""
    return f"peer of {parent_session}" if parent_session else "peer"


async def _ensure_peer_record(
    root: Path, child: str, *, parent_session: str, peer_name: str
) -> None:
    """Create the peer's session record if it does not exist yet.

    ``ensure_session`` is the one creation path, so the peer's record is the
    same shape as any other session's; the only additions are the subtitle
    and, when the name resolves, which agent the session runs under.
    """
    from berg_agents.durable_management import conversation_store

    store = conversation_store.get_store(root)
    await conversation_store.ensure_session(
        store,
        child,
        workspace=conversation_store.project_name(root),
        subtitle=_peer_subtitle(parent_session),
        agent=resolvable_agent(peer_name),
    )


class PeerSessionRecord(AbstractCapability[Any]):
    """Write the peer's own conversation under the peer's own session id.

    ``before_run`` creates the (empty) record so the peer's session exists
    while the delegation is in flight and can be opened mid-delegation.
    ``after_run`` writes the run's messages, the JSONL transcript beside the
    record, and the agent the session ran as - so the session reads as a
    conversation, not a placeholder. Failures are logged and swallowed: a
    peer whose record cannot be written must still answer its delegation.
    """

    def __init__(
        self, *, peer_name: str, parent_session: str, root_dir: str
    ) -> None:
        """Bind the recorder to one peer and its delegating session."""
        self._peer_name = peer_name
        self._parent = parent_session
        self._root = root_dir or "."

    async def before_run(self, ctx: RunContext[Any]) -> None:
        """Create the peer's session record, so it exists mid-delegation."""
        child = _conversation_id(ctx)
        if not child or child == self._parent:
            return
        try:
            await _ensure_peer_record(
                Path(self._root),
                child,
                parent_session=self._parent,
                peer_name=self._peer_name,
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - never break a delegation
            logger.info(
                "peer session pre-create skipped for %s: %s", child, exc
            )

    async def after_run(self, ctx: RunContext[Any], *, result: Any) -> Any:
        """Persist the peer's messages under its own conversation id."""
        child = _conversation_id(ctx)
        if not child or child == self._parent:
            return result
        try:
            messages = list(result.all_messages())
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer records nothing on an unreadable result
            logger.info("peer messages unreadable for %s: %s", child, exc)
            return result
        if not messages:
            return result
        root = Path(self._root)
        try:
            from berg_agents.durable_management import transcripts
            from berg_agents.durable_management.projects import resolve_project

            transcripts.append_new_messages(
                child, resolve_project(root), messages
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the record is the authority
            logger.warning("peer transcript not written for %s: %s", child, exc)
        try:
            from berg_agents.durable_management import conversation_store

            await _ensure_peer_record(
                root,
                child,
                parent_session=self._parent,
                peer_name=self._peer_name,
            )
            store = conversation_store.get_store(root)
            await conversation_store.record_turn(store, child, messages)
            await self._record_agent(store, child)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer outlives its recorder
            logger.warning("peer session not recorded for %s: %s", child, exc)
        return result

    async def _record_agent(self, store: Any, child: str) -> None:
        """Record which agent this session runs as, when it resolves.

        Only when the record carries none yet: a value the user or an
        earlier pass chose is never overwritten here.
        """
        name = resolvable_agent(self._peer_name)
        if not name:
            return
        try:
            saved = await store.get(conversation_id=child)
            if str(saved.summary.agent or ""):
                return
            await store.select(
                source=saved.summary, agent=name, agent_models=None
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - advisory
            logger.info("peer agent not recorded for %s: %s", child, exc)


def peer_session_recording(
    peer_name: str, parent_session: str, root_dir: str | Path | None
) -> list[PeerSessionRecord]:
    """The recorder a peer carries, or none when it cannot be built.

    Mirrors the failure isolation of the step-persistence recorder: a peer
    whose session cannot be witnessed is still a peer that must answer.

    :param peer_name: The name the delegation was given (recorded as the
        session's agent when it resolves).
    :param parent_session: The session that delegated to the peer.
    :param root_dir: Workspace root the transcript resolves against.
    :return: A single recording capability, or empty on failure.
    """
    try:
        return [
            PeerSessionRecord(
                peer_name=peer_name,
                parent_session=parent_session,
                root_dir=str(root_dir or "."),
            )
        ]
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer outlives its recorder
        logger.info("peer session recorder unavailable: %s", exc)
        return []
