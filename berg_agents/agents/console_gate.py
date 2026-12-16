"""Berg's console capability: permission asks park on the approval card.

The console tools come from the backend library's ``ConsoleCapability``
(ruleset-driven hiding and per-path deny checks inside the tools). Berg
adds how an "ask" verdict is answered. The library's async
``ask_callback`` cannot complete an execution (its tool guard is
synchronous and refuses every ask verdict; an ask-default operation also
parks at the framework before any hook runs), so berg's rulesets keep
operation defaults at "allow" and express asks as rules. This
capability's hook reads the verdict with the checker's synchronous
check: "ask" raises ``ApprovalRequired`` - the call ends the pass as
``DeferredToolRequests`` on the same durable card every other approval
uses, a restart resumes it from the conversation record, and the
resumed execution passes the hook exactly once because the framework
marks it approved. The toolset guard runs the projection (asks read as
allows, denies identical) so the resumed execution is not refused;
"deny" falls through to that guard with no card; "allow" runs.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
import os
from typing import Any, ClassVar

from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai_backends.capability import (
    COMMAND_OPERATIONS,
    PATH_OPERATIONS,
    TOOL_OPERATIONS,
    ConsoleCapability,
)
from pydantic_ai_backends.permissions import PermissionOperation

logger = logging.getLogger(__name__)

#: The monitor tool that spawns a shell command, mapped to the execute
#: operation so the compiled ruleset governs it like any other command.
_MONITOR_SPAWN_TOOL = "start_monitor"


def _shell_allowed() -> bool:
    """Whether the execute tool may be offered at all.

    Kill-switch for untrusted deployments: ``BERG_AGENT_ALLOW_SHELL=0``
    (or false/no/off) withholds the shell tool entirely.

    :return: True if the shell tool is allowed, False if withheld.
    """
    return os.getenv("BERG_AGENT_ALLOW_SHELL", "true").strip().lower() not in {
        "0",
        "false",
        "no",
        "off"}


def _operation_target(
    call: Any, args: Any
) -> tuple[PermissionOperation, str] | None:
    """The permission operation and target a console call addresses.

    :param call: The tool call about to execute.
    :param args: Its arguments.
    :return: ``(operation, target)``, or None for a call no rule governs.
    """
    tool_name = str(getattr(call, "tool_name", "") or "")
    if tool_name == _MONITOR_SPAWN_TOOL:
        # start_monitor spawns a shell command through the deep agent's
        # monitor toolset, which the console operations do not name;
        # its command is governed as execute.
        return "execute", str(args.get("command", "*"))
    operation = TOOL_OPERATIONS.get(tool_name)
    if operation is None:
        return None
    if operation in PATH_OPERATIONS:
        target = args.get("path", args.get("file_path", "*"))
    elif operation in COMMAND_OPERATIONS:
        target = args.get("command", "*")
    else:
        return None
    return operation, str(target)


@dataclass
class BergConsoleCapability(ConsoleCapability):
    """ConsoleCapability whose "ask" verdicts park for the user's decision."""

    async def before_tool_execute(
        self, ctx: Any, *, call: Any, tool_def: Any, args: Any
    ) -> Any:
        """Park the call when the ruleset resolves it to "ask".

        :param ctx: The run context.
        :param call: The call about to execute.
        :param tool_def: What is being called.
        :param args: Its arguments, returned untouched when it proceeds.
        :return: The arguments, unchanged.
        :raises ApprovalRequired: When the verdict is "ask" and the user
            has not approved this call yet.
        :raises PermissionDeniedError: When the verdict is "deny" for a
            monitor spawn - that toolset has no guard of its own, so the
            refusal happens here, before anything is spawned.
        """
        if getattr(ctx, "tool_call_approved", False) or self._checker is None:
            return args
        marked = _operation_target(call, args)
        if marked is None:
            return args
        operation, target = marked
        verdict = self._checker.check_sync(operation, target)
        if (
            verdict == "deny"
            and operation == "execute"
            and str(getattr(call, "tool_name", "") or "") == _MONITOR_SPAWN_TOOL
        ):
            from pydantic_ai_backends.permissions import PermissionDeniedError

            raise PermissionDeniedError(operation, target)
        if verdict != "ask":
            return args
        from pydantic_ai.exceptions import ApprovalRequired

        raise ApprovalRequired(
            metadata={
                "origin": "berg-agents.console_gate.v1",
                "operation": operation,
                "target": target}
        )


def berg_console_capability(profile: Any) -> BergConsoleCapability:
    """The console capability one agent builds with.

    The ruleset is the compiled permissions block
    (:func:`berg_agents.config.permissions.compile_ruleset`); a read-only
    profile compiles as read-only mode regardless of the configured one.
    The toolset guard runs the projection (asks read as allows, denies
    identical) while this capability's checker - the one the hook and
    ``prepare_tools`` read - keeps the policy verdicts: the guard is
    synchronous and would refuse every ask outright, approved or not.

    :param profile: The agent profile; its read-only flag and shell
        allowance shape the ruleset and the execute tool.
    :return: The capability, asks parking on the approval card.
    """
    from berg_agents.config.permissions import compile_ruleset, guard_projection
    from pydantic_ai_backends.permissions import PermissionChecker

    policy = compile_ruleset(mode="read-only" if profile.read_only else None)
    capability = BergConsoleCapability(
        include_execute=bool(profile.allow_shell) and _shell_allowed(),
        permissions=guard_projection(policy),
        id="berg-console",
    )
    capability._checker = PermissionChecker(ruleset=policy)
    return capability


@dataclass
class ChangeLedger(AbstractCapability):
    """Record an implementer's file writes and edits into ``deps.changes``.

    The ground truth for "did the work happen": the model's own summary
    is narration, so callers report from here. Attached only where the
    ledger was previously active (the implementation profile); reads
    the path from the call's arguments and records only executions that
    actually wrote - a refused or denied call returns its refusal as
    the result and records nothing.
    """

    _WRITE_TOOLS: ClassVar[dict[str, str]] = {
        "write_file": "write",
        "edit_file": "edit",
        "hashline_edit": "edit"}

    async def after_tool_execute(
        self, ctx: Any, *, call: Any, tool_def: Any, args: Any, result: Any
    ) -> Any:
        """Record one successful write or edit into the run's ledger.

        :param ctx: The run context, whose deps carry the ledger.
        :param call: The call that just ran.
        :param tool_def: What was called.
        :param args: Its arguments (the path lives here).
        :param result: What it returned.
        :return: The result, unchanged.
        """
        action = self._WRITE_TOOLS.get(
            str(getattr(call, "tool_name", "") or "")
        )
        if action is None:
            return result
        changes = getattr(getattr(ctx, "deps", None), "changes", None)
        if changes is None:
            return result
        text = result if isinstance(result, str) else str(result or "")
        if text.lstrip().lower().startswith(("error", "permission denied")):
            return result
        path = args.get("path") or args.get("file_path") or ""
        if path:
            from berg_agents.agent_utilities.deps import FileChange

            changes.append(FileChange(action=action, path=str(path)))
        return result
