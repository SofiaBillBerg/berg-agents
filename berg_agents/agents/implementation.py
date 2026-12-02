# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
#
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

"""Implementation Pydantic AI agent for berg_agents.

Executes code changes: builds a step-by-step execution plan for a
task type, reports which tools the task needs, and scores how
confidently this agent can handle a task.

Model selection resolves the task complexity directly onto a model
from ``.berg-agents/bergagents.jsonc`` (``model_routing.models``), formatted
as a ``provider:model`` string via
:func:`berg_agents.providers.models.resolve_model_string`.
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from typing import Any, Literal

from berg_agents.agent_utilities.deps import AgentDeps, FileChange
from berg_agents.capabilities.registry import ToolCatalog
from berg_agents.config.settings import TOOL_SELECTION_BLOCK
from berg_agents.providers.models import resolve_model_string
from berg_agents.providers.tiers import model_for_complexity
from pydantic import BaseModel
from pydantic_ai import RunContext
from pydantic_ai_harness.file_system import FileEditedEvent, FileWrittenEvent

# module constants (see the comment above each): the
# implementer's step templates, its run-span name, and its explicit
# output-retry budget. They live here so one definition serves both
# the standalone agent and the delegated one.
OUTPUT_RETRIES = 3

IMPLEMENTATION_INSTRUCTIONS = (
    "You are an implementation agent that EXECUTES code changes, not just plans them. "
    "The task you receive IS the plan: a numbered list of steps, one per line. "
    "Work through it in order.\n\n"
    # The ONE tool inventory, shared with the chat agent's prompt.
    f"{TOOL_SELECTION_BLOCK}\n\n"
    "For each step:\n"
    "1. Do the work with the file tools (read_file, list_directory, grep first; "
    "then write_file, edit_file; run_command for tests and commands).\n"
    "2. Check the step off with set_subtask_done(todo_id=<id from the plan heading>, "
    "index=<the step's index>), so the human sees real progress, not narration.\n"
    "3. Move to the next step.\n\n"
    "Do NOT re-plan: the numbered steps are the plan. Steps marked [done] are already "
    "finished - do not redo them. Do not return a plan as your final answer - execute "
    "the steps with the available tools and then give a short summary of what you "
    "changed and what you verified."
)


# Explicit agent name: labels this agent's run span in Logfire so
# traces stay distinguishable when several agents run in one app.
IMPLEMENTATION_AGENT_NAME = "implementation"

# Complexity Level type: plain strings so this module stays
# decoupled from the old core interface being removed.
ComplexityLevel = Literal["trivial", "standard", "complex", "critical"]

# Task types this agent executes with high confidence.
EXECUTABLE_TASK_TYPES: frozenset[str] = frozenset({
    "edit_file",
    "new_file",
    "read_file",
    "delete_file",
    "format_code",
    "execute_command",
    "refactor",
    "implement",
    "fix"})

# Step-by-step execution plans per task type.
_PLAN_STEPS: dict[str, list[dict[str, str]]] = {
    "edit_file": [
        {"action": "read_file", "description": "Read file content"},
        {"action": "analyze", "description": "Analyze changes"},
        {"action": "apply_edit", "description": "Apply the edit"},
        {"action": "verify", "description": "Verify the change"}],
    "new_file": [
        {"action": "check_exists", "description": "Check file exists"},
        {"action": "create_file", "description": "Create new file"},
        {"action": "populate", "description": "Write content"}],
    "delete_file": [
        {"action": "confirm", "description": "Confirm safe deletion"},
        {"action": "backup_check", "description": "Check dependencies"},
        {"action": "delete", "description": "Delete the file"}]}

# Fallback plan for task types without a dedicated template.
_GENERIC_PLAN: list[dict[str, str]] = [
    {"action": "analyze", "description": "Analyze the task"},
    {"action": "execute", "description": "Execute the operation"},
    {"action": "verify", "description": "Verify the result"}]


class PlanStep(BaseModel):
    """One step of an execution plan.

    Attributes:
        action: Machine-readable step identifier.
        description: Human-readable step summary.
    """

    action: str
    description: str


#: Futures a delegated child is waiting on, keyed by tool call id, so the
#: answer endpoint can resolve one from outside the child's run. Process
#: level for the same reason the delegation gate's pending list is: the
#: capability object that waits is not the object the request comes back
#: to. An id leaves the dict the moment its write is decided.
_PENDING_WRITE_APPROVALS: dict[str, Any] = {}

#: Set while a Stop is being carried out, so a pending write decided
#: during one is refused rather than granted.
_STOP_REQUESTED = threading.Event()


def resolve_write_approval(call_id: str, *, approved: bool) -> bool:
    """Answer a delegated child's gated write from the user's decision.

    Called by the endpoint the approval card submits to, which is what
    makes the decision reach a run it did not start.

    :param call_id: The pending tool call's id.
    :param approved: Whether the user allowed it.
    :return: True when a child was waiting on that call.
    """
    future = _PENDING_WRITE_APPROVALS.get(call_id)
    if future is None or future.done():
        return False
    future.set_result(approved)
    return True


def pending_write_approvals() -> list[str]:
    """Call ids a delegated child is currently waiting on.

    :return: The pending ids, for diagnostics and for the status surface.
    """
    return list(_PENDING_WRITE_APPROVALS)


logger = logging.getLogger(__name__)

#: Attempts one model request gets, the first included. A provider hiccup
#: is the provider's problem; the turn should survive it.
_RETRY_ATTEMPTS = 3

#: The longest wait before a retry. An error asking for longer is raised,
#: so a ModelFallback can move to another model at once.
_RETRY_MAX_DELAY = 30.0


def _retry_attempts() -> int:
    """How many times one model request is attempted.

    :return: BERG_AGENT_RETRY_ATTEMPTS, or berg's default.
    """
    raw = (os.environ.get("BERG_AGENT_RETRY_ATTEMPTS") or "").strip()
    return int(raw) if raw.isdigit() and int(raw) > 0 else _RETRY_ATTEMPTS


def _retry_max_delay() -> float:
    """The longest wait before a model retry, in seconds.

    :return: BERG_AGENT_RETRY_MAX_DELAY, or berg's default.
    """
    raw = (os.environ.get("BERG_AGENT_RETRY_MAX_DELAY") or "").strip()
    try:
        return float(raw) if raw else _RETRY_MAX_DELAY
    except ValueError:
        return _RETRY_MAX_DELAY


def _writes_gated() -> bool:
    """Whether the implementer's writes require the user's approval.

    Kill-switch for callers that already gate at their own boundary:
    set ``BERG_IMPLEMENTER_WRITES=off``. On by default, because a write
    the user never approved is the "AI running loose" this exists to
    prevent. The resolver that answers a gated write is registered by
    the delegation (``agents/delegation.py``) through the harness's
    ``shared_capabilities``, which reaches every delegated child - the
    agent's own capability list does not survive that path.

    :return: True when writes pause for approval.
    """
    return os.getenv("BERG_IMPLEMENTER_WRITES", "").strip().lower() not in {
        "off",
        "0",
        "false",
        "no"}


async def _resolve_child_approvals(ctx: Any, requests: Any) -> Any:
    """Wait for the user's decision on a gated write, then apply it.

    Without a resolver, a child whose write needs approval ends its run
    on ``DeferredToolRequests`` - a soft outcome nobody can resume, which
    is how this gap was first described. ``HandleDeferredToolCalls``
    resolves the batch *inline*, so the child's run continues in a single
    call and keeps everything it had reasoned so far.

    This function does not ask. pydantic-ai emits the pending approvals
    as ``DeferredToolRequestsEvent`` before this handler runs, which
    ``delegation_stream`` turns into berg's ordinary approval card, so the
    card and this wait are two halves of one answer. The wait itself is a
    future the answer endpoint resolves, keyed by tool call id.

    A cancelled or expired wait denies: a silent answer must never read
    as consent, and an approval nobody answered is not an approval.

    :param ctx: The child agent's run context (unused - the owner is
        bound by the delegation, not the deps).
    :param requests: The pending approvals (and any external calls).
    :return: Results applying the decision to every pending call.
    """
    _ = ctx
    approvals = getattr(requests, "approvals", None) or []
    if not approvals:
        return requests.build_results()

    loop = asyncio.get_running_loop()
    waits: list[tuple[str, Any]] = []
    for call in approvals:
        call_id = str(getattr(call, "tool_call_id", "") or "")
        if not call_id:
            continue
        future: Any = loop.create_future()
        _PENDING_WRITE_APPROVALS[call_id] = future
        waits.append((call_id, future))

    if not waits:
        return requests.build_results()

    logger.info("child waiting on %d gated write(s)", len(waits))
    granted: dict[str, bool] = {}
    try:
        for call_id, future in waits:
            try:
                granted[call_id] = bool(await future)
            except asyncio.CancelledError:
                # The run was stopped: deny this write, and let the
                # cancellation be re-raised once the batch is answered.
                granted[call_id] = False
                raise
            except Exception as exc:  # a lost answer denies, never grants
                logger.warning("write approval for %s failed: %s", call_id, exc)
                granted[call_id] = False
    finally:
        for call_id, _future in waits:
            _PENDING_WRITE_APPROVALS.pop(call_id, None)

    if _STOP_REQUESTED.is_set():
        # A Stop landed while the answers were being decided: a write the
        # user approved before it must not execute after it.
        granted = dict.fromkeys(granted, False)

    logger.info(
        "child approval for %d write(s): %s",
        len(granted),
        "granted" if granted and all(granted.values()) else "denied (in part)",
    )
    return requests.build_results(approvals=granted)


def resolve_implementation_model(
    complexity: str = "standard", cfg: dict[str, Any] | None = None
) -> str:
    """Resolve the ``provider:model`` string for a complexity level.

    Looks up the complexity's model directly, then formats it through
    :func:`berg_agents.providers.models.resolve_model_string` so the result always carries the
    ``provider:`` prefix Pydantic AI requires.

    Args:
        complexity: Task complexity level.
        cfg: Optional plain configuration dictionary override.

    Returns:
        Model string in ``provider:model`` format, never a bare id.
    """
    # Complexity maps directly onto its model; None selects the
    # configured default model via the resolver.
    model_id = model_for_complexity(complexity, cfg)
    return resolve_model_string(model_id, cfg)


def plan_steps_for(task_type: str) -> list[PlanStep]:
    """Build the step-by-step execution plan for a task type.

    Pure function preserving the previous plan-builder behavior:
    known task types get their dedicated step template, anything
    else falls back to the generic analyze/execute/verify plan.

    :param task_type: Task type (e.g. ``"edit_file"``).

    :return: Ordered list of plan steps; never empty.
    """
    # Copy dicts into PlanStep models so callers cannot mutate
    # the module-level templates through the returned list.
    raw = _PLAN_STEPS.get(task_type, _GENERIC_PLAN)
    return [
        PlanStep(action=s["action"], description=s["description"]) for s in raw
    ]


def estimate_confidence(task_type: str, description: str) -> float:
    """Score how confidently this agent handles a task.

    Preserves the previous confidence behavior: executable task
    types score 0.95, descriptions with execution keywords score
    0.7, everything else scores 0.1.

    :param task_type: Task type string.
    :param description: Free-text task description.

    :return: Confidence score between 0.0 and 1.0.
    """
    # Exact task-type match is the strongest signal.
    if task_type in EXECUTABLE_TASK_TYPES:
        return 0.95
    # Keyword match on free text is a weaker, fuzzy signal.
    lowered = description.lower()
    if any(kw in lowered for kw in ToolCatalog.EXECUTION_KEYWORDS):
        return 0.7
    return 0.1


def attach_implementation_tools(agent: Any) -> None:
    """The implementer's own tools and its write-record event handlers.

    ``build_execution_plan`` and its two neighbours are berg's DEFAULT
    implementation capability: they ship with the package. The two event
    handlers are what makes ``deps.changes`` the ground truth for "did the
    work happen" - the model's own summary is narration, so callers report
    from here.

    :param agent: The implementer, already built.
    """

    @agent.tool
    def build_execution_plan(ctx: RunContext[AgentDeps], task_type: str) -> str:
        """Build the step-by-step execution plan for a task type.

        Args:
            ctx: Run context carrying implementation deps.
            task_type: Task type to plan for.

        Returns:
            Human-readable numbered plan steps.
        """
        # Deps are unused beyond routing context here; the plan
        # itself is a pure function of the task type.
        _ = ctx
        steps = plan_steps_for(task_type)
        lines = [
            f"{i}. {s.action}: {s.description}"
            for i, s in enumerate(steps, start=1)
        ]
        return "\n".join(lines)

    @agent.tool
    def required_tools(ctx: RunContext[AgentDeps], task_type: str) -> str:
        """List the tools a task type requires.

        Args:
            ctx: Run context carrying implementation deps.
            task_type: Task type to inspect.

        Returns:
            Comma-separated required tool names.
        """
        # Deps are unused beyond routing context here; the tool
        # list is a pure function of the task type.
        _ = ctx
        return ", ".join(ToolCatalog.tools_for(task_type))

    @agent.tool
    def task_confidence(
        ctx: RunContext[AgentDeps], task_type: str, description: str
    ) -> str:
        """Score how confidently this agent handles a task.

        Args:
            ctx: Run context carrying implementation deps.
            task_type: Task type string.
            description: Free-text task description.

        Returns:
            Confidence score as a string between 0 and 1.
        """
        # Deps are unused beyond routing context here; the score
        # is a pure function of task type and description.
        _ = ctx
        return str(estimate_confidence(task_type, description))

    # Ground truth for "did the work happen", from the harness's own
    # events rather than from per-tool bookkeeping: every file this run
    # really wrote lands in deps.changes, whatever tool wrote it. The
    # model's own summary is narration and may claim a write that never
    # occurred; callers report from deps.changes, never from the prose.
    @agent.on_event(FileWrittenEvent)
    def _note_write(
        ctx: RunContext[AgentDeps], event: FileWrittenEvent
    ) -> None:
        """Record one file the run wrote.

        :param ctx: The run context carrying the deps.
        :param event: The harness's write event (path relative to the
            workspace root).
        """
        ctx.deps.changes.append(FileChange(action="write", path=event.path))

    @agent.on_event(FileEditedEvent)
    def _note_edit(ctx: RunContext[AgentDeps], event: FileEditedEvent) -> None:
        """Record one file the run edited.

        :param ctx: The run context carrying the deps.
        :param event: The harness's edit event (path relative to the
            workspace root).
        """
        ctx.deps.changes.append(FileChange(action="edit", path=event.path))
