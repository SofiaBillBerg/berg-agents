"""The approval contract: what a parked call waits for, and what answers it.

A turn pauses on a tool call that wants a decision. Only the user may
answer it — approve, reject, or edit the arguments. Nothing here answers
on the user's behalf: a signal that does not name every parked call is a
partial batch, and the run stays parked until the last card is answered.

This module owns the payload shapes and the one exception the routes
raise. It has no execution engine in it: the run that parks lives in the
process, and the decision travels the next request's body.
"""

from __future__ import annotations

from typing import Any


class StaleAnswerError(Exception):
    """A request answered something that is no longer waiting for it.

    The client re-sends its body on every stream reconnect, so an answer
    can race a run that moved on. The routes answer 409 ``stale``.
    """


def decisions(calls: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """One decision per parked call id, as the resume payload carries it.

    :param calls: ``{tool_call_id: {"approved": bool, "reason": str}}``.
    :return: ``{"calls": {...}}`` — the same ids, echoed for the reader.
    """
    return {"calls": dict(calls)}


def user_message(text: str) -> dict[str, Any]:
    """A plain user message delivered to a session waiting on input.

    :param text: The user's words.
    :return: The payload a parked-on-input run resumes with.
    """
    return {"kind": "message", "text": text}


def approved(reason: str | None = None) -> dict[str, Any]:
    """A single approved decision.

    :param reason: Recorded beside it; ``None`` for a plain approval.
    """
    return {"approved": True, "reason": reason}


def denied(reason: str | None = None) -> dict[str, Any]:
    """A single denied decision, carrying the user's reason.

    :param reason: What the model is told about why it was denied.
    """
    return {"approved": False, "reason": reason}


def described(answer: Any) -> str:
    """A one-line human description of a decision payload, for journals.

    :param answer: The payload.
    :return: What it decided, in words.
    """
    if not isinstance(answer, dict):
        return "no decision"
    calls = answer.get("calls")
    if isinstance(calls, dict):
        names: list[str] = []
        for call_id, decision in calls.items():
            state = "approved" if decision.get("approved") else "denied"
            names.append(f"{call_id}:{state}")
        return ", ".join(names) if names else "no calls"
    if answer.get("approved"):
        return "approved"
    return "denied"
