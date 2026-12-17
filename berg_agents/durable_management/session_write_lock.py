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

"""One writer at a time per session, inside one process.

The conversation record is compare-and-swap: a save carries the revision
it read, and a writer whose revision has moved loses. Everything that
writes the record runs in the one backend process — the live run
persists after each pass, the usage/state save rides the same record,
and a restore can backfill it while a pass is still streaming — so a
conflict here is self-inflicted, and the recovery for it (a retry that
re-reads) races the very writer that caused it.

A lock is the fix at the source: it makes the conflict not happen rather
than surviving it. It is per process, because there is one backend
process; the CAS retry in ``record_turn`` stays as the guard for
anything that ever is not.

Locks are created on demand and never removed. A session id set is
bounded by the sessions that exist, so the dict cannot grow without
bound, and an idle lock is one coroutine object of memory.
"""

from __future__ import annotations

import asyncio
from typing import Any

#: session id -> the lock guarding writes to its record.
_LOCKS: dict[str, asyncio.Lock] = {}


def session_write_lock(session_id: str) -> Any:
    """The lock guarding one session's writes.

    :param session_id: Session whose record is being written.
    :return: The lock, created on first use. Hold it around the whole
        read-then-write, not just the write: the revision comes from the
        read, so a lock that excluded only the write would still save
        against a stale one.
    """
    lock = _LOCKS.get(session_id)
    if lock is None:
        lock = asyncio.Lock()
        _LOCKS[session_id] = lock
    return lock


def forget_session_write_lock(session_id: str) -> None:
    """Drop one session's lock, after its record is gone.

    :param session_id: Session to forget.
    """
    _LOCKS.pop(session_id, None)
