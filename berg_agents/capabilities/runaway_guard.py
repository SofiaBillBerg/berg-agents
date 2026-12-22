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

"""Runaway guard - two-stage check-in for a long unstoppered run.

A session here runs for weeks and is resumable, so there is no per-run
budget: nothing should end a turn with an error because a conversation is old.
What a collaborative session does need is a guarantee that the agent cannot
work indefinitely without the user getting a say.

Stage one (soft, at ``limit`` tool calls) adds a fixed advisory system prompt
to the next model request: the agent is told how long it has been working
unattended and asked to check in. It costs no extra model call and it leaves
the wording of the check-in to the model (reply, or call ``ask_user``).

Stage two (hard, at ``2 * limit``) raises
:class:`~pydantic_ai.exceptions.ApprovalRequired` from
``before_tool_execute``, so the next call becomes a deferred approval and the
run pauses until the user answers. That cannot be ignored, which is what
stage one deliberately can.

The count is per session and lives in the session store
(:func:`berg_agents.durable_management.guard_progress.read`), because the agent
object is rebuilt per request. The user stepping in resets it: a fresh
message, a steering note, or a decision on the guard-paused call itself
clears the stretch, so the next pause needs a whole new stretch of
unattended work.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from loguru import logger
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai.messages import (
    InstructionCapabilityPart,
    OperatorSource,
    OperatorText,
)

if TYPE_CHECKING:
    from pydantic_ai import ModelRequestContext, RunContext
    from pydantic_ai.tools import ToolDefinition


#: Fixed advisory sent when the run crosses the soft threshold. Deliberately
#: static: generating the text would cost the extra model call the check-in
#: exists to avoid.
_CHECK_IN_REMINDER = (
    "You have now made {count} tool calls in this session without the user "
    "stepping in. This is a collaboration, not an unattended job: pause and "
    "tell the user what you have found so far and what you are about to do. "
    "If the direction is uncertain, ask them. If they are not there, stop and "
    "wait - do not keep working alone."
)


@dataclass(kw_only=True)
class CheckInReminderPart(
    InstructionCapabilityPart, namespace="berg_runaway_guard"
):
    """The guard's check-in advisory, as a typed capability part.

    A kind of its own rather than a bare ``SystemPromptPart``: the
    framework renders it in the application's voice, and the guard can
    find it again in history by type instead of by matching text.
    """


@dataclass
class RunawayGuard(AbstractCapability[Any]):
    """Ask the agent to check in, then force a pause if it does not.

    :param limit: Tool calls allowed without user intervention before the
        advisory reminder fires. The hard pause follows at ``2 * limit``.
    :param session_id: Session whose counter is tracked; ``None`` disables the
        capability for this run (there is nowhere to persist the count).
    """

    limit: int = 0
    session_id: str | None = None
    # MARKED kw_only so the BASE class's defaulted metadata fields come
    # first: a plain `id: str | None = None` here lands after them with a
    # non-defaulted `limit` before it, which dataclasses refuse outright.
    id: str | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        """Clamp the limit, as the constructor used to.

        The dataclass form is what makes this capability declarable in an
        agent spec (the spec registry requires it), and a dataclass runs
        no constructor body - so the clamp that made a bad limit safe
        moves here, where it still runs.
        """
        # The durable identity is a plain field on the capability dataclass,
        # which has no constructor of its own to forward it through.
        self.limit = max(1, int(self.limit))

    @classmethod
    def from_spec(
        cls, limit: int, session_id: str | None = None
    ) -> RunawayGuard:
        """Build one from a spec, which can set the LIMIT but not the session.

        A spec declares what an agent SHOULD do; the session it runs in is
        state the runtime holds, not something a user's file can know. The
        default ``from_spec`` would have demanded it, so a spec naming
        ``RunawayGuard`` would have needed a ``session_id`` field nobody
        could fill honestly.

        The library's own guidance for exactly this case: override
        ``from_spec`` with the parameters a spec can set and build the
        rest. Berg passes ``session_id`` at build time as it always did,
        so declaring the limit in YAML changes the threshold and nothing
        else about the wiring.

        :param limit: Tool calls before the advisory reminder fires.
        :param session_id: Session to track; berg supplies this at build
            time, so a spec leaves it out.
        :return: The guard, with berg's session bound when it has one.
        """
        return cls(limit=limit, session_id=session_id)

    async def before_model_request(
        self, ctx: RunContext[Any], request_context: ModelRequestContext
    ) -> ModelRequestContext:
        """Fire the advisory reminder once per stretch, at the soft threshold.

        Request-scoped (the part is enqueued for this request only), so it
        adds recency without accumulating copies in the history.
        """
        if not self.session_id:
            return request_context
        from berg_agents.durable_management import guard_progress

        count, nudged = await guard_progress.read(self.session_id)
        if nudged or count < self.limit:
            return request_context
        ctx.enqueue(
            CheckInReminderPart(
                content=OperatorText(_CHECK_IN_REMINDER.format(count=count)),
                source=OperatorSource(),
                # The reminder is a nudge for the next step only; keeping it
                # for the rest of the conversation would re-assert "you have
                # made N calls" long after the count changed.
                scope="request",
                # Origin metadata so the reminder is identifiable in history
                # rather than by matching its text.
                metadata={"origin": "berg-agents.runaway-guard.nudge.v1"},
            )
        )
        await guard_progress.write(
            self.session_id, tool_calls=count, nudged=True
        )
        logger.info(
            "Runaway guard: check-in reminder after {} tool calls (session {})",
            count,
            self.session_id,
        )
        return request_context

    async def before_tool_execute(
        self,
        ctx: RunContext[Any],
        *,
        call: Any,
        tool_def: ToolDefinition,
        args: Any,
    ) -> Any:
        """Count the call, and force a pause once the hard threshold is reached.

        Counting happens here rather than after execution so a tool that
        fails still counts towards "has been working unattended": the point
        is the user's absence, not the tool's success.

        :raises ApprovalRequired: At ``2 * limit`` calls, deferring this call
            so the run pauses for the user through the approval batch.
        """
        if not self.session_id:
            return args
        from berg_agents.durable_management import guard_progress

        # An approved call executes once - the user's decision on this
        # exact call ends the unattended stretch. Counting it (and
        # re-pausing) here would loop one pause per approval click, the
        # same guard the other approval hooks make.
        if getattr(ctx, "tool_call_approved", False):
            try:
                await guard_progress.reset(self.session_id)
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the approval still releases the call
                logger.warning("guard reset on approval skipped: {}", exc)
            return args
        from pydantic_ai.exceptions import ApprovalRequired

        # One statement, not read-then-write: two concurrent hooks reading
        # the same count would both write the same incremented value and
        # lose one call.
        count = await guard_progress.bump(self.session_id)
        nudged = (await guard_progress.read(self.session_id))[1]
        if count >= self.limit * 2:
            await guard_progress.write(
                self.session_id, tool_calls=count, nudged=nudged
            )
            logger.warning(
                "Runaway guard: pausing after {} unattended tool calls "
                "(session {}, tool {})",
                count,
                self.session_id,
                tool_def.name,
            )
            raise ApprovalRequired(
                metadata={
                    "origin": "berg-agents.runaway-guard.pause.v1",
                    "reason": (
                        f"{count} tool calls without the user stepping in - "
                        "the agent must check in before continuing."
                    )}
            )
        await guard_progress.write(
            self.session_id, tool_calls=count, nudged=nudged
        )
        return args


__all__ = ["RunawayGuard"]
