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
# along with this program.  If not, see <https://www.gnu.org/licenses/agpl-3.0.html>.

"""The status endpoint's ``steering`` key — what the strip samples.

The WebUI's steering strip (``webapp/harness/steering.ts``) shows the
messages the agent has not read yet, sampled from
``GET /api/chat/status``: ``data.live === true &&
Array.isArray(data.steering)``. The key was never sent by a live run's
status, so the strip — built, polling — was permanently empty. These
tests pin the contract: queued steer texts appear as an array of
strings, and a consumed steer leaves the list.
"""

from __future__ import annotations

from typing import Any

import pytest

from berg_agents.ui import live_run
from berg_agents.ui.live_run import LiveRun


@pytest.mark.asyncio
async def test_status_lists_queued_steers() -> None:
    """A queued steer is reported as unread steering text.

    The run's own list of mid-turn messages is what the model has not
    read yet: it is drained at the next pass boundary, which is when the
    steer lands in the transcript. Until then the status carries it.
    """
    run = LiveRun("probe-session__berg-agents")
    run._steers.extend(["first steer", "second steer"])
    status = await run.status()
    assert status["steering"] == ["first steer", "second steer"]
    assert status["live"] is False  # the run has not started


@pytest.mark.asyncio
async def test_steering_is_empty_when_nothing_is_queued() -> None:
    """Nothing queued: the key is present and empty, never missing.

    The strip's contract reads ``Array.isArray(data.steering)``; an
    omitted key and an empty array both render as no strip, but the
    shape stays stable for the client.
    """
    run = LiveRun("probe-session__berg-agents")
    status = await run.status()
    assert status["steering"] == []


@pytest.mark.asyncio
async def test_consumed_steers_leave_the_status() -> None:
    """A steer a pass boundary consumed leaves the strip.

    ``_steer_text`` drains the run's list when the next pass starts —
    the steer is in the history the pass continues from from that
    moment. The status must stop reporting it, so the strip empties and
    the steer lives on only in the transcript at its real position.
    """
    run = LiveRun("probe-session__berg-agents")
    run._steers.append("a steer")
    drained: Any = live_run._steer_text(run)
    assert drained == "a steer"
    status = await run.status()
    assert status["steering"] == []
