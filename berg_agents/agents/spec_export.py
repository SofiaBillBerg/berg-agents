"""Export a berg agent as a pydantic-ai ``AgentSpec``.

A user-installed agent and a built-in one are the same thing, so an agent's
description should be a FILE the user can read, edit and version - not Python
only the package author can edit. ``AgentSpec`` is the library's format for
that, and it is one-directional: dict -> spec -> agent. There is no
``Agent.to_spec()``, so an export cannot read a built agent back out; it
reads the description berg already holds - the registry card and, for a
built-in, its :class:`~berg_agents.agents.build.AgentProfile`.

Three forms a capability takes in a spec (documented): ``'Name'`` for no
arguments, ``{'Name': value}`` for one positional, ``{'Name': {kwargs}}``
for keywords. Only capabilities whose CLASS is the library's own can be
declared - the rest take callables or toolset objects and live in Python.

So the export is deliberately partial, and says so. ``from_spec`` MERGES its
capabilities after the spec's, which is what makes a partial spec safe: berg's
Python-only capabilities ride as keyword arguments, so a spec file is a
STARTING POINT for a user's own agent, not a snapshot of a built-in. That is
what :func:`exportable` reports, rather than pretending a round-trip would
reproduce the agent.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from berg_agents.agents import build as build_module

#: profile flag -> the capability berg's assembly constructs, and whether a
#: spec can declare it.
#:
#: A spec CAN declare a capability when berg constructs it with the LIBRARY's
#: own class - which is now all of them. ``capabilities/stable_toolsets.py``
#: (the ``Stable*`` subclasses that existed to survive the durable engine's
# per-run toolset re-collection) is DELETED: the engine is out of the app,
#: the library's classes load fine without it, and those subclasses were the
#: only thing standing between berg and a spec-declarable capability set.
#:
#: Declarable still means something narrow: a spec that declares one of these
#: must turn the matching profile flag OFF, or ``from_spec`` merges the
#: library's instance after the spec's and berg adds a second one. The
#: capability arrives EITHER from the file OR from berg - never both, which is
#: the whole point of making it configurable at all.
_FLAG_CAPABILITIES: dict[str, tuple[str, bool]] = {
    "web_tools": ("WebSearch", True),
    "skills": ("Skills", False),
    "ask_user": ("AskUser", True),
    "runaway_guard": ("RunawayGuard", False),
    "wall_clock_guard": ("WallClockGuard", False),
    "tool_search": ("ToolSearch", False),
    "delegation": ("SubAgents", False),
    "capability_authoring": ("CapabilityCreation", True),
    "reinject_prompt": ("ReinjectSystemPrompt", True),
    "model_retries": ("RetryOnModelErrors", True),
    "mcp_toolsets": ("MCP", True),
    "context_capabilities": ("CompactOnRequest", True)}

#: Flags whose capability is berg's workspace toolset - not a spec capability
#: at all, because its argument is a toolset object.
_WORKSPACE_FLAGS = (
    "workspace_tools",
    "share_context_tools",
    "plugin_tools_as_tools",
)


def profile_for(agent: str) -> Any | None:
    """An agent's profile, when it is a built-in with one.

    :param agent: Roster name.
    :return: The ``AgentProfile``, or None for a user-installed spec agent,
        which carries no profile - its description IS its spec.
    """
    for profile in (
        build_module._GENERAL,
        build_module._PLANNER,
        build_module._GUARDIAN,
        build_module._IMPLEMENTATION,
        build_module._ORCHESTRATOR,
    ):
        if profile.name == agent:
            return profile
    return None


def _capability_names(agent: str) -> tuple[list[str], list[str]]:
    """What a spec for this agent can declare, and what rides as kwargs.

    :param agent: Roster name.
    :return: ``(declarable, as_kwargs)`` capability names.
    """
    profile = profile_for(agent)
    if profile is None:
        # A user-installed agent's spec IS its description - nothing to add.
        return [], []
    declarable: list[str] = []
    as_kwargs: list[str] = []
    for flag, (name, is_library) in _FLAG_CAPABILITIES.items():
        if not getattr(profile, flag, False):
            continue
        (declarable if is_library else as_kwargs).append(name)
    for flag in _WORKSPACE_FLAGS:
        if getattr(profile, flag, False):
            # Named honestly: a workspace toolset cannot travel in a spec.
            as_kwargs.append(f"{flag}=true")
    return sorted(declarable), sorted(as_kwargs)


def spec_dict(agent: str) -> dict[str, Any]:
    """One agent as an ``AgentSpec`` dictionary.

    An empty ``instructions`` is TRUTHFUL, not a gap: the generalist's prompt
    comes from ``settings.system_prompt`` (configuration), not from a profile,
    so there is nothing to put in a file. Which means an exported spec is a
    starting point for a user's own agent - the user writes the instructions
    they want, and berg's assembly no longer supplies the configured base for
    an agent whose instructions the spec now owns.

    :param agent: Roster name - a built-in or a user-installed agent's.
    :return: The dict to hand ``AgentSpec.from_dict`` / ``to_file``.
    """
    from berg_agents.core.harness import shared_harness

    card = shared_harness().get_agent(agent)
    info = card.get_info()
    profile = profile_for(agent)
    declarable, _ = _capability_names(agent)
    return {
        "name": str(info.get("name") or agent),
        "description": str(info.get("description") or ""),
        # Empty means "the configured default", the same meaning an absent
        # model id carries in build_agent - so a spec authored by hand
        # resolves exactly as a build with no model_id does.
        "model": "",
        "instructions": (profile.instructions if profile else None) or "",
        # The plain-name form: no arguments, which is all a declaration
        # carries here - an argumentful capability belongs in kwargs anyway.
        "capabilities": declarable}


def exportable(agent: str) -> dict[str, Any]:
    """What exporting one agent WOULD and would NOT carry in the file.

    :param agent: Roster name.
    :return: ``{"spec", "declarable", "as_kwargs"}`` - the spec dict, the
        capability names the file declares, and the ones berg's assembly adds
        as keyword arguments (merged AFTER the spec's, per the library).
    """
    declarable, as_kwargs = _capability_names(agent)
    return {
        "spec": spec_dict(agent),
        "declarable": declarable,
        "as_kwargs": as_kwargs}


def write_spec(agent: str, path: Path | str) -> Path:
    """Write a spec file, and the JSON schema beside it, for one agent.

    The schema is what gives a YAML editor autocompletion, so it is always
    written beside the spec unless the caller passes ``schema_path=None``.

    :param agent: Roster name.
    :param path: Where to write the spec.
    :return: The path written, so a caller can report it.
    """
    from pydantic_ai import AgentSpec

    target = Path(path)
    spec = AgentSpec.from_dict(spec_dict(agent))
    spec.to_file(target)
    return target
