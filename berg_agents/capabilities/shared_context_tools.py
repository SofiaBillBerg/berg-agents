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

"""The shared-context tools, as a capability with a toolset of its own.

These two tools used to be plain function objects handed to the agent in
``tools=[...]``, which left them with no identity: no toolset id, so
nothing that filters or defers tools can name them; no capability, so
they appear nowhere in what an agent declares and a user has no way to
see that an agent can write her shared context. The plan-store tools have
the same shape and the same cost.

A capability that returns a ``FunctionToolset`` fixes both: the toolset
carries a stable id the tool-filtering keys on, and the capability names
itself in the agent's own list, which is what makes these tools visible
to a user and expressible in a spec.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic_ai.capabilities import AbstractCapability

#: The toolset these tools live in. A stable id, so a tool filter can
#: name them and so the capability's tools are addressed as one unit.
SHARED_CONTEXT_TOOLSET_ID = "shared_context"


def build_shared_context_toolset(root_dir: str | Path | None = None) -> Any:
    """The shared-context tools, in a toolset with a stable id.

    :param root_dir: Workspace root the tools read and write.
    :return: A ``FunctionToolset`` holding the two tools.
    """
    from berg_agents.core.shared_context import SECTIONS, SharedContext
    from pydantic_ai.toolsets import FunctionToolset

    shared_context = SharedContext.resolve(
        Path(root_dir) if root_dir is not None else None
    )

    toolset: Any = FunctionToolset(id=SHARED_CONTEXT_TOOLSET_ID)

    @toolset.tool_plain
    def write_shared_context(section: str, content: str, why: str) -> str:
        """Overwrite a shared-context section (project scope).

        :param section: One of preferences, project, task-state, files, notes, router_stats.
        :param content: Full new Markdown content for the section.
        :param why: Why this change is being made (what/why discipline).

        :return: A short status line.
        """
        if section not in SECTIONS:
            return f"Unknown section '{section}'. Valid: {', '.join(SECTIONS)}."
        changed = shared_context.write(
            section, content, author="agent", why=why, scope="project"
        )
        verb = "Updated" if changed else "No change to"
        return f"{verb} shared context '{section}' (project scope)."

    @toolset.tool_plain
    def append_shared_context(section: str, text: str, why: str) -> str:
        """Append a line to a shared-context section (project scope).

        :param section: One of preferences, project, task-state, files, notes, router_stats.
        :param text: Text to append on a new line.
        :param why: Why this is worth remembering.

        :return: A short status line.
        """
        if section not in SECTIONS:
            return f"Unknown section '{section}'. Valid: {', '.join(SECTIONS)}."
        changed = shared_context.append(
            section, text, author="agent", why=why, scope="project"
        )
        verb = "Appended to" if changed else "No change to"
        return f"{verb} shared context '{section}' (project scope)."

    return toolset


@dataclass
class SharedContextTools(AbstractCapability[Any]):
    """Puts the shared-context toolset on the agent, with its own id."""

    #: The workspace its tools read and write; a declared default id, so
    #: the capability is addressable by name.
    root_dir: str | Path | None = None
    id: str | None = "chat-shared_context"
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
        root_dir: str | Path | None = None,
        id: str | None = "chat-shared_context",  # ruff: ignore[builtin-parameter-shadowing] - the capability API's name
        defer_loading: bool = False,
        description: Any | None = None,
    ) -> SharedContextTools:
        """Build one from a spec, which can set the root_dir but not the session.

        The library's own guidance for exactly this case: override
        ``from_spec`` with the parameters a spec can set and build the
        rest. Berg passes ``session_id`` at build time as it always did,
        so declaring the root_dir in YAML changes the workspace and nothing
        else about the wiring.

        ``id``, ``defer_loading`` and ``description`` are the library's own
        deferred-capability fields, taken from the file so a spec can
        register a bundle as on-demand with a catalog line of its own.

        :param root_dir: The workspace to use for the shared context.
        :param id: The capability's addressable id.
        :param defer_loading: Whether the bundle waits for the model to
            load it, rather than riding every request.
        :param description: What the catalog shows when deferring.
        :return: A ``SharedContextTools`` instance with the given root_dir.
        """
        return cls(
            root_dir=root_dir,
            id=id,
            defer_loading=defer_loading,
            description=description,
        )

    def get_toolset(self) -> Any:
        """The toolset this capability contributes.

        :return: The shared-context toolset.
        """
        return build_shared_context_toolset(self.root_dir)
