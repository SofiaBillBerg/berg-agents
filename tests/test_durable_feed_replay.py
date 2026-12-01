# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture. The system follows a harness-based execution model with multiple specialized agents working together.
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
# You should have received a copy of the the GNU Affero General Public License
# along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.

"""The durable feed's replay must deliver each part exactly once.

The feed polls the durable record on a timer, and every poll walks the
whole history. A part that was delivered and closed on an earlier poll
therefore has to stay closed: emitting it again makes the browser see
the same reasoning step once per poll, which is what the chat UI showed
as a transcript looping the same thought.
"""

from __future__ import annotations

from pydantic_ai.messages import (
    ModelResponse,
    PartStartEvent,
    TextPart,
    ThinkingPart,
    ToolCallPart,
)

from berg_agents.ui.durable_feed import (
    _Replay,  # ruff: ignore[import-private-name]
)


def _history() -> list[ModelResponse]:
    """One settled assistant turn: thinking, a tool call, and text."""
    return [
        ModelResponse(
            parts=[
                ThinkingPart(content="Let me look at the repo first."),
                ToolCallPart(
                    tool_name="list_directory",
                    args={"path": "."},
                    tool_call_id="call-1",
                ),
                TextPart(content="Wrote the file.")]
        )
    ]


def _kinds(events: list[object]) -> list[str]:
    return [type(event).__name__ for event in events]


def test_a_settled_part_is_not_reopened_by_the_next_poll() -> None:
    """The same history polled twice must deliver the parts once.

    This is the loop: the second walk re-started every part the first
    walk had already opened and closed, so the wire saw the same thinking
    step once per poll.
    """
    replay = _Replay()
    history = _history()

    first = replay.open_events(history)
    # The walk closes each part as the next one starts, so only the last
    # stays open; close the rest the way the store's events would.
    first += replay.close_events(history)

    second = replay.open_events(history)
    second += replay.close_events(history)

    assert _kinds(first) == [
        "PartStartEvent",
        "PartEndEvent",
        "PartStartEvent",
        "PartEndEvent",
        "PartStartEvent",
        "PartEndEvent"]
    assert second == [], f"the second poll re-emitted: {_kinds(second)}"


def test_a_growing_part_still_streams_its_delta() -> None:
    """A part still open on the next poll grows, it does not restart."""
    replay = _Replay()
    growing = [ModelResponse(parts=[ThinkingPart(content="First half.")])]

    started = replay.open_events(growing)
    assert _kinds(started) == ["PartStartEvent"]

    growing[0].parts[0].content = "First half. Second half."
    growth = replay.open_events(growing)
    assert _kinds(growth) == ["PartDeltaEvent"]
    assert growth[0].delta.content_delta == " Second half."


def test_a_delivered_text_part_is_not_resent_after_it_settles() -> None:
    """Text a poll delivered is never streamed again."""
    replay = _Replay()
    history = _history()
    replay.open_events(history)
    replay.close_events(history)

    assert replay.open_events(history) == []


def test_event_indexes_stay_stable_across_polls() -> None:
    """The index a part was first delivered under never changes."""
    replay = _Replay()
    history = _history()
    indexes = [
        event.index
        for event in replay.open_events(history)
        if isinstance(event, PartStartEvent)
    ]
    replay.close_events(history)

    assert indexes == [0, 1, 2]
    # A later poll sees the same parts; no new start means no new index.
    assert replay.open_events(history) == []


def test_tool_result_parts_travel_once_as_their_own_event() -> None:
    """A tool result is one event, not repeated with every poll."""
    from pydantic_ai.messages import ToolReturnPart

    replay = _Replay()
    history = [
        ModelResponse(
            parts=[ToolReturnPart(tool_name="list_directory", content="a.md")]
        )
    ]
    first = replay.open_events(history)
    assert _kinds(first) == ["FunctionToolResultEvent"]
    assert replay.open_events(history) == []


def test_a_part_delivered_and_closed_emits_no_delta_either() -> None:
    """A closed part is finished: no restart and no trailing delta."""
    replay = _Replay()
    history = _history()
    replay.open_events(history)
    replay.close_events(history)

    # The record keeps the parts whole, so the settled content is longer
    # than anything a "growth" check could claim as new.
    assert replay.open_events(history) == []
    assert replay.close_events(history) == []


def test_readable_error_is_a_sentence_not_a_payload() -> None:
    """Either shape the error arrives in reads as one sentence."""
    # ruff: ignore[import-private-name] - the sentence rule is the unit under test
    from berg_agents.ui.durable_feed import _readable_error

    assert (
        _readable_error({
            "type": "handler_error",
            "message": "KeyError: nope",
            "retryable": True})
        == "KeyError: nope"
    )
    # the store's run_failed event carries the same error as a JSON string
    assert (
        _readable_error('{"type": "handler_error", "message": "boom"}')
        == "boom"
    )
    assert _readable_error("plain failure") == "plain failure"
    assert _readable_error("") == "the run failed"
    assert _readable_error(None) == "the run failed"
    # a dict with no message falls back to its type, never to "{}"
    assert _readable_error({"type": "timeout"}) == "timeout"


def test_a_stopped_turn_is_not_labelled_a_failure() -> None:
    """Stopping is control: it closes with a stop note, not a failure."""
    from berg_agents.ui import durable_feed

    assert durable_feed._STOPPED_PREFIX == "⏹ Stopped by user."
    assert durable_feed._FAILURE_PREFIX == "❌ This turn failed:"
    assert durable_feed._FAILURE_PREFIX != durable_feed._STOPPED_PREFIX
