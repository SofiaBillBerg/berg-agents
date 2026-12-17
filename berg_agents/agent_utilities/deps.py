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

"""The run context every agent in a delegation tree shares.

A delegated sub-agent runs with the *parent's* deps — that is the
library's contract, and it is what lets a sub-agent work in the same
workspace as the run that asked for it. So the type both sides use cannot
live in the implementer's own module: the chat agent, which has no notion
of "a task being implemented", needs the same class.

Two fields are load-bearing beyond the implementer:

* ``workspace_root`` — every file tool in the tree binds to it, so a
  delegate's relative paths land where the parent's would.
* ``changes`` — the implementer's mutating tools append here, and it is
  the ground truth for "did the work happen": the model's own summary is
  narration and may claim success for a write that never occurred.
  Callers report from here, never from the model's prose.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from berg_agents.config.paths import project_root
from pydantic_deep import DeepAgentDeps


@dataclass
class FileChange:
    """One file a run actually modified on disk.

    Attributes:
        action: Which mutating tool did it (write/edit/patch).
        path: Workspace-relative path as the tool resolved it.
    """

    action: str
    path: str


@dataclass
class AgentDeps(DeepAgentDeps):
    """Dependencies injected into every agent run in the tree.

    DeepAgentDeps is the BASE, not a parallel deps object: pydantic-deep's
    always-on ``_PendingUploads`` capability calls ``deps.write_uploads``
    at the start of every run, and a deep agent built with berg's own deps
    otherwise fails with ``AttributeError`` before the model is called.
    Inheriting satisfies that contract without a shim, and with no uploads
    queued ``write_uploads`` returns immediately. Berg's own fields below
    are additive - the workspace root, the conversation's model pick, the
    complexity tier and the file-change ledger are still the ground truth
    this tree runs on.

    Attributes:
        workspace_root: Workspace directory file tools are bound to.
        complexity: Task complexity level driving model selection.
        task_type: Task type being executed (e.g. ``"edit_file"``).
        changes: Every file this run actually wrote, appended by the
            mutating tools. This is the ground truth for "did the work
            happen" - the model's own summary is narration and may claim
            success for a write that never occurred. Callers report from
            here, never from the model's prose.
    """

    workspace_root: str = str(project_root())
    #: The model THIS conversation recorded, read per request step by the
    #: agent's ``SelectModel``. Empty means the configured default, so a
    #: run that carries no choice behaves exactly as it did before.
    chat_model: str = ""
    complexity: str = "standard"
    task_type: str = "generic"
    changes: list[Any] = field(default_factory=list)

    def clone_for_subagent(self, max_depth: int = 0) -> AgentDeps:
        """The deps a delegated peer runs with.

        ``subagents_pydantic_ai`` calls this once per delegation and
        requires a NEW instance: a shared one leaks state between peers
        that run concurrently. Without the method every delegation dies
        with ``'AgentDeps' object has no attribute 'clone_for_subagent'``
        - which is what left a spawned team unable to start a single
        member.

        What crosses is what a peer shares with the run that asked for
        it: the workspace its file tools bind to, and the model the
        conversation recorded. ``changes`` starts empty - it is the
        ground truth for what THIS run wrote, and a peer's writes are
        its own, not the parent's.

        ``max_depth`` is the remaining nesting budget. Berg does not need
        it to bound the tree - a delegate is built without the
        coordination capability at all (``_inside_delegation``), so a peer
        cannot delegate further by construction rather than by this
        number.

        :param max_depth: Remaining nesting depth, informational here.
        :return: A new deps instance for one delegated run.
        """
        del max_depth  # bounded by construction; see the docstring
        # ``chat_model`` is deliberately not forwarded. It is the
        # parent conversation's choice, and a peer is its own agent with
        # its own model from the config's complexity tiers. A peer
        # that should run on something else is built that way (the
        # naming call names it, or its profile's tier does).
        return AgentDeps(
            workspace_root=self.workspace_root,
            complexity=self.complexity,
            task_type=self.task_type,
            changes=[],
        )
