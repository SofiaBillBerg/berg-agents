# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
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
# along with this program.  If not, see <https://www.gnu.org/licenses/agpl-3.0.html>.

"""One steering queue per session, shared by the agent and its run deps."""

from __future__ import annotations

from berg_agents.agents.monitor_queue import shared_message_queue


def test_each_session_gets_its_own_queue() -> None:
    """A queue is scoped to one session, so steering cannot cross sessions."""
    a = shared_message_queue("session-a")
    b = shared_message_queue("session-b")
    assert a is not b
    assert shared_message_queue("session-a") is a
    assert shared_message_queue("") is shared_message_queue("")
