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

"""The header generator's replace path rewrites only the header run.

The corruption it exists to repair - a bare ``#`` splitting the AGPL
notice's own sentence after "and/or modify" - lived inside ``AGPL_TEXT``,
and the generator was add-only for months, so every existing file kept the
break until the replace path landed. These tests pin the two properties
that make it safe to run across a whole tree: it replaces exactly the
header run and nothing else, and a second run is a byte-identical no-op.
"""

from __future__ import annotations

from project_utils.apply_agpl_bergagents import (
    get_commented_header,
    replace_berg_header,
)


#: A header in the OLD broken shape: the mid-sentence break, the same
#: paragraph blanks the notice keeps, and a body to prove only the header
#: moves.
_BROKEN = (
    "# Berg Agents is a sophisticated multi-agent system.\n"
    "#\n"
    "# Copyright (C) 2026 Sofia Billger Bergström "
    "<sofia.billger.bergstrom@gmail.com>\n"
    "#\n"
    "# This program is free software: you can redistribute it and/or modify\n"
    "#\n"
    "# it under the terms of the GNU Affero General Public License as\n"
    "# published by the Free Software Foundation, either version 3 of the\n"
    "# License, or (at your option) any later version.\n"
    "#\n"
    "# This program is distributed in the hope that it will be useful,\n"
    "# but WITHOUT ANY WARRANTY; without even the implied warranty of\n"
    "# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the\n"
    "# GNU Affero General Public License for more details.\n"
    "#\n"
    "# You should have received a copy of the GNU Affero General Public "
    "License\n"
    "# along with this program.  If not, see "
    "<https://gnu.org/licenses/agpl-3.0.html>.\n"
    "\n"
    '"""A module."""\n'
    "\n"
    "VALUE = 1\n"
)


def _fixed() -> str:
    """The freshly rendered, correct header."""
    header = get_commented_header(".py")
    assert header is not None
    return header


def test_the_break_is_repaired_and_the_notice_stays_whole() -> None:
    """The sentence is one sentence again.

    "modify" flows straight into "it under the terms" - no bare ``#``
    between them, which is the whole defect.
    """
    rewritten = replace_berg_header(_BROKEN, _fixed())
    assert rewritten is not None
    assert "and/or modify\n# it under the terms" in rewritten


def test_the_paragraph_blanks_survive() -> None:
    """The notice's own paragraph format is not the bug.

    Sofia's point: the blank lines between the notice's paragraphs are the
    license's format and stay; only the mid-sentence break goes. The
    rewritten header must equal the canonical rendering exactly.
    """
    rewritten = replace_berg_header(_BROKEN, _fixed())
    assert rewritten is not None
    # The canonical header, then the file's own blank line before the body.
    assert rewritten.split('"""A module."""')[0] == (
        _fixed().rstrip("\n") + "\n\n"
    )


def test_a_second_run_is_a_no_op() -> None:
    """Idempotence: running the tool twice must not touch the file again."""
    once = replace_berg_header(_BROKEN, _fixed())
    assert once is not None
    assert replace_berg_header(once, _fixed()) == once


def test_only_the_header_run_is_replaced() -> None:
    """The body after the header run is kept verbatim."""
    rewritten = replace_berg_header(_BROKEN, _fixed())
    assert rewritten is not None
    assert rewritten.endswith('"""A module."""\n\nVALUE = 1\n')


def test_a_file_without_the_header_is_untouched() -> None:
    """No berg header at the top is not a match - never a rewrite."""
    body = '"""A docstring first."""\n\nVALUE = 2\n'
    assert replace_berg_header(body, _fixed()) is None
    shebang = "#!/usr/bin/env bash\n# something\n"
    assert replace_berg_header(shebang, _fixed()) is None
