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

"""One sanitizer for path segments built from outside names.

berg's own route handlers use it for session ids, and the plugin system
uses it wherever a manifest-declared folder name has to become a path
segment: a segment that escapes its parent would move state outside the
project, so anything outside ``[A-Za-z0-9._-]`` becomes ``-`` and a name
with nothing usable falls back.
"""

from __future__ import annotations


#: Longest single path segment we will create (session ids get long).
_MAX_SEGMENT = 96


def safe_segment(value: str, *, fallback: str) -> str:
    """Make one path segment safe to place under the project folder.

    A segment that escapes its parent would move a plugin's store outside
    the project, so anything outside ``[A-Za-z0-9._-]`` becomes ``-`` and
    a name with nothing usable falls back.

    :param value: Raw segment (session id or project id).
    :param fallback: Used when nothing usable survives sanitizing.
    :return: A single safe path segment.
    """
    cleaned = "".join(
        ch if (ch.isalnum() or ch in "._-") else "-" for ch in value
    ).strip(".-")
    return cleaned[:_MAX_SEGMENT] or fallback
