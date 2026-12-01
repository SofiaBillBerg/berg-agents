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
"""The registry card for agents that have no ``AbstractAgent`` facade."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentCard:
    """Display/override card for agents without an ``AbstractAgent`` facade
    (guardian, implementation, curator, router_agent): the same catalog fields
    ``get_info`` reports, plus the complexity override. ``build_agent``
    assembles the real pydantic-ai agent, so the card is addressable by a
    protocol peer.

    Attributes:
        name: Registry key and display name.
        description: One-line role description.
        preferred_complexity: Default complexity, overridable.
        capabilities: Capability labels for the catalog.
    """

    name: str
    description: str
    preferred_complexity: str = "standard"
    capabilities: list[str] = field(default_factory=list)

    def get_info(self) -> dict[str, Any]:
        """Return catalog info matching the agent contract.

        :return: Mapping with name, description, complexity, and
            capabilities keys.
        """
        # Copy the list so callers cannot mutate the card.
        return {
            "name": self.name,
            "description": self.description,
            "preferred_complexity": self.preferred_complexity,
            "capabilities": list(self.capabilities)}

    def build_agent(self, **kwargs: Any) -> Any:
        """The pydantic-ai agent this card names, from the harness's own
        builders.

        Imports sit inside the method: ``berg_agents.agents`` imports this
        module, so a module-level import would close a cycle.

        :param kwargs: Forwarded to the builder (``root_dir``,
            ``plugin_tools``, ``model_id``).
        :return: A configured pydantic-ai ``Agent``.
        :raises NotImplementedError: When the card names something that is
            not an agent today.
        """
        if self.name == "guardian":
            from berg_agents.agents.guardian import build_guardian_agent

            return build_guardian_agent(**kwargs)
        if self.name == "implementation":
            from berg_agents.agents.implementation import (
                build_implementation_agent,
            )

            return build_implementation_agent(
                complexity=self.preferred_complexity, **kwargs
            )
        if self.name == "planner":
            from berg_agents.agents.planner import build_planner_agent

            return build_planner_agent(**kwargs)
        if self.name == "orchestrator":
            from berg_agents.agents.orchestrator import build_orchestrator_agent

            return build_orchestrator_agent(**kwargs)
        if self.name in {"chat", "curator", "router_agent"}:
            # Chat-shaped agents today: a peer addresses the card and
            # the card answers through the same chat builder the spec
            # agents use. One path, not one per protocol or name.
            # ``chat`` is the default agent itself, so it carries no
            # persona: an empty active_agent is what the builder reads as
            # "no agent selected", which is exactly what the default is.
            from berg_agents.agents.chat_agent import build_chat_agent

            return build_chat_agent(
                active_agent="" if self.name == "chat" else self.name,
                active_agent_description=(
                    "" if self.name == "chat" else self.description
                ),
                **kwargs,
            )
        raise NotImplementedError(
            f"Agent {self.name!r} is not an agent: no builder to "
            "address it over A2A yet."
        )
