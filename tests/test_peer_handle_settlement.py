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

"""A park answered from the peer's own session must settle the delegation.

Answering a peer's card from the peer's session resumes it in a
standalone run, outside the delegation that owns it. The parent's task
handle is the only place that delegation's status lives, so the run has
to write the outcome back: otherwise the handle stays ``DEFERRED`` with
the answered calls forever, the runs panel keeps showing a card nothing
can answer, and ``check_task``/``wait_tasks`` cannot report the member's
result.

The internals are reached through their modules rather than imported:
they are private because they are berg's internals, and a test that
guards an internal is entitled to read it.
"""

from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from pydantic_ai.messages import DeferredToolRequests, ToolCallPart
from subagents_pydantic_ai.types import TaskStatus

from berg_agents.coordination import subagents
from berg_agents.ui import live_run
from berg_agents.ui.live_run import LiveRun


_PEER = "peer1__berg-agents"


def _parked_call(call_id: str = "pc1") -> ToolCallPart:
    """One gated call a peer is suspended on."""
    return ToolCallPart(
        tool_name="write_file",
        args={"path": "probe.txt", "content": "x"},
        tool_call_id=call_id,
    )


def _handle(**overrides: Any) -> Any:
    """A suspended task handle, as the parent's task manager holds it."""
    values: dict[str, Any] = {
        "task_id": "t1",
        "subagent_name": "code_reader",
        "description": "read the files",
        "status": TaskStatus.DEFERRED,
        "conversation_id": None,
        "chat_trace_id": _PEER,
        "deferred_requests": DeferredToolRequests(approvals=[_parked_call()]),
        "parent_run_id": "run-1",
        "result": None,
        "error": None,
        "exception": None}
    values.update(overrides)
    return SimpleNamespace(**values)


@pytest.fixture
def clean_managers() -> Iterator[None]:
    """Keep the process-wide manager registry clean across tests."""
    before = dict(subagents._managers)
    yield
    subagents._managers.clear()
    subagents._managers.update(before)


def test_settling_a_handle_carries_the_result_and_ends_its_run_scope() -> None:
    """A settled handle is a readable result, not a run-owned park.

    ``DEFERRED`` is terminal in the library, so its own finish path is
    spent; the host writes the outcome. ``parent_run_id`` goes with it:
    the run-scoped lookup hides a handle from every later run, and the
    parent's next turn is exactly who must read the member's result.
    """
    handle = _handle()

    subagents.settle_peer_handle(handle, result="the member's answer")

    assert handle.deferred_requests is None
    assert handle.status is TaskStatus.COMPLETED
    assert handle.result == "the member's answer"
    assert handle.parent_run_id is None


def test_settling_a_handle_with_an_error_reads_as_failed() -> None:
    """A resume that failed settles as FAILED, with the error kept."""
    handle = _handle()
    exc = ValueError("bad resume")

    subagents.settle_peer_handle(
        handle, error="the resume failed", exception=exc
    )

    assert handle.deferred_requests is None
    assert handle.status is TaskStatus.FAILED
    assert handle.error == "the resume failed"
    assert handle.exception is exc
    assert handle.parent_run_id is None


def test_a_standalone_peer_resume_settles_its_delegations_handle() -> None:
    """The run that resumes a peer session writes its answer to the handle."""
    handle = _handle()
    run = LiveRun(_PEER)
    run.peer_handle = handle

    run._record_peer_outcome(SimpleNamespace(output="the member's answer"))

    assert handle.status is TaskStatus.COMPLETED
    assert handle.result == "the member's answer"
    assert handle.deferred_requests is None


def test_a_re_parked_peer_keeps_its_handle_deferred_on_the_new_calls() -> None:
    """A second gated call keeps the handle deferred, carrying the new call."""
    first = DeferredToolRequests(approvals=[_parked_call("pc1")])
    handle = _handle(deferred_requests=first)
    run = LiveRun(_PEER)
    run.peer_handle = handle
    second = DeferredToolRequests(approvals=[_parked_call("pc2")])

    run._record_peer_outcome(SimpleNamespace(output=second))

    assert handle.deferred_requests is second
    assert handle.status is TaskStatus.DEFERRED
    assert handle.parent_run_id == "run-1"


def test_a_failed_peer_resume_marks_its_handle_failed() -> None:
    """The failure a standalone resume reached is recorded on the handle."""
    handle = _handle()
    run = LiveRun(_PEER)
    run.peer_handle = handle
    run.detail = "the model went away"
    exc = RuntimeError("boom")

    run._record_peer_failure(exc)

    assert handle.status is TaskStatus.FAILED
    assert handle.error == "the model went away"
    assert handle.exception is exc
    assert handle.deferred_requests is None


def test_the_delegations_parked_handle_is_found_by_the_peers_session(
    clean_managers: None,
) -> None:
    """The settlement lookup finds the suspended handle of the peer's run.

    A settled handle has nothing left to settle, and an unknown session
    holds nothing.
    """
    handle = _handle()
    subagents._managers["parent1"] = SimpleNamespace(
        task_manager=SimpleNamespace(handles={"t1": handle}, tasks={})
    )

    assert subagents.parked_delegation_handle(_PEER) is handle

    subagents.settle_peer_handle(handle, result="done")

    assert subagents.parked_delegation_handle(_PEER) is None
    assert subagents.parked_delegation_handle("") is None


@pytest.mark.asyncio
async def test_answering_a_peer_session_resumes_it_with_its_delegations_handle(
    monkeypatch: pytest.MonkeyPatch, clean_managers: None
) -> None:
    """The standalone peer run is handed the handle it must settle.

    This is the wiring of the bug: the answer arrives at the peer's own
    session, no parent run holds the park, so ``_resume_peer_session``
    builds the run. Without the handle on it, nothing would ever move the
    delegation's status off ``DEFERRED``.
    """
    from berg_agents.ui.route_handlers import chat as chat_module

    handle = _handle()
    subagents._managers["parent1"] = SimpleNamespace(
        task_manager=SimpleNamespace(handles={"t1": handle}, tasks={})
    )
    store = SimpleNamespace(
        record_view=AsyncMock(
            return_value={"metadata": {"spec": {"name": "code_reader"}}}
        )
    )
    monkeypatch.setattr(
        subagents, "berg_agent_factory", lambda *a, **k: object()
    )
    monkeypatch.setattr(chat_module, "_turn_deps", AsyncMock(return_value=None))
    staged: dict[str, Any] = {}

    def _stage(run: Any, **kwargs: Any) -> bool:
        staged["run"] = run
        return True

    monkeypatch.setattr(LiveRun, "resume_from_park", _stage)
    monkeypatch.setattr(chat_module, "register_live_run", lambda run: run)

    parked = DeferredToolRequests(approvals=[_parked_call("pc1")])
    sessions: Any = SimpleNamespace()
    outcome = await chat_module._resume_peer_session(
        sessions,
        store,
        object(),
        parked,
        _PEER,
        "/tmp/berg-test",
        "",
        {"pc1": {"kind": "approval", "approved": True}},
        live_run.pending_calls,
    )

    assert outcome is not None
    run, detail = outcome
    assert detail is None
    assert run is staged["run"]
    assert run.peer_handle is handle


def test_a_settled_handle_is_no_longer_a_parked_peer(
    clean_managers: None,
) -> None:
    """No card is adopted from a member that already finished.

    The parent's park reads its peers from the handles; a settled handle
    must stop being one, or the next park would offer a card whose answer
    can only re-park work that is done.
    """
    handle = _handle()
    subagents._managers["parent1"] = SimpleNamespace(
        task_manager=SimpleNamespace(handles={"t1": handle}, tasks={})
    )

    assert live_run._deferred_peer_handles("parent1", None) == [handle]

    subagents.settle_peer_handle(handle, result="the member's answer")

    assert live_run._deferred_peer_handles("parent1", None) == []


@pytest.mark.asyncio
async def test_the_runs_tree_reads_a_settled_member_as_finished(
    monkeypatch: pytest.MonkeyPatch, clean_managers: None
) -> None:
    """A finished member shows completed with no card, never ``deferred``.

    The runs tree reads status and pending straight off the handle, so
    a handle left ``DEFERRED`` after its member finished is exactly the
    stale card the user saw.
    """
    from berg_agents.durable_management import step_store as step_module
    from berg_agents.ui.route_handlers import sessions as sessions_module

    handle = _handle()
    subagents._managers["parent1"] = SimpleNamespace(
        task_manager=SimpleNamespace(handles={"t1": handle}, tasks={})
    )
    monkeypatch.setattr(
        step_module,
        "step_store",
        lambda: SimpleNamespace(list_runs=AsyncMock(return_value=[])),
    )
    monkeypatch.setattr(
        sessions_module,
        "_durable_peer_pending",
        AsyncMock(return_value=({}, None)),
    )
    monkeypatch.setattr(sessions_module, "_own_pending", lambda *a: [])

    tree = await sessions_module._session_runs(SimpleNamespace(), "parent1")

    assert tree["runs"][0]["status"] == "deferred"
    assert tree["runs"][0]["pending"]

    subagents.settle_peer_handle(handle, result="the member's answer")

    tree = await sessions_module._session_runs(SimpleNamespace(), "parent1")

    assert tree["runs"][0]["status"] == "completed"
    assert tree["runs"][0]["pending"] == []
    assert tree["pending"] == []
