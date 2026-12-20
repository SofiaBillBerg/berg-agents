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

r"""Argument-correction guardrail: a failed call is answered by naming the fix.

When a model calls a tool with arguments that fail validation, the
library retries the call carrying the raw validation details — a
structured ``ErrorDetails`` dump (``loc: ('path',)``, ``type: missing``).
The small local models berg runs read that poorly, and the correction
loop burns its retry budget on calls that keep missing the same field:
observed live, a peer emitted ``{"file": …}`` where the schema wants
``path``, exhausted its retries, and re-parked instead of self-correcting.

The wording is the whole fix — the same pattern as the unverified-tool-
result note in ``live_run.close_unprocessed_tool_calls``. This capability
hooks the library's own extension point for validation failures,
``on_tool_validate_error``, and re-raises the failure as a ``ModelRetry``
that states plainly which argument the tool expects, what the model sent,
and what to do. It fires at the FIRST validation failure, on every agent
(every berg agent is assembled through ``build.py``), inside the retry
budget — so the model gets the correction while it can still act on it.

The retry budget is charged exactly as the raw failure would charge it
(``ModelRetry`` and ``ValidationError`` both count), so nothing about the
loop's limits changes; only the message does.
"""

from __future__ import annotations

import dataclasses
from typing import Any

from pydantic_ai.capabilities import (
    AbstractCapability,
    RawToolArgs,
    ValidatedToolArgs,
)
from pydantic_ai.exceptions import ModelRetry
from pydantic_ai.tools import ToolDefinition

#: How much of the sent arguments the retry text may quote. A tool
#: argument can be a whole file; the correction needs the shape, not the
#: payload.
_MAX_SENT_ARGS_CHARS = 160


@dataclasses.dataclass
class ToolArgumentCorrection(AbstractCapability):
    """Name the expected arguments when a tool call's arguments fail validation.

    The library's retry for a validation failure carries the raw
    validation dump; this replaces it with a direct instruction: the
    field that is wrong, the arguments the tool expects (required ones
    marked), and what the model actually sent. The original error is
    never swallowed — its own words travel inside the correction.
    """

    id: str | None = "chat-tool_argument_correction"

    async def on_tool_validate_error(  # ruff: ignore[unused-self]
        self,
        ctx: Any,
        *,
        call: Any,
        tool_def: ToolDefinition,
        args: RawToolArgs,
        error: Any,
    ) -> ValidatedToolArgs:
        """Re-raise the validation failure as a correction naming the fix.

        :param ctx: The run context (unused; the hook's contract).
        :param call: The call whose arguments failed validation.
        :param tool_def: The tool that was called, carrying its schema.
        :param args: The arguments the model sent.
        :param error: The validation failure (``ValidationError`` or a
            custom validator's ``ModelRetry``).
        :return: Never returns — the correction is raised as a
            ``ModelRetry``, which the tool manager charges against the
            tool's retry budget and sends to the model.
        """
        raise ModelRetry(_correction_text(call, tool_def, args, error))


def _validation_summary(error: Any) -> str:
    """The validation failure's own words, one line.

    A ``ValidationError`` is rendered the way pydantic's text does —
    ``field: message`` per error — so the correction carries what the
    library would have said, before it says what to do about it.

    :param error: The failure the hook received.
    :return: One line naming each bad field and why.
    """
    errors = getattr(error, "errors", None)
    if not callable(errors):
        return str(error)
    try:
        details = errors(include_url=False, include_context=False)
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - naming only
        return str(error)
    lines: list[str] = []
    for detail in details:
        loc = (
            ".".join(str(part) for part in detail.get("loc", ())) or "__root__"
        )
        lines.append(f"{loc}: {detail.get('msg', '')}")
    return "; ".join(lines) if lines else str(error)


def _expected_arguments(tool_def: ToolDefinition) -> str:
    """The tool's argument names, required ones marked, for the retry text.

    :param tool_def: The tool that was called.
    :return: ``"path (required), content"``-style list, or "" when the
        schema declares no properties.
    """
    schema = getattr(tool_def, "parameters_json_schema", None) or {}
    properties = schema.get("properties") or {}
    if not isinstance(properties, dict) or not properties:
        return ""
    required = set(schema.get("required") or ())
    return ", ".join(
        f"{name} (required)" if name in required else str(name)
        for name in properties
    )


def _short_sent(args: RawToolArgs) -> str:
    """The sent arguments in one short quoted line, for the retry text.

    :param args: What the model sent.
    :return: The arguments' repr, truncated.
    """
    try:
        raw = repr(args)
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - naming only
        raw = "{...}"
    if len(raw) > _MAX_SENT_ARGS_CHARS:
        return f"{raw[: _MAX_SENT_ARGS_CHARS - 3]}..."
    return raw


def _correction_text(
    call: Any, tool_def: ToolDefinition, args: RawToolArgs, error: Any
) -> str:
    """The correction the model receives: what is wrong, what is expected.

    :param call: The call whose arguments failed validation.
    :param tool_def: The tool that was called.
    :param args: The arguments the model sent.
    :param error: The validation failure.
    :return: The retry message, in the operator's direct voice.
    """
    tool_name = str(getattr(call, "tool_name", "") or tool_def.name or "tool")
    lines: list[str] = [
        f"Tool '{tool_name}' arguments failed validation:",
        f"  {_validation_summary(error)}"]
    expected = _expected_arguments(tool_def)
    if expected:
        lines.append(f"Expected arguments for '{tool_name}': {expected}.")
    lines.extend((
        f"You sent: {_short_sent(args)}",
        (
            "Correct the argument names to match the tool schema and "
            "call the tool again."
        ),
    ))
    return "\n".join(lines)
