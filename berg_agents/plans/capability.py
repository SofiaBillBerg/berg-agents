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

"""The plan store's tools, as a capability with a toolset of its own.

The same shape as the shared-context tools, for the same reason: these
sixteen were handed to the agent through the plugin's ``tools=[...]``
with no toolset id and no capability, so nothing that filters or defers
tools could name them and nothing declared them. The difference is that
a plan is per SESSION: every tool is ``todo_path``-bound to one
session's directory, so the toolset is built for the session that runs.

``plan_tools(root_dir, session_id)`` stays the one place that binding
happens; this module is the one place it becomes a toolset.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic_ai.capabilities import AbstractCapability

#: The toolset these tools live in. A stable id, so a tool filter can
#: name the plan tools as a unit.
PLAN_TOOLSET_ID = "plan_tools"


def build_plan_toolset(
    root_dir: str | None = None, session_id: str | None = None
) -> Any:
    """The plan tools for one session, in a toolset with a stable id.

    :param root_dir: Workspace root the plan store lives under.
    :param session_id: Session whose plan this is.
    :return: A ``FunctionToolset`` holding the bound tools.
    """
    from berg_agents.plans.store import plan_tools
    from pydantic_ai.toolsets import FunctionToolset

    return FunctionToolset(
        tools=list(plan_tools(root_dir, session_id)), id=PLAN_TOOLSET_ID
    )


@dataclass
class PlanTools(AbstractCapability[Any]):
    """Puts the session's plan toolset on the agent, with its own id."""

    #: The session whose plan the tools read and write.
    session_id: str | None = None
    #: The workspace root the plan store lives under.
    root_dir: str | None = None
    #: A declared default id, so the capability is addressable by name.
    id: str | None = "chat-plan_tools"

    def get_toolset(self) -> Any:
        """The toolset this capability contributes.

        :return: The plan toolset, bound to this session.
        """
        return build_plan_toolset(self.root_dir, self.session_id)
