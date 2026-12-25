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


def build_plans_toolset(root_dir: str | None = None) -> Any:
    """The plan-document toolset, rooted beside the per-item todos.

    ``save_plan`` and ``ask_user`` write structured Markdown plans into the
    capability's sibling ``plans`` directory, never into the per-item todos
    directory.
    """
    from berg_agents.plans.store import plans_dir
    from pydantic_deep.features.plan.toolset import create_plan_toolset

    directory = plans_dir(root_dir)
    directory.mkdir(parents=True, exist_ok=True)
    return create_plan_toolset(plans_dir=str(directory))


@dataclass
class PlanTools(AbstractCapability[Any]):
    """Puts the project's plan toolset on the agent, with its own id."""

    #: The workspace root the plan store lives under; a plan is the
    #: project's, so the root is the whole of what scopes it.
    root_dir: str | None = None
    #: A declared default id, so the capability is addressable by name.
    id: str | None = "chat-plan_tools"
    #: Collapsed to a one-line catalog entry until the model loads it, so
    #: the whole tool list stops riding every request. The catalog steers
    #: the model to LOAD rather than to search, which is the difference
    #: between a bundle it pulls in one call and tools it must discover
    #: by keyword.
    defer_loading: bool = False
    #: What the catalog shows the model. Required when deferring: an entry
    #: with no description is a line the model has no reason to act on.
    description: Any | None = None

    @classmethod
    def from_spec(
        cls,
        root_dir: str | None = None,
        id: str | None = "chat-plan_tools",  # ruff: ignore[builtin-parameter-shadowing] - the capability API's name
        defer_loading: bool = False,
        description: Any | None = None,
    ) -> PlanTools:
        """Build one from a spec, which can set the root_dir but not the session.

        The library's own guidance for exactly this case: override
        ``from_spec`` with the parameters a spec can set and build the
        rest. Berg passes ``session_id`` at build time as it always did,
        so declaring the root_dir in YAML changes the workspace and nothing
        else about the wiring.

        ``id``, ``defer_loading`` and ``description`` are the library's own
        deferred-capability fields, taken from the file so a spec can
        register a bundle as on-demand with a catalog line of its own.

        :param root_dir: The workspace to use for the plan.
        :param id: The capability's addressable id.
        :param defer_loading: Whether the bundle waits for the model to
            load it, rather than riding every request.
        :param description: What the catalog shows when deferring.
        :return: A ``PlanTools`` instance with the given root_dir.
        """
        return cls(
            root_dir=root_dir,
            id=id,
            defer_loading=defer_loading,
            description=description,
        )

    @property
    def todos_dir(self) -> Path:
        """The pinned directory holding one Markdown file per todo item."""
        from berg_agents.plans.store import plan_dir

        return plan_dir(self.root_dir)

    @property
    def plans_dir(self) -> Path:
        """The sibling directory holding plan documents (``plans_dir``)."""
        from berg_agents.plans.store import plans_dir

        return plans_dir(self.root_dir)

    def get_storage(self) -> Any:
        """The durable Sharedodo store backing deep-todo and team tasks."""
        from berg_agents.plans.adapter import BergPlanStore

        return BergPlanStore(directory=self.todos_dir)

    def get_shared_todos(self) -> Any:
        """A ``SharedTodoList``-compatible view over the Markdown files."""
        from berg_agents.plans.adapter import BergCollabTodoList

        return BergCollabTodoList(directory=self.todos_dir)

    def get_plans_toolset(self) -> Any:
        """The plan-document toolset for this capability's ``plans_dir``."""
        return build_plans_toolset(self.root_dir)

    def get_toolset(self) -> Any:
        """The toolset this capability contributes.

        :return: The plan toolset, bound to this project.
        """
        return build_plan_toolset(self.root_dir)
