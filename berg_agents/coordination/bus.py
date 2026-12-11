"""Berg's message bus for the coordination surface.

``subagents_pydantic_ai`` defines ``MessageBusProtocol`` and ships
``InMemoryMessageBus`` as its default, and the docs name the replacement
seam explicitly. Berg used to write its own bus over that protocol - a
second queue map, a second set of pending-question futures, a second
ask/answer correlation - and the copy drifted into two defects the
original does not have: a synchronous ``get_messages`` against a protocol
that declares it ``async``, and no ``is_registered``. That is what a
duplicate of library machinery always does, so this module no longer
carries one. It is the library's own bus with ONE addition.

The DURABLE half is berg's Postgres, riding the pool every other store
shares (see :mod:`berg_agents.durable_management.coordination`). Delivery
stays in-process - a delegated run and its parent are asyncio tasks in one
loop, so a queue per registered agent delivers immediately and a
question's answer resolves without a network hop - which is the topology
the library's default is built for, and the topology berg runs in. What
has to outlive the process is what was SAID between runs: the steering a
parent released into a peer, the questions a peer asked and the answers it
got. That is a database row, not a second transport.

Messages are the library's own ``AgentMessage``, reduced by ``_encode``
to the fields a bus record needs. ``AgentMessage`` is a plain dataclass
with no pydantic-ai adapter, so this record is deliberately a projection
rather than a second type: keeping a parallel schema is how two formats
drift apart, and the fork would fail exactly where it matters - reading
back what a run said.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from subagents_pydantic_ai import AgentMessage
from subagents_pydantic_ai.message_bus import InMemoryMessageBus

logger = logging.getLogger(__name__)


def _encode(message: Any) -> dict[str, Any]:
    """One message as a JSON-safe dict.

    :param message: The library's ``AgentMessage``.
    :return: Its fields, normalised.
    """
    return {
        "type": str(getattr(message, "type", "")),
        "sender": str(getattr(message, "sender", "")),
        "receiver": str(getattr(message, "receiver", "")),
        "payload": getattr(message, "payload", None),
        "task_id": str(getattr(message, "task_id", "") or ""),
        "id": str(getattr(message, "id", "") or ""),
        "correlation_id": getattr(message, "correlation_id", None)}


class BergMessageBus(InMemoryMessageBus):
    """The library's in-memory bus, recording every message it delivers.

    Every method the protocol names is inherited rather than re-written,
    so ``get_messages`` is ``async`` and ``is_registered`` exists because
    the library wrote them - not because berg copied them and drifted.
    The ONE override appends a message to berg's Postgres before it is
    delivered, which preserves the behaviour that mattered in the old
    hand-rolled bus: a message that cannot be delivered is still a fact
    about the run, and losing it would make the tree lie about what was
    sent.

    ``register_agent`` is deliberately NOT overridden. A registration is
    process-local delivery state (the queue is handed to the caller and
    dies with the run), and the id a child registers under is
    ``subagent-{task_id}`` - never a conversation - so writing it down
    would produce a durable record that answers no question.
    """

    def __init__(self, root_dir: str | Path | None = None) -> None:
        """Build the library's bus and keep berg's project root on it.

        :param root_dir: Workspace root the recorded traffic belongs to;
            None resolves the project from the process's working
            directory, which is why a caller that knows its root passes it.
        """
        super().__init__()
        self.root_dir = root_dir
        from berg_agents.durable_management import coordination

        # Resolved once, at construction: the project a bus records under
        # is fixed for the bus's life, and re-deriving it per message
        # would pay a path resolution for every steer.
        self.project_id = coordination.project_id(root_dir)

    async def send(self, message: AgentMessage) -> None:
        """Record one message, then deliver it as the library does.

        Recording first, on purpose: the base class raises ``KeyError``
        for an unregistered receiver, and an undeliverable message is
        still something that happened.

        :param message: The library's ``AgentMessage``.
        :raises KeyError: When the receiver was never registered.
        """
        await self._record(message)
        await super().send(message)

    # -- the durable half ---------------------------------------------------

    async def _record(self, message: Any) -> None:
        """Append one message to this project's coordination traffic.

        Failure-isolated: a store that cannot be written must not fail the
        delivery it is recording, and the failure is logged rather than
        swallowed - a message lost from the tree is why a run looks like
        it never happened.

        :param message: The message to record.
        """
        try:
            from berg_agents.durable_management import coordination

            await coordination.ensure()
            await coordination.record(self.project_id, _encode(message))
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception]
            logger.info("bus record skipped: %s", exc)

    # -- reads --------------------------------------------------------------

    async def recorded(self, limit: int = 200) -> list[dict[str, Any]]:
        """This project's recorded coordination traffic, newest last.

        :param limit: Maximum messages to read.
        :return: The messages as dicts, oldest first.
        """
        from berg_agents.durable_management import coordination

        return await coordination.recent(self.project_id, limit=limit)


__all__ = ["BergMessageBus"]
