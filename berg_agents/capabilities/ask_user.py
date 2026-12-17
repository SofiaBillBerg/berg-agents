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

"""AskUser as a spec can declare it.

The harness's own ``AskUser.from_spec`` takes a REQUIRED keyword-only
``answerer`` whose declared type is literally ``None`` — the library's way
of saying "from a spec, an answerer cannot be named, so every call defers".
A YAML file calling it with no arguments therefore fails with
``missing 1 required keyword-only argument: 'answerer'``, which is a
signature detail rather than a capability limit: the only value the
library ALLOWS from a spec is ``None``, and that is exactly what berg
constructs for its own agents anyway (``AskUser(answerer=None,
id="chat-ask_user")`` in ``agents/build.py``).

So this subclass supplies the one value that is not a choice. Nothing is
invented and nothing is withheld: a spec-declared AskUser behaves as
berg's own does, and ``_apply_spec`` drops berg's copy when a spec names
it — one capability, either from the file or from berg, never both.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic_ai_harness.ask_user import AskUser as _HarnessAskUser


@dataclass
class AskUser(_HarnessAskUser[Any]):
    """The harness's AskUser, with the spec-only argument pre-supplied."""

    @classmethod
    def from_spec(cls, **kwargs: Any) -> AskUser:
        """Build from a spec, deferring every call as the library intends.

        :param kwargs: Whatever the spec declares. ``answerer`` is not
            among them: a spec cannot name a Python callable, and the
            library allows exactly one value here.
        :return: The capability, with no answerer bound.
        """
        kwargs.pop("answerer", None)
        return cls(answerer=None, **kwargs)
