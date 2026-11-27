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

"""Save a durable turn where the session machinery can find it.

The in-memory engine persisted from the route's finish hook; the durable
engine has no hook a reader watches — the task itself is the only thing
guaranteed to run to the end, so persistence belongs to it. A turn with no
browser attached still lands in the session's transcript, which is the
property the process-local engine could never offer.

The task id IS the session id — the chat surface adopts it from the run's
response header — so the durable record and the transcript store name the
same session, and a reload reads what the task already wrote.

Known gap, deliberately not papered over: the JSONL audit log that the
in-memory engine appended per turn needs a delta (the messages this turn
produced), and a durable turn's snapshots carry the whole conversation.
The transcript row below carries the full list, which is what the UI
reloads; the Postgres durable record remains the audit trail.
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
        from berg_agents.ui import session_store
        from berg_agents.ui.transcripts import append_new_messages
        from pydantic_ai.messages import ModelResponse, TextPart

        root = str(root_dir or "") or None
        store = session_store.get_store(root)
        saved = list(messages)
        if kind != "completed":
            note = (
                f"❌ This turn failed: {detail}".strip()
                if kind == "failed"
                else "❌ This turn was stopped."
            )
            saved = [*saved, ModelResponse(parts=[TextPart(content=note)])]
        # Replace-semantics: the record's full list IS the conversation.
        await session_store.record_turn(store, task_id, saved)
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
    from berg_agents.ui.projects import resolve_project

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
        from berg_agents.core.harness import Harness
        from berg_agents.core.turn import record_turn_outcome

        harness = Harness(enable_inference=False)
        record_turn_outcome(
            harness,
            task_type="chat",
            complexity="standard",
            description="chat turn",
            inference_attempted=True,
            model_used=model_id or "unknown",
            success=success,
        )
    except Exception as exc:
        logger.warning("router stats record skipped: %s", exc)
