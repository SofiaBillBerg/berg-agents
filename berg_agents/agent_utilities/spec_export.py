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

import logging
from pathlib import Path
from typing import Any

from berg_agents.agents import build as build_module

logger = logging.getLogger(__name__)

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
    # berg's own web search is a LOCAL backend (web_backends.make_web_search),
    # so it works on every provider. The library's WebSearch uses the model's
    # NATIVE tool and raises UserError on models without it - so a spec that
    # declares WebSearch turns berg's working local search off for a native
    # tool that needs the Responses API, and every turn then fails with
    # "WebSearchTool is not supported with OpenAIChatModel". That is what the
    # export did to Sofia's spec; it does not do it again.
    "web_tools": ("WebSearch", False),
    # Skills and ToolSearch now ride in ``custom_capability_types`` at the
    # spec build (the documented mechanism, and the reason a YAML file can
    # name them). They were listed as kwarg-only, which is why an agent
    # that had skills exported them as "berg adds these" instead of
    # declaring them in the file.
    # Skills needs `directories`; a bare name in the file fails with
    # "from_spec() missing 1 required positional argument".
    "skills": ("Skills", False),
    "ask_user": ("AskUser", True),
    # RunawayGuard needs `limit`.
    "runaway_guard": ("RunawayGuard", False),
    # WallClockGuard needs `limit_seconds`.
    "wall_clock_guard": ("WallClockGuard", False),
    "tool_search": ("ToolSearch", True),
    # SubAgents cannot be declared: its get_serialization_name() returns
    # None, the library opting out.
    "delegation": ("SubAgents", False),
    # berg's own delegation gate. NOT a profile flag: berg adds it for
    # every agent, with ``BERG_DELEGATION_GATE`` as the kill switch, so
    # there is no flag for a profile to turn off. It rides in
    # ``custom_capability_types``, so a spec CAN declare it, and
    # ``_apply_spec`` drops berg's copy when one does - which is why it is
    # reported in the berg-adds list rather than omitted from both.
    "delegation_gate": ("DelegationApprovalGate", True),
    "capability_authoring": ("CapabilityCreation", False),
    "reinject_prompt": ("ReinjectSystemPrompt", True),
    "model_retries": ("RetryOnModelErrors", True),
    # MCP needs `url`.
    "mcp_toolsets": ("MCP", False),
    # CompactOnRequest is a HARNESS class, not a library one, and berg
    # does not register it in `custom_capability_types` - so a spec
    # naming it fails with "Capability 'CompactOnRequest' is not in the
    # provided custom_capability_types". It has a serialization name and
    # is still not nameable, which is the distinction this column carries.
    "context_capabilities": ("CompactOnRequest", False)}

#: Capabilities the library can build from a spec with no arguments -
#: measured against `Agent.from_spec`, so this set is evidence rather
#: than a list someone maintained by hand. A capability here is
#: declarable whatever berg's own flag map says.
SETTINGS_LESS_CAPABILITIES = frozenset({
    "Caching",
    "WebSearch",
    "WebFetch",
    "ToolSearch",
    "RetryOnModelErrors",
    "ReinjectSystemPrompt",
    "Thinking",
    "Instrumentation",
    "BatchModelRequests"})


#: The library's own plumbing: a wrapper and an auto-injected drain,
#: neither of which a spec can name and neither of which a user is
#: choosing. Reported, they bury the capabilities a user DOES choose.
PLUMBING_CAPABILITIES = frozenset({
    "CombinedCapability",
    "PendingMessageDrainCapability"})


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


def _carried_names(agent: str) -> list[str]:
    """The capability names the BUILT agent actually carries, by name.

    A flag map can only name what berg thought of, which is why a new
    capability - a toolset with its own id, a capability a profile turns
    on - was invisible here until someone added a row. The agent is
    already built everywhere else in this module; walking it is the same
    walk the settings surface will need, so the two cannot drift apart.

    :param agent: Roster name.
    :return: Serialization names, deduplicated; empty for an agent that
        cannot be built here.
    """
    try:
        from berg_agents.agents.build import build_agent

        agent_obj = build_agent(agent)
    except Exception as exc:  # ruff: ignore[blind-except] - export never breaks
        logger.warning("agent %s could not be built for export: %s", agent, exc)
        return []
    names: list[str] = []

    def walk(cap: Any) -> None:
        name = getattr(cap, "get_serialization_name", None)
        label = name() if callable(name) else None
        if label and str(label) not in PLUMBING_CAPABILITIES:
            names.append(str(label))
        for child in getattr(cap, "capabilities", None) or []:
            walk(child)

    root = getattr(agent_obj, "_root_capability", None)
    if root is not None:
        walk(root)
    return sorted(set(names))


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
    # What the agent ACTUALLY carries. The walk is the AUTHORITY on what
    # exists - a capability that is not in the flag map is invisible to a
    # flag-driven report, which is how a whole toolset went missing from
    # this export - but the map's judgement decides how each name it DOES
    # name is reported, because that judgement is per-capability: Skills
    # is a library class a spec can name, and still cannot be declared by
    # a bare name, because from_spec needs `directories`. So: the walk
    # contributes only names the map has no opinion about.
    carried = set(_carried_names(agent))
    mapped = {name for name, _ in _FLAG_CAPABILITIES.values()}
    from berg_agents.agents.build import _spec_capability_types

    # Declarable means the LIBRARY can build it from a spec, which is
    # two sets, not one: the built-ins whose own from_spec takes no
    # arguments, and the classes berg registers. Measured, not assumed -
    # `Caching`, `WebSearch`, `WebFetch`, `ToolSearch`,
    # `RetryOnModelErrors` and `ReinjectSystemPrompt` all build from a
    # bare name without berg doing anything, so a spec can configure
    # them. The flag map's own column is not consulted here: it encodes a
    # per-capability judgement that predates the library's three-form
    # syntax, and following it would report these as untouchable when
    # they are not.
    spec_names = {
        getattr(t, "get_serialization_name", lambda: None)()
        for t in _spec_capability_types()
    } | SETTINGS_LESS_CAPABILITIES
    for name in sorted(carried - mapped):
        (declarable if name in spec_names else as_kwargs).append(name)
    for flag, (name, is_library) in _FLAG_CAPABILITIES.items():
        on = getattr(profile, flag, None)
        if on is None:
            # No profile field: berg adds this one for every agent
            # regardless of the profile (the gate, held behind an env
            # kill switch). It cannot be withheld, and it cannot be
            # offered as this profile's choice - it is reported where the
            # rest of berg's assembly is. Still one report per name: the
            # walk above is the authority, so a capability the agent
            # already carries is not added a second time here.
            if name not in carried:
                as_kwargs.append(name)
            continue
        if not on:
            continue
        # No dedup against `carried` here: the walk contributes only
        # names the map has NO opinion about, so a mapped name reaches
        # this loop exactly once and the map's judgement decides it.
        (declarable if is_library else as_kwargs).append(name)
    for flag in _WORKSPACE_FLAGS:
        if getattr(profile, flag, False):
            # Named honestly: a workspace toolset cannot travel in a spec.
            as_kwargs.append(f"{flag}=true")
    return sorted(declarable), sorted(as_kwargs)


def spec_dict(
    agent: str, model: str = "", instructions: str | None = None
) -> dict[str, Any]:
    """One agent as an ``AgentSpec`` dictionary.

    :param agent: Roster name - a built-in or a user-installed agent's.
    :param model: Model id to write; empty means "the configured default",
        the same meaning an absent model id carries at build time.
    :param instructions: Written instead of the agent's own. ``None``
        (the default) keeps the agent's own - an empty STRING is a real
        choice ("this agent has no instructions of its own") and is
        preserved rather than treated as "unset".
    :return: The dict to hand ``AgentSpec.from_dict`` / ``to_file``.

    An empty ``instructions`` is TRUTHFUL, not a gap: the generalist's prompt
    comes from ``settings.system_prompt`` (configuration), not from a profile,
    so there is nothing to put in a file. Which means an exported spec is a
    starting point for a user's own agent - the user writes the instructions
    they want, and berg's assembly no longer supplies the configured base for
    an agent whose instructions the spec now owns.

    The rest is the agent's OWN shape, because a file that omits it describes
    an agent that does not exist: the planner's smaller retry budget, the
    guardian's structured decision instead of free text, the planner's own
    deps type. Those are the differences that make each agent what it is, and
    every one of them is a field ``AgentSpec`` accepts - so writing them is
    not decoration, it is the round-trip.
    """
    from berg_agents.core.harness import shared_harness

    card = shared_harness().get_agent(agent)
    info = card.get_info()
    profile = profile_for(agent)
    declarable, _ = _capability_names(agent)
    general = build_module._GENERAL
    spec = {
        "name": str(info.get("name") or agent),
        "description": str(info.get("description") or ""),
        # Empty means "the configured default", the same meaning an absent
        # model id carries in build_agent - so a spec authored by hand
        # resolves exactly as a build with no model_id does.
        "model": model,
        "instructions": instructions
        if instructions is not None
        else ((profile.instructions if profile else None) or ""),
        # The plain-name form: no arguments, which is all a declaration
        # carries here - an argumentful capability belongs in kwargs anyway.
        "capabilities": declarable}
    if profile is None:
        # A user-installed agent's spec IS its description - nothing to add.
        return spec
    # Retries, when the agent has its own budget. Written as the real
    # numbers rather than omitted, because an export that hides them
    # exports an agent that retries differently from the one that runs.
    if profile.retries != general.retries:
        spec["retries"] = dict(profile.retries)
    # The run's return type and context are deliberately NOT written.
    # ``AgentSpec`` takes them as dicts and a name-only dict does not
    # build - ``UserError: Schema must be an object`` - so writing the
    # guardian's ``output_schema`` produced a file that fails on the
    # first build. They are Python objects berg supplies from the
    # profile, so the honest place for them is the report, where they
    # are named rather than faked as a schema a spec cannot use.
    return spec


def exportable(agent: str) -> dict[str, Any]:
    """What exporting one agent WOULD and would NOT carry in the file.

    :param agent: Roster name.
    :return: ``{"spec", "declarable", "as_kwargs", "withheld", "own_tools"}`` -
        the spec dict, the capability names the file declares, the ones berg's
        assembly adds as keyword arguments (merged AFTER the spec's, per the
        library), the capability flags this agent has switched OFF (so the
        file's silence about them is legible rather than looking like an
        omission), and the agent's own tools, which are Python and cannot
        travel in a spec.
    """
    declarable, as_kwargs = _capability_names(agent)
    return {
        "spec": spec_dict(agent),
        "declarable": declarable,
        "as_kwargs": as_kwargs,
        "withheld": _withheld_flags(agent),
        "own_tools": _own_tool_names(agent),
        "python_only": _python_only_types(agent)}


def _python_only_types(agent: str) -> dict[str, str]:
    """The run's deps and output types, which no spec file can carry.

    ``AgentSpec`` takes ``deps_schema`` / ``output_schema`` as dicts, and a
    name-only dict does not build - so a spec that named the guardian's
    decision type produced a file that failed on its first build. The
    honest report is the name, in the place a user reads to learn what a
    spec cannot express.

    :param agent: Roster name.
    :return: ``{field: type name}`` for the types berg supplies from
        Python; empty when the agent matches the generalist.
    """
    profile = profile_for(agent)
    if profile is None:
        return {}
    general = build_module._GENERAL
    out: dict[str, str] = {}
    if profile.output_type != general.output_type:
        out["output_type"] = getattr(
            profile.output_type, "__name__", str(profile.output_type)
        )
    if profile.deps_type != general.deps_type:
        out["deps_type"] = getattr(
            profile.deps_type, "__name__", str(profile.deps_type)
        )
    return out


def _withheld_flags(agent: str) -> list[str]:
    """The capability flags this agent has switched OFF.

    A spec's silence about a capability is ambiguous: it can mean "off" or
    "not written". For a BUILT-IN profile the answer is known, so the export
    says it - a guardian's missing workspace tools are a decision, and a user
    comparing a spec against the roster needs to see which agents chose what.

    :param agent: Roster name.
    :return: Flag names that are OFF, empty when none are or the agent has
        no profile (a user-installed agent's spec is its own truth).
    """
    profile = profile_for(agent)
    if profile is None:
        return []
    general = build_module._GENERAL
    return sorted(
        flag
        for flag in _FLAG_CAPABILITIES
        if getattr(profile, flag, False) is False
        and getattr(general, flag, False) is True
    )


#: Whether this process already warmed what an export needs.
_EXPORT_BOOTED = False


def _boot_for_export() -> None:
    """Warm the plugin system and the Postgres pool, once, for a build.

    The server does exactly this in its lifespan. An export that skips it
    builds an agent MISSING two capabilities it really has, so the file
    describes something other than the agent that runs. A short-lived CLI
    process can afford the warm-up, and it is the difference between a
    report describing the app and one describing a stripped-down build.

    Both steps are best-effort: an export that cannot reach the database
    still answers with what it has, and logs why, rather than failing.

    :return: None.
    """
    global _EXPORT_BOOTED  # ruff: ignore[global-statement] - once per process
    if _EXPORT_BOOTED:
        return
    _EXPORT_BOOTED = True
    import asyncio

    async def _boot() -> None:
        try:
            from plugin_system import ensure_plugin_system_ready

            await ensure_plugin_system_ready()
        except Exception as exc:  # ruff: ignore[blind-except] - best effort
            logger.info("export: plugin system not warmed: %s", exc)
        try:
            from berg_agents.durable_management import postgres

            await postgres.start()
        except Exception as exc:  # ruff: ignore[blind-except] - best effort
            logger.info("export: Postgres not started: %s", exc)

    try:
        asyncio.run(_boot())
    except Exception as exc:  # ruff: ignore[blind-except] - never fail an export
        logger.info("export: warm-up skipped: %s", exc)


def _own_tool_names(agent: str) -> list[str]:
    """The agent's OWN tool names, which no spec can carry.

    A planner's ``decompose_task`` and an implementer's three tools are the
    difference between those agents, and they are Python closures attached
    after construction. Naming them in the report is the honest answer: the
    file cannot reproduce them, so it should not pretend the agent has none.

    Read from a BUILT agent rather than a hand-written list, because a list
    goes stale the day a factory gains or loses a tool and then lies with a
    straight face. Building one costs a second in a CLI that runs once.

    The build is the APP's, not a bare one: the plugin system is warmed
    and the Postgres pool started first, because an agent built without
    them is a DIFFERENT agent - it loses the plan store tools and the
    persistence capability, and the export then describes an agent that
    does not exist (observed: the export's own output printing "Workspace
    stage tools withheld: plan store tools missing" and "Persistence
    capabilities unavailable" beside a report that read as if the agent
    were whole).

    :param agent: Roster name.
    :return: Tool names, or ``[]`` when the agent adds none of its own.
    """
    profile = profile_for(agent)
    if profile is None or profile.tool_factory is None:
        return []
    try:
        _boot_for_export()
        from berg_agents.agents.build import build_agent

        agent_obj = build_agent(agent)
    except Exception as exc:  # ruff: ignore[blind-except] - naming only
        logger.info("own tools unavailable for %s: %s", agent, exc)
        return []
    names: set[str] = set()
    for toolset in getattr(agent_obj, "toolsets", None) or []:
        names.update(
            str(name) for name in getattr(toolset, "tools", None) or {}
        )
    return sorted(names)


def write_spec(
    agent: str,
    path: Path | str,
    model: str = "",
    instructions: str | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Write a spec file, and the JSON schema beside it, for one agent.

    Returns the dict it WROTE, not just the path, because a caller that
    computes its own copy gets a different one: the CLI used to build the
    spec for its report from the command line's defaults and then let this
    function build the file from the agent's own, so the report said
    "instructions: (none)" about a file that was full of them. One
    computation, both consumers.

    The schema is what gives a YAML editor autocompletion, so it is always
    written beside the spec unless the caller passes ``schema_path=None``.

    The DECLARATIONS are only what a spec can carry: name, description,
    model, instructions, capabilities, retries. What the agent actually
    DOES - its own tools, the capability flags that are off, the deps and
    output types berg supplies from Python - cannot be declared, because
    a spec naming them would not build. So it goes in a comment header,
    which travels with the file, is visible in any editor, and changes
    nothing about how the agent is built.

    A file without that header is the "subset" problem Sofia named:
    the planner's export looked like the generalist's, and nothing said
    the planner has no workspace tools and two tools of its own that no
    spec declaration can express.

    :param agent: Roster name.
    :param path: Where to write the spec.
    :param model: Model id to write; empty means "the configured default",
        the same meaning an absent model id carries at build time.
    :param instructions: Written instead of the agent's own. ``None``
        (the default) keeps the agent's own - an empty STRING is a real
        choice ("this agent has no instructions of its own") and is
        preserved rather than treated as "unset".
    :return: The path written, so a caller can report it.
    """
    from pydantic_ai import AgentSpec

    target = Path(path)
    # The nested destination is the documented form
    # (``agent_specs/planner/planner.yaml``), so the folders along the way
    # are made rather than handed back as a FileNotFoundError: the caller
    # named a place, not a directory it had already created.
    target.parent.mkdir(parents=True, exist_ok=True)
    exported = spec_dict(agent, model=model, instructions=instructions)
    spec = AgentSpec.from_dict(exported)
    spec.to_file(target)
    # A header of COMMENTS, so nothing here is a declaration: the file
    # still builds exactly as the bare declarations would, and the answer
    # to "what does this agent actually do" is in the file rather than in
    # a console line the user has to have kept.
    target.write_text(
        _describe_comment(agent) + target.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return target, exported


def _describe_comment(agent: str) -> str:
    """A comment header describing what the agent actually is.

    Three groups, because three different things are true of a built-in
    that a spec cannot say: the tools the agent carries of its own (Python
    closures), the capability flags its profile switched OFF (so the
    file's silence is a choice rather than an omission), and the deps and
    output types berg supplies from Python rather than from the spec.

    :param agent: Roster name.
    :return: A ``#``-prefixed block, empty when there is nothing to add.
    """
    report = exportable(agent)
    own_tools = report.get("own_tools") or []
    withheld = report.get("withheld") or []
    python_only = report.get("python_only") or {}
    as_kwargs = report.get("as_kwargs") or []
    if not (own_tools or withheld or python_only):
        return ""
    lines = ["# What this agent is, beyond what a spec file can declare:"]
    if own_tools:
        lines.append(
            "#   tools of its own (Python; a spec cannot carry them): "
            + ", ".join(own_tools)
        )
    # The per-session tools are named as ABSENT, with the reason, rather
    # than left out: berg's plan store and every enabled plugin's tools
    # are bound to a session at turn time (berg_agents.plans.plan_tools /
    # get_plugin_tools_for), not at construction, so no build - including
    # this export's - can enumerate them. The plan store is core, so a
    # file that did not say so read as if the agent had no plan store at
    # all.
    lines.append(
        "#   tools bound per turn, not carried here: berg's plan store "
        "and every enabled plugin's tools (they need a session id)"
    )
    if withheld:
        lines.append(
            "#   capability flags this agent turns OFF (its own choices): "
            + ", ".join(withheld)
        )
    if python_only:
        lines.append(
            "#   supplied by berg from Python, not by this file: "
            + ", ".join(f"{k}={v}" for k, v in python_only.items())
        )
    if as_kwargs:
        lines.append(
            "#   berg's assembly adds these as well (merged after the spec's): "
            + ", ".join(as_kwargs)
        )
    lines.append("#")
    return "\n".join(lines) + "\n"
