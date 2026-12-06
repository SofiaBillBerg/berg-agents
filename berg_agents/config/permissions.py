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

"""Which commands need the user's approval, read from their config.

``bergagents.jsonc``::

    "permissions": {
      "mode": "auto",
      "allow_commands": ["ls", "pwd", "cat", "grep", "rg"],
      "ask_commands": ["rm", "git push"],
      "deny_commands": ["rm -rf /"]
    }

``mode`` is the baseline; the lists are regexes matched in the command,
checked before the mode decides. deny beats ask beats allow, so a broad
allow cannot override a deny. File writes keep their own per-tool gate in
the workspace toolset.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

#: Config block holding the policy, and the modes the capability accepts.
_BLOCK = "permissions"
_MODES = ("full", "auto", "read-only")


def _block() -> dict[str, Any]:
    """The ``permissions`` block; empty when absent or unreadable."""
    try:
        from berg_agents.config.settings import get_settings

        raw = get_settings().model_dump().get(_BLOCK)
        return dict(raw) if isinstance(raw, dict) else {}
    except Exception as exc:  # ruff: ignore[blind-except] - logged
        logger.warning("permissions config unreadable: %s", exc)
        return {}


def _list(block: dict[str, Any], key: str) -> list[str]:
    """One configured command list; empty unless it is a list of strings."""
    raw = block.get(key)
    if not isinstance(raw, list):
        return []
    return [str(v) for v in raw if isinstance(v, str) and v.strip()]


def build_permissions_capability() -> Any | None:
    """The ``Permissions`` the config describes, or None when unconfigured.

    None is the honest default for an absent block: it is not a decision
    to let everything run, so the caller keeps the gate it already has.

    :return: A configured capability, or None.
    """
    block = _block()
    if not block:
        return None
    try:
        from pydantic_ai_harness.permissions import PermissionRule, Permissions

        mode = str(block.get("mode") or "").strip()
        if mode not in _MODES:
            if mode:
                logger.warning(
                    "permissions.mode %r is not one of %s; using 'auto'",
                    mode,
                    ", ".join(_MODES),
                )
            mode = "auto"
        rules = []
        for verdict, key in (
            ("deny", "deny_commands"),
            ("ask", "ask_commands"),
            ("allow", "allow_commands"),
        ):
            rules.extend(
                PermissionRule(verdict, command=command)
                for command in _list(block, key)
            )
        return Permissions(mode, rules=rules)
    except Exception as exc:  # ruff: ignore[blind-except] - logged
        logger.warning("permissions capability not built: %s", exc)
        return None
