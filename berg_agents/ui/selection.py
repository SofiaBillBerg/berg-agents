"""The chat surface's agent and model selection, persisted.

A picker's answer used to live on the session manager's attributes: process
memory. Every backend restart — and every dev reload — therefore reset the
user's agent and model to the config defaults, which read as the app
forgetting the choice. This is the one place the selection is stored, as a
JSON file beside berg's own project state, written on every change and read
at startup: the same ownership as the durable steer store, for the same
reason — a choice the user made must outlive the process that holds it.

The shape is a MAP of agent id to model id, not one pair. Every agent is a
row: the default chat agent is one row, and the planner, the implementer,
the orchestrator and any agent the user installs are the others. One agent
calls another during a session, so the user needs to say which model each
of them runs on — which is what a single global picker could never express.

An ABSENT agent means the tier default from configuration. An empty value
is never stored, so "no choice" is the absence of a row rather than a row
holding a blank; that is what lets a call tell "explicitly set to X" from
"not chosen yet".

Where it lives: the project's own folder
(``~/.berg-agents/projects/<project-id>/selection.json``), so every checkout
of that project reads one file. The global config dir
(``~/.berg-agents/selection.json``) is the fallback for a choice made
before any project was resolved. The path declarations live in
:mod:`berg_agents.config.paths` with every other one.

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

from berg_agents.agent_utilities.agent_card import DEFAULT_AGENT


def _project_selection_path(root_dir: str | Path | None) -> Path | None:
    """This project's selection file, or None when no project resolved.

    :param root_dir: Workspace root; None falls back to the CWD.
    :return: The project's selection path, or None when the project could
        not be resolved.
    """
    try:
        from berg_agents.config.paths import selection_path
        from berg_agents.durable_management.projects import (
            project_id_for,
            project_name,
        )

        return selection_path(project_id_for(project_name(root_dir)))
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - no project, no path
        return None


def _selection_paths(root_dir: str | Path | None = None) -> list[Path]:
    """Every selection file to read, project first.

    :param root_dir: Workspace root; None falls back to the CWD.
    :return: Paths in precedence order; the project's own first, the
        global fallback last.
    """
    from berg_agents.config.paths import global_selection_path

    paths: list[Path] = []
    project_path = _project_selection_path(root_dir)
    if project_path is not None:
        paths.append(project_path)
    global_path = global_selection_path()
    if global_path not in paths:
        paths.append(global_path)
    return paths


def _write_path(root_dir: str | Path | None = None) -> Path:
    """Where a choice is written: the project's file, else the global one.

    :param root_dir: Workspace root; None falls back to the CWD.
    :return: The path to write to.
    """
    return _project_selection_path(root_dir) or _selection_paths(root_dir)[-1]


def _coerce_map(raw: Any) -> dict[str, str]:
    """A parsed selection file as the agent->model map.

    Only agent keys with a non-empty model are kept: an empty value means
    "not chosen", which is the absence of a row, so storing one would make
    a cleared choice indistinguishable from an unpicked agent.

    :param raw: The parsed JSON, any shape.
    :return: Agent id to model id, empty when the file holds none.
    """
    agents = raw.get("agents") if isinstance(raw, dict) else None
    if not isinstance(agents, dict):
        return {}
    out: dict[str, str] = {}
    for agent, model in agents.items():
        name = str(agent).strip()
        value = str(model).strip() if isinstance(model, str) else ""
        # The chat agent is the session's brain, and its key is the one
        # name that must never be dropped: a file that somehow lost it
        # would reset the app to the configured default on every restart.
        if name and (value or name == DEFAULT_AGENT):
            out[name] = value
    return out


def read_selection(root_dir: str | Path | None = None) -> dict[str, str]:
    """The last agent->model choices the user made.

    :param root_dir: Workspace root the choice belongs to; None falls
        back to the CWD.
    :return: Agent id to model id. An absent agent means the tier default;
        a missing or broken file reads as no selection, so chat falls back
        to configuration.
    """
    for path in _selection_paths(root_dir):
        chosen, _active = _read_file(path)
        if chosen:
            return chosen
    return {}


def _read_file(path: Path) -> tuple[dict[str, str], str | None]:
    """One selection file as ``(agents, active_agent)``.

    Both halves are read together because both are written together: a
    writer that read only one would rebuild the file without the other.

    :param path: The file to read.
    :return: The agent->model map and the active agent, either empty
        when the file holds none of them.
    """
    if not path.is_file():
        return {}, None
    try:
        raw: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, None
    if not isinstance(raw, dict):
        return {}, None
    agent = raw.get("active_agent")
    active = str(agent).strip() if isinstance(agent, str) else None
    return _coerce_map(raw), (active or None)


def read_active_agent(root_dir: str | Path | None = None) -> str | None:
    """The agent the chat surface last ran as, or None for the default.

    Stored BESIDE the map rather than inside it: which agent a
    conversation runs as and which model each agent runs on are two
    different choices that change for different reasons, so they keep
    their own keys. Mixing them would let a model edit change the live
    agent by accident.

    :param root_dir: Workspace root; None falls back to the CWD.
    :return: The agent id, or None when the default chat agent applies.
    """
    for path in _selection_paths(root_dir):
        _agents, active = _read_file(path)
        if active:
            return active
    return None


def _write_file(
    path: Path, *, agents: dict[str, str], active_agent: str | None
) -> None:
    """Write both halves of the choice in one atomic replace.

    The two keys are written by the SAME writer on purpose: they are one
    choice stored in two keys, so a writer that rebuilt the file from
    one half alone dropped the other. A crash mid-write must never leave
    half a choice.

    :param path: The file to write.
    :param agents: The agent->model map to store.
    :param active_agent: The agent the surface runs as, or None.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"agents": agents, "active_agent": active_agent}
    handle, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(payload, file)
        Path(tmp).replace(path)
    finally:
        if Path(tmp).exists():
            Path(tmp).unlink(missing_ok=True)


def _merge_from_disk(
    root_dir: str | Path | None, agents: dict[str, str] | None
) -> tuple[dict[str, str], str | None]:
    """The stored choice with ``agents`` merged into it.

    Both halves are read from the file that will be written, so a value
    inherited from the global fallback is carried into the project file
    rather than silently read from one place and written to another.

    :param root_dir: Workspace root the choice belongs to.
    :param agents: Rows to merge; an empty value clears that row.
    :return: The merged map and the stored active agent.
    """
    path = _write_path(root_dir)
    current, active = _read_file(path)
    merged = dict(current)
    for agent, model in (agents or {}).items():
        name = str(agent).strip()
        if not name:
            continue
        value = str(model).strip()
        if value:
            merged[name] = value
        else:
            merged.pop(name, None)
    return merged, active


def write_active_agent(
    agent: str | None, *, root_dir: str | Path | None = None
) -> None:
    """Record which agent the chat surface runs as.

    :param agent: The agent id, or None for the default chat agent.
    :param root_dir: Workspace root; None falls back to the CWD.
    """
    agents, _active = _merge_from_disk(root_dir, None)
    _write_file(_write_path(root_dir), agents=agents, active_agent=agent)


def write_selection(
    *, agents: dict[str, str] | None = None, root_dir: str | Path | None = None
) -> None:
    """Record the user's choices; a half left out keeps its stored value.

    :param agents: The agent->model map to store. An empty VALUE clears
        that agent's row back to the tier default rather than pinning it
        to the empty string. Omitted entirely carries the stored map.
    :param root_dir: Workspace root the choice belongs to; None falls
        back to the CWD.
    """
    merged, active = _merge_from_disk(root_dir, agents)
    _write_file(_write_path(root_dir), agents=merged, active_agent=active)
