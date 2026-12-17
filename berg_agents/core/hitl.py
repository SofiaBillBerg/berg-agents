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

"""Human-in-the-loop (HITL) vocabulary the live gates share.

Pure data, no I/O: :data:`HITL_APPROVAL_DECISIONS` is the decision set
that counts as approved, and :data:`DEFAULT_INTERRUPT_TOOLS` names the
tools that always pause. The harness approval path and the routing
mutation guard both read this one vocabulary, so the two layers never
fork.
"""

from __future__ import annotations

#: Decisions that count as "approved" (the user accepted the action).
#: ``approve`` and ``edit`` both resume execution; ``reject`` does not.
HITL_APPROVAL_DECISIONS: frozenset[str] = frozenset({"approve", "edit"})

#: Mutating built-ins get a full HITL pause.
DEFAULT_INTERRUPT_TOOLS: frozenset[str] = frozenset({
    "edit_file",
    "write_file",
    "delete",
    "execute"})


__all__ = ["DEFAULT_INTERRUPT_TOOLS", "HITL_APPROVAL_DECISIONS"]
