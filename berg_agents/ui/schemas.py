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

"""Pydantic schemas for the berg_agents web API.

Single source of truth for the HTTP contract between the FastAPI backend
(:mod:`berg_agents.ui.routes`) and the Next.js frontend (``ui/webapp``).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ProviderInfo(BaseModel):
    """One provider/model pair."""

    name: str
    model: str


class ProviderListResponse(BaseModel):
    """Response from GET /api/providers."""

    providers: list[ProviderInfo]


class ModelTier(BaseModel):
    """One routing tier and the models it offers, best first."""

    name: str
    models: list[str]


class TierListResponse(BaseModel):
    """Response from GET /api/tiers."""

    tiers: list[ModelTier]


class ActiveProvider(BaseModel):
    """Currently active provider/model pair."""

    provider: str
    model: str


class ResolvedModel(BaseModel):
    """One model resolved to the endpoint that actually serves it.

    The answer to "where does this model live", for a caller that must build
    its own model object — which is what the orchestrator does, because its
    agent runs on the TypeScript side of the language boundary. Everything
    here comes from ``providers`` in ``bergagents.jsonc`` through
    :func:`berg_agents.providers.registry.resolve_model`, the same resolver
    every Python agent already uses, so a model moves provider without the
    front end learning a second rule.

    ``api`` is the wire: ``anthropic-messages`` means the endpoint speaks
    Anthropic's Messages API and anything else means OpenAI Chat
    Completions. ``base_url`` and ``api_key`` are what a model constructor
    needs for that wire, already normalized the way the Python resolver
    normalizes them.
    """

    model: str
    provider: str
    api: str
    base_url: str
    api_key: str = ""
    #: The provider block's ``timeout``, in milliseconds as the configuration
    #: declares it (the AI SDK convention). Absent means no override.
    timeout_ms: int | None = None


class AgentSettings(BaseModel):
    """A session's agent setting: which agent runs, and each one's model.

    One agent calls another during a session, so the choice is a MAP of
    agent id to model id, not one pair. An agent absent from the map has
    no choice of its own and keeps the tier default from configuration.

    Only the rows a caller CHANGED are sent on write: the record merges,
    so a half that is not sent keeps what the record already holds. An
    empty value clears a row back to the default rather than pinning it
    to the empty string.
    """

    #: Agent id this session runs as. "" is the default chat agent.
    #: None leaves the recorded agent alone — the record is the truth, so
    #: a picker that changes only a model must not clear the agent by
    #: sending an empty half.
    active_agent: str | None = None
    #: agent id -> model id. An empty value clears that agent's row.
    agents: dict[str, str] = Field(default_factory=dict)


class ToolExecuteRequest(BaseModel):
    """Request to execute one tool synchronously.

    Matches what the webapp's ``executeTool`` sends: ``{tool, args}``.
    ``args`` is normally a mapping (``{"file_path": ...}``), but a
    bare string is accepted for single-argument tools and treated
    as ``file_path``.
    """

    tool: str
    args: dict[str, Any] | str | None = None


class ToolExecuteResponse(BaseModel):
    """Result of a synchronous tool execution."""

    tool: str
    output: str
    status: str = "ok"


class SessionCompactRequest(BaseModel):
    """Request to compact one session's history (the /compact command).

    ``focus`` is optional: the model decides what still matters, and the
    user's instruction steers that judgement when given.
    """

    focus: str | None = None


class SessionCreateRequest(BaseModel):
    """Request to create a server-side chat session."""

    title: str | None = None


class SessionRenameRequest(BaseModel):
    """Request to rename a session (explicit user title)."""

    title: str


class SessionSelectionRequest(BaseModel):
    """Request to record which agent and per-agent models a session runs under.

    A conversation's choice is the session's own, so the pickers write it
    here rather than to a process-global file: opening the session again
    runs what it ran. The model the history already records per message
    stays the record of what ran; this is the choice.

    "" is the default chat agent, and an empty model clears that agent's
    row back to the tier default rather than pinning it to the blank.
    """

    #: Agent id this session runs as. "" is the default chat agent. None
    #: leaves the recorded agent alone - the record is the truth, so a
    #: picker that changes only a model must not clear the agent by
    #: sending an empty half.
    #:
    #: Spelled ``active_agent`` to match what ``GET .../agents`` answers:
    #: one name for one field, in both directions, so the client cannot
    #: send a key the server ignores and believe it saved.
    active_agent: str | None = None
    #: agent id -> model id. An empty value clears that agent's row.
    agents: dict[str, str] = Field(default_factory=dict)
