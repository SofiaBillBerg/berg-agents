# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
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

"""A send stays in the session its client named.

A send carries the session id the client is viewing. Resolving that
session can fail partway (a transient store hiccup, an unreadable
record). The turn must still run in THAT session: it was minted by the
user's explicit restore, and a failure that silently diverted the turn
into a freshly minted session made the restored history look lost the
moment one message was sent.
"""

from __future__ import annotations

import asyncio

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any, cast

import pytest

from berg_agents.durable_management import conversation_store
from berg_agents.ui.route_handlers import chat


class _Request:
    def __init__(self, body: dict) -> None:
        self._body = body

    async def json(self) -> dict:
        return self._body


class _Sessions:
    def _harness_root_dir(self) -> str:
        return "/tmp"


class _BoomStore:
    """A store whose read fails, as a transient backend fault would."""

    async def conversation(self, conversation_id: str) -> object:
        raise RuntimeError("boom")


async def _track(request: _Request, sessions: _Sessions) -> Any:
    """Call the private tracker with duck-typed doubles.

    The doubles stand in for FastAPI's ``Request`` and berg's
    ``SessionManager`` and implement only the surface the tracker reads,
    so the cast says exactly that: trust the double.
    """
    return await chat._track_chat_session(
        cast(Any, request), cast(Any, sessions), "model", mint=False
    )


@pytest.fixture(autouse=True)
def _no_restore_io(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    async def _noop_adopt(*args: Any, **kwargs: Any) -> None:
        await asyncio.sleep(0)

    monkeypatch.setattr(chat, "_adopt_session", _noop_adopt)
    monkeypatch.setattr(
        chat, "resolve_project", lambda root: SimpleNamespace(id="test-project")
    )
    yield


@pytest.mark.asyncio
async def test_failed_tracking_keeps_the_named_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A store failure must not redirect the turn into a new session."""
    monkeypatch.setattr(
        conversation_store, "get_store", lambda root: _BoomStore()
    )
    request = _Request({"sessionId": "sub-restore-kill__berg-agents"})
    session_id, conversation = await _track(request, _Sessions())
    assert session_id == "sub-restore-kill__berg-agents"
    assert conversation is None


@pytest.mark.asyncio
async def test_no_session_id_keeps_the_mint_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A request with no session id still mints nothing and still mints nothing."""
    called: list[str] = []

    def _get_store(root: str) -> _BoomStore:
        called.append(root)
        return _BoomStore()

    monkeypatch.setattr(conversation_store, "get_store", _get_store)
    request = _Request({"messages": []})
    session_id, conversation = await _track(request, _Sessions())
    assert session_id is None
    assert conversation is None
    assert called == []  # the store is never touched on the mint=False path


@pytest.mark.asyncio
async def test_healthy_tracking_round_trips(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A readable record comes back as the open conversation."""
    sentinel = object()

    class _OkStore:
        """A store whose read succeeds, echoing the requested id."""

        async def conversation(self, conversation_id: str) -> object:
            assert conversation_id == "sub-restore-kill__berg-agents"
            return sentinel

    monkeypatch.setattr(
        conversation_store, "get_store", lambda root: _OkStore()
    )
    request = _Request({"sessionId": "sub-restore-kill__berg-agents"})
    session_id, conversation = await _track(request, _Sessions())
    assert session_id == "sub-restore-kill__berg-agents"
    assert conversation is sentinel
