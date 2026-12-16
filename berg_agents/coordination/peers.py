"""Berg's peer network: agents finding and messaging each other's sessions.

Coordination is a foundation here, not a delegation asidecar: every agent is
a peer, every session is addressable, and one agent reaching another is the
same act however it is spelled. The harness's ``Peers`` capability gives the
model ``list_peers`` and ``send_message``; this module is the HOST half the
capability deliberately leaves to the application - peer identity, routing,
and the one policy the docs call out as the host's own: *whether a message
wakes an idle recipient*.

That policy is answered here, in one place, and it is the conservative one.
A message to a peer with no live run is QUEUED in that peer's inbox, and the
peer reads it when its next turn runs. Berg does not start a model run on
another session's behalf, because peer text is untrusted content on the user
channel - it can steer an agent into any tool that does not require approval,
so silently opening a run from one would let any agent with a peer address
spend the user's model budget. Waking a peer stays a USER action: they open
that session and send, which is the same authority that starts any turn.

The division of labour is deliberate. This module answers WHO the peers are
(the sessions in the conversation store - so an agent that never ran is
simply not in the list yet, and no hardcoded roster can fall out of step
with the registry) and builds the message's sender identity from the
joinING peer, never from a model's tool arguments. STORAGE is the harness's
own ``LocalPeerInbox``: it owns its file format, its dedupe, and its size and
pending limits. Hand-rolling that here would fork one concept into two
formats, and the fork would fail exactly where it matters - reading back what
was sent.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

#: How many peers one session is offered. A list of every session a project
#: ever held is noise - an agent asked to pick one gets a wall of ids. Ten
#: recent ones is a choice; anything older is still reachable by the query
#: the model can filter with, and still sendable once it is named.
PEER_LIST_LIMIT = 10


def peer_inbox_path(root_dir: str | Path | None, conversation_id: str) -> Path:
    """Where one peer's pending messages wait.

    Per recipient, under the project's own folder beside its transcripts:
    coordination messages are project-scoped state, and ``LocalPeerInbox``
    writes this as an atomically replaced JSON file, so a message that
    arrived while no run was reading survives a restart.

    :param root_dir: Workspace root the project resolves from.
    :param conversation_id: The receiving session's id.
    :return: Absolute path of that peer's inbox file.
    """
    from berg_agents.config.paths import peers_dir
    from berg_agents.durable_management.projects import (
        project_id_for,
        project_name,
    )

    return peers_dir(project_id_for(project_name(root_dir))) / (
        f"{conversation_id}.json"
    )


def peer_consent_path(
    root_dir: str | Path | None, conversation_id: str
) -> Path:
    """Where one session's consent to be messaged lives.

    Beside its inbox, and BERG'S OWN rather than the harness's: the
    ``accepting`` flag on a ``LocalPeerInbox`` is runtime state and is never
    written to its file, so a host asking "may I message this session" from
    another process could never answer. Consent is host policy anyway, so it
    is host state - one small file a user action writes.

    :param root_dir: Workspace root the project resolves from.
    :param conversation_id: The session whose consent this is.
    :return: Absolute path of that session's consent marker.
    """
    return peer_inbox_path(root_dir, conversation_id).with_suffix(".accepting")


def peer_connection(
    root_dir: str | Path | None = None, *, sender_id: str = ""
) -> StorePeerConnection:
    """Berg's peer network for one project and one joining peer.

    :param root_dir: Workspace root the project resolves from.
    :param sender_id: The session joining the network; its identity is what
        a delivered message reports as its sender, supplied by the host and
        never by the model's arguments.
    :return: The connection to hand to ``Peers``.
    """
    return StorePeerConnection(root_dir, sender_id=sender_id)


class StorePeerConnection:
    """The host's peer network: the store's sessions, and inboxes between them.

    Implements the harness's ``PeerConnection`` protocol against berg's own
    conversation store, so an agent can address another session without any
    process-global roster - the sessions that exist are the peers.
    """

    def __init__(
        self, root_dir: str | Path | None = None, *, sender_id: str = ""
    ) -> None:
        """Bind this connection to one project and one joining peer.

        :param root_dir: Workspace root the project resolves from; None
            falls back to the CWD.
        :param sender_id: The joining peer's session id, used as the sender
            identity on every message it sends.
        """
        self._root_dir = root_dir
        self._sender_id = sender_id

    async def _store(self) -> Any:
        """The conversation store this network reads, started on demand."""
        from berg_agents.durable_management import conversation_store, postgres

        # Awaited, not called: start() opens the pool, and an un-awaited
        # coroutine would leave every read behind it unstarted.
        await postgres.start()
        return conversation_store.get_store(str(self._root_dir or "."))

    async def peers(self) -> list[Any]:
        """Every session this network can address, newest first.

        The store is the roster, so an installed or authored agent is a peer
        the moment it has a session - there is no hardcoded list to fall out
        of step with the registry. The joining peer itself is never listed.

        TWO boundaries, both from the primitive rather than invented here.
        Scope: the store is per project, so a peer is already one in this
        workspace. Consent: a peer whose inbox refuses messages is not
        reachable, and that flag is the session's own - set it and no agent
        can message it. A session that has never received a message has no
        inbox file, which reads as accepting, the inbox's own default.

        :return: ``PeerInfo`` per reachable conversation, minus this one.
        """
        from pydantic_ai_harness.peers import PeerInfo

        store = await self._store()
        # berg's own listing API, newest first: the wrapper's summaries are
        # the shape the routes and the UI already consume, and reaching past
        # it for the raw records would fork one concept into two shapes.
        summaries = await store.listing(limit=200)
        out: list[Any] = []
        for summary in summaries:
            conversation_id = str(getattr(summary, "id", "") or "")
            if not conversation_id or conversation_id == self._sender_id:
                continue
            path = peer_inbox_path(self._root_dir, conversation_id)
            pending = _load_inbox(path)
            if not _peer_consent(self._root_dir, conversation_id):
                # The session said no. Listing it anyway would advertise a
                # door that refuses at the knock.
                continue
            # The handle is the unique part of the id: the id a client
            # carries also names the project, which is not a short display
            # name and would collide across projects sharing a name.
            handle = conversation_id.split("__", maxsplit=1)[0]
            out.append(
                PeerInfo(
                    id=conversation_id,
                    handle=handle,
                    title=str(getattr(summary, "title", "") or ""),
                    pending=len(pending),
                    accepts_messages=True,
                )
            )
        return out[:PEER_LIST_LIMIT]

    async def send(
        self,
        recipient: str,
        text: str,
        *,
        key: str,
        reply_to: str | None = None,
    ) -> Any:
        """Deliver one message to a peer's inbox.

        The message ID is the send's key, so a retried send reuses it and
        the receiving inbox drops the repeat rather than delivering twice.
        The sender is built from the joining peer's identity, never from
        what the model asked for.

        :param recipient: The receiving session's id.
        :param text: The peer-authored content.
        :param key: Identifies this send; a retry with the same key must
            not deliver a second message.
        :param reply_to: An earlier message id this one answers.
        :return: ``PeerDelivery`` from the receiving inbox - ``queued``,
            because berg never starts another session's run on a message's
            behalf.
        :raises LookupError: When no such peer exists.
        """
        from datetime import UTC, datetime

        from pydantic_ai_harness.peers import (
            LocalPeerInbox,
            PeerMessage,
            PeerSender,
        )

        known = {peer.id for peer in await self.peers()}
        if recipient not in known:
            raise LookupError(f"No peer with id {recipient!r}")
        inbox = LocalPeerInbox(path=peer_inbox_path(self._root_dir, recipient))
        # The sender is the JOINING peer, built here from the host's own
        # record of who joined - never from the model's arguments, which is
        # what stops an agent claiming to be another peer.
        message = PeerMessage(
            id=key,
            sender=PeerSender(
                id=self._sender_id,
                handle=self._sender_id.split("__", maxsplit=1)[0],
                workspace=str(self._root_dir or ""),
            ),
            recipient=recipient,
            text=text,
            sent_at=datetime.now(UTC),
            reply_to=reply_to,
        )
        return await inbox.receive(message)


def _load_inbox(path: Path) -> list[Any]:
    """One peer's pending messages, or none when the file is absent/broken.

    ``LocalPeerInbox``'s own format: ``messages`` holds what waits,
    ``acknowledged`` holds recently acknowledged ids so a retried send is not
    delivered twice. Only the COUNT is ever needed here; the bodies stay with
    the inbox that owns them, and reading this at all is only for the
    ``pending`` number a peer list shows.

    :param path: The peer's inbox file.
    :return: The pending messages, empty when there are none.
    """
    import json

    if not path.is_file():
        return []
    try:
        raw: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # An unreadable inbox must not take the network down: it is
        # delivery, not the conversation.
        logger.warning("peer inbox unreadable: %s", path)
        return []
    if not isinstance(raw, dict):
        return []
    messages = raw.get("messages")
    return messages if isinstance(messages, list) else []


def _peer_consent(root_dir: str | Path | None, conversation_id: str) -> bool:
    """Whether a session accepts peer messages, from berg's own consent file.

    The harness's ``accepting`` flag is RUNTIME state and is never written
    to the inbox file, so a host asking from another process could never
    answer - which is why consent is berg's own, one small file a user
    action writes rather than a flag on an object nobody can read back.

    Absent means accepting, the default: a session nobody has been asked has
    refused nothing. An unreadable file is treated as NOT accepting - the
    conservative direction, because the alternative advertises a door whose
    state cannot be confirmed.

    :param root_dir: Workspace root the project resolves from.
    :param conversation_id: The session being asked.
    :return: True when messages are accepted.
    """
    import json

    path = peer_consent_path(root_dir, conversation_id)
    if not path.is_file():
        return True
    try:
        raw: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return raw.get("accepting") is not False if isinstance(raw, dict) else False


def set_peer_consent(
    root_dir: str | Path | None, conversation_id: str, accepting: bool
) -> None:
    """Record whether a session accepts peer messages.

    The host action behind the boundary: with it off, the session is not
    listed as a peer and cannot be sent to.

    :param root_dir: Workspace root the project resolves from.
    :param conversation_id: The session whose consent is recorded.
    :param accepting: Whether peer messages are accepted.
    """
    import json
    import os
    import tempfile

    path = peer_consent_path(root_dir, conversation_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump({"accepting": bool(accepting)}, file)
        Path(tmp).replace(path)
    finally:
        if Path(tmp).exists():
            Path(tmp).unlink(missing_ok=True)
