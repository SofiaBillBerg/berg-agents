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

"""The agent registry.

The harness holds one roster: every agent berg can build, addressed by
name. Construction and turns live elsewhere — ``build_agent`` builds,
the durable chat host runs — so the registry only answers which agents
exist and hands one out by name.
"""

from __future__ import annotations

from typing import Any

from berg_agents.agent_utilities.agent_card import AgentCard
from berg_agents.agents.planner import Planner


class Harness:
    """The agent registry: name → entry, and the catalog readers."""

    def __init__(self) -> None:
        """Build the roster with berg's agents.

        ``chat`` leads the roster, because a roster is what every agent
        in it can be chosen from — including the one a fresh chat
        already runs as.
        """
        self._planner = Planner()
        self._agents: dict[str, Any] = {
            "general": AgentCard(
                name="general",
                description=(
                    "The default chat agent: talks with the user and "
                    "calls on the others when the work needs them"
                ),
                preferred_complexity="standard",
                capabilities=["conversation", "delegation"],
            ),
            "planner": self._planner,
            "guardian": AgentCard(
                name="guardian",
                description=(
                    "Decides when human review is needed "
                    "(risk x complexity x confidence)"
                ),
                preferred_complexity="standard",
                capabilities=["risk_assessment", "hitl_policy"],
            ),
            "implementation": AgentCard(
                name="implementation",
                description=(
                    "Resolves models and execution plans per task type"
                ),
                preferred_complexity="standard",
                capabilities=[
                    "model_resolution",
                    "step_planning",
                    "tool_requirements"],
            ),
            "curator": AgentCard(
                name="curator",
                description=(
                    "Derives doc and pattern actions from changed files"
                ),
                preferred_complexity="trivial",
                capabilities=["curation", "doc_updates"],
            ),
            "router_agent": AgentCard(
                name="router_agent",
                description="Routes tasks and advises on model/agent choice",
                preferred_complexity="standard",
                capabilities=["outcome_tracking", "routing_advice"],
            ),
            "orchestrator": AgentCard(
                name="orchestrator",
                description=(
                    "Plans work with the user and coordinates the "
                    "agents as their own durable sessions"
                ),
                preferred_complexity="standard",
                capabilities=["planning", "delegation", "coordination"],
            )}

    def get_agent(self, name: str) -> Any:
        """Return one registry entry by name.

        :param name: Registered agent name.

        :return: The agent facade or catalog card.

        :raises KeyError: When no agent has that name.
        """
        try:
            return self._agents[name]
        except KeyError:
            raise KeyError(f"Unknown agent '{name}'") from None

    def get_agent_info(self) -> list[dict[str, Any]]:
        """List catalog info for all registered agents.

        :return: Info mappings in registration order.
        """
        infos: list[dict[str, Any]] = []
        for name, agent in self._agents.items():
            get_info = getattr(agent, "get_info", None)
            info: Any = get_info() if callable(get_info) else {"name": name}
            if isinstance(info, dict):
                infos.append(info)
            else:
                infos.append({"name": name})
        return infos

    def register_agent(self, name: str, agent: Any) -> None:
        """Register a custom agent facade.

        :param name: Registry key for the agent.
        :param agent: Agent implementing the contract.
        """
        self._agents[name] = agent
