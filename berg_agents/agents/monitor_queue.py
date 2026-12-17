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

"""The one message queue monitors steer into.

A monitor's sink reads ``ctx.deps.message_queue``; the deep agent's
``MessageQueueCapability`` drains the queue it was constructed with,
before each model request. Both must be the same instance or monitor
events buffer unheard. Agents are built once per session and cached,
turns are rebuilt per request, so the queue lives here process-wide:
one instance, shared by capability and deps alike.
"""

from __future__ import annotations

from typing import Any


def shared_message_queue() -> Any:
    """The process-wide message queue, built on first use.

    :return: The shared ``MessageQueue`` instance.
    """
    holder = shared_message_queue.__dict__
    queue = holder.get("_queue")
    if queue is None:
        from pydantic_deep.features.message_queue import MessageQueue

        queue = MessageQueue()
        holder["_queue"] = queue
    return queue
