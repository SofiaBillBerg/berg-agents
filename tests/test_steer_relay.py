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

"""The steer relay: a mid-pass steer reaches the model inside the pass.

``steer`` hands the user's words to the library's pending-message queue
through the pass's live run, so the model reads them at its next step
instead of waiting for a pass boundary. The live run is not an attribute
of the event-stream handle — the run attaches itself to the handle's
binding when it starts — so the wiring resolves it from there. The
boundary drain is the fallback for steers the relay could not take, and
it skips what the relay delivered: one delivery, always. These tests
pin the wiring, the relay, the exclusion, and the strip's contract.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Self

import pytest

from berg_agents.ui import live_run
from berg_agents.ui.live_run import LiveRun


class _FakeAgentRun:
    """The library's AgentRun stand-in: records what the relay enqueues."""

    def __init__(self) -> None:
        """Start with an empty queue."""
        self.enqueued: list[str] = []

    def enqueue(self, *content: Any, **kwargs: Any) -> str:
        """Record the content and answer with an enqueue id."""
        self.enqueued.extend(str(item) for item in content)
        return f"enqueue-{len(self.enqueued)}"


class _FakeStream:
    """One pass's event stream: an async context manager and iterator.

    Carries the binding a real handle attaches its live run to, and
    yields the scripted events in order.
    """

    def __init__(self, run: Any, events: list[Any]) -> None:
        """Bind the fake live run and the events this pass yields."""
        self._binding = SimpleNamespace(agent_run=run)
        self._events = list(events)

    async def __aenter__(self) -> Self:
        """Enter the pass, as ``async with`` does."""
        return self

    async def __aexit__(self, *exc: object) -> None:
        """Leave the pass; the fake run needs no teardown."""

    def __aiter__(self) -> Any:
        """Iterate the scripted events."""
        return self._iterate()

    async def _iterate(self) -> Any:
        for event in self._events:
            yield event


class _FakeAgent:
    """Hands the test's one scripted pass to ``run_stream_events``."""

    def __init__(self, stream: _FakeStream) -> None:
        """Bind the pass the run will stream."""
        self._stream = stream

    def run_stream_events(
        self, prompt: Any = None, **kwargs: Any
    ) -> _FakeStream:
        """Return the scripted pass."""
        return self._stream


def _result() -> Any:
    """A pass result with nothing to guard, persist, or park on."""
    return SimpleNamespace(
        output="the answer",
        all_messages=list,
        new_messages=list,
        conversation=None,
    )


def test_live_run_resolves_from_the_event_handle() -> None:
    """The handle's binding is the route to the live run.

    ``AgentRunEvents`` has no ``run`` attribute — the live run attaches
    itself to the handle's binding when the background run starts, and
    that binding is the library's only route to it. A handle whose run
    has not started resolves to None, and the relay falls back to the
    boundary drain.
    """
    fake_run = _FakeAgentRun()
    started = _FakeStream(fake_run, [])
    assert live_run._live_run_from_events(started) is fake_run
    not_started = SimpleNamespace(_binding=SimpleNamespace(agent_run=None))
    assert live_run._live_run_from_events(not_started) is None
    assert live_run._live_run_from_events(SimpleNamespace()) is None


@pytest.mark.asyncio
async def test_mid_pass_steer_is_relayed_and_delivered_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A steer sent mid-pass reaches the run, once, and leaves the strip.

    The pass's live run is observed from the event handle as events
    flow, so a steer sent while the pass runs is enqueued into the
    library's pending-message queue — the model reads it at its next
    step inside this pass. The boundary drain skips it (the relay
    delivered it), the run's list is consumed with it, and the handle
    is released when the pass ends.
    """
    run = LiveRun("probe-session__berg-agents")
    run.root_dir = "/tmp"
    fake_run = _FakeAgentRun()
    stream = _FakeStream(
        fake_run,
        [SimpleNamespace(result=None), SimpleNamespace(result=_result())],
    )
    agent = _FakeAgent(stream)

    steered = False
    real_push = run.push

    def push_and_steer(event: Any) -> None:
        nonlocal steered
        real_push(event)
        if not steered:
            steered = True
            # Mid-pass: the pass is running and the handle is observed.
            run.steer("a steer mid-pass")

    monkeypatch.setattr(run, "push", push_and_steer)

    await run._run(agent, "the question", "model", [])

    assert run.state == "done"
    assert fake_run.enqueued == ["a steer mid-pass"]
    # The drain consumed the steer without prompting it again: the
    # relay's delivery is the only one.
    assert run._steers == []
    assert run._relayed_steers == []
    # The pass is over: its handle is released.
    assert run._active_run is None
    if run._guard_reset_task is not None:
        await run._guard_reset_task


@pytest.mark.asyncio
async def test_steer_with_a_live_run_enqueues_and_remembers() -> None:
    """A steer with a live run is enqueued and marked as relayed."""
    run = LiveRun("probe-session__berg-agents")
    fake_run = _FakeAgentRun()
    run._active_run = fake_run
    assert run.steer("a steer") is True
    assert fake_run.enqueued == ["a steer"]
    assert run._relayed_steers == ["a steer"]
    assert run._steers == ["a steer"]
    # The user's arrival ends the unattended stretch: the guard reset
    # the steer kicked off must not outlive the test.
    if run._guard_reset_task is not None:
        await run._guard_reset_task


@pytest.mark.asyncio
async def test_steer_without_a_live_run_queues_for_the_boundary() -> None:
    """No live handle: the steer waits for the boundary drain.

    Between passes, and while parked, there is no run to enqueue to;
    the words stay queued and the boundary carries them.
    """
    run = LiveRun("probe-session__berg-agents")
    assert run.steer("a steer") is True
    assert run._steers == ["a steer"]
    assert run._relayed_steers == []
    if run._guard_reset_task is not None:
        await run._guard_reset_task


@pytest.mark.asyncio
async def test_relay_failure_falls_back_to_the_boundary_drain() -> None:
    """A run that ended refuses the enqueue; the steer still queues.

    ``AgentRun.enqueue`` raises once its run has ended. The refusal is
    logged and the steer falls back to the boundary drain — the words
    are never lost because the relay could not take them.
    """
    from pydantic_ai.exceptions import UserError

    class EndedRun:
        def enqueue(self, *content: Any, **kwargs: Any) -> None:
            """Refuse, as an ended run does."""
            raise UserError("the run has ended")

    run = LiveRun("probe-session__berg-agents")
    run._active_run = EndedRun()
    assert run.steer("a steer") is True
    assert run._steers == ["a steer"]
    assert run._relayed_steers == []
    if run._guard_reset_task is not None:
        await run._guard_reset_task


def test_boundary_drain_skips_relayed_steers() -> None:
    """A delivered steer is not prompted again at the boundary.

    The relay handed it to the library's queue and the model reads it
    from there; the drain skips it (like a send-time-persisted steer)
    but still consumes it from the run's list, so the strip empties.
    """
    run = LiveRun("probe-session__berg-agents")
    run._steers.extend(["delivered", "queued"])
    run._relayed_steers.append("delivered")
    assert live_run._steer_text(run) == "queued"
    assert run._steers == []
    assert run._relayed_steers == []


def test_boundary_drain_skips_relayed_and_persisted_steers() -> None:
    """Both exclusion reasons apply, in the order the steers arrived.

    A steer persisted at send time and one the relay delivered are both
    already on their way to the model; only the steer neither channel
    took is prompted at the boundary.
    """
    run = LiveRun("probe-session__berg-agents")
    run._steers.extend(["relay", "boundary", "record"])
    run._relayed_steers.append("relay")
    run._persisted_steers.append("record")
    assert live_run._steer_text(run) == "boundary"
    assert run._steers == []
    assert run._relayed_steers == []
    assert run._persisted_steers == []


@pytest.mark.asyncio
async def test_relayed_steers_stay_in_the_strip_until_consumed() -> None:
    """A delivered steer still shows as queued until the boundary consumes it.

    The relay's delivery lands in the model's next request, but the
    strip empties only when the boundary consumes the steer — by then
    the model has read it (or it is recorded at a pause, for the next
    request), so the strip never claims "read" before the run does.
    """
    run = LiveRun("probe-session__berg-agents")
    run._active_run = _FakeAgentRun()
    run.steer("a steer")
    status = await run.status()
    assert status["steering"] == ["a steer"]
    live_run._steer_text(run)
    status = await run.status()
    assert status["steering"] == []
    if run._guard_reset_task is not None:
        await run._guard_reset_task
