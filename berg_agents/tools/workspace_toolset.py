#  Copyright (c) 2026 Sofia Billger Bergström
#

# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
#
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

"""Workspace toolset for berg_agents chat agents.

The file tools are the harness's, not berg's: a
:class:`~pydantic_ai_harness.FileSystem` toolset (ripgrep-backed grep,
containment to ``root_dir``, ``.git``/``.env``/secrets protected by
default, content hashes and optimistic-concurrency writes) wrapped here
for what berg adds on top, following the documented custom-toolset
pattern (subclass :class:`~pydantic_ai.toolsets.WrapperToolset`,
override the extension points you need, delegate the rest):

- One stable ``id`` (``"workspace"``) identifying every instruction
  and tool the workspace contributes - addressable as
  ``toolset:workspace`` and safe for durable execution.
- One ``get_instructions`` block teaching explore-first usage in the
  harness tools' own terms (regex-vs-literal grep, hashes, exact-string
  edits), instead of repeating usage guidance per tool and in the prompt.
- Selective approval: the mutating tools (``write_file``,
  ``edit_file``, ``create_directory``) pause for the user through the
  framework's own ``approval_required``, so berg's HITL surface stays
  the one pydantic-ai already drives for the chat approval cards.
- Dynamic membership: ``read_only`` / ``allow_shell`` constructor flags
  select the registered subset per deployment, and ``call_tool`` is
  the single audit/logging switch for every invocation.
- The two tools berg still owns alongside it: ``plan_task`` (the
  staged delegate that writes the plan into the session's todo list)
  and the ``run_command`` bridge - berg's one shell function until the
  Shell capability replaces it.
"""

from __future__ import annotations

import dataclasses
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic_ai.toolsets import FunctionToolset
from pydantic_ai.toolsets.wrapper import WrapperToolset
from pydantic_ai_harness import FileSystem

if TYPE_CHECKING:
    from berg_agents.tools.tool_spec import ToolSpec

logger = logging.getLogger(__name__)

#: Cap on one command's combined output. A command that prints more is
#: truncated with a note rather than flooding the model's context.
_MAX_OUTPUT_CHARS = 8000

#: The workspace tools whose calls pause for the user's approval. Reads,
#: searches and listings run unattended; anything that changes the tree
#: does not. Names, not risk classes: the harness's toolset is the source
#: of the membership, and this is the gate berg puts on it.
_APPROVAL_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "edit_file",
    "create_directory"})


#: The shell command is NOT in that set, and deliberately: gating the tool
#: asks about every command, including the harmless `ls`, and a person who
#: is asked about everything stops reading the questions. Which commands
#: run unattended is configured per command in `.berg-agents/bergagents.jsonc`
#: (see berg_agents.config.permissions), and the harness's Permissions
#: capability enforces it on the call - so `ls` runs and `rm -rf` asks.


def _needs_approval(ctx: Any, tool_def: Any, tool_args: Any) -> bool:
    """Whether one workspace call must wait for a user decision.

    The predicate the framework's ApprovalRequiredToolset calls per tool
    call. Only the mutating tools answer yes — a search or a read that
    paused for approval would make the agent unusable, and a write that
    did not would be the "AI running loose" this exists to prevent.

    :param ctx: The run context (unused — the policy is per tool name).
    :param tool_def: The tool definition about to run.
    :param tool_args: Its arguments (unused — the policy is per tool).
    :return: True when the call pauses for approval.
    """
    _ = ctx, tool_args
    return tool_def.name in _APPROVAL_TOOLS


def run_command_tool(root_dir: str | Path) -> Any:
    """Berg's one shell function, bound to *root_dir*.

    The bridge: the harness's Shell capability is the eventual home for
    command execution, but its ``run_command`` needs a run context this
    route/toolset level does not have, and until it lands there must be
    exactly one shell implementation, not two. This is that one — the
    same body the ``/api/tool/execute`` seam serves.

    :param root_dir: The workspace root the command runs in.
    :return: The ``run_command`` tool function.
    """
    import subprocess

    def run_command(command: str, timeout: int = 30) -> str:
        """Run a shell command in the workspace root.

        Use this to run tests, builds, linters, or inspect the system
        (e.g. ``pytest -q``, ``ls``, ``python --version``). There is no
        other shell/terminal tool - this is it.

        Paths: relative paths resolve from the workspace root. A
        ``/workspace/...`` spelling — the mount name older prompts
        advertised — is rewritten to the root, because there is no
        ``/workspace`` on disk and the command would otherwise read a
        path that does not exist.

        Safety: commands run with ``cwd`` bound to the workspace root, a
        timeout (default 30s, capped at 120s), and output truncated at
        8000 characters. Every invocation is logged.

        :param command: Shell command to run (via ``bash -c``).
        :param timeout: Seconds before the command is killed.
        """
        # The mount name is not a real path here; rewrite it rather than
        # run a command against a directory that does not exist.
        root = str(root_dir)
        command = command.replace("/workspace/", f"{root.rstrip('/')}/")
        try:
            clamped = max(1, min(int(timeout), 120))
        except (TypeError, ValueError):
            clamped = 30
        logging.getLogger(__name__).warning("run_command tool: %s", command)
        try:
            proc = subprocess.run(
                command,
                check=False,
                shell=True,
                executable="/bin/bash",
                cwd=str(root_dir),
                capture_output=True,
                text=True,
                timeout=clamped,
            )
        except subprocess.TimeoutExpired:
            return (
                f"Command timed out after {clamped}s and was killed: {command}"
            )
        except OSError as exc:
            return f"Could not run command: {exc}"
        combined = (proc.stdout or "") + (
            f"\n[stderr]\n{proc.stderr}" if proc.stderr else ""
        )
        if len(combined) > _MAX_OUTPUT_CHARS:
            combined = (
                combined[:_MAX_OUTPUT_CHARS] + f"\n... output truncated "
                f"({len(combined)} chars total)"
            )
        return f"[exit {proc.returncode}]\n{combined}".strip()

    return run_command


#: Stable toolset id for berg's STAGED tools (the run_command bridge and
#: the plan_task delegate). Instruction parts and durable-execution
#: records key off this string, so keep it constant. The file tools
#: answer to the capability's own id (``workspace``, set on
#: :class:`WorkspaceFileSystem`) — one id per surface, no sharing.
STAGED_TOOLSET_ID = "workspace_staged"

#: Usage guide injected into the agent's instructions once per run.
#: Complements (not replaces) the system prompt's authoritative tool
#: list: this text teaches *how* to work the filesystem, the prompt
#: names *what* exists.
_WORKSPACE_INSTRUCTIONS = """\
Workspace tools (toolset `workspace`) - how to work the filesystem:

- EXPLORE FIRST: call list_directory before reading anything. Never guess
  at paths; use the exact paths list_directory returns.
- Directories are not files: read_file on a directory says so - follow
  its guidance instead of retrying.
- SEARCH before assuming: use grep to find definitions, references, or
  error strings instead of reading trees by hand. grep is ripgrep: its
  pattern is a REGEX unless you pass literal=True. For plain text (a
  name, an error string) pass literal=True, and narrow with path= and
  glob= instead of searching the whole tree.
- RUN things with run_command (tests, builds, inspection). It has a
  timeout and truncated output; long jobs should be split or
  backgrounded by the caller. There is no other shell tool.
- WRITE with intent: write_file replaces a whole file; edit_file
  replaces one exact block - old_text must appear verbatim, exactly
  once, or the edit is refused with guidance. Both need human approval
  in chat - the user sees an approve/reject dialog, so say what you are
  about to do before calling.
- read_file answers with line numbers and a content hash, and writes
  return the new hash. Pass expected_hash to a write when you read the
  file earlier and must not overwrite a change made since.
- COMPLEX work (multistep plans, refactors, research) starts with
  plan_task, which writes the plan into this session's todo list (the
  plan panel the user can see and edit). Then read it back with
  list_todos and hand its steps to the implementation agent with
  start_agent; the user approves that start, and the work streams
  inside its own card so progress stays visible.
- The todo list IS the plan. If the user edits it, that edited version
  is what you hand to the delegate — never re-plan over their changes.
  Use the todo tools to update it (add_subtask, complete_todo) instead
  of restating the plan in chat.
- If a tool answers "not found" or "is a directory", follow the
  message. Do not retry the same call and do not invent tool names —
  the toolset above is the complete inventory.
"""


def workspace_file_tools(read_only: bool = False) -> list[str]:
    """The file tools berg offers, in the order the model should reach.

    The harness registers ten; berg keeps the classic five — the surface
    its agents always had — so a small local model is not handed more
    tools to choose between. In read-only mode the harness's own
    ``READ_ONLY_TOOL_NAMES`` intersects the selection, so neither the
    tools nor the derived prompt inventory can offer a write the agent
    does not have.

    :param read_only: Whether the agent may not write at all.
    :return: The tool names, in the order to register them.
    """
    from pydantic_ai_harness.file_system import READ_ONLY_TOOL_NAMES

    selected = [
        "read_file",
        "write_file",
        "edit_file",
        "list_directory",
        "grep"]
    if read_only:
        selected = [t for t in selected if t in READ_ONLY_TOOL_NAMES]
    return selected


class WorkspaceFileSystem(FileSystem):
    """The harness's FileSystem as a CAPABILITY, with berg's gate on writes.

    Registered through ``capabilities=``, never ``toolsets=``: the
    harness's file tools emit capability events (``FileReadEvent``,
    ``FileWrittenEvent``, ``DirectoryListedEvent`` ...), and pydantic-ai
    accepts those only from tools a CAPABILITY contributes — a plain
    toolset is refused at call time, which is how the first iteration of
    this integration failed.

    The approval wrapper rides the toolset the capability hands the
    framework: writes pause for the user, reads and searches do not, and the
    gate is the framework's own (``ApprovalRequiredToolset``), so those
    calls land in the same ``DeferredToolRequests`` batch the chat
    approval cards and the auto-approve opt-in already speak — one HITL
    surface.
    """

    def __init__(
        self,
        root_dir: str | Path | None = None,
        *,
        read_only: bool = False,
        **kwargs: Any,
    ) -> None:
        """Berg's file-tool capability: root, tools, id and instructions.

        Defaults carry berg's whole workspace policy in one place — the
        stable id, the usage instructions the model reads, and the tool
        selection — so a caller says only WHERE the workspace is.

        :param root_dir: Containment boundary for every file tool.
        :param read_only: When True, the mutating tools are absent.
        :param kwargs: Any other FileSystem argument (denied_patterns,
            max_read_chars, ...), passed through untouched.
        """
        kwargs.setdefault("id", "workspace")
        kwargs.setdefault("description", _WORKSPACE_INSTRUCTIONS)
        kwargs.setdefault("tools", workspace_file_tools(read_only))
        super().__init__(root_dir, read_only=read_only, **kwargs)

    def get_toolset(self) -> Any:
        """The capability's toolset, writes gated unless read-only.

        :return: The file toolset, wrapped in the approval gate when the
            agent may write.
        """
        toolset = super().get_toolset()
        if self.read_only:
            # Nothing to gate: the mutating tools are not registered.
            return toolset
        return toolset.approval_required(approval_required_func=_needs_approval)


@dataclasses.dataclass
class WorkspaceToolset(WrapperToolset[None]):
    """Berg's staged workspace tools as one named toolset.

    The FILE tools are the harness's, registered as the
    :class:`WorkspaceFileSystem` capability beside this toolset (they
    emit capability events, which only a capability may contribute).
    What remains here is what berg still owns: the ``run_command``
    bridge — the one shell function until the Shell capability lands —
    and the staged ``plan_task`` delegate, plus the stable toolset id,
    the usage instructions, and the audited call path over both.

    A dataclass, not a bespoke ``__init__``: the durable machinery swaps
    the wrapped toolset through ``dataclasses.replace``, which needs the
    constructor to take its fields. Tool population therefore happens in
    :meth:`staged`, not in ``__post_init__`` — a re-construction must not
    add berg's tools twice.

    ``wrapped`` is inherited, not redeclared: the parent types it as
    ``AbstractToolset`` because its own ``for_run`` may swap in a
    different toolset, and narrowing the field would refuse that write.
    """

    root_dir: str = "."
    read_only: bool = False
    allow_shell: bool = True
    plan_tools: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        """Normalize the root; a replace re-construction must not re-add tools."""
        self._root_dir = str(self.root_dir)

    @classmethod
    def staged(
        cls,
        root_dir: str | Path,
        *,
        read_only: bool = False,
        allow_shell: bool = True,
        plan_tools: dict[str, Any] | None = None,
    ) -> WorkspaceToolset:
        """Build the staged toolset for one workspace.

        :param root_dir: Workspace root the bridge and delegate act in.
        :param read_only: When True, the staged tools are withheld with
            the mutating file tools — a read-only agent gets neither.
        :param allow_shell: When False, the ``run_command`` tool is
            withheld (safe default for untrusted deployments).
        :param plan_tools: The session-bound plan-store tools, keyed by
            the names the delegates call (``create_todo``,
            ``add_subtask``). Both delegates go through these, so the
            plan they write and the plan they execute is the one store
            the user also edits — never a string passed between stages.
            When None the staged delegates are withheld entirely: a
            planner with nowhere to write a plan would otherwise hand
            back prose that the implementer has to guess at, which is
            the seam this replaced.
        :return: The toolset, ready for ``toolsets=``.
        """
        extra = FunctionToolset(id=STAGED_TOOLSET_ID)
        cls._populate(extra, root_dir, read_only, allow_shell, plan_tools)
        return cls(
            extra,
            str(root_dir),
            read_only=read_only,
            allow_shell=allow_shell,
            plan_tools=plan_tools,
        )

    @staticmethod
    def _populate(
        extra: FunctionToolset[None],
        root_dir: str | Path,
        read_only: bool,
        allow_shell: bool,
        plan_tools: dict[str, Any] | None,
    ) -> None:
        """Initialize the staged-tools toolset.

        :param root_dir: Workspace root the bridge and delegate act in.
        :param read_only: When True, the staged tools are withheld with
            the mutating file tools — a read-only agent gets neither.
        :param allow_shell: When False, the ``run_command`` tool is
            withheld (safe default for untrusted deployments).
        :param plan_tools: The session-bound plan-store tools, keyed by
            the names the delegates call (``create_todo``,
            ``add_subtask``).
            Both delegates go through these, so the plan they write and
            the plan they execute is the one store the user also edits —
            never a string passed between stages. When None the staged
            delegates are withheld entirely: a planner with nowhere to
            write a plan would otherwise hand back prose that the
            implementer has to guess at, which is the seam this replaced.
        """
        if allow_shell and not read_only:
            extra.add_function(
                run_command_tool(root_dir),
                name="run_command",
                description=(
                    "Run a shell command in the workspace root (tests, "
                    "builds, linters, inspection). Bounded timeout, "
                    "truncated output."
                ),
                # Asked of the SAME set the harness's own file tools are
                # asked of. The literal `True` this replaces made two
                # lists answer one question and disagree about this very
                # tool: `_APPROVAL_TOOLS` gated write_file and friends,
                # while shell gated itself by a separate flag, so no one
                # place said which tools pause for the user. Now the set
                # is the one declaration - add a tool here and it gates.
                requires_approval="run_command" in _APPROVAL_TOOLS,
            )

    async def call_tool(
        self, name: str, tool_args: dict[str, Any], ctx: Any, tool: Any
    ) -> Any:
        """Audit-log every staged-tool invocation, then run it.

        The single audit switch for the tools berg still owns here
        (``run_command`` bridge, ``plan_task``); the file tools are
        audited by the harness's own events on the capability side.

        :param name: The tool to run.
        :param tool_args: Its arguments.
        :param ctx: Context from the agent.
        :param tool: The tool as the framework resolved it.
        :return: The tool's result.
        """
        logger.info("workspace tool call: %s(%s)", name, tool_args)
        try:
            result = await super().call_tool(name, tool_args, ctx, tool)
        except Exception as exc:
            logger.warning("workspace tool %s failed: %s", name, exc)
            raise
        logger.debug(
            "workspace tool %s returned %d chars", name, len(str(result))
        )
        return result

    def inventory_specs(self) -> list[ToolSpec]:
        """The staged tools as specs for the prompt inventory.

        DERIVED from the toolset the agent is built with (see
        :func:`~berg_agents.tools.tool_spec.specs_from_toolset`), so the
        prompt cannot name a parameter these tools reject. The file
        tools contribute their own specs from the capability side.

        :return: The specs.
        """
        from berg_agents.tools.tool_spec import specs_from_toolset

        return specs_from_toolset(self.wrapped)

    @property
    def id(self) -> str | None:
        """Stable toolset id for berg's staged tools (``"workspace_staged"``).

        The workspace's FILE tools answer to the capability's id
        (``"workspace"``, set on :class:`WorkspaceFileSystem`); this one
        identifies the bridge and the delegate.

        :return: Toolset id.
        """
        return STAGED_TOOLSET_ID
