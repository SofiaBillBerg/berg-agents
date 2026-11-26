"""The retired Vercel-Workflow host's readable past.

What remains is the OLD run records: frozen history under
``.berg-agents/workflow-data``, the specialist sessions list, and the two
readers the retiring in-process doors still use. Every live surface is on
the durable pgtask host (``pgtask_routes``); nothing here starts, parks,
answers or steers a turn.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _decode_payload(raw: Any) -> Any:
    """Decode a stored payload with the runtime's own decoder.

    The runtime stores inputs, outputs and step results as format-prefixed,
    **compressed** payloads, and ``serialization.hydrate`` is its own decoder
    for them — so berg reads through it rather than parsing bytes by hand.
    The value also arrives JSON-wrapped as ``{"__type": "Uint8Array",
    "data": ...}`` when it comes from the event log, which is unwrapped first.

    :param raw: The stored value, in either shape.
    :return: The decoded value, or ``None`` when it cannot be read.
    """
    import base64

    if isinstance(raw, dict) and raw.get("__type") == "Uint8Array":
        try:
            raw = base64.urlsafe_b64decode(str(raw.get("data", "")) + "===")
        except Exception:  # ruff: ignore[blind-except] - unreadable stays None
            return None
    if not isinstance(raw, (bytes, bytearray)) or not raw:
        return None
    try:
        # The runtime owns this format; berg decodes through it rather than
        # re-implementing its compression and framing.
        from vercel.workflow._internal import serialization  # ruff: ignore[import-private-name]

        return serialization.hydrate(bytes(raw), what="a stored run payload")
    except Exception:  # ruff: ignore[blind-except] - an unreadable payload is not parked
        return None


def _workflow_data_dir() -> Any:
    """The retired host's data directory, via its registry helper."""
    from berg_agents.workflow.registry import _workflow_data_dir as _dir

    return _dir()


def _run_record(run_id: str) -> dict[str, Any] | None:
    """One run's stored record, read straight from its own file."""
    path = _workflow_data_dir() / Path("runs") / f"{run_id}.json"
    if not path.is_file():
        return None
    try:
        record = _load_json(path)
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def _load_json(path: Path) -> Any:
    """One JSON file, or the reason it could not be read."""
    import json

    return json.loads(path.read_text(encoding="utf-8"))


def _turn_token(run_id: str) -> str | None:
    """The turn's token for a run, from the run's own stored input.

    :param run_id: Any run belonging to the turn.
    :return: The token, or ``None`` when the record cannot be read.
    """
    started = _decode_payload((_run_record(run_id) or {}).get("input"))
    if isinstance(started, list) and started and isinstance(started[0], dict):
        started = started[0]
    if isinstance(started, dict):
        token = started.get("token")
        if isinstance(token, str) and token:
            return token
    return None


def _specialist_sessions() -> list[dict[str, Any]]:
    """Every specialist run berg has a record of, newest first.

    A specialist is a full-scale agent with its own run, so it is a
    session that must be findable the way any launched subagent is: by
    name, by what it was asked to do, and by how it is doing — not only
    through the link in the conversation that launched it.

    :return: One entry per specialist run: its id, agent, status, age,
        and the task it was given.
    """
    runs_dir = _workflow_data_dir() / Path("runs")
    sessions: list[dict[str, Any]] = []
    for record_path in runs_dir.glob("*.json"):
        record = _run_record(record_path.stem)
        if record is None:
            continue
        started = _decode_payload(record.get("input"))
        if (
            isinstance(started, list)
            and started
            and isinstance(started[0], dict)
        ):
            started = started[0]
        if not isinstance(started, dict):
            continue
        agent = str(started.get("active_agent") or "").strip()
        if not agent:
            continue
        sessions.append({
            "runId": record_path.stem,
            "agent": agent,
            "status": str(record.get("status") or ""),
            "createdAt": record.get("createdAt"),
            "task": str(started.get("prompt") or "")[:200]})
    sessions.sort(key=lambda entry: str(entry["createdAt"] or ""), reverse=True)
    return sessions[:50]


def _parked_pass(run_id: str) -> dict[str, Any] | None:
    """What the run parked on, and the context to resume it with.

    The durable record holds all of it: the step's own outcome (which carries
    the pending calls) sits in the run's event log, and the run's inputs sit
    on the run itself. Reading both through the runtime's own files is what
    makes the answer key durable — the run id resolves it, wherever the
    process is.

    :param run_id: The run that parked on the gate.
    :return: The pending calls plus the context to resume with, or ``None``
        when that run holds no parked gate.
    """
    events_dir = _workflow_data_dir() / Path("events") / run_id
    if not events_dir.is_dir():
        return None

    # The LATEST pass outcome decides: a turn is one run looping on its gate
    # hook, so an earlier pass's answered gate must not read as still parked.
    latest: dict[str, Any] | None = None
    for path in sorted(events_dir.glob("*.json")):
        try:
            event = _load_json(path)
        except (OSError, ValueError):
            continue
        if event.get("eventType") != "step_completed":
            continue
        outcome = _decode_payload((event.get("eventData") or {}).get("result"))
        # Only pass outcomes carry ``pending``; steps like closing the stream
        # return None, and the steer read returns a list.
        if not isinstance(outcome, dict) or "pending" not in outcome:
            continue
        latest = outcome
    if latest is None:
        return None
    pending = [
        call for call in (latest.get("pending") or []) if isinstance(call, dict)
    ]
    # The pass's own history rides with the outcome: the next pass of the
    # loop continues this turn with what this pass saw.
    history = latest.get("history")
    history = history if isinstance(history, list) else []
    if not pending:
        return None

    run_record = _run_record(run_id)
    started = _decode_payload((run_record or {}).get("input"))
    # The stored input is the workflow's own keyword arguments, as a mapping —
    # the runtime encodes them by name, not by position.
    if isinstance(started, list) and started and isinstance(started[0], dict):
        started = started[0]
    if not isinstance(started, dict):
        return None
    return {"pending": pending, "history": history, **started}


def register_workflow_diagnostics(router: Any) -> None:
    """The retired host's read-only history surface, until the pgtask-backed
    specialist list replaces it.

    :param router: Router to attach endpoints to.
    """
    from fastapi.responses import JSONResponse

    @router.get("/api/specialists")
    def list_specialist_sessions() -> Any:
        """The specialist sessions, newest first."""
        return JSONResponse(_specialist_sessions())
