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

"""The capability-authoring gate must actually gate.

``build.py`` attaches ``CapabilityCreation`` to every agent whose profile
allows authoring, and the chat path loads what the model writes into
later runs - so an ``author_capability`` call is a model writing Python
this process executes. The guardrail that used to sit there approved
unconditionally, which parks nothing; this capability raises
``ApprovalRequired`` instead, the same mechanism the coordination gate
uses, so the call lands on the user's approval card.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from pydantic_ai.exceptions import ApprovalRequired

from berg_agents.capabilities.authoring_gate import (
    AUTHORING_TOOLS,
    GATE_ORIGIN,
    authoring_gate,
)


def _run_context(*, approved: bool) -> Any:
    """A run context, with or without the framework's approval mark."""
    return SimpleNamespace(tool_call_approved=approved)


def _tool_def(name: str) -> Any:
    """A tool definition carrying one name."""
    return SimpleNamespace(name=name)


async def _call(gate: Any, name: str, *, approved: bool = False) -> Any:
    """Run one call through the gate, the way the framework calls it."""
    return await gate.before_tool_execute(
        _run_context(approved=approved),
        call=SimpleNamespace(tool_call_id="call-1"),
        tool_def=_tool_def(name),
        args={"name": "x", "code": "print('hi')"},
    )


@pytest.mark.asyncio
async def test_a_writing_call_parks_for_the_user() -> None:
    """An authoring call raises, and the card says where it came from."""
    with pytest.raises(ApprovalRequired) as raised:
        await _call(authoring_gate(), "author_capability")
    assert raised.value.metadata is not None
    metadata = raised.value.metadata
    assert metadata["origin"] == GATE_ORIGIN
    assert "approval" in metadata["reason"]


@pytest.mark.asyncio
async def test_a_disabling_call_parks_too() -> None:
    """Disabling an authored capability changes what later runs load."""
    with pytest.raises(ApprovalRequired):
        await _call(authoring_gate(), "disable_authored_capability")


@pytest.mark.asyncio
async def test_an_approved_call_executes_once() -> None:
    """The framework marks the context when the decision lands; without
    this the resumed call would park again, in a loop nobody breaks.
    """
    args = await _call(authoring_gate(), "author_capability", approved=True)
    assert args == {"name": "x", "code": "print('hi')"}


@pytest.mark.asyncio
async def test_a_read_is_never_gated() -> None:
    """Listing what exists changes nothing, so it never waits."""
    for name in ("list_authored_capabilities", "read_file", "anything"):
        assert await _call(authoring_gate(), name) is not None


def test_the_default_list_is_the_state_changing_tools() -> None:
    """The factory gates exactly the two calls that change what runs."""
    gate = authoring_gate()
    assert set(gate.tools) == set(AUTHORING_TOOLS)
    assert "list_authored_capabilities" not in gate.tools


def test_an_empty_list_gates_nothing() -> None:
    """``None`` and "nothing" are expressible separately, so a caller
    assembling without an authoring surface gets a genuinely inert gate.
    """
    assert authoring_gate(tools=frozenset()).tools == frozenset()
