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

r"""Turn-shape normalizer: one user turn per model request.

Several strict chat templates reject a conversation that carries two
``user`` turns in a row — Mistral/Devstral's Unsloth template raises
``After the optional system message, conversation roles must alternate
user and assistant roles except for tool calls and results`` and answers
**HTTP 500**, because the check runs inside Jinja rather than as request
validation.

berg's own request shape produces exactly that, for two reasons that only
combine into a failure on strict backends:

1. The harness Memory capability enqueues its ``<memory>`` snapshot with ``ctx.enqueue(UserPromptPart(...))``,
which lands it **beside** the user's own prompt in the same ``ModelRequest`` (a tool call's enqueued content rides
along with that call's ``ToolReturnPart``, so a steered message does the same).
2. pydantic-ai's repair merges
adjacent ``ModelRequest``\\ s into one turn but keeps each ``UserPromptPart`` separate, and the OpenAI serializer
emits **one wire message per part** — so two user parts become two ``user`` messages.

Permissive backends (ollama, most OpenAI-compatible servers) accept the
shape silently, which is why this never surfaced until a strict template
was pointed at it.

The fix is a history processor (``ProcessHistory``, the documented hook for
exactly this) that coalesces a request's user prompt parts into one,
tool results first. It only merges *text* prompts: a multimodal part is
left untouched rather than flattened, so no image or file is ever lost.
Content is preserved verbatim — the merge joins texts with a blank line —
and the transform is idempotent, so a second pass over already-merged
history changes nothing.
"""

from __future__ import annotations

from dataclasses import replace
import logging
from typing import Any

from pydantic_ai import ModelMessage, ModelRequest, UserPromptPart
from pydantic_ai.capabilities import ProcessHistory
from pydantic_ai.messages import ToolReturnPart

logger = logging.getLogger(__name__)

#: Adjacent user-prompt requests that must exist before folding is worth it.
_MIN_FOLD_REQUESTS = 2

#: A request needs at least this many user prompt parts before a merge is
#: worth doing — one part is already the shape providers want.
_MIN_USER_PARTS = 2


def _prompt_text(part: UserPromptPart) -> str | None:
    """Text of one user prompt part, or ``None`` when it is multimodal.

    :param part: The user prompt part to read.
    :return: The text when the part is a plain string, else ``None`` —
        a multimodal part carries images or files and must not be
        flattened into text.
    """
    content = part.content
    return content if isinstance(content, str) else None


def _merge_request(message: ModelRequest) -> ModelRequest:
    """Coalesce one request's user prompt parts into a single part.

    Non-prompt parts keep their position; the merged part takes the place
    of the first prompt so tool results still precede it and system
    prompts stay where they were.

    :param message: The request to normalize.
    :return: A normalized copy, or the same object when nothing changed.
    """
    texts = [
        text
        for part in message.parts
        if isinstance(part, UserPromptPart)
        and (text := _prompt_text(part)) is not None
    ]
    if len(texts) < _MIN_USER_PARTS:
        return message
    merged = UserPromptPart(content="\n\n".join(texts))
    parts: list[Any] = []
    placed = False
    for part in message.parts:
        if isinstance(part, UserPromptPart) and _prompt_text(part) is not None:
            if placed:
                continue
            parts.append(merged)
            placed = True
            continue
        parts.append(part)
    # ``replace`` keeps the request's identity (timestamp, instructions,
    # run_id, metadata) so the framework still recognizes it as the same
    # message — required for new_messages() boundary detection.
    return replace(message, parts=parts)


def _merge_adjacent(messages: list[ModelMessage]) -> list[ModelMessage]:
    """Fold an earlier user turn into the request that follows it.

    pydantic-ai coalesces *part-style* enqueues into one request, so the
    shape that survives :func:`_merge_request` is an earlier request
    holding a user prompt followed by a later one that also holds one —
    including the mixed case where the earlier request also carries a
    tool result.

    Text always travels **forward**, into the later request: that is the
    one the current run stamped, so it keeps its identity while the
    earlier request simply loses its prompt parts. A request left with
    nothing at all is dropped — it carries no content — while a request
    that still holds a tool result keeps it, because a tool result must
    stay addressed by its call.

    :param messages: Requests already normalized by :func:`_merge_request`.
    :return: The list with adjacent user turns folded forward.
    """
    out: list[ModelMessage] = []
    index = 0
    while index < len(messages):
        current = messages[index]
        if not isinstance(current, ModelRequest):
            out.append(current)
            index += 1
            continue

        # Collect all consecutive ModelRequests that carry a user prompt
        carried: list[str] = []
        lookahead = index
        while lookahead < len(messages):
            cand = messages[lookahead]
            if not isinstance(cand, ModelRequest):
                break
            texts = [
                text
                for part in cand.parts
                if isinstance(part, UserPromptPart)
                and (text := _prompt_text(part)) is not None
            ]
            if not texts:
                break
            carried.extend(texts)
            lookahead += 1

        # Fewer than two adjacent user-prompt requests -> nothing to fold
        if lookahead - index < _MIN_FOLD_REQUESTS:
            out.append(current)
            index += 1
            continue

        # Keep non-prompt parts (e.g. tool results) on all earlier requests
        for prev_idx in range(index, lookahead - 1):
            prev_req = messages[prev_idx]
            assert isinstance(prev_req, ModelRequest)
            remaining = [
                part
                for part in prev_req.parts
                if not (
                    isinstance(part, UserPromptPart)
                    and _prompt_text(part) is not None
                )
            ]
            if remaining:
                out.append(replace(prev_req, parts=remaining))

        # Fold all collected text into the final request in the run
        last_req = messages[lookahead - 1]
        assert isinstance(last_req, ModelRequest)
        merged_text = "\n\n".join(carried)
        rebuilt: list[Any] = []
        placed = False
        for part in last_req.parts:
            is_user_text = (
                isinstance(part, UserPromptPart)
                and _prompt_text(part) is not None
            )
            if not is_user_text:
                rebuilt.append(part)
            elif not placed:
                rebuilt.append(UserPromptPart(content=merged_text))
                placed = True

        out.append(replace(last_req, parts=rebuilt))
        index = lookahead

    return out


def _split_user_from_tool_results(
    messages: list[ModelMessage],
) -> list[ModelMessage]:
    """Give a steered-in user turn its own message, not a tool result.

    This is the fix for the shape ``_fold_user_into_tool_results`` used to
    "solve" by APPENDING the user's text to a ``ToolReturnPart``'s content.
    That made the wire format valid and destroyed the message: the model
    then read the operator's own words — mid-turn, asking for something —
    as part of a tool's output. Observed live as the agent answering "this
    input appears to be a collection of system tool definitions and schemas
    rather than an actionable request", and as the user's instruction being
    forgotten so she had to retype it. The content barely travels either:
    a tool result is DATA, and a model is entitled to treat data as less
    authoritative than the user turn it was folded into.

    A ``ModelRequest`` may hold tool returns and a user prompt together,
    and the strict templates render the user text as part of the result
    block — which is why the fold existed. Splitting instead keeps exactly
    that content in a request of its own, arriving AFTER the returns: the
    one shape where a user turn is unambiguously a user turn.

    :param messages: The history as the run holds it.
    :return: The history with each mixed request split into two.
    """
    out: list[ModelMessage] = []
    for message in messages:
        if not isinstance(message, ModelRequest):
            out.append(message)
            continue
        prompts = [
            text
            for part in message.parts
            if isinstance(part, UserPromptPart)
            for text in (_prompt_text(part),)
            if text is not None
        ]
        returns = [
            part
            for part in message.parts
            if type(part) is ToolReturnPart and isinstance(part.content, str)
        ]
        if not prompts or not returns:
            out.append(message)
            continue
        # One message for the results, a second for what the user said.
        carried = "\n\n".join(prompts)
        first = replace(
            message,
            parts=[
                part
                for part in message.parts
                if not (
                    isinstance(part, UserPromptPart)
                    and _prompt_text(part) is not None
                )
            ],
        )
        second = replace(message, parts=[UserPromptPart(content=carried)])
        out.extend((first, second))
    return out


def coalesce_user_turns(messages: list[ModelMessage]) -> list[ModelMessage]:
    """Merge each request's user prompt parts so one turn is one message.

    A user turn that arrives mid-run, alongside a tool call's results, is
    SPLIT into a message of its own rather than folded into the result —
    see :func:`_split_user_from_tool_results`. Folding preserved the bytes
    and lost the turn.

    :param messages: The history as the run holds it.
    :return: Normalized history — same content, one user turn per request.
    """
    merged = _split_user_from_tool_results(list(messages))
    merged = [
        _merge_request(m) if isinstance(m, ModelRequest) else m for m in merged
    ]
    result = _merge_adjacent(merged)
    if len(result) != len(merged) or any(
        a is not b for a, b in zip(result, merged)
    ):
        logger.info(
            "Turn shape normalized: %d user prompt part(s) merged into one "
            "turn per request (strict chat templates reject two user "
            "turns in a row).",
            sum(len(m.parts) for m in merged)
            - sum(len(m.parts) for m in result),
        )
    return result


def build_turn_shape_capability() -> Any | None:
    """Build the turn-shape normalizer, or ``None`` if unavailable.

    Wrapped in a guard because a capability that cannot be imported must
    not stop the agent from being built: chat keeps working, it just
    keeps the old wire shape.

    :return: A ready ``ProcessHistory`` capability, or ``None``.
    """
    try:
        return ProcessHistory(coalesce_user_turns, id="chat-process_history")
    except Exception as exc:  # pragma: no cover - import-time failure only
        logger.warning("Turn-shape normalizer unavailable: %s", exc)
        return None
