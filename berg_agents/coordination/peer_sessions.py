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

from pathlib import Path
from typing import Any

from loguru import logger
from pydantic_ai import RunContext
from pydantic_ai.capabilities import AbstractCapability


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
            "snapshot backfill read skipped for {}: {}", summary.id, exc
        )
        return None
    if not messages:
        return None
    try:
        await store.save(summary=summary, messages=messages)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the read below still serves the caller
        logger.warning(
            "snapshot backfill not written for {}: {}", summary.id, exc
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


#: Cap on the assistant text persisted for reply-on-behalf-of replay. The
#: full turn is in the messages table anyway; this is the working copy a
#: resumed parent reads without parsing the whole transcript.
_MAX_LAST_OUTPUT = 32_000


def _peer_subtitle(parent_session: str) -> str:
    """The sidebar line for a peer: which session spawned it."""
    return f"peer of {parent_session}" if parent_session else "peer"


def final_message_text(messages: list[Any]) -> str:
    """The last assistant text in a run's messages, if any."""
    try:
        from pydantic_ai.messages import ModelResponse, TextPart

        for message in reversed(messages):
            if not isinstance(message, ModelResponse):
                continue
            parts = [
                str(getattr(p, "content", ""))
                for p in getattr(message, "parts", [])
                if isinstance(p, TextPart) and getattr(p, "content", "")
            ]
            if parts:
                return "\n".join(parts)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the text is a convenience, never load-bearing
        logger.info("peer final text unreadable: {}", exc)
    return ""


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
        # The durable parent link the sidebar's tree reads. The subtitle
        # above is replaced by the peer's first message, so it cannot be
        # the grouping key.
        parent=parent_session,
    )


async def _record_run_end(store: Any, child: str, result: Any) -> None:
    """Persist what the peer is waiting on, or that it is done.

    A peer that stops on a gated call parks with its deferred requests on
    its own record, so a restart can resume it without any handle. A peer
    that finished carries no deferred requests, and its final text rides
    the record so a parent resuming after a crash can deliver it without
    re-running anything. Stamped on every pass, so a re-park overwrites a
    stale state either way.
    """
    from pydantic_ai import Conversation
    from pydantic_ai.usage import RunUsage

    conversation = getattr(result, "conversation", None)
    deferred = (
        getattr(conversation, "deferred_tool_requests", None)
        if conversation is not None
        else None
    )
    if conversation is None:
        # No conversation on the result: synthesize one, so the deferred
        # slot still lands on the record.
        output = getattr(result, "output", None)
        try:
            from pydantic_ai.messages import DeferredToolRequests

            deferred = (
                output if isinstance(output, DeferredToolRequests) else None
            )
        except Exception:  # ruff: ignore[catch-exception-or-base-exception] - leave empty on any surprise
            deferred = None
        conversation = Conversation(
            messages=list(getattr(result, "all_messages", list)() or []),
            usage=RunUsage(),
            conversation_id=child,
            deferred_tool_requests=deferred,
        )
    else:
        conversation = Conversation(
            messages=list(conversation.messages),
            usage=getattr(conversation, "usage", RunUsage()),
            conversation_id=child,
            deferred_tool_requests=deferred,
        )
    await store.save_conversation_state(child, conversation)
    if deferred is None:
        text = final_message_text(list(conversation.messages))
        if text:
            try:
                await store.merge_metadata(
                    child, {"last_output": text[:_MAX_LAST_OUTPUT]}
                )
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - convenience field only
                logger.info(
                    "peer last output not recorded for {}: {}", child, exc
                )


async def clear_peer_park(root_dir: str | Path | None, child: str) -> None:
    """Drop a peer's consumed park from its record.

    Called when the resume that took the answers ends without writing its
    own state - a failed pass, or a peer settled through another surface.
    Leaving the old requests on the record would offer the answered card
    again, and answering it would replay the run.

    Failure-isolated: the caller has already reported the outcome, and a
    stale card is recoverable where a broken turn is not.

    :param root_dir: Workspace root the store resolves under.
    :param child: The peer's conversation id.
    """
    if not child:
        return
    try:
        from berg_agents.durable_management import conversation_store

        store = conversation_store.get_store(root_dir or ".")
        await store.clear_parked(child)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the outcome is already reported
        logger.warning("peer park clear skipped for {}: {}", child, exc)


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
        self,
        *,
        peer_name: str,
        parent_session: str,
        root_dir: str,
        spec: dict[str, str] | None = None,
    ) -> None:
        """Bind the recorder to one peer and its delegating session.

        :param spec: The minimal rebuild input for this peer (name,
            description, instructions, model). Persisted on the record so
            a restart can rebuild the peer that is parked on a decision.
        """
        self._peer_name = peer_name
        self._parent = parent_session
        self._root = root_dir or "."
        self._spec = dict(spec) if spec else None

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
                "peer session pre-create skipped for {}: {}", child, exc
            )
        # The spec rides the record so a restart can rebuild this exact
        # peer; rewritten each pass, it survives config edits between
        # passes rather than only the first. The delegating session rides
        # with it, because a peer resumed from its OWN session is rebuilt
        # with that session as its identity - and its recorder must still
        # know which session it belongs to.
        mapping: dict[str, Any] = {"parent_session": self._parent}
        if self._spec is not None:
            mapping["spec"] = self._spec
        try:
            from berg_agents.durable_management import conversation_store

            store = conversation_store.get_store(self._root)
            await store.merge_metadata(child, mapping)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - never break a delegation
            logger.info("peer spec not recorded for {}: {}", child, exc)

    async def handle_deferred_tool_calls(
        self, ctx: RunContext[Any], *, requests: Any
    ) -> Any:
        """Write the peer's park onto its record the moment it parks.

        A run that pauses can end either by RETURNING the deferred requests
        as its output or by RAISING the suspension, and only the first route
        reaches ``after_run``. Without this write the second route leaves
        the park on the in-memory task handle alone: the peer's own session
        shows nothing to answer, the parent's adoption cannot find it, and a
        restart loses it entirely. The record is where a park is durable, so
        it is written here, in one record write together with the messages
        the pause happened on.

        Resolves nothing - every parked call waits for the user.

        :param ctx: The run context; its conversation id is the peer's.
        :param requests: The calls the run deferred (approvals, external
            calls, ask-user questions).
        :return: ``None``, leaving every call pending for the next handler.
        """
        child = _conversation_id(ctx)
        if child and child != self._parent:
            await self._write(
                child,
                list(getattr(ctx, "messages", None) or []),
                deferred=requests,
            )
        return None

    async def on_run_error(
        self, ctx: RunContext[Any], *, error: BaseException
    ) -> Any:
        """Write the pass that failed, when the error carries its conversation.

        A resumed peer that dies after its answer was applied must not leave
        the answered park on the record: the next read would offer the same
        card again and answering it would replay the run. The library stamps
        a failed run's conversation on its ``AgentRunError``, so the state
        that run reached - advanced past the answered calls - is what lands.

        :param ctx: The run context; its conversation id is the peer's.
        :param error: The exception that ended the run.
        :raises BaseException: The same error, always.
        """
        child = _conversation_id(ctx)
        if child and child != self._parent:
            conversation = getattr(error, "conversation", None)
            if conversation is not None:
                await self._write(
                    child,
                    list(getattr(conversation, "messages", None) or []),
                    deferred=getattr(
                        conversation, "deferred_tool_requests", None
                    ),
                )
        raise error

    async def after_run(self, ctx: RunContext[Any], *, result: Any) -> Any:
        """Persist the peer's messages under its own conversation id."""
        child = _conversation_id(ctx)
        if not child or child == self._parent:
            return result
        try:
            messages = list(result.all_messages())
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer records nothing on an unreadable result
            logger.info("peer messages unreadable for {}: {}", child, exc)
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
            logger.warning("peer transcript not written for {}: {}", child, exc)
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
            await _record_run_end(store, child, result)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer outlives its recorder
            logger.warning("peer session not recorded for {}: {}", child, exc)
        return result

    async def _write(
        self, child: str, messages: list[Any], *, deferred: Any
    ) -> None:
        """Put messages and a park on the peer's record in one write.

        Failure-isolated like every other write this recorder makes: a peer
        whose park cannot be recorded must still finish its delegation, and
        the next write retries the same record.

        :param child: The peer's conversation id.
        :param messages: The messages the pass reached.
        :param deferred: The parked calls, or None when a resume consumed
            them.
        """
        try:
            from berg_agents.durable_management import conversation_store

            root = Path(self._root)
            await _ensure_peer_record(
                root,
                child,
                parent_session=self._parent,
                peer_name=self._peer_name,
            )
            store = conversation_store.get_store(root)
            if messages:
                await conversation_store.record_turn(
                    store, child, messages, deferred=deferred
                )
            else:
                # No messages to append: carry the park alone, keeping the
                # usage the record already accumulated.
                conversation = await store.conversation(child)
                if conversation is not None:
                    conversation.deferred_tool_requests = deferred
                    await store.save_conversation_state(child, conversation)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer outlives its recorder
            logger.warning("peer park not recorded for {}: {}", child, exc)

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
            logger.info("peer agent not recorded for {}: {}", child, exc)


def peer_session_recording(
    peer_name: str,
    parent_session: str,
    root_dir: str | Path | None,
    *,
    spec: dict[str, str] | None = None,
) -> list[PeerSessionRecord]:
    """The recorder a peer carries, or none when it cannot be built.

    Mirrors the failure isolation of the step-persistence recorder: a peer
    whose session cannot be witnessed is still a peer that must answer.

    :param peer_name: The name the delegation was given (recorded as the
        session's agent when it resolves).
    :param parent_session: The session that delegated to the peer.
    :param root_dir: Workspace root the transcript resolves against.
    :param spec: The minimal rebuild input (name, description,
        instructions, model) persisted on the peer's record, so a
        restart can rebuild this exact peer to resume it.
    :return: A single recording capability, or empty on failure.
    """
    try:
        return [
            PeerSessionRecord(
                peer_name=peer_name,
                parent_session=parent_session,
                root_dir=str(root_dir or "."),
                spec=spec,
            )
        ]
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer outlives its recorder
        logger.info("peer session recorder unavailable: {}", exc)
        return []
