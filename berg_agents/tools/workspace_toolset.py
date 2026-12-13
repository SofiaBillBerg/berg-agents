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

"""Berg's one shell function, for the out-of-run tool seam.

Agents run shell through the console capability's ``execute`` tool,
governed by the compiled permission ruleset. This module keeps only the
subprocess bridge the HTTP tool seam (``ui/route_handlers/tools.py``)
serves outside any run - the one shell implementation both once shared,
kept in one body so the seam and the agents cannot drift apart on what
running a command means.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

#: Cap on one command's combined output. A command that prints more is
#: truncated with a note rather than flooding the model's context.
_MAX_OUTPUT_CHARS = 8000


def run_command_tool(root_dir: str | Path) -> Any:
    """Berg's one shell function, bound to *root_dir*.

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
                combined[:_MAX_OUTPUT_CHARS]
                + f"\n... output truncated ({len(combined)} chars total)"
            )
        return f"[exit {proc.returncode}]\n{combined}".strip()

    return run_command
