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

"""The message queues monitors steer into, one per session.

A monitor's sink reads ``ctx.deps.message_queue``; the deep agent's
``MessageQueueCapability`` drains the queue it was constructed with,
before each model request. Both must be the same instance or monitor
events buffer unheard - and the instance must be scoped to the session,
or steering one session delivers into every other live session. Agents
are built once per session and cached, so a per-session queue lives here
process-wide: one instance per session, shared by capability and deps.
"""

from __future__ import annotations

from typing import Any


def shared_message_queue(session_id: str = "") -> Any:
    """The message queue for one session, built on first use.

    :param session_id: The session the queue belongs to; an empty id
        falls back to the legacy process-wide slot.
    :return: The ``MessageQueue`` instance for that session.
    """
    holder = shared_message_queue.__dict__
    queues = holder.setdefault("_queues", {})
    queue = queues.get(session_id)
    if queue is None:
        from pydantic_deep.features.message_queue import MessageQueue

        queue = MessageQueue()
        queues[session_id] = queue
    return queue
