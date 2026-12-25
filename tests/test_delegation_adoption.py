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
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/agpl-3.0.html>.

"""A parked delegation must resume its peer, never re-execute it.

When a peer parks on its own gated call, the suspension lands on the
parent keyed by the delegation call. Adoption from the live handles is
the first source; when the handles come up short, the peer's own record
takes over, and when neither can produce the peer the approval is
refused with the reason instead of re-executing the delegation. These
tests pin that fallback chain and the refusal it ends on.

The internals are reached through their modules rather than imported:
they are private because they are berg's internals, and a test that
guards an internal is entitled to read it.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

import berg_agents.durable_management.conversation_store as cs

from berg_agents.coordination import subagents
from berg_agents.ui import live_run
from berg_agents.ui.live_run import LiveRun


# The delegation call a parent parks on: the library raises the peer's
# suspension into the parent keyed by this call.
_PARENT_PENDING: dict[str, dict[str, Any]] = {
    "d1": {
        "tool_name": "task",
        "args": {"description": "write the file", "subagent_type": "peer"},
        "kind": "approval"}
}

# One parked peer as `parked_peer_calls` reports it: the peer's own
# gated call, waiting on the user.
_PEER_RECORD: dict[str, Any] = {
    "conversation_id": "peer1__berg-agents",
    "agent_name": "peer",
    "pending": {
        "pc1": {
            "tool_name": "write_file",
            "args": {"path": "probe.txt"},
            "kind": "approval"}
    },
    "finished": False,
    "final_text": "",
    "metadata": {"spec": {"name": "peer"}}}


def _run() -> LiveRun:
    return LiveRun("s1__berg-agents")


def _no_handles(monkeypatch: pytest.MonkeyPatch) -> None:
    """The live handles come up empty: the record fallback must take over."""
    monkeypatch.setattr(live_run, "_deferred_peer_handles", lambda *a: [])


def _peer_records(
    monkeypatch: pytest.MonkeyPatch, records: list[dict[str, Any]]
) -> None:
    monkeypatch.setattr(
        live_run, "parked_peer_calls", AsyncMock(return_value=records)
    )


def _children(
    monkeypatch: pytest.MonkeyPatch, children: list[dict[str, str]]
) -> None:
    monkeypatch.setattr(cs, "child_runs", AsyncMock(return_value=children))


def _factory(monkeypatch: pytest.MonkeyPatch, built: Any) -> None:
    def _build(spec: Any, **kwargs: Any) -> Any:
        if isinstance(built, Exception):
            raise built
        return built

    monkeypatch.setattr(subagents, "berg_agent_factory", _build)


def _store(monkeypatch: pytest.MonkeyPatch, conv: Any) -> None:
    monkeypatch.setattr(
        cs,
        "get_store",
        lambda root_dir=None: SimpleNamespace(
            conversation=AsyncMock(return_value=conv)
        ),
    )


@pytest.mark.asyncio
async def test_record_fallback_adopts_the_parked_peer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No handles, a matchable record: the peer is adopted from the record.

    The adopted entry carries the shape the live resume drives on — no
    handle, the rebuilt agent, the peer's pending calls and its stored
    conversation — so the answer resumes the peer instead of re-executing
    the delegation.
    """
    _no_handles(monkeypatch)
    _peer_records(monkeypatch, [_PEER_RECORD])
    agent = object()
    _factory(monkeypatch, agent)
    conv = SimpleNamespace(messages=["m1"])
    _store(monkeypatch, conv)

    adopted = await live_run._adopt_deferred_peers(
        _run(),
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=_PARENT_PENDING,
    )

    assert list(adopted) == ["d1"]
    entry = adopted["d1"]
    assert entry["handle"] is None
    # With no handle to read it from, the entry carries the peer's own
    # session id: that is what lets an answer arriving at the peer's
    # session find the run holding it (see ``holder_of``).
    assert entry["conversation_id"] == _PEER_RECORD["conversation_id"]
    assert entry["agent"] is agent
    assert entry["pending"] == _PEER_RECORD["pending"]
    assert entry["conversation"] is conv
    assert entry["messages"] == ["m1"]


@pytest.mark.asyncio
async def test_unbuildable_peer_blocks_its_approval(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A record whose peer cannot be rebuilt blocks the delegation call.

    The block carries the reason and the ids a card may be answered
    under — the delegation id and the peer's own call ids — and the
    approval keyed by either is refused; a denial passes through, because
    it ends the call without running it.
    """
    _no_handles(monkeypatch)
    _peer_records(monkeypatch, [_PEER_RECORD])
    _factory(monkeypatch, ValueError("bad spec"))
    _store(monkeypatch, SimpleNamespace(messages=[]))

    run = _run()
    adopted = await live_run._adopt_deferred_peers(
        run,
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=_PARENT_PENDING,
    )

    assert adopted == {}
    blocked = run._blocked_delegations["d1"]
    assert "could not be rebuilt" in blocked["reason"]
    assert blocked["call_ids"] == frozenset({"d1", "pc1"})
    approval = {"kind": "approval", "approved": True}
    denial = {"kind": "approval", "approved": False, "reason": "no"}
    assert run.blocked_approval({"d1": approval}) == blocked["reason"]
    assert run.blocked_approval({"pc1": approval}) == blocked["reason"]
    assert run.blocked_approval({"d1": denial}) is None
    # A question's result is not a decision either.
    assert (
        run.blocked_approval({"d1": {"kind": "answer", "result": "x"}}) is None
    )


@pytest.mark.asyncio
async def test_missing_record_with_children_blocks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A spawned peer whose record cannot be read blocks the call.

    The session spawned a peer, so the park is not a delegation gate from
    before the peer existed: the missing record is a failure, and the
    approval is refused rather than re-executing the delegation.
    """
    _no_handles(monkeypatch)
    _peer_records(monkeypatch, [])
    _children(
        monkeypatch, [dict(_PEER_RECORD, run_id="r2", parent_run_id="r1")]
    )

    run = _run()
    adopted = await live_run._adopt_deferred_peers(
        run,
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=_PARENT_PENDING,
    )

    assert adopted == {}
    blocked = run._blocked_delegations["d1"]
    assert "missing or unmatchable" in blocked["reason"]
    assert blocked["call_ids"] == frozenset({"d1"})


@pytest.mark.asyncio
async def test_gate_park_before_peer_exists_stays_answerable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No child run at all: the gate park is on the delegation itself.

    Approving it legitimately runs the delegation, so the call is left on
    the parent's pending and nothing is blocked.
    """
    _no_handles(monkeypatch)
    _peer_records(monkeypatch, [])
    _children(monkeypatch, [])

    run = _run()
    adopted = await live_run._adopt_deferred_peers(
        run,
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=_PARENT_PENDING,
    )

    assert adopted == {}
    assert run._blocked_delegations == {}


@pytest.mark.asyncio
async def test_park_without_delegations_is_untouched() -> None:
    """A park on the parent's own calls adopts nothing and blocks nothing."""
    pending = {
        "c1": {"tool_name": "write_file", "args": {}, "kind": "approval"}
    }
    adopted = await live_run._adopt_deferred_peers(
        _run(),
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=pending,
    )
    assert adopted == {}


def test_a_team_member_is_rebuilt_as_a_berg_peer() -> None:
    """A member compiled by a foreign factory is stored as berg's peer.

    pydantic_deep's team toolset compiles members with its own factory.
    The registry berg hands that toolset rebuilds such a config through
    berg's peer factory, so the member runs with berg's capabilities; a
    config already compiled by berg's factory is left alone.
    """
    peer = object()
    registry = subagents.BergCoordinationRegistry(
        session_id="s1__berg-agents",
        root_dir="/tmp/berg-test",
        factory=lambda config: peer,
    )
    registry.register(
        {
            "name": "member",
            "description": "a team member",
            "agent_factory": lambda c: object()},
        object(),
    )
    assert registry.get("member") is peer

    own = object()
    registry.register(
        {
            "name": "other",
            "description": "a berg peer",
            "agent_factory": subagents.peer_factory("s1__berg-agents")},
        own,
    )
    assert registry.get("other") is own


# A team assignment parks the delegation itself before any member runs:
# the gate paused ``assign_task``, so the members' records do not exist yet.
_TEAM_PENDING: dict[str, dict[str, Any]] = {
    "d1": {
        "tool_name": "assign_task",
        "args": {"member_name": "readers", "task_description": "read files"},
        "kind": "approval"}
}


@pytest.mark.asyncio
async def test_a_finished_peer_is_delivered_not_re_executed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A peer that already answered delivers its output instead of a card.

    Approving the delegation call would run the peer a second time; the
    recorded final text is the delegation's result, so it is staged as a
    delivery exactly as the durable path predelivers it.
    """
    _no_handles(monkeypatch)
    _peer_records(
        monkeypatch,
        [
            dict(
                _PEER_RECORD, pending={}, finished=True, final_text="the answer"
            )
        ],
    )

    run = _run()
    adopted = await live_run._adopt_deferred_peers(
        run,
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=_PARENT_PENDING,
    )

    assert adopted == {}
    assert run._predelivered["d1"].return_value == "the answer"


@pytest.mark.asyncio
async def test_an_unrelated_child_does_not_block_a_team_gate_park(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A peer from an earlier turn is not evidence about this call.

    The session already delegated to ``general`` in a previous turn, and
    the team assignment for ``readers`` is now parked at the gate before
    its member ever ran. Scoping the lineage check to the call's own peer
    keeps the approval runnable; treating any child as evidence refused
    it with "missing or unmatchable" forever.
    """
    _no_handles(monkeypatch)
    _peer_records(
        monkeypatch,
        [
            dict(
                _PEER_RECORD,
                conversation_id="old__berg-agents",
                agent_name="general",
                pending={},
                finished=True,
            )
        ],
    )
    _children(
        monkeypatch,
        [
            {
                "conversation_id": "old__berg-agents",
                "agent_name": "general",
                "run_id": "r0",
                "parent_run_id": "r-prev"}
        ],
    )

    run = _run()
    adopted = await live_run._adopt_deferred_peers(
        run,
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=_TEAM_PENDING,
    )

    assert adopted == {}
    assert run._blocked_delegations == {}


@pytest.mark.asyncio
async def test_a_child_of_the_named_peer_still_blocks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A child named like the call's peer keeps the refusal.

    The team member ``readers`` did run, so its missing record is a
    failure rather than a gate park: approving would re-execute the
    assignment.
    """
    _no_handles(monkeypatch)
    _peer_records(monkeypatch, [])
    _children(
        monkeypatch,
        [
            {
                "conversation_id": "member__berg-agents",
                "agent_name": "readers",
                "run_id": "r2",
                "parent_run_id": "r1"}
        ],
    )

    run = _run()
    adopted = await live_run._adopt_deferred_peers(
        run,
        agent=None,
        result=SimpleNamespace(run_id="r1"),
        parent_pending=_TEAM_PENDING,
    )

    assert adopted == {}
    assert "missing or unmatchable" in run._blocked_delegations["d1"]["reason"]
