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

#: Capabilities the file must NEVER declare, however valid the
#: declaration looks. The library merges a spec's capabilities and drops
#: berg's own copy of the same name, so declaring one of these replaces
#: a working berg instance with a WEAKER one built from the file alone:
#:
#: - ``WebSearch`` / ``WebFetch``: berg builds them with ``local=`` a
#   chain of backends resolved from configuration, which works on every
#   provider. A file cannot hold a callable, so it can only declare them
#   bare - and a bare declaration is NATIVE-ONLY, which fails at run
#   time with "WebSearchTool is not supported with OpenAIChatModel" on
#   exactly the models berg runs. That is the failure this export did to
#   Sofia's spec once already; it does not do it again. The probe cannot
#   catch it: the construction is valid, and only a turn shows the
#   breakage.
#:
#: Berg still builds both, so omitting them loses nothing - the agent
#: keeps the web tools either way.
_NEVER_EMIT_CAPABILITIES = frozenset({"WebSearch", "WebFetch"})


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


def _holdable(value: Any) -> tuple[bool, Any]:
    """Whether a value can live in a YAML/JSON spec, and its file form.

    A spec is text: it holds strings, numbers, booleans, null, and
    lists/mappings of those. Everything else - a callable, a toolset, a
    Path - is Python, and a file naming it either fails to build or
    silently means something other than what berg built.

    :param value: The constructor argument to test.
    :return: ``(ok, converted)``; ``converted`` is ``None`` unless ok.
    """
    if value is None or isinstance(value, (bool, int, float, str)):
        return True, value
    if isinstance(value, Path):
        return True, str(value)
    if isinstance(value, (list, tuple, set, frozenset)):
        items: list[Any] = []
        for item in value:
            ok, converted = _holdable(item)
            if not ok:
                return False, None
            items.append(converted)
        return True, list(items)
    if isinstance(value, dict):
        mapping: dict[str, Any] = {}
        for key, item in value.items():
            ok, converted = _holdable(item)
            if not ok:
                return False, None
            mapping[str(key)] = converted
        return True, mapping
    return False, None


def _spec_params(cap: Any) -> list[str]:
    """The argument names a spec file could set for this capability.

    A class with its OWN ``from_spec`` decides what a spec may set - that
    is what the override is for, and it is the only honest source. For
    the rest, the constructor's own fields are the surface, because the
    library's default ``from_spec`` passes them straight through.

    Private fields are skipped: they are the library's plumbing, not a
    user's choice, and a file naming them is noise.

    :param cap: The capability instance the agent carries.
    :return: Parameter names, in declaration order.
    """
    from pydantic_ai.capabilities import AbstractCapability

    own = getattr(type(cap), "from_spec", None)
    base = getattr(AbstractCapability, "from_spec", None)
    if (
        own is not None
        and base is not None
        and own.__func__ is not base.__func__
    ):
        import inspect

        return [
            name
            for name in inspect.signature(own).parameters
            if name not in {"cls", "self", "args", "kwargs"}
            and not name.startswith("_")
        ]
    fields = getattr(cap, "__dataclass_fields__", None) or {}
    return [
        field.name
        for field in fields.values()
        if field.init and not field.name.startswith("_")
    ]


def _carried(agent: str | Any) -> list[tuple[str, Any]]:
    """The capabilities the BUILT agent carries, in attach order.

    A flag map can only name what berg thought of, which is why a new
    capability - a toolset with its own id, a capability a profile turns
    on - was invisible to this export until someone added a row. Walking
    the agent is the same walk the settings surface needs, so the two
    cannot drift apart.

    :param agent: Roster name, OR an already-built agent. A built one is
        accepted so the in-app export can hand over the agent the running
        app actually turns under - the same builder, the same plugin set,
        the same session-scoped everything - rather than a second, bare
        construction that describes an agent nobody runs.
    :return: ``(serialization name, instance)`` pairs, deduplicated by
        name, in the order the agent assembles them; empty for an agent
        that cannot be built here.
    """
    if isinstance(agent, str):
        try:
            from berg_agents.agents.build import build_agent

            agent_obj: Any = build_agent(agent)
        except Exception as exc:  # ruff: ignore[blind-except] - export never breaks
            logger.warning(
                "agent %s could not be built for export: %s", agent, exc
            )
            return []
    else:
        agent_obj = agent
    pairs: list[tuple[str, Any]] = []
    seen: set[str] = set()

    def walk(cap: Any) -> None:
        # Some capabilities opt out of serialization entirely and answer
        # None here; the class name is then the only name they have, and
        # it is the one a spec would have to use.
        getter = getattr(type(cap), "get_serialization_name", None)
        label = getter() if callable(getter) else None
        name = str(label) if label else type(cap).__name__
        if name not in PLUMBING_CAPABILITIES and name not in seen:
            seen.add(name)
            pairs.append((name, cap))
        for child in getattr(cap, "capabilities", None) or []:
            walk(child)

    root = getattr(agent_obj, "_root_capability", None)
    if root is not None:
        walk(root)
    return pairs


#: Capability declarations already proven to build this process, so one
#: export probes the library once per name rather than once per write.
_PROBED: dict[tuple[str, str], bool] = {}


def _builds(name: str, args: dict[str, Any]) -> bool:
    """Whether a spec file declaring EXACTLY this builds.

    One form, not "either of two". A capability can fail as the argument
    form and build as the bare name - ToolSearch does, because its
    ``__init__`` rejects ``function_tool_name`` while its own
    ``from_spec`` supplies it - and a probe that answers for whichever
    form happens to work lets the caller emit the form that does not.
    That is precisely the file that fails on its first load.

    The probe carries berg's OWN registered capability types, because a
    spec file is loaded through ``Agent.from_file`` /
    ``build_agent(spec=...)``, and berg hands it that very list. Without
    them every berg class - PlanTools, SharedContextTools, AskUser - reads
    as undeclarable, and the export tells the user their configurable
    agent is not one.

    :param name: The capability's serialization name.
    :param args: The arguments the file would declare; empty means the
        bare-name form.
    :return: True when ``Agent.from_spec`` accepts that ONE declaration.
    """
    key = (name, repr(sorted(args.items())))
    if key in _PROBED:
        return _PROBED[key]

    from berg_agents.agents.build import _spec_capability_types
    from pydantic_ai import Agent

    entry: Any = {name: args} if args else name
    try:
        Agent.from_spec(
            {"model": "test", "capabilities": [entry]},
            custom_capability_types=_spec_capability_types(),
        )
        ok = True
    except Exception:  # ruff: ignore[blind-except] - the point is the failure
        ok = False
    _PROBED[key] = ok
    return ok


def _declaration(name: str, cap: Any) -> tuple[Any, list[str]]:
    """What the file should declare for this capability, and what it can't.

    The ARGUMENT form is tried first, so a file that can be specific is -
    and only if it builds. A capability whose own ``from_spec`` supplies
    the rest (ToolSearch's strategy, WebSearch's local backend) falls back
    to its bare name, which is what the library is for. Emitting an
    argument form that does not build would hand the user a file that
    fails on its first load, which is the failure this export exists to
    stop.

    :param name: The capability's serialization name.
    :param cap: The instance the agent carries.
    :return: ``(entry, withheld_args)``. ``entry`` is ``'Name'``,
        ``{'Name': {args}}``, or ``None`` when no declaration builds;
        ``withheld_args`` names the arguments a file cannot hold.
    """
    args: dict[str, Any] = {}
    withheld: list[str] = []
    for param in _spec_params(cap):
        ok, converted = _holdable(getattr(cap, param, None))
        if ok:
            if converted is not None:
                # A None is the class default; writing it as an explicit
                # null says the same thing in more words - and some
                # constructors reject the name outright, so it is dropped
                # rather than probed for.
                args[param] = converted
        else:
            withheld.append(param)
    if args and _builds(name, args):
        return {name: args}, withheld
    if _builds(name, {}):
        return name, withheld
    return None, withheld


def _capability_entries(agent: str) -> tuple[list[Any], list[str]]:
    """The three-form entries for the file, and what cannot travel in one.

    ONE derivation, so the file, the report and the in-app export cannot
    disagree about what an agent carries.

    :param agent: Roster name.
    :return: ``(entries, withheld)`` - the entries to write under
        ``capabilities``, and every carried capability a file cannot
        express, named with the reason.
    """
    entries: list[Any] = []
    withheld: list[str] = []
    for name, cap in _carried(agent):
        if name in _NEVER_EMIT_CAPABILITIES:
            withheld.append(
                f"{name} (berg's own build is the working one; a file can "
                "only declare it native-only, which fails on berg's models)"
            )
            continue
        entry, missing = _declaration(name, cap)
        if entry is None:
            # Two different walls, named as what they are: an argument
            # only Python can supply, or a name no spec can resolve.
            reason = (
                f"a file cannot hold: {', '.join(missing)}"
                if missing
                else "berg does not register this name for a spec"
            )
            withheld.append(f"{name} ({reason})")
            continue
        entries.append(entry)
        if missing:
            # Carried, and declared, but not with everything it was built
            # with: the file's version has berg or the library supply the
            # rest. Said rather than left to look complete.
            withheld.append(
                f"{name} (a file omits: {', '.join(missing)}; berg or the "
                "library supplies them)"
            )
    return entries, withheld


def _capability_names(
    agent: str, built: Any = None
) -> tuple[list[str], list[str]]:
    """What the file declares, and what berg's assembly supplies.

    The first list is the capability NAMES in the file - every one the
    agent carries whose declaration builds. The second is what the file
    cannot express, named with the reason, so "berg's assembly adds
    these" is an explanation rather than a second-class list.

    :param agent: Roster name - ALWAYS a name, even when a built agent is
        supplied: the profile is found by name, and an Agent object has
        none, so passing one here silently reported "no profile" and an
        empty file for an agent that carries fourteen capabilities.
    :param built: The agent to walk, when the caller holds one.
    :return: ``(declarable, as_kwargs)`` capability names.
    """
    profile = profile_for(agent)
    if profile is None:
        # A user-installed agent's spec IS its description - nothing to add.
        return [], []
    entries, withheld = _capability_entries(
        built if built is not None else agent
    )
    declarable = [
        (entry if isinstance(entry, str) else next(iter(entry)))
        for entry in entries
    ]
    as_kwargs = list(withheld)
    for flag in _WORKSPACE_FLAGS:
        if getattr(profile, flag, False):
            # Named honestly: a workspace toolset cannot travel in a spec.
            as_kwargs.append(f"{flag}=true")
    return sorted(set(declarable)), sorted(set(as_kwargs))


def spec_dict(
    agent: str | Any,
    model: str = "",
    instructions: str | None = None,
    built: Any = None,
) -> dict[str, Any]:
    """One agent as an ``AgentSpec`` dictionary.

    :param agent: Roster name - a built-in or a user-installed agent's.
    :param model: Model id to write; empty means "the configured default",
        the same meaning an absent model id carries at build time.
    :param instructions: Written instead of the agent's own. ``None``
        (the default) keeps the agent's own - an empty STRING is a real
        choice ("this agent has no instructions of its own") and is
        preserved rather than treated as "unset".
    :param built: An already-built agent to walk instead of building one,
        which is what the in-app export passes - the agent the running app
        turns under, carrying the card's capabilities and the live plugin
        set that a bare ``build_agent`` never sees.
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
    entries, _withheld = _capability_entries(agent if built is None else built)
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
        # Three-form entries carrying the REAL arguments - the retention
        # caching was built with, the directories skills read, the root the
        # plan store is bound to. A bare name would build an agent whose
        # capabilities differ from the one that runs, which is the whole
        # thing an export exists to prevent.
        "capabilities": entries}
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


def exportable(agent: str | Any, built: Any = None) -> dict[str, Any]:
    """What exporting one agent WOULD and would NOT carry in the file.

    :param agent: Roster name, or an already-built agent.
    :param built: The agent to walk, when the caller holds one - the
        in-app export's case, where the built agent is the one running.
    :return: ``{"spec", "declarable", "as_kwargs", "withheld", "own_tools",
        "python_only"}`` - the spec dict, the capability names the file
        declares, what the file cannot express and why, the capability
        flags this agent has switched OFF (so the file's silence about
        them is legible rather than looking like an omission), the agent's
        own tools, and the types berg supplies from Python.

    ``as_kwargs`` is no longer "berg adds these after the spec's" - a
    capability the file declares REPLACES berg's copy, per the library's
    merge - it is the list of what the file had to leave out.
    """
    target = agent if built is None else built
    declarable, as_kwargs = _capability_names(agent, built=built)
    # `agent` stays the NAME for everything that looks the roster up - the
    # card, the profile, the flags - because a built Agent object is not a
    # name and the harness indexes by one. Only the WALK answers to the
    # built agent.
    return {
        "spec": spec_dict(agent, built=built),
        "declarable": declarable,
        "as_kwargs": as_kwargs,
        "withheld": _withheld_flags(agent),
        "own_tools": _own_tool_names(target),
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

    :param agent: Roster name, or an already-built agent.
    :return: Tool names, or ``[]`` when the agent adds none of its own.
    """
    if not isinstance(agent, str):
        agent_obj = agent
    else:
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


def spec_text(spec: dict[str, Any]) -> str:
    """One spec dict as the file's TEXT, ready to return or save.

    ``write_spec`` writes to a path, which is why it exists; this returns
    the same bytes, for the callers that answer a request rather than a
    filesystem - the in-app export, whose download must not depend on the
    CLI's directory layout. One serialization path (the library's
    ``to_file``), so a spec served over HTTP is byte-identical to one the
    CLI writes.

    :param spec: The dict from :func:`spec_dict`.
    :return: The spec as YAML text.
    """
    import tempfile

    from pydantic_ai import AgentSpec

    # Serialized through the library into a throwaway file: there is no
    # `to_yaml` on AgentSpec, and hand-writing YAML here would be a second
    # writer that drifts from what a spec loader accepts.
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "agent.yaml"
        AgentSpec.from_dict(spec).to_file(target, schema_path=None)
        return target.read_text(encoding="utf-8")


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
    # `as_kwargs` is where the whole story lives now - every capability
    # the file could not express, named with the reason. Leaving it out of
    # this check wrote files with no header at all, which is the one thing
    # a spec file must never be without: it is the only place a user learns
    # what their agent has that the file does not.
    if not (own_tools or withheld or python_only or as_kwargs):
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
