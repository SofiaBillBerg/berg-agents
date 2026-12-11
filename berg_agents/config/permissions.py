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

from dataclasses import dataclass
from dataclasses import field as dataclass_field
import logging
from typing import Any, Literal

from pydantic_ai.capabilities import AbstractCapability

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
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("permissions config unreadable: %s", exc)
        return {}


def _list(block: dict[str, Any], key: str) -> list[str]:
    """One configured command list; empty unless it is a list of strings."""
    raw = block.get(key)
    if not isinstance(raw, list):
        return []
    return [str(v) for v in raw if isinstance(v, str) and v.strip()]


@dataclass
class Permissions(AbstractCapability[Any]):
    """The user's command policy, as plain lists a spec file can name.

    The library's own ``Permissions`` takes ``rules`` as a list of
    ``PermissionRule`` objects, which no YAML file can hold - so the
    capability the config built was never declarable, and the export
    reported it as untouchable. These three lists ARE the same policy in
    a form a file can carry, and this class turns them into rules on
    build.

    The gate itself is the library's: this delegates every hook to it,
    built once and held, because the library's own ``remembered`` state
    - what the user already approved in this session - lives on that
    instance and a per-call rebuild would ask the same question twice.

    Declared under the library's serialization name on purpose: a spec
    file writes ``Permissions: {mode: auto, ...}``, and berg's own copy
    is then dropped by ``_apply_spec`` rather than doubled up against
    the native tool id.
    """

    #: Baseline verdict; one of :data:`_MODES`.
    mode: Literal["full", "auto", "read-only"] = "auto"
    #: Commands allowed without asking (regexes, matched in the command).
    allow_commands: list[str] = dataclass_field(default_factory=list)
    #: Commands that always ask.
    ask_commands: list[str] = dataclass_field(default_factory=list)
    #: Commands refused outright; beats ask, which beats allow.
    deny_commands: list[str] = dataclass_field(default_factory=list)
    #: A declared default id, so the capability is addressable by name.
    id: str | None = "chat-permissions"
    #: The library's gate, built once and reused across calls.
    _gate: Any | None = dataclass_field(
        default=None, init=False, repr=False, compare=False
    )

    @classmethod
    def get_serialization_name(cls) -> str:
        """The library's own name, so a file declares what it means.

        :return: ``"Permissions"``.
        """
        return "Permissions"

    @classmethod
    def from_spec(
        cls,
        mode: Literal["full", "auto", "read-only"] = "auto",
        allow_commands: list[str] | None = None,
        ask_commands: list[str] | None = None,
        deny_commands: list[str] | None = None,
    ) -> Permissions:
        """Build one from a spec, which names the lists and nothing else.

        The library's own ``Permissions`` needs ``rules`` as objects; a
        file can only name the plain strings, which is why this class
        exists rather than the library's being registered.

        :param mode: Baseline verdict; an unknown one falls back to
            ``auto`` with a warning, as the config path does.
        :param allow_commands: Regexes allowed without asking.
        :param ask_commands: Regexes that always ask.
        :param deny_commands: Regexes refused outright.
        :return: The capability, with the lists as the file named them.
        """
        return cls(
            mode=mode,
            allow_commands=list(allow_commands or []),
            ask_commands=list(ask_commands or []),
            deny_commands=list(deny_commands or []),
        )

    def _rules(self) -> Any:
        """The library's ``Permissions`` for these lists, built once.

        :return: A ``pydantic_ai_harness.permissions.Permissions``.
        """
        if self._gate is None:
            from pydantic_ai_harness.permissions import PermissionRule
            from pydantic_ai_harness.permissions import (
                Permissions as LibraryPermissions,
            )

            self._gate = LibraryPermissions(
                self.mode,
                rules=[
                    PermissionRule(verdict, command=command)
                    for verdict, key in (
                        ("deny", "deny_commands"),
                        ("ask", "ask_commands"),
                        ("allow", "allow_commands"),
                    )
                    for command in getattr(self, key)
                ],
            )
        return self._gate

    async def before_tool_execute(
        self,
        ctx: Any,
        *,
        call: Any,
        tool_def: Any = None,
        args: Any = None,
        **kwargs: Any,
    ) -> Any:
        """Ask the library's gate before a tool runs.

        Keyword-only after ``ctx``, which is the library's own contract -
        not something to guess. Passing ``call`` positionally here made
        EVERY tool execution in a live turn fail with "takes 2 positional
        arguments but 3 were given", so the turn died on the first tool.
        The app surfaced it; nothing else would have, because nothing ran
        a tool.

        :param ctx: The run context.
        :param call: The call about to run.
        :param kwargs: Forwarded unchanged.
        :return: The library's decision.
        """
        return await self._rules().before_tool_execute(
            ctx, call=call, tool_def=tool_def, args=args, **kwargs
        )

    async def after_tool_execute(
        self,
        ctx: Any,
        *,
        call: Any,
        tool_def: Any = None,
        args: Any = None,
        result: Any = None,
        **kwargs: Any,
    ) -> Any:
        """Let the library's gate see the result, as it always has.

        :param ctx: The run context.
        :param call: The call that ran.
        :param result: What it returned.
        :param kwargs: Forwarded unchanged.
        :return: The library's answer.
        """
        return await self._rules().after_tool_execute(
            ctx,
            call=call,
            tool_def=tool_def,
            args=args,
            result=result,
            **kwargs,
        )


def build_permissions_capability() -> Any | None:
    """The ``Permissions`` the config describes, or None when unconfigured.

    None is the honest default for an absent block: it is not a decision
    to let everything run, so the caller keeps the gate it already has.

    :return: The capability, or None.
    """
    block = _block()
    if not block:
        return None
    mode = str(block.get("mode") or "").strip()
    if mode not in _MODES:
        if mode:
            logger.warning(
                "permissions.mode %r is not one of %s; using 'auto'",
                mode,
                ", ".join(_MODES),
            )
        mode = "auto"
    try:
        return Permissions(
            mode=mode,
            allow_commands=_list(block, "allow_commands"),
            ask_commands=_list(block, "ask_commands"),
            deny_commands=_list(block, "deny_commands"),
        )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("permissions capability not built: %s", exc)
        return None
