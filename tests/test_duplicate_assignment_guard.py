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

"""A team assignment must not be duplicated by a ``task`` call."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

import pytest

from pydantic_ai.exceptions import ApprovalRequired, ModelRetry

from berg_agents.coordination.gate import CoordinationGate


def _gate() -> CoordinationGate:
    return CoordinationGate(tools=frozenset({"assign_task", "task"}))


async def _before(
    gate: CoordinationGate, name: str, args: dict[str, Any]
) -> Any:
    return await gate.before_tool_execute(
        cast(Any, SimpleNamespace(tool_call_approved=False)),
        call=SimpleNamespace(),
        tool_def=cast(Any, SimpleNamespace(name=name)),
        args=args,
    )


@pytest.mark.asyncio
async def test_an_assignment_blocks_a_duplicate_task_call() -> None:
    """``assign_task`` parks once; a ``task`` repeating its description is refused."""
    gate = _gate()
    assignment = {
        "member_name": "reader_e",
        "task_description": "Write verify-e.txt"}
    with pytest.raises(ApprovalRequired):
        await _before(gate, "assign_task", assignment)
    with pytest.raises(ModelRetry) as refused:
        await _before(
            gate,
            "task",
            {"subagent_type": "general", "description": "Write verify-e.txt"},
        )
    assert "already assigned" in str(refused.value)
    # Different work is still allowed through the gate (parks for approval).
    with pytest.raises(ApprovalRequired):
        await _before(gate, "task", {"description": "Write something else"})


@pytest.mark.asyncio
async def test_a_task_before_any_assignment_is_not_blocked() -> None:
    """Normal delegation is untouched by the duplicate guard."""
    gate = _gate()
    with pytest.raises(ApprovalRequired):
        await _before(gate, "task", {"description": "Write verify-e.txt"})
