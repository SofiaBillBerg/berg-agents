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

"""Delegation as the chat agent's task-controlled sub-agent roster.

The roster is built here and handed to the chat agent alongside the staged
delegates. With ``TaskControl(forward_events=True)`` a delegated run's
whole stream arrives on the parent's own node stream, as
``TaskProgressEvent`` bracketed by ``DelegationStartEvent`` /
``DelegationEndEvent`` — no relay to maintain.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

#: The roster name the chat model uses in ``delegate_task``.
DELEGATE_NAME = "implementation"


def build_delegation_capabilities(
    plan_tools: dict[str, Any] | None = None,
    agent_models: dict[str, str] | None = None,
    *,
    durable: bool = False,
    _delegating: str | None = None,
) -> list[Any]:
    """Build the delegation capabilities for the chat agent.

    :param plan_tools: The shared-todo plan store's tools.
    :param agent_models: Per-agent model choices this session made.
    :param durable: Unused: the durable host is gone, live turns run
        in-process. Kept named so a caller passing it fails here rather
        than being silently accepted.
    :param _delegating: The agent whose build this is called from. Carried
        for symmetry with ``build_agent``'s guard; the delegate's build is
        what carries the marker that breaks the cycle.
    """
    try:
        from berg_agents.agents.build import build_agent
        from berg_agents.agents.implementation import (
            _resolve_child_approvals,
            _writes_gated,
        )
        from pydantic_ai.capabilities import HandleDeferredToolCalls
        from pydantic_ai.usage import UsageLimits
        from pydantic_ai_harness import SubAgent, SubAgents
        from pydantic_ai_harness.sub_agents import TaskControl
    except ImportError as exc:  # pragma: no cover - older harness
        logger.warning(
            "delegation unavailable (%s); the staged delegates carry the turn",
            exc,
        )
        return []

    # Per-delegate budget. The library default of 50 requests would kill
    # the implementer mid-plan - the exact failure already recorded once
    # for the inline run (decision-log, UsageLimits(request_limit=None)).
    # forward_usage stays True so the chat run's budget still bounds the
    # whole tree.
    # The one rule a delegated implementer needs beyond the staged one:
    # it may ASK. The library's `TaskLink` tells the child its delegating
    # agent may steer it, and `SubAgents` tells the parent it can answer -
    # but nothing tells the child that stopping to ask is a legitimate
    # move. The default prompt actively works against it: the task IS the
    # plan, and "do NOT re-plan" plus "execute the steps" reads as "never
    # stop". Left unsaid, the model simply guesses - observed live: a child
    # told to ask a question replied "Got it! I will ask the user which
    # single file they want me to inspect" and then kept going, which is
    # the failure this text has to prevent: stating an intention is not
    # calling a tool.
    delegation_instructions = (
        "When a step needs a decision the task text does not answer - "
        "which file, which of two plausible readings, whether to overwrite "
        "something that exists - call ask_parent(question=...) and WAIT "
        "for the answer. Do not guess and do not proceed on an "
        "assumption.\n\n"
        "Asking means calling the ask_parent TOOL. Writing the question "
        "into your reply is not asking: your text goes back as your final "
        "answer, the task ends, and nobody ever answers it. If you find "
        "yourself typing a question mark at the user, stop and call "
        "ask_parent instead.\n\n"
        "Ask only when you cannot reasonably continue; a step the task "
        "answers outright is yours to do."
    )
    implementer = build_agent(
        DELEGATE_NAME,
        plugin_tools=list((plan_tools or {}).values()),
        # None keeps the tier default, so a session that never chose still
        # behaves exactly as it did; a chosen model takes priority over it.
        model_id=(agent_models or {}).get(DELEGATE_NAME) or None,
        extra_instructions=delegation_instructions,
        # The guard, passed THROUGH: a delegate that delegates would build
        # this capability again, and again, with nothing to stop it. The
        # build knows it is inside a delegation, so it declines. This is
        # what makes `delegation=True` on the implementer's own profile
        # safe to flip, rather than a stack trace being the signal.
        _inside_delegation=DELEGATE_NAME,
    )
    return [
        SubAgents(
            agents=[
                SubAgent(
                    implementer,
                    name=DELEGATE_NAME,
                    description=(
                        "Executes a stored step plan in this workspace: "
                        "reads and writes the files the plan names and "
                        "checks each step off the todo list."
                    ),
                    usage_limits=UsageLimits(request_limit=None),
                    can_ask_questions=True,
                )
            ],
            # Under durable execution the pair is refused: a durable
            # turn's record replays its own events, and a delegated child
            # is addressed through the orchestrator's own ops rather than
            # steered from inside the parent's run.
            task_control=None if durable else TaskControl(forward_events=True),
            # The resolver for the implementer's gated writes. Registered
            # here rather than on the implementer itself because a
            # delegated child does not run with its agent's own capability
            # list - shared_capabilities is the harness's documented way to
            # give every delegated child one. Without it a gated write ends
            # the child's run on DeferredToolRequests: a soft outcome
            # nothing resumes, which is how this gap was first described.
            shared_capabilities=[
                HandleDeferredToolCalls(handler=_resolve_child_approvals)
            ]
            if _writes_gated()
            else [],
        )
    ]
