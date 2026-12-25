"""Berg's approval gate over the coordination tools, as a capability.

A call that releases work to a peer - delegating it, creating it, spawning
a team, handing a member a task, steering one that is already working -
has to wait for the user. That rule is Sofia's, and it is the whole
difference between coordination and a black box.

The gate used to be a wrapper: ``ApprovalRequiredToolset`` around the
combined coordination toolset. That works only for a toolset berg built
itself. The coordination tools are contributed by the library's own
toolsets, and ``Agent.toolsets`` is a read-only property with no setter,
so a wrapper cannot be put around them after the fact. So the gate
becomes what the framework already offers and ``RunawayGuard`` already
uses: a capability whose ``before_tool_execute`` raises
:class:`~pydantic_ai.exceptions.ApprovalRequired`. The call then becomes
a deferred approval, the run parks, and the decision is the user's - taken
on the same card every other approval uses.

One list of gated names, shared with the surface that used to wrap them
(:data:`berg_agents.coordination.subagents.GATED_TOOLS`), so the two
cannot drift into gating different things.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from loguru import logger
from pydantic_ai.capabilities import AbstractCapability

if TYPE_CHECKING:
    from pydantic_ai import RunContext
    from pydantic_ai.tools import ToolDefinition


#: Where a gated call's pause came from, carried on the deferred call's
#: metadata. The UI does not currently branch on this (the live-run index
#: keeps the call's name, args and kind, and ``chat.py`` only special-cases
#: the runaway-guard prefix), so coordination pauses render as ordinary
#: approvals - which is correct today because an approval is an approval.
GATE_ORIGIN = "berg-agents.coordination.gate.v1"


@dataclass
class CoordinationGate(AbstractCapability[Any]):
    """Hold every work-releasing call for the user's decision.

    Reads and management (``check_task``, ``list_active_tasks``,
    ``wait_tasks``, ``check_teammates``) are deliberately NOT gated: an
    agent that needs a card before it may read a task's state is
    unusable, and the gate exists for the calls that change the world.

    :param tools: Tool names that wait for the user. Empty gates nothing,
        which is the safe default for a capability assembled without a
        coordination surface.
    """

    tools: frozenset[str] = frozenset()
    # A durable identity, the way berg's other gate types carry one.
    # KW_ONLY so the base class's defaulted metadata fields come first.
    id: str | None = field(default=None, kw_only=True)
    #: Descriptions of assignments already handed to a team member in this
    #: run, so a ``task`` call duplicating one is refused instead of parking
    #: a second card for work that is already running.
    assignments: set[str] = field(default_factory=set, init=False)

    def _record_assignment(self, args: Any) -> None:
        """Remember a ``assign_task`` description for duplicate detection."""
        if not isinstance(args, dict):
            return
        description = str(args.get("task_description") or "").strip().lower()
        if description:
            self.assignments.add(description)

    def _duplicates_assignment(self, args: Any) -> bool:
        """Whether a ``task`` call repeats an assignment already in flight."""
        if not isinstance(args, dict):
            return False
        description = str(args.get("description") or "").strip().lower()
        return bool(description) and description in self.assignments

    async def before_tool_execute(
        self,
        ctx: RunContext[Any],
        *,
        call: Any,
        tool_def: ToolDefinition,
        args: Any,
    ) -> Any:
        """Park the call when it releases work, and let the rest through.

        :param ctx: The run context.
        :param call: The call about to execute.
        :param tool_def: What is being called.
        :param args: Its arguments, returned untouched when it proceeds.
        :raises ApprovalRequired: For a gated tool, so the call becomes a
            deferred approval the user answers.
        :return: The arguments, unchanged.
        """
        name = str(getattr(tool_def, "name", ""))
        # An approved call executes ONCE. The framework marks the run
        # context when the decision lands, and without this check the hook
        # would fire again on the resumed execution and park the same call
        # a second time - an approval loop with nobody to break it. This is
        # the same guard ``ApprovalRequiredToolset`` makes, copied because
        # the framework's own wrapper is the thing this capability replaces.
        if name not in self.tools or getattr(ctx, "tool_call_approved", False):
            return args
        # An assignment already given to a team member must not be duplicated
        # by a ``task`` call for the same description: the member is doing it.
        # A ModelRetry refusal (not ApprovalRequired) keeps a second card
        # off the parent and lets the model read check_teammates instead.
        if name == "task" and self._duplicates_assignment(args):
            logger.info("coordination gate: refusing duplicate task call")
            # ModelRetry (not ApprovalRequired) keeps a second card off the
            # parent: the hook's return value replaces the tool arguments,
            # so a returned string would reach the tool as **kwargs.
            from pydantic_ai.exceptions import ModelRetry

            raise ModelRetry(
                "Error: this work is already assigned to a team member. "
                "Use check_teammates to follow its progress; do not delegate "
                "it again."
            )
        if name == "assign_task":
            self._record_assignment(args)
        from pydantic_ai.exceptions import ApprovalRequired

        logger.info("coordination gate: {} waits for the user", name)
        raise ApprovalRequired(
            metadata={
                "origin": GATE_ORIGIN,
                "reason": (
                    f"'{name}' starts, hands work to, or steers a peer "
                    "agent, so it runs only with your approval."
                )}
        )


def gate_capability(tools: frozenset[str] | None = None) -> CoordinationGate:
    """The gate for one agent, over berg's own list of work-releasing tools.

    :param tools: Names to gate; berg's coordination list when None, and
        a genuinely EMPTY set when the caller passes ``set()`` - ``None``
        and "nothing" have to be expressible separately.
    :return: The capability.
    """
    from berg_agents.coordination.subagents import GATED_TOOLS

    return CoordinationGate(
        tools=frozenset(GATED_TOOLS if tools is None else tools),
        id="chat-coordination_gate",
    )


__all__ = ["GATE_ORIGIN", "CoordinationGate", "gate_capability"]
