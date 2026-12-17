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

"""Answered tool approvals must survive the client's part shape.

The browser (AI SDK v7) sends ``rawInput`` beside ``input`` on every tool
part; pydantic-ai's part models do not declare it on any state a tool
call can be in, so an extra-forbidden rejection fails the whole request.
An answered approval re-POSTs the whole history, so one such part made
every resume fail to parse - the run then waited for a decision it could
not read, and the client saw the stream end as "TypeError: network
error".
"""

from __future__ import annotations

import json

import pytest

from pydantic_ai.tools import ToolApproved
from pydantic_core import ValidationError

# ruff: ignore[import-private-name] - the body normaliser is the unit under test
from berg_agents.ui.route_handlers.chat import (
    BergVercelAIAdapter,
    _normalise_tool_parts,
)


def _body(
    tool_type: str,
    state: str,
    *,
    tool_name: str | None = None,
    raw_input: bool = True,
) -> bytes:
    """One submit-message whose assistant turn ends in a tool part."""
    part: dict[str, object] = {
        "type": tool_type,
        "toolCallId": "call-1",
        "state": state,
        "input": {"path": "feat_dev/spec.md", "content": "hello"},
        "approval": {"id": "call-1", "approved": True}}
    if raw_input:
        part["rawInput"] = '{"path": "feat_dev/spec.md", "content": "hello"}'
    if tool_name:
        part["toolName"] = tool_name
    return json.dumps({
        "id": "chat-1",
        "trigger": "submit-message",
        "messages": [
            {
                "id": "m0",
                "role": "user",
                "parts": [{"type": "text", "text": "go"}]},
            {"id": "m1", "role": "assistant", "parts": [part]}]}).encode()


def test_the_bodys_tool_part_parses() -> None:
    """The shape the browser sends must not fail request validation."""
    run_input = BergVercelAIAdapter.build_run_input(
        _body("tool-write_file", "approval-responded")
    )
    assert type(run_input).__name__ == "SubmitMessage"
    assert len(BergVercelAIAdapter.load_messages(run_input.messages)) == 2


def test_an_answered_approval_reaches_the_resume() -> None:
    """The decision, and the user's edited args, ride the resume."""
    run_input = BergVercelAIAdapter.build_run_input(
        _body("tool-write_file", "approval-responded")
    )
    deferred = BergVercelAIAdapter.deferred_tool_results_from(run_input)
    assert deferred is not None
    approved = deferred.approvals["call-1"]
    assert isinstance(approved, ToolApproved)
    assert approved.override_args == {
        "path": "feat_dev/spec.md",
        "content": "hello"}


def test_a_denied_part_parses_without_an_approval() -> None:
    """The terminal denied state is not an unanswered call to answer."""
    run_input = BergVercelAIAdapter.build_run_input(
        _body("tool-write_file", "output-denied")
    )
    assert type(run_input).__name__ == "SubmitMessage"
    deferred = BergVercelAIAdapter.deferred_tool_results_from(run_input)
    assert deferred is None or not deferred.approvals


def test_the_dynamic_spelling_parses_too() -> None:
    """A part already in pydantic's dynamic shape is not broken."""
    run_input = BergVercelAIAdapter.build_run_input(
        _body("dynamic-tool", "approval-responded", tool_name="write_file")
    )
    deferred = BergVercelAIAdapter.deferred_tool_results_from(run_input)
    assert deferred is not None
    dynamic = deferred.approvals["call-1"]
    assert isinstance(dynamic, ToolApproved)
    assert dynamic.override_args is not None
    assert dynamic.override_args["path"] == "feat_dev/spec.md"


def test_raw_input_is_what_had_to_go() -> None:
    """Without the strip the very same body fails validation."""
    # ruff: ignore[import-private-name] - the adapter is berg's own seam
    from pydantic_ai.ui.vercel_ai._adapter import VercelAIAdapter

    body = _body("tool-write_file", "approval-responded")
    with pytest.raises(ValidationError):
        VercelAIAdapter.build_run_input(body)
    assert BergVercelAIAdapter.build_run_input(body)


def test_a_body_without_tool_parts_is_untouched() -> None:
    """A plain text body comes back byte-identical."""
    plain = json.dumps({
        "id": "chat-2",
        "trigger": "submit-message",
        "messages": [
            {
                "id": "m0",
                "role": "user",
                "parts": [{"type": "text", "text": "hi"}]}
        ]}).encode()
    assert _normalise_tool_parts(plain) == plain


def test_only_raw_input_is_dropped() -> None:
    """Every other field on the part survives the strip."""
    body = _body("tool-write_file", "approval-responded")
    before = json.loads(body)["messages"][1]["parts"][0]
    after = json.loads(_normalise_tool_parts(body))["messages"][1]["parts"][0]
    assert "rawInput" not in after
    before.pop("rawInput")
    assert after == before
