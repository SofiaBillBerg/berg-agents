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

"""Berg's approval gate over runtime capability authoring.

``CapabilityCreation`` lets the model write Python files that berg loads
into LATER runs (the chat path injects them per turn, failure-isolated).
That is the one place a model writes code this process executes, so the
call waits for the user on the same durable approval card every other
approval uses.

The gate is a capability rather than a guardrail for the same reason the
coordination gate is: the framework's guard is synchronous and can only
approve or refuse, while ``before_tool_execute`` raising
:class:`~pydantic_ai.exceptions.ApprovalRequired` is what turns a call
into a deferred approval the user answers. Reads are deliberately NOT
gated - listing what exists changes nothing, and an agent that needs a
card before it may list is unusable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from loguru import logger
from pydantic_ai.capabilities import AbstractCapability

if TYPE_CHECKING:
    from pydantic_ai import RunContext
    from pydantic_ai.tools import ToolDefinition


#: Tools that write or disable runtime-authored Python. The listing tool
#: is not here on purpose: a read is not a gate.
AUTHORING_TOOLS: frozenset[str] = frozenset({
    "author_capability",
    "disable_authored_capability"})

#: Where a gated call's pause came from, carried on the deferred call's
#: metadata so the card's respondent can tell an authoring approval from
#: any other kind.
GATE_ORIGIN = "berg-agents.authoring-gate.v1"


@dataclass
class AuthoringGate(AbstractCapability[Any]):
    """Hold capability authoring for the user's decision.

    :param tools: Tool names that wait for the user. Empty gates nothing,
        which is the safe default for a capability assembled without an
        authoring surface.
    """

    tools: frozenset[str] = frozenset()
    # A durable identity, the way berg's other gate types carry one.
    # KW_ONLY so the base class's defaulted metadata fields come first.
    id: str | None = field(default=None, kw_only=True)

    async def before_tool_execute(
        self,
        ctx: RunContext[Any],
        *,
        call: Any,
        tool_def: ToolDefinition,
        args: Any,
    ) -> Any:
        """Park the call when it writes or disables authored code.

        :param ctx: The run context.
        :param call: The call about to execute.
        :param tool_def: What is being called.
        :param args: Its arguments, returned untouched when it proceeds.
        :raises ApprovalRequired: For a gated tool, so the call becomes a
            deferred approval the user answers.
        :return: The arguments, unchanged.
        """
        name = str(getattr(tool_def, "name", ""))
        # An approved call executes ONCE - the same guard the coordination
        # gate makes: the framework marks the run context when the decision
        # lands, and without this the hook would re-park the resumed call
        # in a loop with nobody to break it.
        if name not in self.tools or getattr(ctx, "tool_call_approved", False):
            return args
        from pydantic_ai.exceptions import ApprovalRequired

        logger.info("authoring gate: {} waits for the user", name)
        raise ApprovalRequired(
            metadata={
                "origin": GATE_ORIGIN,
                "reason": (
                    f"'{name}' writes or disables Python this process later "
                    "executes, so it runs only with your approval."
                )}
        )


def authoring_gate(tools: frozenset[str] | None = None) -> AuthoringGate:
    """The gate for one agent, over berg's own list of authoring tools.

    :param tools: Names to gate; berg's authoring list when None, and a
        genuinely EMPTY set when the caller passes ``set()`` - ``None``
        and "nothing" have to be expressible separately.
    :return: The capability.
    """
    return AuthoringGate(
        tools=frozenset(AUTHORING_TOOLS if tools is None else tools),
        id="chat-authoring_gate",
    )


__all__ = ["AUTHORING_TOOLS", "GATE_ORIGIN", "AuthoringGate", "authoring_gate"]
