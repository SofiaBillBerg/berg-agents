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
"""The model's working view, kept beside the append-only record.

A compaction replaces the history the next model request sees with a
summary, receipts and the retained tail. That is a *view*: the recorded
conversation and the transcript still hold every original turn. This
module serializes that view so the next pass - including one in another
process after a restart - can hand the exact same messages to the model
without summarizing the record a second time.

No hashes or covered-prefix arithmetic: the view is a complete message
list, not a diff against the record. A view that cannot be decoded is
discarded and the model sees the full record; the record is authoritative.
"""

from __future__ import annotations

import logging
from typing import Any

from pydantic_ai.messages import ModelMessagesTypeAdapter

logger = logging.getLogger(__name__)

#: Record metadata key holding the serialized working history.
WORKING_HISTORY_KEY = "working_history"


def dump(messages: list[Any]) -> list[Any]:
    """Serialize the model view for record metadata.

    :param messages: The pass's ``result.all_messages()``.
    :return: JSON-safe message dicts.
    """
    return ModelMessagesTypeAdapter.dump_python(messages, mode="json")


def load(raw: Any) -> list[Any] | None:
    """Decode a stored working view, or ``None`` when it cannot be trusted.

    :param raw: The metadata value read from the record.
    :return: Validated messages, or ``None`` to fall back to the record.
    """
    if not isinstance(raw, list) or not raw:
        return None
    try:
        messages = ModelMessagesTypeAdapter.validate_python(raw)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the record is the fallback
        logger.warning("working history unreadable: %s", exc)
        return None
    return list(messages)
