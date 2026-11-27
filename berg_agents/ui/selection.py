"""The chat surface's agent and model selection, persisted.

A picker's answer used to live on the session manager's attributes: process
memory. Every backend restart — and every dev reload — therefore reset the
user's agent and model to the config defaults, which read as the app
forgetting the choice. This is the one place the selection is stored, as a
JSON file beside berg's own config, written on every change and read at
startup: the same ownership as the durable steer store, for the same reason
— a choice the user made must outlive the process that holds it.

The selection is the user's LAST choice, not a session's identity: opening
a session runs whatever agent and model that session's durable record
names (see ``_adopt_session``), and this file is what a fresh chat starts
from.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Any

#: "Leave this half unchanged" — distinct from ``None``, which selects the
#: default agent or no model override.
_UNSET = object()


def _store_path() -> Path:
    """Where the selection lives, under berg's own config dir."""
    from berg_agents.config.paths import resolve_config_dir

    return resolve_config_dir(None) / "chat-selection.json"


def read_selection() -> dict[str, Any]:
    """The last agent and model the user picked.

    :return: ``{"agent": str|None, "model": str|None}``; a missing or broken
        file reads as no selection, so chat falls back to configuration.
    """
    path = _store_path()
    if not path.is_file():
        return {"agent": None, "model": None}
    try:
        raw: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"agent": None, "model": None}
    if not isinstance(raw, dict):
        return {"agent": None, "model": None}
    return {
        "agent": raw.get("agent")
        if isinstance(raw.get("agent"), str)
        else None,
        "model": raw.get("model")
        if isinstance(raw.get("model"), str)
        else None}


def write_selection(*, agent: Any = _UNSET, model: Any = _UNSET) -> None:
    """Record the user's choice; a half left out keeps its stored value.

    :param agent: The picked agent — ``None`` is the default chat agent,
        not "unchanged". Omit it to carry the stored one.
    :param model: The picked model. Omit it to carry the stored one.
    """
    current = read_selection()
    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "agent": current["agent"] if agent is _UNSET else agent,
        "model": current["model"] if model is _UNSET else model}
    # Atomic replace: a crash mid-write must never leave half a choice.
    handle, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(payload, file)
        Path(tmp).replace(path)
    finally:
        if Path(tmp).exists():
            Path(tmp).unlink(missing_ok=True)
