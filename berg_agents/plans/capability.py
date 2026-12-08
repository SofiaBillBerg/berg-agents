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
were handed to the agent through the plugin's ``tools=[...]`` with no
toolset id and no capability, so nothing that filters or defers tools
could name them and nothing declared them.

A plan is the PROJECT's, so the only thing that scopes it is the
workspace root - which configuration resolves. ``plan_tools(root_dir)``
stays the one place the directory is bound and ``todo_path`` removed
from the model-visible schema, so a model cannot redirect the store.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic_ai.capabilities import AbstractCapability

#: The toolset these tools live in. A stable id, so a tool filter can
#: name the plan tools as a unit.
PLAN_TOOLSET_ID = "plan_tools"


def build_plan_toolset(root_dir: str | None = None) -> Any:
    """The plan tools, in a toolset with a stable id.

    :param root_dir: Workspace root the plan store lives under.
    :return: A ``FunctionToolset`` holding the bound tools.
    """
    from berg_agents.plans.store import plan_tools
    from pydantic_ai.toolsets import FunctionToolset

    return FunctionToolset(tools=list(plan_tools(root_dir)), id=PLAN_TOOLSET_ID)


@dataclass
class PlanTools(AbstractCapability[Any]):
    """Puts the project's plan toolset on the agent, with its own id."""

    #: The workspace root the plan store lives under; a plan is the
    #: project's, so the root is the whole of what scopes it.
    root_dir: str | None = None
    #: A declared default id, so the capability is addressable by name.
    id: str | None = "chat-plan_tools"

    @classmethod
    def from_spec(cls, root_dir: str | None = None) -> PlanTools:
        """Build one from a spec, which can set the root_dir but not the session.

        The library's own guidance for exactly this case: override
        ``from_spec`` with the parameters a spec can set and build the
        rest. Berg passes ``session_id`` at build time as it always did,
        so declaring the root_dir in YAML changes the workspace and nothing
        else about the wiring.

        :param root_dir: The workspace to use for the plan.
        :return: A ``PlanTools`` instance with the given root_dir.
        """
        return cls(root_dir=root_dir)

    def get_toolset(self) -> Any:
        """The toolset this capability contributes.

        :return: The plan toolset, bound to this project.
        """
        return build_plan_toolset(self.root_dir)
