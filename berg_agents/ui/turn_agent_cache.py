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

"""The built turn agent, cached per session and invalidated on change.

A turn rebuilds its agent every request. The build is ~40 ms warm, which
is small against a turn that spends seconds in a model — but the cost is
not only time: a delegating agent rebuilds the implementer each request,
and the tool inventory and the prompt are re-derived each time only to
produce the same string.

What makes caching safe is the key. Everything an agent's shape depends
on is either in it or deliberately NOT on it:

IN the key: the session, the agent, the workspace root, and a plugin
fingerprint. The session matters because the plan store's tools are bound
per session; the fingerprint because a plugin enabled or disabled
mid-session must reach the next turn, not the next restart.

NOT on the agent: the model. It is answered per request step by the
`SelectModel` capability from the run's deps, so a cached agent honours a
model changed mid-conversation. Recording (`StepPersistence`) is likewise
off the agent — it is a per-run observer, and a cached agent handing the
second pass the first pass's observer would record run 2's steps against
run 1's frontier. Both are therefore supplied per RUN rather than carried.

The fingerprint is a registry READ, not a tool construction: names and
states, so the cache still saves the expensive half of the build.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

#: How many built agents to hold. A session's agent is the hot entry; a
#: handful covers a session switched between agents, and the cap is what
#: stops a long-lived process from holding one per session ever opened.
_MAX_ENTRIES = 32

#: The cache: key -> (agent, plugin fingerprint it was built under).
_ENTRIES: dict[tuple[Any, ...], tuple[Any, str]] = {}

#: Insertion order, so the oldest entry is the one dropped.
_ORDER: list[tuple[Any, ...]] = []


def plugin_fingerprint() -> str:
    """A cheap digest of what the plugin system would contribute.

    Names and states only — never the tools, which are the expensive
    part. A plugin enabled, disabled or discovered changes this, and
    that is the whole point: the next turn rebuilds rather than serving
    an agent whose toolset no longer matches the plugins that are on.

    Unavailable when the plugin system is down or cold, and that is a
    fingerprint too: a system that was unwarmable at one request and
    warmable at the next must produce a different value.

    :return: A stable string, or ``""`` when the registry is unreadable.
    """
    try:
        from plugin_system.chat_integration import (
            _plugin_entries,  # ruff: ignore[import-private-name]
        )

        # A dict read in practice: the server's lifespan warms the plugin
        # system, and `_build_turn_agent`'s own `get_plugin_tools_for`
        # call runs first on every request. No `ensure_plugin_system_ready()`
        # here — warming needs a loop, and calling it from inside a request
        # handler raises "run_until_complete cannot be called from a running
        # event loop", which silently made every fingerprint empty.
        entries = _plugin_entries()
        rows = sorted(f"{entry.metadata.id}:{entry.state}" for entry in entries)
        return ";".join(rows)
    except Exception as exc:  # ruff: ignore[blind-except] - naming only
        logger.debug("plugin fingerprint unavailable: %s", exc)
        return ""


def get_or_build(
    *, session_id: str, agent: str, root_dir: str, build: Any
) -> Any:
    """The built agent for this key, building it once per change.

    :param session_id: Session the turn belongs to.
    :param agent: Roster name (or a user-installed agent's).
    :param root_dir: Workspace root the agent's file tools bind to.
    :param build: Zero-argument callable that builds the agent.
    :return: The agent, cached across requests where nothing changed.
    """
    fingerprint = plugin_fingerprint()
    key = (session_id, agent, root_dir, fingerprint)
    hit = _ENTRIES.get(key)
    if hit is not None:
        return hit[0]

    built = build()
    _remember(key, built, fingerprint)
    return built


def _remember(key: tuple[Any, ...], agent: Any, fingerprint: str) -> None:
    """Store one entry, dropping the oldest past the cap."""
    _ENTRIES[key] = (agent, fingerprint)
    _ORDER.append(key)
    while len(_ORDER) > _MAX_ENTRIES:
        oldest = _ORDER.pop(0)
        _ENTRIES.pop(oldest, None)


def forget_all() -> None:
    """Drop every entry.

    For tests and for a deploy that changed plugin state wholesale: a
    stale agent served after the plugin system was rebuilt is exactly
    the failure this module exists to avoid.
    """
    _ENTRIES.clear()
    _ORDER.clear()
