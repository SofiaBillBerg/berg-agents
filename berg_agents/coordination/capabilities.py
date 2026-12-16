"""The coordination capability every agent carries.

One function, so no builder assembles the capability its own way. The
connection and the inbox are both per SESSION: the connection's sender is
this session's identity, and the inbox is the one file where this session's
peer messages wait. Building them per session is what makes a coordinated
run separately owned - its own conversation, its own inbox, its own consent -
rather than a child bound to whoever started it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def peers_capability(
    session_id: str, root_dir: str | Path | None = None
) -> Any:
    """The ``Peers`` capability for one session, ready to add to an agent.

    :param session_id: The session this agent runs as; its identity is the
        sender on every message it sends and the inbox its messages wait in.
    :param root_dir: Workspace root the project resolves from; None falls
        back to the CWD.
    :return: A configured ``Peers`` capability.
    """
    from berg_agents.coordination.peers import peer_connection, peer_inbox_path
    from pydantic_ai_harness import Peers
    from pydantic_ai_harness.peers import LocalPeerInbox

    connection = peer_connection(root_dir, sender_id=session_id)
    inbox = LocalPeerInbox(path=peer_inbox_path(root_dir, session_id))
    return Peers(connection, inbox=inbox)
