"""The orchestrator's seven operations, over the durable host.

The builds the orchestrator's tools and the HTTP routes on the same
functions: a specialist is started, watched, answered, steered and stopped
through one implementation, whether the caller is a tool inside the agent
or a peer over the wire.
"""

from __future__ import annotations

from typing import Any

from berg_agents.workflow.pgtask_host import enqueue_session, host_dsn
from pgtask import Client


async def list_specialists() -> list[str]:  # ruff: ignore[unused-async]
    """The specialists berg registers, so the orchestrator names real ones.

    :return: Registry names, from berg's own registry.
    """
    from berg_agents.core.harness import Harness

    return [
        str(info.get("name") or "")
        for info in Harness(enable_inference=False).get_agent_info()
        if str(info.get("name") or "")
    ]


async def start_specialist(
    agent: str, task: str, model_id: str | None = None
) -> dict[str, Any]:
    """Start a specialist's work as a durable session of its own.

    :param agent: Which specialist, by registry name.
    :param task: The complete job, in the user's words.
    :param model_id: Model override; the specialist's own default.
    :return: The run id, which is the only handle for everything after.
    """
    return {
        "run_id": await enqueue_session(
            agent=agent, prompt=task, model_id=model_id
        )
    }


async def specialist_state(run_id: str) -> dict[str, Any]:
    """What the specialist is doing, from its durable record.

    :param run_id: The specialist's run id.
    :return: State, status, the pending calls while parked, and the gate a
        decision must emit for.
    """
    from berg_agents.workflow.pgtask_routes import turn_state

    return await turn_state(run_id)


async def specialist_report(run_id: str) -> dict[str, Any]:
    """What the specialist said and did, from its durable record.

    :param run_id: The specialist's run id.
    :return: Its state, its own words (``said``) and the tool calls it made
        (``did``).
    """
    from berg_agents.workflow.pgtask_routes import _host_pool, turn_state
    from pydantic_ai.messages import TextPart, ToolCallPart
    from pydantic_ai_harness.step_persistence import PostgresStepStore

    store = PostgresStepStore(_host_pool())
    runs = await store.list_runs(conversation_id=run_id)
    report: dict[str, Any] = {"run_id": run_id}
    if runs:
        snapshot = await store.latest_snapshot(
            run_id=runs[-1].run_id, include_interrupted=True
        )
        messages = getattr(snapshot, "messages", []) or []
        report["said"] = "\n".join(
            part.content
            for message in messages
            for part in getattr(message, "parts", [])
            if isinstance(part, TextPart)
        ).strip()
        report["did"] = [
            {"tool_name": part.tool_name, "args": part.args}
            for message in messages
            for part in getattr(message, "parts", [])
            if isinstance(part, ToolCallPart)
        ]
    return {**report, **await turn_state(run_id)}


async def answer_specialist(
    run_id: str,
    *,
    approved: bool,
    reason: str | None = None,
    steer: str | None = None,
) -> dict[str, Any]:
    """Answer a specialist's gate, or withdraw the work with a denial.

    :param run_id: The specialist's run id.
    :param approved: Whether the user allowed the calls.
    :param reason: Why not, when denied — or what is being released.
    :param steer: A new instruction that supersedes the pending ones.
    :return: The run id, answered.
    """
    from berg_agents.workflow.pgtask_routes import answer_gate, turn_state

    state = await turn_state(run_id)
    if state["state"] == "waiting":
        await answer_gate(
            run_id,
            {
                "decision": "approved" if approved else "rejected",
                "reason": reason,
                "steer": steer,
                "occurrence": state["occurrence"]},
        )
    return {"run_id": run_id, "answered": approved}


async def steer_specialist(run_id: str, text: str) -> dict[str, Any]:
    """Send the user's instruction to a specialist.

    A parked specialist is answered, not steered: the instruction rides the
    decision. A working one stores it for its next pass.

    :param run_id: The specialist's run id.
    :param text: What the user wants instead.
    :return: Queued, with the state it was delivered into.
    """
    from berg_agents.workflow.pgtask_routes import answer_gate, turn_state
    from berg_agents.workflow.steering import append_steer

    state = await turn_state(run_id)
    if state["state"] == "waiting":
        await answer_gate(
            run_id,
            {
                "decision": "approved",
                "steer": text,
                "occurrence": state["occurrence"]},
        )
        return {"run_id": run_id, "queued": True, "state": "waiting"}
    append_steer(run_id, text)
    return {
        "run_id": run_id,
        "queued": True,
        "state": state["state"],
        "delivered": False}


async def stop_specialist(run_id: str, reason: str) -> dict[str, Any]:
    """Stop a specialist on its durable record.

    :param run_id: The specialist's run id.
    :param reason: Recorded with the stop.
    :return: Whether it was stopped, and how.
    """
    client = await Client.connect(host_dsn())
    try:
        await client.cancel(run_id)
    except Exception as exc:  # ruff: ignore[blind-except] - reported
        return {"stopped": False, "how": f"cancelled: {exc}"}
    return {"stopped": True, "how": "cancelled", "reason": reason}
