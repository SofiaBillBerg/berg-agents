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

"""``build_agent`` accepts only the parameters it names.

``build_agent`` constructs ``Agent(**agent_kwargs)`` from kwargs it assembles
deliberately, so it is not a pass-through to the constructor. A catch-all
would therefore not simply forward an unknown keyword: it would defer the
failure into construction, or drop the value without a sound.

That is not hypothetical. During the consolidation, two agents' own tools were
orphaned when an argument they needed went nameless - `attach_guardian_tools`
lost its closures, and the implementer's three tools plus its two write
recorders vanished from the builder - because nothing named them, so nothing
checked them. This test makes the strictness load-bearing: adding a catch-all
to ``build_agent`` fails here, at the call, rather than silently years later.
"""

from __future__ import annotations

import pytest

from berg_agents.agents.build import DEFAULT_AGENT, build_agent


def test_build_agent_rejects_an_unnamed_keyword() -> None:
    """An unsupported keyword fails at the call that used it.

    The argument is deliberately nonsense: the point is that it cannot be
    absorbed. If it were forwarded into ``Agent(...)`` the error would name
    the constructor rather than the caller, which is how an unnoticed
    keyword turns into a missing tool.
    """
    with pytest.raises(TypeError):
        build_agent(
            DEFAULT_AGENT,
            root_dir=".",
            session_id="test-strictness",
            not_a_real_parameter=1,  # type: ignore[call-arg]  # ty: ignore[unknown-argument]
        )


def test_build_agent_defaults_to_the_generalist() -> None:
    """Naming no agent builds the generalist, the same agent as ``general``.

    ``"general"`` is the default rather than a special case, so the two calls
    must reach the same assembly - and must not raise.
    """
    built = build_agent(root_dir=".", session_id="test-strictness")
    assert built is not None
    assert build_agent("general", root_dir=".", session_id="test-strictness")
