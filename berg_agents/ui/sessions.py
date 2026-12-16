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
# along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.

"""In-memory session state for the FastAPI layer.

Holds the active provider/model selection and workspace root directory.
The single :class:`SessionManager` instance lives on ``app.state`` (see
:mod:`berg_agents.ui.server`) so routes stay thin and testable through
dependency injection - no module-level singletons.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class SessionManager:
    """Session-scoped state for the chat endpoint.

    The old SSE-thread / HITL / background-task machinery was removed
    when the chat endpoint migrated to ``VercelAIAdapter``. Only the
    provider and agent/model selection and root directory remain.
    """

    def __init__(
        self,
        *,
        active_provider: str = "ollama",
        agent_models: dict[str, str] | None = None,
        active_agent: str | None = None,
        root_dir: str = ".",
    ) -> None:
        """Initialize session state.

        :param active_provider: Initially selected provider name.
        :param agent_models: The project's agent->model defaults, read at
            startup from the persisted selection. A session's own record
            shadows these per agent (see ``record_session_selection``), so
            what is held here is the default a fresh chat starts from,
            never the answer for a conversation that has chosen.
        :param active_agent: Initially selected agent (None = default chat agent).
        :param root_dir: Workspace root directory for file tools.
        """
        self.active_provider = active_provider
        #: agent id -> model id. An absent agent means the tier default;
        #: an empty value is never stored.
        self.agent_models: dict[str, str] = dict(agent_models or {})
        self.active_agent = active_agent
        self._root_dir = root_dir

    def agent_model(self, agent_id: str) -> str:
        """The model an agent runs on by default, or "" for the tier default.

        :param agent_id: The agent whose model is wanted.
        :return: The recorded model, empty when the tier default applies.
        """
        return self.agent_models.get(agent_id, "") or ""

    def _harness_root_dir(self) -> str:
        """Return the workspace root directory for file tools.

        :return: Root directory path string.
        """
        return self._root_dir
