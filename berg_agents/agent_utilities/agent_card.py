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

#: The agent used when nothing specific is chosen: the generalist, which
#: talks with the user and calls on the others. An ordinary roster entry, so
#: a user's own agent can be the default too - which is why this is a value
#: rather than a branch. Lives beside the roster card because both are
#: dependency-light naming, and a UI module reading it must not pull the
#: whole agent stack in with it.
DEFAULT_AGENT = "general"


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

        ``source`` says which KIND of agent this is, with the same
        vocabulary a user-installed spec agent uses, so one field answers
        "is this mine or berg's?" for every row in a list that mixes them.

        :return: Mapping with name, description, complexity, capabilities
            and source keys.
        """
        # Copy the list so callers cannot mutate the card.
        return {
            "name": self.name,
            "description": self.description,
            "preferred_complexity": self.preferred_complexity,
            "capabilities": list(self.capabilities),
            "source": "builtin"}

    def build_agent(self, **kwargs: Any) -> Any:
        """The pydantic-ai agent this card names, from the harness's own
        builders.

        Imports sit inside the method: ``berg_agents.agents`` imports this
        module, so a module-level import would close a cycle.

        :param kwargs: Forwarded to the builder (``root_dir``,
            ``plugin_tools``, ``model_id``, ``session_id``).
        :return: A configured pydantic-ai ``Agent``.
        :raises NotImplementedError: When the card names something that is
            not an agent today.
        """
        # Coordination is a FOUNDATION, not a role: every agent carries the
        # same Peers capability, so this is where it is added rather than in
        # six builders' bodies. ONE place, and the session id is what makes a
        # coordinated run separately owned - its own identity as a sender, its
        # own inbox, its own consent - rather than a child bound to whoever
        # started it. Binding it twice with two inboxes raises, so this really
        # is the only call site.
        session_id = kwargs.pop("session_id", None)
        if session_id:
            from berg_agents.coordination.capabilities import peers_capability

            kwargs["capabilities"] = [
                *(kwargs.get("capabilities") or []),
                peers_capability(session_id, kwargs.get("root_dir"))]
            # Forwarded, not consumed: the build binds session-scoped
            # pieces (the runaway guard's counters, the live task manager
            # the run tree reads) to this id, so dropping it here left a
            # card-built coordinating agent unregistered under its session.
            kwargs["session_id"] = session_id
        # ONE entry point, whichever agent this card names. The card used
        # to dispatch by name itself - a second registry that had to agree
        # with the real one about which agents exist, and did not: it knew
        # "guardian"/"implementation"/... while `agents.build` knows the same
        # list again, differently. Now there is one table and one dispatch.
        from berg_agents.agents.build import build_agent

        return build_agent(self.name, _card=self, **kwargs)

        raise NotImplementedError(
            f"Agent {self.name!r} is not an agent: no builder to "
            "address it over A2A yet."
        )
