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

"""A turn interrupted mid-tool-loop must not block every later send.

The observed failure, from the server's own record of a real session:

    "Cannot provide a new user prompt when the message history contains
     unprocessed tool calls."

A pass that died between "the model called these tools" and "their
results came back" leaves calls with no answer, and pydantic-ai then
refuses every later turn with a new prompt. From the outside that looks
like the chat dying silently - a 200 and no answer - because the run's
recorded reason never reached the browser.

The fix closes the calls out with the results the transcript already
holds, and with a plain note when no result was ever recorded, so the
history becomes consistent before the next prompt goes in.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from pydantic_ai import Conversation
from pydantic_ai.messages import (
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)

from berg_agents.ui.live_run import close_unprocessed_tool_calls


def _conversation_with_unprocessed_calls() -> Conversation:
    """A history ending on tool calls with no answers after them."""
    return Conversation(
        messages=[
            ModelRequest(parts=[UserPromptPart(content="read these files")]),
            ModelResponse(
                parts=[
                    TextPart(content="Reading the files now."),
                    ToolCallPart(
                        tool_name="read_file",
                        args={"path": "a.py"},
                        tool_call_id="call-a",
                    ),
                    ToolCallPart(
                        tool_name="read_file",
                        args={"path": "b.py"},
                        tool_call_id="call-b",
                    )]
            )]
    )


def test_recorded_results_close_the_calls_out() -> None:
    """A call whose result was recorded keeps that result.

    The work survives: the model is told what its tool actually returned
    rather than being sent back to re-read the file.
    """
    conversation = _conversation_with_unprocessed_calls()
    recovered = {
        "call-a": ToolReturnPart(
            tool_name="read_file",
            content="[a.py | 1 line] print(1)",
            tool_call_id="call-a",
        )
    }
    unverified = close_unprocessed_tool_calls(conversation, recovered)
    # Only call-b had no recorded result, so it is the one named.
    assert unverified == ['read_file({"path": "b.py"})']
    added = conversation.messages[-1]
    assert added.kind == "request"
    returned = {
        p.tool_call_id: p.content
        for p in added.parts
        if isinstance(p, ToolReturnPart)
    }
    assert returned["call-a"] == "[a.py | 1 line] print(1)"


def test_a_call_with_no_recorded_result_is_not_fabricated() -> None:
    """No result recorded means a note, not an invented success.

    The honest answer - "this was lost, re-run it" - beats an empty
    success the model would trust.
    """
    conversation = _conversation_with_unprocessed_calls()
    close_unprocessed_tool_calls(conversation, {})
    returned = {
        p.tool_call_id: p.content
        for p in conversation.messages[-1].parts
        if isinstance(p, ToolReturnPart)
    }
    assert "call-a" in returned
    note = returned["call-a"]
    assert isinstance(note, str)
    assert "lost" in note.lower()
    assert "re-run" in note.lower()


def test_the_output_is_a_consistent_history() -> None:
    """After the close-out, every call has an answer."""
    conversation = _conversation_with_unprocessed_calls()
    close_unprocessed_tool_calls(conversation, {})
    answered = {
        part.tool_call_id
        for message in conversation.messages
        if message.kind == "request"
        for part in message.parts
        if isinstance(part, ToolReturnPart)
    }
    called = {
        part.tool_call_id
        for message in conversation.messages
        if message.kind == "response"
        for part in message.parts
        if isinstance(part, ToolCallPart)
    }
    assert called == answered


def test_a_healthy_history_is_untouched() -> None:
    """Idempotence: a conversation that is already consistent is a no-op.

    The close-out runs on every send, so it must never touch a history
    that has nothing to fix.
    """
    conversation = Conversation(
        messages=[
            ModelRequest(parts=[UserPromptPart(content="read a.py")]),
            ModelResponse(
                parts=[
                    ToolCallPart(
                        tool_name="read_file",
                        args={"path": "a.py"},
                        tool_call_id="call-a",
                    )
                ]
            ),
            ModelRequest(
                parts=[
                    ToolReturnPart(
                        tool_name="read_file",
                        content="[a.py | 1 line] print(1)",
                        tool_call_id="call-a",
                    )
                ]
            )]
    )
    before = len(conversation.messages)
    assert close_unprocessed_tool_calls(conversation, {}) == []
    assert len(conversation.messages) == before


def test_a_history_that_carries_no_calls_is_a_noop() -> None:
    """A text-only conversation has nothing to close."""
    conversation = Conversation(
        messages=[
            ModelRequest(parts=[UserPromptPart(content="hello")]),
            ModelResponse(parts=[TextPart(content="hi")])]
    )
    assert close_unprocessed_tool_calls(conversation, {}) == []
    assert len(conversation.messages) == 2


def test_no_conversation_is_not_a_crash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An empty or absent conversation must never raise.

    The close-out runs inside the turn path, where an exception would
    take the send down with it - the very failure this fixes.
    """
    assert close_unprocessed_tool_calls(Conversation(messages=[]), {}) == []
