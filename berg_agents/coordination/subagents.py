"""Berg's coordination capability: peer agents, with the user as master.

One surface, built on ``SubAgentCapability`` rather than reimplemented.
The library already carries the tools berg was hand-building: ``task``
with sync/async/auto modes, ``check_task``, ``answer_subagent``,
``send_message_to_subagent``, ``wait_tasks``, ``list_active_tasks``,
``soft_cancel_task``/``hard_cancel_task``, ``create_agent``/``delegate``,
``ask_parent`` on the child, and the ``wrap_run`` finalizer that stops a
background task when its parent run ends.

This subclass supplies only what the library leaves to the host: which
agent a peer is, what a child's question reaches, how a child's work is
seen, and what pauses for the user. :mod:`berg_agents.coordination.peers`
holds the addressability half.

Two constraints from the library shape this module, both found by building
it rather than by reading:

- a subagent's ``agent_factory`` is called when the toolset COMPILES the
  config, which is inside the delegating agent's own construction. That
  call builds another berg agent, and pydantic's ``GenerateJsonSchema``
  cannot be re-entered while a schema is being generated - so an eagerly
  compiled roster recurses. Peers therefore come into existence through
  ``create_agent`` at RUN time, never pre-built at construction.
- a delegate carries no coordination capability of its own
  (``_inside_delegation``), so the tree is finite by construction.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal
import weakref

from berg_agents.coordination.bus import BergMessageBus
from loguru import logger
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai.toolsets import CombinedToolset
from subagents_pydantic_ai import DynamicAgentRegistry, SubAgentCapability

#: The factories :func:`peer_factory` built, so a registry can tell a config
#: berg compiled from one a foreign factory did. Weak so a discarded agent's
#: factory is not kept alive by the marker alone.
_PEER_FACTORIES: weakref.WeakSet[Any] = weakref.WeakSet()

#: Tools that release work, and so pause for the user. Reads and
#: management (``check_task``, ``list_active_tasks``, ``wait_tasks``)
#: never ask - an agent that needs a card before it may read a task's
#: state is unusable.
GATED_TOOLS: frozenset[str] = frozenset({
    "task",
    "delegate",
    "create_agent",
    "answer_subagent",
    # ``remove_agent`` lives in the separate factory toolset, which this
    # capability does not attach - the subagent toolset already exposes
    # ``create_agent`` in this mode and a second one would be a duplicate
    # tool name. Not gating an absent tool keeps the list honest.
    # Steering releases an instruction into a peer that is already
    # working, so it waits like the call that started it.
    "send_message_to_subagent",
    "soft_cancel_task",
    "hard_cancel_task",
    # The team surface: spawning one, handing a member work, reaching a
    # member, and dissolving it all release or stop something.
    "spawn_team",
    "assign_task",
    "message_teammate",
    "dissolve_team"})


def berg_model_ids() -> list[str]:
    """The models berg declares, for the library's allow-list.

    A peer runs on a model BERG names. Without the allow-list the library
    happily takes whatever string the model hands it and lets pydantic
    infer a provider from the ambient environment - the exact failure the
    library's own refusal is there to prevent, reached from the other side.
    """
    try:
        from berg_agents.config.settings import get_settings
        from berg_agents.providers.registry import list_models

        return [
            str(m.get("model") or "")
            for m in list_models(get_settings().model_dump())
        ]
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - advisory
        logger.info("coordination model list unavailable: {}", exc)
        return []


def berg_default_model() -> str:
    """The configured default model, as the id berg's registry resolves.

    Passed as ``default_model`` so a ``create_agent`` call that names no
    model still gets a peer on the user's own configured model, and so
    the tool description can SAY which model that is. The string is never
    handed to pydantic's ``infer_model``: ``default_agent_factory``
    builds the peer, and berg's factory resolves the id itself.
    """
    try:
        from berg_agents.config.settings import get_settings
        from berg_agents.providers.registry import declared_default_model

        return str(declared_default_model(get_settings().model_dump()) or "")
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - advisory
        logger.info("coordination default model unavailable: {}", exc)
        return ""


def berg_roster_configs(
    session_id: str = "", root_dir: str | Path | None = None
) -> list[Any]:
    """Every berg agent - and every user-installed one - as a SubAgentConfig.

    Registers berg's roster as peers, so ``task(subagent_type=...)`` and a
    ``spawn_team`` member naming a berg agent both run the berg agent: the
    library skips a team member whose name is already in the registry
    (``pydantic_deep.features.teams.toolset``), and only substitutes its own factory when a
    config carries none.

    Built from the harness's card list rather than a hardcoded roster, so
    a user-installed agent is a peer the moment it registers.
    ``instructions`` is deliberately not carried: a name berg knows builds
    as that agent with its own prompt, and a spec carries its own.

    :param session_id: The session the peers are accountable to.
    :param root_dir: Workspace root their tools bind to.
    :return: One ``SubAgentConfig`` per registered agent.
    """
    from berg_agents.core.harness import shared_harness
    from subagents_pydantic_ai import SubAgentConfig

    factory = peer_factory(session_id, root_dir)
    configs: list[Any] = []
    for info in shared_harness().get_agent_info():
        name = str(info.get("name") or "")
        if not name:
            continue
        configs.append(
            SubAgentConfig(
                name=name,
                description=str(info.get("description") or ""),
                # Berg hands out its own agents rather than a prompt: the
                # library still requires the field, and every berg roster
                # entry builds its agent from berg's assembly, so the
                # instructions this carries are unused by design.
                instructions="",
                agent_factory=factory,
            )
        )
    return configs


def peer_factory(
    session_id: str = "", root_dir: str | Path | None = None
) -> Any:
    """The peer factory bound with one session's identity and workspace.

    The library hands a factory only the subagent config, so the values
    that are not in that config - which session this peer belongs to, and
    which project its tools bind to - have to be closed over here. Both
    the capability and the deep-agent assembly use this one builder, so a
    peer is the same agent whichever surface spawned it.

    :param session_id: The session the peer is accountable to.
    :param root_dir: Workspace root its file tools bind to.
    :return: A callable taking a SubAgentConfig and returning an agent.
    """
    root = root_dir or _root_for_config()

    def _factory(config: Any) -> Any:
        return berg_agent_factory(
            config, session_id=session_id or "", root_dir=root
        )

    # Remembered so a registry can tell berg's members from a foreign
    # factory's: a config compiled by this factory is already a co-agent.
    _PEER_FACTORIES.add(_factory)
    return _factory


def is_peer_factory(factory: Any) -> bool:
    """Whether a subagent factory is berg's peer factory.

    :param factory: The config's ``agent_factory``, if any.
    :return: True for one built by :func:`peer_factory`.
    """
    return factory in _PEER_FACTORIES


def berg_agent_factory(
    config: Any,
    *,
    session_id: str = "",
    root_dir: str | Path | None = None,
    parent_session: str = "",
) -> Any:
    """Build one peer as a full berg agent.

    Every peer reaches the model through berg's own assembly: berg's
    provider registry, berg's capabilities, berg's plan store, the
    workspace file tools. Without this a peer is a bare ``Agent`` the
    library built from the config's model string, which resolves whatever
    provider credential the process happens to hold.

    Called at RUN time, from ``create_agent``, so it is never nested
    inside another agent's construction.

    The session's identity is a PARAMETER, not something read out of the
    framework: the library hands this factory the config and nothing else
    (``dynamic_agent.build_agent_instance`` passes the config while the
    run context sits unused in scope), so ``session_id`` and ``root_dir``
    arrive bound by ``session_capability`` - the one place that already
    knows both. They used to be invented here from config keys that do not
    exist, which is how every peer ended up with its runaway guard off and
    its file tools pointed at the server's cwd.

    :param config: The subagent config naming the agent.
    :param session_id: The session this peer is accountable to. Not a
        convenience: ``RunawayGuard`` disables itself outright on a falsy
        id, so without it a peer runs unattended with no check-in and no
        pause. A peer's tool calls ARE the session's tool calls - the
        user's absence is what the guard measures - so the parent's
        session is the honest counter, not an invented one.
    :param root_dir: Workspace root the peer's file tools bind to.
    :param parent_session: The session that delegated this peer, when it
        is known separately from ``session_id`` - a peer rebuilt to answer
        its own park runs AS itself, so its recorder still has to name the
        session it belongs to.
    :return: A built pydantic-ai agent.
    """
    from berg_agents.agents.build import DEFAULT_AGENT, build_agent

    # The name the call gave is also the peer's identity in the durable
    # record; the resolved name below only decides which berg agent to
    # build. Collapsing them made every ad-hoc peer's RunRecord say
    # "general", which is neither what the call asked for nor useful when
    # reading the tree afterwards.
    requested_name = str(config.get("name") or "")
    name = requested_name
    description = str(config.get("description") or "")
    instructions = str(config.get("instructions") or "")

    # A peer's NAME is not necessarily one of berg's agents: ``reader`` and
    # ``subagents-analyst`` are peers the model named, and
    # ``build_agent`` resolves an unknown name to an installed spec and
    # raises when there is none - which is what killed a live
    # ``spawn_team`` as "'reader' is not a buildable agent". A name berg
    # DOES know builds as that agent, so a peer may still be the
    # implementer; anything else is the generalist carrying the
    # instructions the call gave it.
    from berg_agents.core.harness import shared_harness

    registry = shared_harness()
    try:
        registry.get_agent(name)
        known = True
    except KeyError:
        known = False
        name = DEFAULT_AGENT

    # The model the CALL named is honoured, not discarded: a peer the user
    # asked to run on a specific model must run on it.
    #
    # Its instructions are honoured as its prompt when it is an ad-hoc peer
    # and as an append when it is one of berg's agents. The library's own
    # contract is ``system_prompt=config["instructions"]`` - the peer the
    # model described is what the peer should be - and the append form this
    # used for everything left an ad-hoc peer reading berg's generalist
    # persona with a paragraph about itself tacked on the end. A berg agent
    # keeps its own voice, so there the append is right.
    prompt_kwargs: dict[str, Any]
    if known or not instructions:
        prompt_kwargs = {"extra_instructions": instructions or None}
    else:
        # And the description rides with it: without it an ad-hoc peer is
        # told what to do and never told what it IS.
        own = instructions
        if description:
            own = f"{description}\n\n{own}"
        prompt_kwargs = {"instructions": own or None}

    from berg_agents.coordination.peer_sessions import peer_session_recording
    from berg_agents.ui.delegation_stream import delegation_event_stream_handler

    # The minimal rebuild input, persisted on the peer's record so a
    # restart can rebuild this exact peer to resume it. Roster peers
    # rebuild from the name alone; ad-hoc ones need these.
    peer_spec = {
        "name": requested_name,
        "description": description,
        "instructions": instructions,
        "model": str(config.get("model") or "")}

    # A peer's own stream is relayed onto the turn that delegated it, so
    # its work is visible instead of a card that answers once at the end.
    # Set on the instance because ``Agent``'s constructor takes no handler
    # and ``pydantic_ai.agent.abstract`` reads the agent's own before a
    # per-run one.
    built = build_agent(
        name,
        root_dir=str(root_dir or ""),
        model_id=str(config.get("model") or "") or None,
        session_id=session_id or None,
        capabilities=[
            *_peer_recorder(requested_name),
            # The peer's own conversation, written under the peer's own id:
            # a peer session must read as a session, not an empty row.
            *peer_session_recording(
                requested_name,
                parent_session or session_id or "",
                root_dir,
                spec=peer_spec,
            )],
        # The peer's own tier, so auto-mode and the complexity pool pick
        # for the work it is doing rather than inheriting whatever the
        # spawning agent was running. The tier is berg's own setting for
        # the resolved agent (``agents.<name>.preferred_complexity``) - a
        # SubAgentConfig has no such key, and the library's own
        # ``complexity`` argument only chooses sync from async execution.
        complexity=_agent_complexity(name),
        _inside_delegation=True,
        **prompt_kwargs,
    )
    built._event_stream_handler = delegation_event_stream_handler()
    return built


def _peer_recorder(agent_name: str) -> list[Any]:
    """The observer a peer carries, so its run is durably real.

    ``live_run`` attaches StepPersistence per PASS, because there the agent
    is built once per session and cached. A peer is built once per
    DELEGATION, so it rides the build instead - and that is what leaves a
    ``RunRecord`` in step persistence for the child, carrying the
    ``parent_run_id`` the tree is read from afterwards. Without it a
    delegated run leaves no durable trace at all: the turn ends, the
    process ends, and the child's session is unreachable.

    Failure-isolated the same way the per-pass attachment is: an
    unavailable store returns empty rather than raising, because a peer
    that cannot be recorded is still a peer that should work.

    :param agent_name: The peer's own name, recorded on its run.
    :return: The recording capability, or empty when it cannot build.
    """
    try:
        from berg_agents.durable_management import step_store

        recording = step_store.persistence_capability(agent_name)
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer outlives its recorder
        logger.info("peer recorder unavailable: {}", exc)
        return []
    return [recording] if recording is not None else []


def _agent_complexity(name: str) -> str | None:
    """The complexity an agent's config declares, or None to use its profile's.

    ``agents.<name>.preferred_complexity`` in bergagents.jsonc is the
    authority; a peer named for a berg agent gets that agent's tier, and
    anything else gets None so the builder's own default applies.
    """
    try:
        from berg_agents.config.settings import get_settings

        agents = get_settings().model_dump().get("agents") or {}
        block = agents.get(name) or {}
        return str(block.get("preferred_complexity") or "") or None
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - advisory
        return None


def bind_team_shared_todo_list(root_dir: str | Path | None = None) -> None:
    """Make pydantic-deep's spawned teams share Berg's CollabTodo store.

    The library builds ``AgentTeam`` without ``shared_todos``, so every
    team silently gets the in-memory ``SharedTodoList`` and the todos
    ``assign_task`` creates vanish on restart. The one seam the library
    exposes is the ``AgentTeam`` symbol its ``spawn_team`` closure
    resolves from its module globals, so swapping that one symbol for a
    factory that injects ``shared_todos`` is the bridge: no library
    code is copied or modified.

    Idempotent: the swap happens once per process.

    :param root_dir: Workspace root the CollabTodo store binds to;
        resolved from the configuration when omitted.
    """
    import pydantic_deep.features.teams.toolset as teams_toolset_module

    original = getattr(teams_toolset_module, "AgentTeam", None)
    if original is None or getattr(original, "_berg_shared_todo_list", False):
        return
    if root_dir is None:
        root_dir = _root_for_config()
    from berg_agents.plans.adapter import BergCollabTodoList

    collab = BergCollabTodoList(root_dir=root_dir)

    def _agent_team_factory(**kwargs: Any) -> Any:
        kwargs["shared_todos"] = collab
        return original(**kwargs)

    _agent_team_factory._berg_shared_todo_list = True  # ty: ignore[missing-attribute]
    teams_toolset_module.AgentTeam = _agent_team_factory  # ty: ignore[invalid-assignment]


def berg_team_toolset(subagents: Any, agent_factory: Any = None) -> Any:
    """The team surface: flat peers, a shared todo list, one execution engine.

    Built on top of the SAME subagent toolset, not beside it. The library
    requires ``registry`` to be the one the subagent toolset resolves
    names against, and ``subagent_toolset`` to be passed at all: without
    it, ``message_teammate`` records a message on a bus no member ever
    reads. Five tools fall out of it - ``spawn_team``, ``assign_task``,
    ``check_teammates``, ``message_teammate``, ``dissolve_team`` - which
    is the peer-flat shape the subagent tools do not cover: equals
    working one problem side by side, over a shared todo list whose items
    can be claimed and can block each other.

    :param subagents: The capability's own subagent toolset.
    :param agent_factory: What builds a team member. The capability's own
        factory, so a member is a peer under the SAME session and root as
        any other - not the module-level function, which knows neither.
    :return: The team toolset, sharing its registry and engine.
    """
    from pydantic_deep.features.teams import create_team_toolset

    bind_team_shared_todo_list()

    # The bus is not bound here. ``message_teammate`` sends on the team's
    # own bus, which pydantic-deep's ``Team`` primitive owns and berg is
    # not handed - so binding the subagent toolset's bus would leave team
    # traffic unrecorded while the comment claimed otherwise. The
    # subagent toolset's bus is bound once, in ``session_capability``,
    # under the session's own workspace root; that is the one surface a
    # ``TaskManager`` bus actually serves.
    return create_team_toolset(
        registry=subagents.registry,
        agent_factory=agent_factory or berg_agent_factory,
        subagent_toolset=subagents,
        task_fn=subagents.task,
        task_manager=subagents.task_manager,
    )


async def dissolve_idle_team(toolset: Any, ctx: Any = None) -> str | None:
    """Dissolve a team whose members are all idle or finished, if one exists.

    pydantic_deep's team state lives in a closure in its toolset, so a team
    whose members finished - or whose process restarted - still makes
    ``spawn_team`` answer "A team is already active". Calling the toolset's
    own ``dissolve_team`` is the one way to clear that state; this check
    calls it only when ``check_teammates`` shows no running member, so a
    live team is never torn down.

    :param toolset: The team toolset (library's or berg's).
    :param ctx: The run context, when called from a capability hook.
    :return: The dissolve result when an idle team was cleared, or None.
    """
    tools = getattr(toolset, "tools", None)
    if not tools:
        return None
    check = tools.get("check_teammates")
    dissolve = tools.get("dissolve_team")
    if check is None or dissolve is None:
        return None
    report = str(await check.call_func({}, ctx))
    if report.strip() == "No team is active.":
        return None
    for line in report.splitlines():
        # "  - name: running" is the only member status that owns work.
        # Idle, completed and failed members hold no task slot.
        if line.startswith("- ") and ": running" in line:
            return None
    return str(await dissolve.call_func({}, ctx))


def arm_idle_team_dissolve(toolset: Any) -> None:
    """Make ``spawn_team`` clear an idle team before refusing a new one.

    Wraps the toolset's own ``spawn_team.call_func`` in place, so every
    caller - the model or a direct tool call - goes through one path and
    no second tool or polling loop is needed. A team with a running member
    is left untouched and still refuses to be replaced.

    :param toolset: The team toolset to arm.
    """
    tools = getattr(toolset, "tools", None)
    if not tools:
        return
    spawn = tools.get("spawn_team")
    if spawn is None or getattr(spawn, "_berg_idle_armed", False):
        return
    original = spawn.call_func

    async def _spawn(args: dict[str, Any], ctx: Any) -> Any:
        dissolved = await dissolve_idle_team(toolset, ctx)
        if dissolved is not None:
            logger.info("idle team dissolved before spawn: {}", dissolved)
        return await original(args, ctx)

    from contextlib import suppress

    spawn.call_func = _spawn
    with suppress(AttributeError):
        spawn._berg_idle_armed = True


@dataclass
class BergIdleTeamCapability(AbstractCapability[Any]):
    """Arm the team toolset to dissolve an idle team before a new spawn.

    The deep agent builds its own team toolset from the library, so this
    capability finds it through the run's model request parameters once
    per run and wraps its ``spawn_team`` in place. A team whose members are
    all finished, or whose process restarted with no running members, no
    longer blocks a new team.
    """

    _armed: bool = field(default=False, init=False)

    async def before_model_request(self, ctx: Any, request_context: Any) -> Any:
        """Arm the team toolset once, before the model can call ``spawn_team``."""
        if not self._armed:
            params = getattr(request_context, "model_request_parameters", None)
            for tool in getattr(params, "function_tools", None) or ():
                toolset = getattr(tool, "toolset", None)
                if getattr(toolset, "id", "") == "deep-team":
                    arm_idle_team_dissolve(toolset)
                    self._armed = True
                    break
        return request_context


def bind_bus(toolset: Any, *, root_dir: str | Path | None = None) -> Any:
    """Replace a toolset's in-memory bus with berg's recording one.

    The seam the library documents: ``SubAgentToolset`` constructs its own
    ``TaskManager`` with an ``InMemoryMessageBus``, and ``steer_task``
    reads ``self.task_manager.message_bus`` directly - so replacing that
    attribute changes the bus the tools actually use, without patching
    the library's internals.

    The bus is berg's only in one respect: it records. Every message is
    the library's own value on the library's own queues, so the protocol
    surface cannot drift from the library's - which is exactly how the
    hand-written copy this replaced broke, twice.

    :param toolset: The subagent toolset to bind.
    :param root_dir: Workspace root the bus records under.
    :return: The bus now bound, or None when the seat is absent.
    """
    bus = BergMessageBus(root_dir=root_dir)
    manager = getattr(toolset, "task_manager", None)
    if manager is None:
        # No seat: the toolset is a kind that carries no bus, and
        # inventing one would leave it unused and the caller unaware.
        logger.info(
            "coordination bus not bound: no task manager on the toolset"
        )
        return None
    manager.message_bus = bus
    return bus


def _root_for_config() -> Any:
    """The workspace root a bus records under, from the configuration.

    Only the fallback: ``session_capability`` is handed the session's own
    root and binds the bus with it, so this answers for a capability built
    without one.
    """
    try:
        from berg_agents.config.paths import project_root

        return project_root()
    except Exception:  # ruff: ignore[catch-exception-or-base-exception]
        return None


#: ``default_agent_factory`` and ``capabilities``/``toolsets`` are
#: mutually exclusive in the library: a factory builds the agent itself,
#: and a call naming ``capabilities=`` alongside one is refused outright
#: ("capabilities are not supported when a custom default_agent_factory is
#: configured"). Berg's factory gives every peer the WHOLE berg assembly,
#: so there is nothing left for a per-call capability list to add - which
#: is why none is published.


def registry_roster() -> list[str]:
    """The peers berg ships, so a coordinating agent knows who exists.

    Names only, for the instructions: building each agent to describe it
    would pay for peers the turn never reaches, and would nest a build
    inside this agent's own construction.
    """
    try:
        from berg_agents.core.harness import shared_harness

        registry = shared_harness()
        return [
            str(info.get("name") or "")
            for info in registry.get_agent_info()
            if info.get("name") and info.get("name") != "orchestrator"
        ]
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - advisory
        logger.info("coordination roster unavailable: {}", exc)
        return []


#: The capabilities this process has built, per session. A tree has to be
#: readable long after the turn that created it ended, and the manager that
#: holds a live handle dies with the agent instance - so the endpoint reads
#: what is live here and folds it into `tasks`' index, which outlives it.
_managers: dict[str, Any] = {}


def remember_managers(session_id: str, capability: Any) -> None:
    """Record the capability this session's agent was built with.

    :param session_id: The session the agent runs as.
    :param capability: The built coordination capability.
    """
    if session_id:
        _managers[session_id] = capability


def remember_task_manager(session_id: str, manager: Any) -> None:
    """Register a task manager the live run tree can read.

    A deep-agent-built coordinating agent has no ``BergSubAgents``
    capability to remember it, but its task manager is still the source
    of live peer status - so the tree registers the manager directly.

    :param session_id: The session the manager belongs to.
    :param manager: The library's ``TaskManager``.
    """
    if not session_id:
        return
    import types

    _managers[session_id] = types.SimpleNamespace(task_manager=manager)


def live_managers(session_id: str = "") -> list[Any]:
    """The capabilities whose task managers this session can read.

    :param session_id: The session to read, or "" for all of them.
    :return: The capabilities.
    """
    if session_id:
        found = _managers.get(session_id)
        return [found] if found is not None else []
    return list(_managers.values())


#: Task statuses that are finished, for the busy check. Anything else - a
#: task that has not started, is running, is waiting on an answer, or is
#: suspended on a decision - still owns its peer's conversation, so a new
#: turn must not be started against it.
_TERMINAL_TASK_STATUSES = frozenset({"completed", "failed", "cancelled"})


def _task_status(handle: Any) -> str:
    """A handle's status as its plain value.

    ``TaskStatus`` is a ``str`` enum, so the member VALUE is what callers
    compare; str() alone renders the member name on some versions.

    :param handle: The library's ``TaskHandle``.
    :return: The lowercase status value, or "" when it has none.
    """
    status = getattr(handle, "status", "")
    return str(getattr(status, "value", status) or "").lower()


def handle_is_settled(handle: Any) -> bool:
    """Whether a task handle has nothing left to answer or resume.

    Settled means the delegation's outcome is already recorded: a
    terminal status with no parked calls. A handle still carrying
    deferred requests is NOT settled however its status reads, and
    ``deferred`` alone is not settled either - a parked peer still owes
    the user a decision, and the resume that consumes it is what settles
    the handle.

    One rule for every reader: the peer driver skips a settled entry
    instead of replaying it, and the run tree reports it as finished.

    :param handle: The library's ``TaskHandle``.
    :return: True when the handle carries a final outcome.
    """
    if getattr(handle, "deferred_requests", None) is not None:
        return False
    return _task_status(handle) in _TERMINAL_TASK_STATUSES


def settle_peer_handle(
    handle: Any,
    *,
    result: str | None = None,
    error: str | None = None,
    exception: BaseException | None = None,
) -> None:
    """Record a resumed peer's terminal outcome on its handle.

    The library's own finish path ran when the peer first suspended, and
    ``DEFERRED`` is terminal there, so its terminal transition is already
    spent; the host records the outcome the resume reached directly.

    ``parent_run_id`` is cleared with it. The handle outlives its run as a
    result record, and the library's run-scoped lookup would otherwise
    hide it from every later run - including the parent turn that must
    read what its member produced.

    :param handle: The peer's task handle.
    :param result: The peer's final output, for a completed resume.
    :param error: The failure detail, for a failed resume.
    :param exception: The exception behind ``error``, when there is one.
    """
    if handle is None:
        # Rebuilt from the record by a durable resume: there is no handle
        # left to mark; the record is already written by the pass itself.
        return
    handle.deferred_requests = None
    # A finished task has no owner left to protect: nothing can be
    # answered, steered or cancelled through it any more.
    handle.parent_run_id = None
    try:
        from subagents_pydantic_ai.types import TaskStatus

        if error is not None:
            handle.status = TaskStatus.FAILED
            handle.error = error
            handle.exception = exception
        else:
            handle.status = TaskStatus.COMPLETED
            handle.result = result
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - bookkeeping only
        logger.info("peer handle completion skipped: {}", exc)


async def settle_task_handles(manager: Any) -> None:
    """Bring one task manager's handles in line with the runs they stand for.

    Two drifts, both observed live:

    - A handle is scoped to the run that started it, but a member outlives
      that run: the next turn of the SAME session is just another run, and
      the library's run-scoped lookup hid the member from it. That is why
      ``check_task`` answered "not found" for a task the runs panel listed
      and ``wait_tasks`` said "not found" for a member it had just listed.
      The toolset is session-scoped here, so the scope protects nothing and
      is released, exactly as :func:`settle_peer_handle` releases it for a
      settled one.
    - A handle left ``DEFERRED`` after its own record stopped carrying a
      park. The record is the durable truth and the handle a cache of it,
      so a member resumed elsewhere is settled from its record instead of
      reading as still waiting.

    Failure-isolated: an unreadable manager or record is skipped, never
    raised into the turn.

    :param manager: The library's ``TaskManager`` (or a capability
        holding one).
    """
    task_manager = getattr(manager, "task_manager", manager)
    handles = getattr(task_manager, "handles", None)
    if not handles:
        return
    for handle in list(handles.values()):
        try:
            if getattr(handle, "parent_run_id", None) is not None:
                handle.parent_run_id = None
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a handle is a cache
            logger.info("task handle scope release skipped: {}", exc)
            continue
        if getattr(handle, "deferred_requests", None) is None:
            continue
        await _settle_handle_from_record(handle)


async def _settle_handle_from_record(handle: Any) -> None:
    """Settle one parked handle when its own record no longer parks.

    The record is the durable truth and the handle a cache of it: a peer
    resumed through another surface (its own session, a restart's durable
    resume) has advanced its record, and a handle still reading
    ``DEFERRED`` would keep offering a card nothing can answer.

    Failure-isolated: an unreadable record leaves the handle as it is.

    :param handle: The parked ``TaskHandle`` to check.
    """
    try:
        child = handle_child_id(handle)
        if not child:
            return
        from berg_agents.durable_management import conversation_store

        store = conversation_store.get_store()
        conversation = await store.conversation(child)
        if (
            conversation is None
            or conversation.deferred_tool_requests is not None
        ):
            return
        from berg_agents.coordination.peer_sessions import final_message_text

        messages = list(getattr(conversation, "messages", None) or [])
        settle_peer_handle(
            handle,
            result=final_message_text(messages)
            or "The subagent finished without a final message.",
        )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a handle is a cache
        logger.info(
            "task handle reconcile skipped for {}: {}",
            getattr(handle, "task_id", ""),
            exc,
        )


def handle_child_id(handle: Any) -> str:
    """The conversation a task handle's delegated run owns.

    A handle learns its ``conversation_id`` when the run finishes; while
    it is running the chat trace id - assigned at creation - names the
    same conversation. One expression, because the busy check, the runs
    tree and the settlement of a park answered from the peer's own
    session must agree on which session a handle belongs to.

    :param handle: The library's ``TaskHandle``.
    :return: The child conversation id, or "" when it names none.
    """
    return str(
        getattr(handle, "conversation_id", "")
        or getattr(handle, "chat_trace_id", "")
        or ""
    )


def delegation_parent(session_id: str) -> str:
    """The session whose task manager holds a peer's delegation handle.

    A peer resumed from its own session has only its record to say where it
    came from; the handle that owns its delegation is held by the parent's
    manager, so the manager's own key is the answer when the record is an
    older one that never wrote it.

    :param session_id: The peer's own conversation id.
    :return: The delegating session id, or "" when no manager holds one.
    """
    if not session_id:
        return ""
    for owning_session, manager in _managers.items():
        handles = getattr(
            getattr(manager, "task_manager", None), "handles", None
        )
        for handle in (handles or {}).values():
            if handle_child_id(handle) == session_id:
                return owning_session
    return ""


def parked_delegation_handle(session_id: str) -> Any | None:
    """The suspended task handle of the delegation that owns a peer session.

    A park answered from the peer's own session resumes the peer outside
    the delegation, so the delegation's handle - the one place its status
    lives - would otherwise stay ``DEFERRED`` with the answered calls
    forever. The standalone resume settles it through this lookup.

    :param session_id: The peer's own conversation id.
    :return: The handle suspended on a decision, or ``None`` when this
        process holds none for the peer.
    """
    if not session_id:
        return None
    for manager in _managers.values():
        try:
            handles = getattr(
                getattr(manager, "task_manager", None), "handles", None
            )
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a manager is optional
            logger.info("parked delegation handle read skipped: {}", exc)
            continue
        for handle in (handles or {}).values():
            if handle_child_id(handle) != session_id:
                continue
            if (
                _task_status(handle) == "deferred"
                or getattr(handle, "deferred_requests", None) is not None
            ):
                return handle
    return None


def busy_delegation(session_id: str) -> Any | None:
    """The delegated task currently holding a child conversation, if any.

    A peer's run is owned by its delegation, not by that session's own
    ``LiveRun``: only one writer may hold a conversation at a time. A
    session whose id is the ``conversation_id`` of a live delegated task
    is therefore not writable from the chat path - the user's message
    would race the delegated run for the same record and the same tool
    state, so the caller refuses rather than forks it.

    A task is only "live" while something still drives it. A background
    (async) task has an entry in the manager's ``tasks`` dict until it
    finishes, whatever its parent does; an inline (sync) task does not,
    so its liveness is the parent session's own live run - which is what
    strands it as "running" forever if that run is stopped.

    :param session_id: The conversation to look up as a delegation child.
    :return: The live handle, or ``None`` when no delegation holds it.
    """
    if not session_id:
        return None

    from berg_agents.ui.live_run import get as _live_run_for

    for owning_session, manager in _managers.items():
        handles = getattr(
            getattr(manager, "task_manager", None), "handles", None
        )
        if not handles:
            continue
        # For inline delegations liveness is the parent's run; a stopped
        # parent strands the child's handle, and the child must be usable.
        parent_run = _live_run_for(owning_session)
        parent_alive = parent_run is not None and parent_run.state in {
            "running",
            "waiting"}
        tasks = getattr(manager.task_manager, "tasks", None)
        for handle in handles.values():
            # A handle learns its conversation id only when the run
            # finishes; while it is running the chat trace id - assigned at
            # creation - names the same conversation.
            child = handle_child_id(handle)
            if child != session_id:
                continue
            if _task_status(handle) in _TERMINAL_TASK_STATUSES:
                continue
            task = (
                tasks.get(getattr(handle, "task_id", None)) if tasks else None
            )
            if task is not None:
                if not task.done():
                    return handle
                continue
            if parent_alive:
                return handle
    return None


_REGISTRY: DynamicAgentRegistry | None = None


def shared_registry() -> DynamicAgentRegistry:
    """The process-wide peer registry, so a peer outlives the turn that made it."""
    global _REGISTRY  # ruff: ignore[global-statement] - one registry per process
    if _REGISTRY is None:
        _REGISTRY = DynamicAgentRegistry()
    return _REGISTRY


class BergCoordinationRegistry(DynamicAgentRegistry):
    """The subagent registry that keeps team members berg co-agents.

    pydantic_deep's team toolset compiles each member with its own
    factory, so a member run would carry none of berg's capabilities - no
    session record of its own, no approval gate, no console. Every member
    is registered here, so a config compiled by a factory that is not
    berg's is rebuilt through berg's peer factory before it is stored: a
    team member is a co-agent like any other peer, with its own session
    and its own gate.
    """

    def __init__(
        self,
        *,
        session_id: str = "",
        root_dir: str | Path | None = None,
        factory: Any = None,
    ) -> None:
        """Bind the registry to the session its members run under.

        :param session_id: The session team members are accountable to.
        :param root_dir: Workspace root their tools bind to.
        :param factory: The peer factory; defaults to the session's own.
        """
        super().__init__()
        self._peer_factory = factory or peer_factory(session_id, root_dir)

    def register(self, config: Any, agent: Any) -> None:
        """Register a subagent, rebuilding a foreign-factory one as a peer.

        :param config: The subagent config being registered.
        :param agent: The agent its compiler produced.
        """
        factory = (
            config.get("agent_factory") if isinstance(config, dict) else None
        )
        if factory is not None and not is_peer_factory(factory):
            # The config was compiled by a factory that is not berg's
            # (pydantic_deep's team members are): rebuild it through berg's
            # so the member is a peer with a session of its own.
            try:
                agent = self._peer_factory(config)
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - the library's agent still runs
                logger.warning(
                    "team member rebuild skipped for {}: {}",
                    config.get("name"),
                    exc,
                )
        super().register(config, agent)


@dataclass
class BergSubAgents(SubAgentCapability):
    """Berg's coordination surface: peers, not black boxes."""

    # ``persisted_and_oneshot`` is not a preference: the ``default`` mode
    # rejects ``default_agent_factory``, ``capabilities_map`` and
    # ``allowed_models`` outright ("only create_agent / delegate consult
    # them"), so the host decisions below could not ride with it.
    delegation_configuration: Literal[
        "default", "persisted", "persisted_and_oneshot", "oneshot_only"
    ] = "persisted_and_oneshot"

    def __post_init__(self) -> None:
        """Build the library's toolset, with berg's host pieces beside it.

        Wrapped here rather than in ``get_toolset`` because that may be
        asked more than once, and wrapping an already-wrapped toolset
        would nest approval layers that all refuse the same call.
        """
        super().__post_init__()
        # Two surfaces in one toolset: delegated tasks and flat teams,
        # sharing the registry and engine. ``create_agent`` is already
        # exposed by the subagent toolset in ``persisted_and_oneshot``
        # mode, which is why there is no separate factory toolset here:
        # attaching one would define ``create_agent`` twice, and
        # ``CombinedToolset._merge_tools`` raises on duplicate names.
        #
        # The factory toolset IS needed under ``create_deep_agent``,
        # whose subagent toolset runs in ``default`` (task-only) mode;
        # phase 3 attaches it there, with this same registry and factory.
        factory = self.default_agent_factory or berg_agent_factory
        self._combined = CombinedToolset([
            self._toolset,
            berg_team_toolset(self._toolset, factory)])
        # Not gated here. The gate is a capability now
        # (:mod:`berg_agents.coordination.gate`): ``Agent.toolsets`` is a
        # read-only property, so a wrapper cannot be put around the
        # coordination tools the deep-agent factory builds, and one
        # mechanism for one rule is worth more than two that can drift.

    @classmethod
    def get_serialization_name(cls) -> str:
        """Berg's own name, not the library's.

        The library's ``SubAgentCapability`` would have a spec file write
        the bare library name, which both collides with it and hides that
        this is berg's assembly with berg's host decisions in it.

        :return: The name a spec file writes.
        """
        return "BergSubAgents"

    async def before_run(self, ctx: Any) -> None:
        """Reconcile this session's task handles before the model reads them.

        The handles are what ``check_task``, ``answer_subagent``,
        ``send_message_to_subagent`` and ``wait_tasks`` resolve, and what
        the runs panel lists: one handle whose run has ended must stay
        reachable from this run too, and one whose record no longer parks
        must not read as waiting. :func:`settle_task_handles` is that one
        reconcile, for both readers.

        :param ctx: The run context.
        """
        try:
            await settle_task_handles(self._toolset.task_manager)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a reconcile must not end a run
            logger.info("task handle reconcile skipped: {}", exc)

    def get_toolset(self) -> Any:
        """The coordination toolset, both surfaces, ungated.

        The gate is a capability the assembler attaches
        (:func:`berg_agents.coordination.gate.gate_capability`), not a
        wrapper around this toolset - see ``__post_init__`` for why.
        """
        return self._combined

    def get_instructions(self) -> Any:
        """The library's prompt, plus who berg's peers are.

        The capability compiles no roster, so the model is told which
        agents exist and must reach them through ``create_agent`` first -
        the library's documented pattern for a peer that survives into
        the next turn.
        """
        base = super().get_instructions()
        roster = registry_roster()

        def _instructions(ctx: Any) -> str:
            text = base(ctx) if callable(base) else ""
            if not roster:
                return text
            return (
                f"{text}\n\n"
                "Berg's peers (reachable through create_agent, then task): "
                + ", ".join(roster)
            )

        return _instructions

    @classmethod
    def from_spec(cls, **kwargs: Any) -> BergSubAgents:
        """Build from a spec, supplying what a file cannot name.

        A file can declare the delegation configuration and the budgets.
        It cannot name the callables, so berg supplies them, exactly as
        ``capabilities/ask_user.py`` supplies the one value the harness's
        ``AskUser`` allows from a spec.

        :param kwargs: Whatever the spec declares; the callables are
            dropped and berg's own are used.
        :return: The capability.
        """
        for name in (
            "ask_user",
            "event_stream_handler",
            "event_stream_handler_factory",
            "default_agent_factory",
            "toolsets_factory",
            "registry",
        ):
            kwargs.pop(name, None)
        return cls.session_capability(**kwargs)

    @classmethod
    def session_capability(
        cls,
        *,
        session_id: str = "",
        root_dir: str | None = None,
        ask_user: Any = None,
        event_stream_handler_factory: Any = None,
        **kwargs: Any,
    ) -> BergSubAgents:
        """The coordination capability for one session.

        The one construction site, so no builder assembles it its own
        way. The session id is what makes a coordinated run separately
        owned: its own identity, its own inbox, its own consent.

        :param session_id: The session this agent runs as.
        :param root_dir: Workspace root the project resolves from.
        :param ask_user: What a child's ``ask_parent`` reaches: the USER,
            never the parent model.
        :param event_stream_handler_factory: Resolved per delegation, so a
            child's events arrive labelled by task id.
        :return: The configured capability.
        """
        kwargs.setdefault("registry", shared_registry())
        # A default model and an allow-list are both berg's, so a dynamic
        # peer never resolves a provider from the ambient environment and
        # can only run on a model the user declared.
        kwargs.setdefault("default_model", berg_default_model() or None)
        kwargs.setdefault("allowed_models", berg_model_ids() or None)
        kwargs.setdefault("ask_user", ask_user)
        kwargs.setdefault(
            "event_stream_handler_factory", event_stream_handler_factory
        )
        # The general-purpose delegate is berg's factory, not a library
        # default that would resolve an ambient provider credential.
        kwargs.setdefault("include_general_purpose", False)
        # The peer factory, bound with this session's identity - the one
        # builder both this capability and the deep-agent assembly use, so
        # a peer is the same agent whichever surface spawned it.
        root = root_dir or _root_for_config()
        kwargs.setdefault(
            "default_agent_factory", peer_factory(session_id, root)
        )
        built = cls(**kwargs)
        # The bus this session's coordination traffic is recorded under,
        # bound to the session's own workspace root - the same `root` the
        # peer factory above closes over, so a session's peers and its bus
        # always resolve the same project.
        bind_bus(built, root_dir=root)
        remember_managers(session_id, built)
        return built
