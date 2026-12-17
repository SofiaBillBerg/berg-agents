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

"""The user's permission policy, compiled to one backend ruleset.

``bergagents.jsonc``::

    "permissions": {
      "mode": "auto",
      "allow_commands": ["ls", "pwd", "cat", "grep", "rg"],
      "ask_commands": ["rm", "git push"],
      "deny_commands": ["rm -rf /"]
    }

``mode`` is the baseline; the lists are checked before the mode decides.
deny beats ask beats allow, so a broad allow cannot override a deny.

The lists were regexes searched anywhere in the command. Compiled rules
keep that substring semantics as ``**entry**`` glob patterns with the
entry's glob metacharacters escaped, so "git status" matches
"git status --short" and "/usr/bin/git status", and "uv " (trailing
space kept) matches "uv pip install" but not "uvx".

One engine: this compiled ruleset is the only permission layer. The
console capability hides denied tools, its guard refuses denied paths
and commands inside the tools, and an "ask" verdict parks on the
approval card (see agents/console_gate.py).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from loguru import logger

if TYPE_CHECKING:
    from pydantic_ai_backends.permissions import PermissionAction


#: Config block holding the policy, and the modes it accepts.
_BLOCK = "permissions"
_MODES = ("full", "auto", "read-only")


def _block() -> dict[str, Any]:
    """The ``permissions`` block; empty when absent or unreadable."""
    try:
        from berg_agents.config.settings import get_settings

        raw = get_settings().model_dump().get(_BLOCK)
        return dict(raw) if isinstance(raw, dict) else {}
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - logged
        logger.warning("permissions config unreadable: {}", exc)
        return {}


def _validated_mode(block: dict[str, Any]) -> str:
    """The mode a block names, validated; ``"auto"`` when absent or unknown.

    :param block: The permissions block to read.
    :return: One of :data:`_MODES`.
    """
    mode = str(block.get("mode") or "").strip()
    return mode if mode in _MODES else "auto"


def configured_mode() -> str:
    """The mode the permissions block names, validated against the known modes.

    :return: ``"full"``, ``"auto"`` or ``"read-only"``; ``"auto"`` when the
        block is absent or names anything else.
    """
    return _validated_mode(_block())


def _list(block: dict[str, Any], key: str) -> list[str]:
    """One configured command list; empty unless it is a list of strings.

    Entries are kept verbatim (a trailing space is meaningful: "uv "
    matches "uv pip" but not "uvx"); only whitespace-only entries go.

    :param block: The permissions block to read.
    :param key: The list's key in the block.
    :return: The entries, in config order.
    """
    raw = block.get(key)
    if not isinstance(raw, list):
        return []
    return [str(v) for v in raw if isinstance(v, str) and v.strip()]


def _escape_glob(entry: str) -> str:
    """Escape one user entry for a glob pattern, matching it literally.

    :param entry: The configured entry, verbatim.
    :return: The entry with glob metacharacters bracket-escaped.
    """
    return "".join(f"[{ch}]" if ch in "*?[" else ch for ch in entry)


def _existing_rules(section: Any) -> list[Any]:
    """A ruleset section's rules, or none when the section is absent.

    The library's sections are optional: a provider may build a ruleset
    without declaring any rule for an operation. Reading one that is not
    there is a permission hole, not an error - nothing is declared for
    that operation, so nothing is inherited from it.

    :param section: An ``OperationPermissions`` or None.
    :return: The section's rules, empty when there is no section.
    """
    return list(section.rules) if section is not None else []


def _command_rule(entry: str, action: PermissionAction) -> Any:
    """One compiled command rule: the entry matched anywhere in the command.

    :param entry: The configured entry, verbatim.
    :param action: ``"allow"``, ``"ask"`` or ``"deny"``.
    :return: A backend ``PermissionRule``.
    """
    from pydantic_ai_backends.permissions import PermissionRule

    return PermissionRule(
        pattern=f"**{_escape_glob(entry)}**", action=action, description=entry
    )


def guard_projection(ruleset: Any) -> Any:
    """The guard's view of a ruleset: every "ask" verdict becomes "allow".

    The console toolset's guard is synchronous and refuses any target
    resolving to "ask" without consulting a callback, so an approved
    call could never execute under the policy ruleset itself. The hook
    parks on the policy checker; the guard runs this projection, whose
    deny rules are identical and whose allows never block a resumed
    call.

    :param ruleset: The compiled policy ruleset.
    :return: A ruleset with ask rules rewritten to allow.
    """
    from pydantic_ai_backends.permissions import (
        OperationPermissions,
        PermissionRuleset,
    )

    def flipped(ops: Any) -> Any:
        if ops is None:
            return None
        return OperationPermissions(
            default="allow" if ops.default == "ask" else ops.default,
            rules=[
                rule.model_copy(update={"action": "allow"})
                if rule.action == "ask"
                else rule
                for rule in ops.rules
            ],
        )

    return PermissionRuleset(
        default=ruleset.default,
        read=flipped(ruleset.read),
        write=flipped(ruleset.write),
        edit=flipped(ruleset.edit),
        execute=flipped(ruleset.execute),
        glob=ruleset.glob,
        grep=ruleset.grep,
        ls=ruleset.ls,
    )


def compile_ruleset(
    block: dict[str, Any] | None = None, *, mode: str | None = None
) -> Any:
    """Compile the permissions block into the one backend ruleset.

    Rule order is the policy: deny commands first, then the preset's
    dangerous-command denials, then ask commands, then allow commands -
    the checker takes the first match. Operation defaults stay "allow"
    (tool registration reads only the default, and an ask default would
    park before any hook runs); the auto posture's ask-everything is an
    explicit trailing ask rule instead, so deny still refuses without a
    card and ask parks from the capability hook.

    :param block: The permissions block; the configured one when None.
    :param mode: A mode override (a read-only profile passes
        ``"read-only"``); the block's validated mode when None.
    :return: A backend ``PermissionRuleset``.
    """
    from pydantic_ai_backends.permissions import (
        PERMISSIVE_RULESET,
        READONLY_RULESET,
        OperationPermissions,
        PermissionRule,
        PermissionRuleset,
    )

    resolved_block = _block() if block is None else block
    resolved_mode = mode if mode in _MODES else _validated_mode(resolved_block)
    if resolved_mode == "read-only":
        return READONLY_RULESET

    deny = [
        _command_rule(e, "deny") for e in _list(resolved_block, "deny_commands")
    ]
    ask = [
        _command_rule(e, "ask") for e in _list(resolved_block, "ask_commands")
    ]
    allow = [
        _command_rule(e, "allow")
        for e in _list(resolved_block, "allow_commands")
    ]
    execute_rules = [
        *deny,
        *_existing_rules(PERMISSIVE_RULESET.execute),
        *ask,
        *allow]
    write_rules = _existing_rules(PERMISSIVE_RULESET.write)
    edit_rules = _existing_rules(PERMISSIVE_RULESET.edit)
    if resolved_mode == "auto":
        ask_all = PermissionRule(
            pattern="**",
            action="ask",
            description="permissions mode auto: ask before mutating",
        )
        execute_rules.append(ask_all)
        write_rules.append(ask_all)
        edit_rules.append(ask_all)
    return PermissionRuleset(
        default=PERMISSIVE_RULESET.default,
        read=PERMISSIVE_RULESET.read,
        write=OperationPermissions(default="allow", rules=write_rules),
        edit=OperationPermissions(default="allow", rules=edit_rules),
        execute=OperationPermissions(default="allow", rules=execute_rules),
        glob=PERMISSIVE_RULESET.glob,
        grep=PERMISSIVE_RULESET.grep,
        ls=PERMISSIVE_RULESET.ls,
    )
