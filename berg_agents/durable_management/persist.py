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

"""Persist a durable turn into its session's record and transcript.

The task itself persists, because it is the only thing guaranteed to run
to the end: a turn with no browser attached still lands. The task id IS
the session id, so the record and the transcript name one session.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


async def persist_durable_turn(
    task_id: str,
    messages: list[Any],
    *,
    kind: str,
    detail: str = "",
    root_dir: str | None = None,
    model_id: str = "",
) -> None:
    """Save one durable turn: the session's transcript and the router stats.

    Failure-isolated: a broken session store must never fail a durable
    turn, so each step logs and returns.

    :param task_id: The session's task id.
    :param messages: The record's full message list for this session.
    :param kind: How the turn ended - ``completed``, ``failed`` or
        ``cancelled``.
    :param detail: Why it failed, when it did — saved as the turn's
        closing note, so a reload shows it rather than a hanging answer.
    :param root_dir: Workspace root, naming the transcript's project.
    :param model_id: Model used, for the outcome record.
    """
    try:
        from berg_agents.durable_management import conversation_store
        from berg_agents.durable_management.transcripts import (
            append_new_messages,
        )
        from pydantic_ai.messages import ModelResponse, TextPart

        root = str(root_dir or "") or None
        store = conversation_store.get_store(root)
        saved = list(messages)
        if kind != "completed":
            note = (
                f"❌ This turn failed: {detail}".strip()
                if kind == "failed"
                else "❌ This turn was stopped."
            )
            saved = [*saved, ModelResponse(parts=[TextPart(content=note)])]
        # Replace-semantics: the record's full list IS the conversation.
        await conversation_store.record_turn(store, task_id, saved)
        # The autosaved JSONL is append-only: each pass re-sends the whole
        # conversation, and append_new_messages dedupes on a stable
        # signature, so passing the full list costs only this turn's new
        # rows. Without this the durable path left a header and no
        # conversation, which is the autosave the chat surface depends on.
        append_new_messages(task_id, _project(root), saved)
    except Exception as exc:
        logger.warning("Durable transcript save skipped: %s", exc)

    _record_outcome(task_id, model_id=model_id, success=kind == "completed")


def _project(root: str | None) -> Any:
    """The workspace's project record, the one way berg resolves it.

    :param root: Workspace root, or ``None`` for the default project.
    :return: The project the transcript's header lines name.
    """
    from berg_agents.durable_management.projects import resolve_project

    return resolve_project(root or ".")


def _record_outcome(task_id: str, *, model_id: str, success: bool) -> None:
    """Feed the turn into the shared outcome store, failure-isolated.

    Chat is the main surface, so its turns must reach the same store as
    harness tasks — otherwise router stats never fires. A durable turn has
    no request to read the harness from, so the same harness the host
    builds is used here.

    :param task_id: The session's task id.
    :param model_id: Model used.
    :param success: Whether the turn completed.
    """
    try:
        from berg_agents.core.harness import shared_harness
        from berg_agents.core.turn import record_turn_outcome

        # THE ONE registry. This used to build a throwaway
        # ``Harness(enable_inference=False)`` to call ``record_turn_outcome``,
        # which recorded into a router-stats object nobody ever read:
        # the UI reads ``shared_harness().get_router_stats()``. So every
        # chat turn recorded a successful outcome into an instance that
        # was garbage-collected at the end of this function — which is
        # why the stats surface looked like it never worked.
        record_turn_outcome(
            shared_harness(),
            task_type="chat",
            complexity="standard",
            description="chat turn",
            inference_attempted=True,
            model_used=model_id or "unknown",
            success=success,
        )
    except Exception as exc:
        logger.warning("router stats record skipped: %s", exc)
