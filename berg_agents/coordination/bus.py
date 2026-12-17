"""Berg's message bus: the library's bus, plus a durable record.

Delivery is ``subagents_pydantic_ai``'s in-memory bus - a delegated run
and its parent are asyncio tasks in one loop, so a queue per registered
agent delivers immediately. What has to outlive the process is what was
said between runs, so berg records every message to its own Postgres
(:mod:`berg_agents.durable_management.coordination`, over the pool every
other store shares) before the library delivers it.

The record is a projection of the library's ``AgentMessage`` built by
:func:`_encode` - not a parallel schema, which would drift from the
library's own and fail exactly where it matters: reading back what a
run said.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from loguru import logger
from subagents_pydantic_ai import AgentMessage
from subagents_pydantic_ai.message_bus import InMemoryMessageBus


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

    Every method the protocol names is inherited. The one override,
    :meth:`send`, records before it delivers, because the base class
    raises ``KeyError`` for an unregistered receiver and an
    undeliverable message is still a fact about the run.

    ``register_agent`` is NOT overridden: a registration is
    process-local delivery state, and the id a child registers under is
    ``subagent-{task_id}`` - never a conversation - so recording it
    would answer no question.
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

        A store that cannot be written must not fail the delivery it
        records, so a failure is logged and delivery proceeds.

        :param message: The message to record.
        """
        try:
            from berg_agents.durable_management import coordination

            await coordination.ensure()
            await coordination.record(self.project_id, _encode(message))
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception]
            logger.info("bus record skipped: {}", exc)

    # -- reads --------------------------------------------------------------

    async def recorded(self, limit: int = 200) -> list[dict[str, Any]]:
        """This project's recorded coordination traffic, newest last.

        :param limit: Maximum messages to read.
        :return: The messages as dicts, oldest first.
        """
        from berg_agents.durable_management import coordination

        return await coordination.recent(self.project_id, limit=limit)


__all__ = ["BergMessageBus"]
