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

"""The argument-correction guardrail names the expected argument.

Observed live (2026-12-18 18:46): a peer emitted ``{"file": …}`` where
the ``write_file`` schema wants ``path``, exhausted its retry budget on
the raw validation dump, and re-parked instead of self-correcting. The
small local models berg runs read a structured ``ErrorDetails`` dump
poorly; the correction has to state plainly which argument the tool
expects. These tests pin the correction text and the hook's behaviour.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from pydantic_ai.exceptions import ModelRetry
from pydantic_ai.tools import ToolDefinition

# ruff: ignore[import-private-name] - the correction text builder is the unit under test
from berg_agents.capabilities.tool_argument_correction import (
    ToolArgumentCorrection,
    _correction_text,
    _expected_arguments,
)


def _write_file_def() -> ToolDefinition:
    """The reference case's tool: ``write_file(path, content)``."""
    return ToolDefinition(
        name="write_file",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"}},
            "required": ["path", "content"]},
    )


class _FakeValidationError(Exception):
    """A validation failure shaped like pydantic's ``ValidationError``."""

    def errors(self, **kwargs: Any) -> list[dict[str, Any]]:
        return [
            {
                "loc": ("path",),
                "msg": "Field required",
                "input": {"file": "feat_dev/analysis/core.md"}}
        ]


def test_expected_arguments_marks_required_ones() -> None:
    """The schema's properties become the named list, required marked."""
    expected = _expected_arguments(_write_file_def())
    assert "path (required)" in expected
    assert "content (required)" in expected


def test_expected_arguments_empty_without_properties() -> None:
    """A tool with no declared properties names nothing."""
    tool = ToolDefinition(
        name="bare", parameters_json_schema={"type": "object"}
    )
    assert not _expected_arguments(tool)


def test_correction_text_names_the_expected_argument() -> None:
    """The reference case: ``file`` sent, ``path`` expected — named."""
    text = _correction_text(
        SimpleNamespace(tool_name="write_file"),
        _write_file_def(),
        {"file": "feat_dev/analysis/core.md"},
        _FakeValidationError(),
    )
    assert "write_file" in text
    assert "path" in text  # the expected argument is named
    assert "Field required" in text  # the failure's own words travel
    assert "Expected arguments" in text
    assert "file" in text  # what was sent is quoted back


@pytest.mark.asyncio
async def test_hook_raises_model_retry_with_the_correction() -> None:
    """The hook re-raises the failure as a correction the model reads.

    Raising (rather than returning validated args) keeps the failure a
    failure: the tool manager charges the retry budget and sends the
    message to the model, which can correct the call inside the budget.
    """
    capability = ToolArgumentCorrection()
    with pytest.raises(ModelRetry) as raised:
        await capability.on_tool_validate_error(
            None,
            call=SimpleNamespace(tool_name="write_file"),
            tool_def=_write_file_def(),
            args={"file": "feat_dev/analysis/core.md"},
            error=_FakeValidationError(),
        )
    text = str(raised.value)
    assert "path" in text
    assert "Expected arguments for 'write_file'" in text
