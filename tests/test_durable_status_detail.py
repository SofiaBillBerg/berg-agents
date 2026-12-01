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
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.

"""A failed run's status must carry the sentence explaining it.

The browser's failure card reads ``detail`` from ``/api/chat/status``.
That field was hardcoded empty, so the card showed a title over nothing
while the transcript - built from the same record - carried the whole
story. Both readers now share one rule.
"""

from __future__ import annotations

import asyncio

from typing import Any
from unittest.mock import AsyncMock, patch

# ruff: ignore[import-private-name] - the sentence rule is the unit under test
from berg_agents.ui.durable_feed import DurableRun, _readable_error


#: The task record's error, as pgtask stores it: a JSON *string*.
_RECORDED_ERROR = (
    '{"type": "handler_error", "message": "ModelAuthenticationError: '
    'status_code: 401, model_name: sofia/free-stack", "retryable": true}'
)


def _status_with(state: dict[str, Any]) -> dict[str, Any]:
    """Run one status read against a stubbed durable record."""
    from berg_agents.durable_layer import pgtask_host

    with patch.object(pgtask_host, "turn_state", AsyncMock(return_value=state)):
        return asyncio.run(DurableRun("task-1").status())


def _outcome_with(state: dict[str, Any]) -> tuple[str, str]:
    """Run one outcome read against a stubbed durable record."""
    from berg_agents.durable_layer import pgtask_host

    with patch.object(pgtask_host, "turn_state", AsyncMock(return_value=state)):
        return asyncio.run(DurableRun("task-1").outcome())


def test_a_failure_reports_its_sentence() -> None:
    """The record's JSON becomes the message, never the payload."""
    status = _status_with({"state": "failed", "error": _RECORDED_ERROR})
    assert status["outcome"] == "failed"
    assert status["detail"].startswith(
        "ModelAuthenticationError: status_code: 401"
    )
    assert "handler_error" not in status["detail"]


def test_a_stop_reports_the_stop_note() -> None:
    """A cancelled run says it was stopped, not that it failed."""
    state = {"state": "cancelled", "error": {"type": "cancelled"}}
    status = _status_with(state)
    kind, detail = _outcome_with(state)
    assert status["outcome"] == "cancelled"
    assert status["detail"] == "⏹ Stopped by user."
    assert kind == "cancelled"
    assert detail == "⏹ Stopped by user."


def test_a_completed_run_has_no_detail() -> None:
    """A turn that worked carries no failure sentence."""
    status = _status_with({"state": "succeeded"})
    assert status["outcome"] == "completed"
    assert not status["detail"]


def test_status_and_outcome_agree() -> None:
    """One rule: the two readers never describe an ending differently."""
    state = {"state": "failed", "error": _RECORDED_ERROR}
    assert _status_with(state)["detail"] == _outcome_with(state)[1]


def test_readable_error_handles_both_records() -> None:
    """The dict and its JSON-string spelling read the same."""
    assert _readable_error({"type": "x", "message": "boom"}) == "boom"
    assert _readable_error('{"type": "x", "message": "boom"}') == "boom"
    assert _readable_error(None) == "the run failed"
