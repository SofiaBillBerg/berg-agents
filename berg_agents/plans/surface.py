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

"""The Todos panel's declaration, served to the web app.

The panel is a component berg ships itself
(``berg_agents/ui/webapp/app/components/TodoSurface.tsx``), so the server
owes the app only what the app cannot derive: the id the app looks the
component up by, the tool-bar label, and the plan tool names whose
completion must reload the panel. Those names come from
:data:`berg_agents.plans.tools.TOOLS`, so the panel cannot listen for a
tool the store no longer offers.
"""

from __future__ import annotations

from typing import Any

from berg_agents.plans.tools import TOOLS

#: The id the web app maps to its Todos component.
SURFACE_ID = "todos"


def surface() -> dict[str, Any]:
    """The panel exactly as ``GET /api/plans`` reports it.

    :return: ``{"id", "label", "refresh_tools"}`` for the web app.
    """
    return {
        "id": SURFACE_ID,
        "label": "📋 Todos",
        "refresh_tools": [tool.__name__ for tool in TOOLS]}
