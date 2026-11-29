"""The gate contract: how a parked run and its decision meet.

One decision covers the batch of tool calls a pass parked, delivered as the
signal payload ``{"approved": bool, "reason": str | None, "steer": str |
None}``. The run fans it out over the parked call ids itself.

A steer travels as a denial's message, not a silent approval: approving
leaves the call to execute with the arguments the model committed, which a
local model keeps; a denial makes the model re-plan with the new
instruction.
"""

from __future__ import annotations

from typing import Any


class StaleAnswerError(Exception):
    """A request answered something that is no longer waiting for it.

    The chat client re-sends its body on every stream reconnect, so an
    answer can arrive for a gate that has already taken its decision —
    or a send can arrive with nothing in it. Both are the client racing
    a run that moved on, not errors: the routes answer 409 with
    ``stale: true`` and the client expires the card and stops.
    """


def pending_calls(deferred: Any) -> list[dict[str, Any]]:
    """The calls a pass parked, as plain dicts.

    :param deferred: The run's ``DeferredToolRequests`` output.
    :return: One ``{"tool_call_id", "tool_name", "args"}`` per parked call.
    """
    return [
        {
            "tool_call_id": call.tool_call_id,
            "tool_name": call.tool_name,
            "args": call.args_as_dict()}
        for call in deferred.approvals
    ]


def to_approval(answer: Any) -> Any:
    """One decision for one call id, in the shape pydantic-ai resumes with.

    :param answer: ``{"approved", "reason", "steer"}`` — a mapping in every
        shape this contract delivers; anything else denies.
    :return: ``ToolApproved``, or ``ToolDenied`` for a rejection or a steer.
    """
    from pydantic_ai.tools import ToolApproved, ToolDenied

    payload = answer if isinstance(answer, dict) else {}
    steer = str(payload.get("steer") or "").strip()
    if steer:
        return ToolDenied(
            message=(
                "The user changed the plan before this call ran. "
                f"{steer} Re-plan and call the tools again, using the new "
                "instruction instead of the arguments you had chosen."
            )
        )
    if payload.get("approved"):
        return ToolApproved()
    return ToolDenied(
        message=payload.get("reason") or "The user rejected this call."
    )


def approvals_for(deferred: Any, answer: Any) -> dict[str, Any]:
    """The answer fanned out over every parked call id.

    A per-call answer decides each call it names; any call it leaves out
    takes the batch's own decision, because a resume must answer them all.

    :param deferred: The run's ``DeferredToolRequests`` output.
    :param answer: The signal payload — a mapping in every shape this
        contract delivers; anything else is an empty decision.
    :return: ``{tool_call_id: approval}`` for ``DeferredToolResults``.
    """
    payload = answer if isinstance(answer, dict) else {}
    calls = payload.get("calls")
    if not calls:
        return {
            call["tool_call_id"]: to_approval(payload)
            for call in pending_calls(deferred)
        }
    return {
        call["tool_call_id"]: to_approval(
            calls.get(call["tool_call_id"], payload)
        )
        for call in pending_calls(deferred)
    }


def decision(
    *, approved: bool, reason: str | None = None, steer: str | None = None
) -> dict[str, Any]:
    """One decision on the batch a gate parked.

    :param approved: Whether the user allowed the calls.
    :param reason: Why not, when denied.
    :param steer: A new instruction that supersedes the parked calls.
    :return: The signal payload, exactly as ``to_approval`` reads it.
    """
    return {"approved": bool(approved), "reason": reason, "steer": steer}


def user_message(text: str) -> dict[str, Any]:
    """The user's next message, for a session parked on its input signal.

    :param text: What the user said.
    :return: The signal payload the session's next pass opens with.
    """
    return {"kind": "message", "text": text}


def user_done() -> dict[str, Any]:
    """The user closing the conversation.

    :return: The signal payload that ends the session's loop.
    """
    return {"kind": "done"}


def decisions(calls: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """One decision per parked call: what an answer per card carries.

    The chat surface answers one card at a time, and a batch may hold
    several calls. This keeps the per-call answers instead of collapsing
    them to one verdict.

    :param calls: ``{tool_call_id: {"approved": bool, "reason": str|None}}``.
    :return: The signal payload, per call.
    """
    return {
        "calls": {
            call_id: {
                "approved": bool(decision.get("approved")),
                "reason": decision.get("reason")}
            for call_id, decision in calls.items()
        }
    }


def turn_history(messages: Any) -> list[Any]:
    """A pass's messages as the next pass's history, minus the system turn.

    The agent puts its own instructions back on every call, and a history
    carrying one is rejected by berg's local endpoint.

    :param messages: The finished pass's messages.
    :return: The carry-forward history.
    """
    return [
        message
        for message in (messages or [])
        if getattr(message, "role", "") != "system"
    ]


def user_turn(text: str) -> Any:
    """One user message in the model-facing shape.

    :param text: What the user (or a steer) said.
    :return: The request as the agent's history carries it.
    """
    from pydantic_ai.messages import ModelRequest, UserPromptPart

    return ModelRequest(parts=[UserPromptPart(content=text)])
