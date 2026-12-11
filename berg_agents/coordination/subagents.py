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

import asyncio
import concurrent.futures
from dataclasses import dataclass
import logging
from pathlib import Path
from typing import Any

from berg_agents.coordination.bus import BergMessageBus
from pydantic_ai.toolsets import CombinedToolset
from subagents_pydantic_ai import DynamicAgentRegistry, SubAgentCapability

logger = logging.getLogger(__name__)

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
        logger.info("coordination model list unavailable: %s", exc)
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
        logger.info("coordination default model unavailable: %s", exc)
        return ""


def berg_roster_configs(
    session_id: str = "", root_dir: str | Path | None = None
) -> list[Any]:
    """Every berg agent - and every user-installed one - as a SubAgentConfig.

    Registers berg's roster as peers, so ``task(subagent_type=...)`` and a
    ``spawn_team`` member naming a berg agent both run the berg agent: the
    library skips a team member whose name is already in the registry
    (``teams/toolset.py``), and only substitutes its own factory when a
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
                agent_factory=factory,
            )
        )
    return configs


#: The session the roster is currently registered for, and the names it
#: registered. A peer carries its session's identity (the runaway guard
#: reads it, and it disables itself without one), so a second session
#: cannot inherit the first session's peers - they are replaced, not
#: shared.
_ROSTER_SESSION: dict[str, Any] = {"session": "", "names": [], "root": None}


def register_roster(
    session_id: str = "", root_dir: str | Path | None = None
) -> None:
    """Register berg's whole roster as peers in the shared registry.

    ONE build per agent, registered in the registry both coordination
    surfaces read. The same list passed as ``subagents=`` would land only
    in the toolset's own ``_compiled`` dict, never in the registry, so
    team members would still be built by the library.

    The session is remembered so another session's build REPLACES these
    peers rather than inheriting them: a peer carries its session's
    identity, and the runaway guard disables itself without one.

    :param session_id: The session the peers are accountable to.
    :param root_dir: Workspace root their tools bind to.
    :return: None.
    """
    registry = shared_registry()
    root = root_dir or _root_for_config()
    previous = _ROSTER_SESSION.get("session")
    if previous and previous != session_id:
        for name in _ROSTER_SESSION.get("names") or []:
            try:
                registry.remove(name)
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - advisory
                logger.info("roster peer %s not replaced: %s", name, exc)

    factory = peer_factory(session_id, root)
    names: list[str] = []
    stale = _ROSTER_SESSION.get("names") or []
    for config in berg_roster_configs(session_id, root):
        if registry.exists(config["name"]) and config["name"] not in stale:
            # The name belongs to another owner - a create_agent peer the
            # model made, or a name this process registered for something
            # else. Berg does not take it.
            continue
        try:
            registry.register(config, factory(config))
        except ValueError as exc:
            # Already there - the name belongs to another owner, and
            # berg does not take it.
            logger.info(
                "roster peer %s not registered: %s", config["name"], exc
            )
            continue
        names.append(str(config["name"]))
    _ROSTER_SESSION.update({
        "session": session_id,
        "names": names,
        "root": root})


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

    return _factory


def _run_sync(coro: Any) -> Any:
    """Run one coroutine to its end, from code that is not async.

    A peer is built inside a running loop, so ``asyncio.run`` cannot be
    called here directly; a worker thread gives the coroutine a loop of
    its own.

    :param coro: The coroutine to run.
    :return: Whatever the coroutine returned.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _ensure_peer_session(
    name: str, description: str, instructions: str, root_dir: str
) -> str:
    """Mint and record the session a peer's own run will carry.

    :param name: The peer's name, as the call asked for it.
    :param description: What the peer is for, as the call described it.
    :param instructions: The peer's prompt, as the call wrote it.
    :param root_dir: Workspace root the peer's tools bind to.
    :return: The minted session id, or "" when the store is unreachable.
    """
    from berg_agents.durable_management import conversation_store

    workspace = conversation_store.project_name(root_dir)
    session_id = conversation_store.mint_session_id(workspace)
    subtitle = description or instructions or name
    try:
        _run_sync(
            conversation_store.ensure_session(
                conversation_store.get_store(root_dir),
                session_id,
                workspace=workspace,
                subtitle=subtitle[:200],
            )
        )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - a peer without a record still runs
        logger.info("peer session %s not recorded: %s", session_id, exc)
    return session_id


def berg_agent_factory(
    config: Any, *, session_id: str = "", root_dir: str | Path | None = None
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

    from berg_agents.ui.delegation_stream import delegation_event_stream_handler

    # A peer's own stream is relayed onto the turn that delegated it, so
    # its work is visible instead of a card that answers once at the end.
    # Set on the instance because ``Agent``'s constructor takes no handler
    # and ``pydantic_ai.agent.abstract`` reads the agent's own before a
    # per-run one.
    # A peer's conversation id is a REAL session, so the tree the runs
    # endpoint reads links to something the sidebar can open. Without this
    # a peer's run carries a bare framework uuid that names no session
    # record, and the sidebar adopts the id into an empty conversation.
    peer_session = _ensure_peer_session(
        requested_name, description, instructions, str(root_dir or "")
    )

    built = build_agent(
        name,
        root_dir=str(root_dir or ""),
        model_id=str(config.get("model") or "") or None,
        session_id=session_id or None,
        capabilities=_peer_recorder(requested_name),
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
    if peer_session:
        # The library reads this as the run's conversation id
        # (``_execution``), which is the link the durable tree and the
        # sidebar follow.
        built._chat_trace_id = peer_session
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
        logger.info("peer recorder unavailable: %s", exc)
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
        logger.info("coordination roster unavailable: %s", exc)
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


_REGISTRY: DynamicAgentRegistry | None = None


def shared_registry() -> DynamicAgentRegistry:
    """The process-wide peer registry, so a peer outlives the turn that made it."""
    global _REGISTRY  # ruff: ignore[global-statement] - one registry per process
    if _REGISTRY is None:
        _REGISTRY = DynamicAgentRegistry()
    return _REGISTRY


@dataclass
class BergSubAgents(SubAgentCapability):
    """Berg's coordination surface: peers, not black boxes."""

    # ``persisted_and_oneshot`` is not a preference: the ``default`` mode
    # rejects ``default_agent_factory``, ``capabilities_map`` and
    # ``allowed_models`` outright ("only create_agent / delegate consult
    # them"), so the host decisions below could not ride with it.
    delegation_configuration: str = "persisted_and_oneshot"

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
