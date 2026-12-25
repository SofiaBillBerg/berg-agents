"""The one entry point for building an agent.

This is the one call. It names an agent, and a user-installed agent is as
valid as a built-in one: both are assembled the same way, so "reviewer.yaml
the user wrote" and "general, which berg ships" reach the model, the tools
and the prompt through one path.

`"general"` is the default. It is the generalist entry
in the roster, the agent used when the user has not chosen a specific one -
which is why the parameter defaults to it rather than to nothing.
"""

from __future__ import annotations

from collections.abc import Sequence
import dataclasses
from datetime import UTC
import os
from pathlib import Path
from typing import Any

from berg_agents.agent_utilities.deps import AgentDeps
from berg_agents.agents.guardian import (
    _GUARDIAN_INSTRUCTIONS as GUARDIAN_INSTRUCTIONS,
)
from berg_agents.agents.guardian import GuardianDecision, GuardianDeps
from berg_agents.agents.implementation import (
    IMPLEMENTATION_AGENT_NAME,
    IMPLEMENTATION_INSTRUCTIONS,
    OUTPUT_RETRIES,
)
from berg_agents.agents.orchestrator import (
    INSTRUCTIONS as ORCHESTRATOR_INSTRUCTIONS,
)
from berg_agents.agents.planner import (
    _PLANNER_INSTRUCTIONS as PLANNER_INSTRUCTIONS,
)
from berg_agents.agents.planner import PLANNER_COMPLEXITY, PlannerDeps
from loguru import logger
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai_harness import AnnounceCurrentTime, ReportStaleFiles

#: The agent used when nothing specific is chosen: the generalist, which
#: talks with the user and calls on the others. An ordinary roster entry, so
#: a user's own agent can be the default too - which is why this is a value
#: rather than a branch.
DEFAULT_AGENT = "general"


#: Attempts one model request gets, the first included. A provider hiccup
#: is the provider's problem; the turn should survive it.
_RETRY_ATTEMPTS = 3

#: The longest wait before a retry. An error asking for longer is raised,
#: so a ModelFallback can move to another model at once.
_RETRY_MAX_DELAY = 30.0


def _defer_to_user(ctx: Any, requests: Any) -> Any:
    """Resolve no deferred call: every one waits for the user.

    The handler a run needs so a parked approval ends as
    ``DeferredTokenRequests`` rather than as an error about output types.
    It deliberately resolves nothing - approving a write is the user's
    decision, taken through the HITL card, and a handler that answered
    on the user behalf would do the one thing the approval exists to stop.

    :param ctx: The run context.
    :param requests: The calls the model deferred (approvals, external
        calls, ask-user questions).
    :return: An empty result set, leaving every call pending.
    """
    return requests.build_results()


def _config_gated_capabilities(profile: Any) -> list[Any]:
    """The capabilities a config block decides, in attach order.

    These are gated on something outside this function - a profile flag
    or the user's caching preference - so they are collected in one
    place rather than branching through the assembly. The permissions
    block is not here: it compiles into the console capability's
    ruleset (see agents/console_gate.py), the one permission engine.

    :param profile: The agent's profile, carrying its flags.
    :return: The capabilities to attach; empty when config says no.
    """
    from pydantic_ai.capabilities import Caching, RetryOnModelErrors

    capabilities: list[Any] = []
    # Prompt caching: the agent resends the whole conversation every step,
    # so without it the provider re-processes tools, instructions and the
    # entire history on every request. On by default because a chat turn
    # always reads its own prefix back - the one case where the cache
    # write pays for itself. Config can turn it off or set a retention
    # ('5m', '1h', ...) for a conversation that continues after long gaps.
    capabilities.append(Caching(**_caching_options()))
    if profile.model_retries:
        capabilities.append(
            RetryOnModelErrors(
                max_attempts=_retry_attempts(), max_delay=_retry_max_delay()
            )
        )
    return capabilities


def _caching_options() -> dict[str, Any]:
    """Prompt-caching options from the config's ``caching`` block.

    :return: Keyword arguments for ``Caching``; ``retention`` only when
        configured, so the capability's own default applies otherwise.
    """
    try:
        from berg_agents.config.settings import get_settings

        block = get_settings().model_dump().get("caching")
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - logged below
        return {}
    if not isinstance(block, dict):
        return {}
    retention = str(block.get("retention") or "").strip()
    return {"retention": retention} if retention else {}


#: What the model is told a deferred bundle is for. These lines are the
#: whole reason deferring is safe on bundles the agent cannot work
#: without: the catalog is what the model reads to decide to load one,
#: so it has to say what the bundle does rather than naming it.
_PLAN_CATALOG = (
    "This project's plan: create, list, update and complete todos, and "
    "add or reorder subtasks. Load it before planning or tracking work."
)
_SHARED_CONTEXT_CATALOG = (
    "Berg's shared context: read and write the project's shared "
    "sections. Load it before updating shared context."
)


#: Which bundles load on demand rather than riding every request.
#:
#: ALL False, on evidence rather than preference. The directive was that
#: planning, the plan store, shared context, ask-user, memory and the
#: workspace file tools stay always available, and the web bundle was
#: deferred on the docs' own criterion ("not used on most turns").
#:
#: The web bundle was then measured in the app, and it FAILED: naming a
#: ``CombinedCapability`` ``web-tools`` makes the model call it as a tool
#: — it emitted ``web-tools({"query": ...})``, which no tool answers,
#: and the turn died as "Failed to run web-tools" before it could load
#: anything. A bundle has to be LOADED, not called, and a tool-shaped
#: name points the model the wrong way. The two capabilities need their
#: own deferred entries before this can be the default; until then every
#: bundle stays on, and the switch is here for when it works.
_DEFER_DEFAULTS = {
    "web_tools": False,
    "plan_tools": False,
    "shared_context": False}


def _defer_flag(name: str) -> bool:
    """Whether one named bundle loads on demand, from config.

    One block, one switch per bundle, so the policy is readable in one
    place rather than scattered through the assembly::

        "defer_capabilities": {
          "web_tools": false,
          "plan_tools": true
        }

    An absent block means the :data:`_DEFER_DEFAULTS` above, which is the
    directive rather than a guess.

    :param name: Bundle name — a key of :data:`_DEFER_DEFAULTS`.
    :return: True when the bundle should be deferred.
    """
    try:
        from berg_agents.config.settings import get_settings

        block = get_settings().model_dump().get("defer_capabilities")
        configured = dict(block).get(name) if isinstance(block, dict) else None
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - default is the answer
        configured = None
    if configured is None:
        return _DEFER_DEFAULTS[name]
    return bool(configured)


def _checkpoint_capability(root_dir: str) -> list[Any]:
    """The conversation checkpointer, when the config asks for one.

    ``CheckpointMiddleware`` is an ``AbstractCapability``, so it rides
    berg's own capability list - and its store is berg's Postgres, beside
    step persistence and the conversation store
    (:mod:`berg_agents.durable_management.checkpoints`). One block, read
    the way the other optional blocks are::

        "checkpoints": {
          "enabled": true,
          "frequency": "every_tool",
          "max_checkpoints": 20
        }

    OFF unless the config says otherwise, on evidence rather than
    preference: ``every_tool`` writes a full message-history snapshot to
    Postgres after every tool call of every turn, and that is a cost the
    user opts into rather than one berg assumes on their behalf. The
    rewind tools themselves (``save_checkpoint``, ``list_checkpoints``,
    ``rewind_to``) come from the library's ``CheckpointToolset``, which
    berg does not attach - an auto-saved checkpoint with no tool to name
    one is a snapshot nothing can ask for yet.

    :param root_dir: Workspace root the project resolves from.
    :return: The capability, or empty when checkpoints are off.
    """
    try:
        from berg_agents.config.settings import get_settings

        block = get_settings().model_dump().get("checkpoints")
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - off is the answer
        return []
    if not isinstance(block, dict) or not block.get("enabled"):
        return []
    from berg_agents.durable_management.checkpoints import checkpoint_capability

    frequency = str(block.get("frequency") or "every_tool")
    try:
        max_checkpoints = int(block.get("max_checkpoints") or 20)
    except (TypeError, ValueError):
        max_checkpoints = 20
    return [
        checkpoint_capability(
            root_dir, frequency=frequency, max_checkpoints=max_checkpoints
        )
    ]


#: The catalog line for the web bundle. This is the ONLY thing the model
#: sees before it loads, so it has to say what the bundle does and when —
#: a catalog entry the model cannot act on is an invisible capability,
#: which is the failure the tool-search surface already had.
_WEB_TOOLS_CATALOG = (
    "Search the web for current information and fetch the contents of a "
    "URL. Load this when the question needs up-to-date facts, a live "
    "documentation page, or anything you cannot know from the workspace."
)


def _defer_web_tools() -> bool:
    """Whether the web bundle loads on demand.

    :return: True unless the config turns deferral off.
    """
    return _defer_flag("web_tools")


def _defer_toolsets() -> bool:
    """Whether berg's toolset bundles load on demand.

    The plan store and the shared-context tools are the core of what
    makes berg berg, so they ride every request by default - and they are
    thirteen tool schemas, which is the whole inventory paid on every
    step of every turn. Deferring collapses each bundle to one catalog
    line the model LOADS in a single call, so the cost is paid only by a
    turn that actually needs it.

    A user can turn deferral on for both bundles::

        "defer_toolsets": true

    ``defer_toolsets`` absent means OFF: the tools ride every request,
    because they are the core of what makes berg berg.

    :return: True only when the config switches deferral on.
    """
    try:
        from berg_agents.config.settings import get_settings

        block = get_settings().model_dump().get("defer_toolsets")
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - logged below
        return True
    if block is None:
        # Default OFF: the plan and shared-context tools are ALWAYS
        # available, which is what makes berg berg. Measured with
        # deferring on, the turn still completes - the model reached for
        # the visible `plan_task`, and after one failed call adapted and
        # created the todo, with the panel rendering it. So this is a
        # cost trade, not a correctness one, and the default is the one
        # that keeps the core tools in front of the model.
        return False
    return bool(block)


def _retry_attempts() -> int:
    """How many times one model request is attempted.

    :return: ``BERG_AGENT_RETRY_ATTEMPTS``, or berg's default.
    """
    raw = (os.environ.get("BERG_AGENT_RETRY_ATTEMPTS") or "").strip()
    return int(raw) if raw.isdigit() and int(raw) > 0 else _RETRY_ATTEMPTS


def _retry_max_delay() -> float:
    """The longest wait before a model retry, in seconds.

    :return: ``BERG_AGENT_RETRY_MAX_DELAY``, or berg's default.
    """
    raw = (os.environ.get("BERG_AGENT_RETRY_MAX_DELAY") or "").strip()
    try:
        return float(raw) if raw else _RETRY_MAX_DELAY
    except ValueError:
        return _RETRY_MAX_DELAY


def _select_conversation_model(context: Any) -> Any:
    """The model this conversation's next request runs on.

    The run's own deps carry the model the conversation recorded — the
    choice the user made for THIS session, which a resume restores. An
    empty choice is the configured default, resolved exactly as a build
    with no ``model_id`` would.

    :param context: The pydantic-ai ``ModelSelectionContext``; its
        ``deps`` are this run's :class:`AgentDeps`.
    :return: A ready-to-run model instance.
    """
    from berg_agents.providers.models import resolve_model_instance

    picked = str(getattr(context.deps, "chat_model", "") or "")
    if picked:
        return resolve_model_instance(picked)
    # No choice on this run, so the agent keeps the model it was built
    # with - the tier model its own profile resolved, or the one the
    # caller named. Collapsing an empty choice to the configured default
    # flattened every agent onto one model, so a peer could never reach
    # the advanced model its complexity tier is configured for.
    return context.model


def authored_capabilities_dir() -> Path:
    """Directory holding runtime-authored capabilities.

    Deliberately the **global** config dir, not the project one: the
    harness requires the authored files to sit outside the workspace, or
    the model could rewrite them (and ``manifest.json``) with its own
    file tools and skip the validation ``author_capability`` performs. A
    project-local directory would be inside the workspace by definition.

    :return: ``~/.berg-agents/authored`` (``BERG_AGENTS_CONFIG_DIR``
        overrides the root).
    """
    from berg_agents.config.paths import global_config_dir

    return global_config_dir() / "authored"


def disabled_skills() -> list[str]:
    """Skill names withheld from the model, from settings.

    One source for the toggle: the config file's ``disabled_skills``
    list. Bare names, the way the catalog and the harness's own
    ``Skills`` capability name a skill (``lat-md``), NOT the old
    ``skill-<name>`` plugin ids — that spelling came from the retired
    skill-as-plugin adapter and never matched anything.

    :return: Skill names to exclude; empty when the list is unset.
    """
    from berg_agents.config.settings import get_settings

    return [str(name) for name in (get_settings().disabled_skills or [])]


@dataclasses.dataclass
class AgentProfile:
    """What one agent genuinely contributes to the shared assembly.

    Everything here is a what difference between agents, and everything not
    here is shared: the model and its request options, the prompt's
    operational blocks, the file and workspace tools, and berg's capability
    list were being repeated in five bodies. That is what this removes.

    Attributes:
        name: Labels the agent's run span; ``None`` is the generalist's.
        deps_type: The run context type this agent's tools read.
        output_type: What the run returns. ``str`` for a free-form answer,
            a model class where the agent must return a decision.
        instructions: The agent's own instructions, replacing the
            configured base prompt. ``None`` keeps the base prompt.
        read_only: When True the file tools' mutating half is absent rather
            than merely discouraged.
        workspace_tools: Whether this agent carries the workspace tools
            (the console surface). Guardian and the planner deliberately
            have no store of their own.
        plugin_tools_as_tools: Plugin tools as plain functions rather than
            through a toolset.
        share_context_tools: Whether the shared-context write/append tools
            are offered.
        mcp_toolsets: Whether the configured MCP servers are mounted.
        tool_guardrail: Approval over the runtime capability authoring.
        retries: Per-channel retry budget.
        tool_factory: Attaches the agent's OWN tools, and only those that
            need the built agent to close over. Called after construction, so
            a profile without one simply contributes nothing.
    """

    name: str | None = None
    deps_type: Any = AgentDeps
    output_type: Any = str
    instructions: str | None = None
    read_only: bool = False
    workspace_tools: bool = True
    plugin_tools_as_tools: bool = False
    share_context_tools: bool = True
    mcp_toolsets: bool = True
    tool_guardrail: bool = True
    retries: dict[str, int] = dataclasses.field(
        default_factory=lambda: {"output": 3, "tools": 3}
    )
    tool_factory: Any | None = None
    #: Whether this agent records its file writes/edits into
    #: ``deps.changes`` (the implementer's ground truth). Off for others.
    record_changes: bool = False
    #: Whether ``execute`` is offered to the model. The orchestrator
    #: reads the repo, it does not shell out in the workspace.
    allow_shell: bool = True
    #: The remaining berg capabilities, each off for an agent whose job is
    #: narrow enough that the capability would be noise. Default on: they
    #: are the base
    web_tools: bool = True
    context_capabilities: bool = True
    skills: bool = True
    ask_user: bool = True
    runaway_guard: bool = True
    wall_clock_guard: bool = True
    tool_search: bool = True
    delegation: bool = True
    capability_authoring: bool = True
    #: Cross-agent message sharing passes a prior run's messages in; this
    #: keeps this agent's own system prompt at their head.
    reinject_prompt: bool = False
    model_retries: bool = True


def _retries_for_deep(agent_kwargs: dict[str, Any], profile: Any) -> int:
    """The tool-retry budget the deep entry point binds.

    ``create_deep_agent`` takes an int, so only the tools channel
    crosses - berg's profile carries both, and a spec's declared budget
    arrives in agent_kwargs as an int or a two-channel dict. A file that
    declares a budget is the user's choice, so it wins over the
    profile's default.

    :param agent_kwargs: The assembly's kwargs, possibly carrying the
        spec's declared budget.
    :param profile: The agent profile, whose tools channel is berg's
        default.
    :return: The tools-channel budget to bind.
    """
    declared = agent_kwargs.get("retries")
    if isinstance(declared, dict):
        return int(declared.get("tools", 3))
    if isinstance(declared, int) and not isinstance(declared, bool):
        return int(declared)
    return int(profile.retries.get("tools", 3))


def _deep_agent_for_one_path(
    agent_kwargs: dict[str, Any],
    *,
    profile: Any,
    session_id: str | None,
    root_dir: str,
    inside_delegation: bool = False,
) -> Any:
    """Build ANY berg agent through pydantic-deep's entry point.

    One call gives the agent the subagent engine, the team surface and the
    checkpoint tools wired by the library itself: a team member is a
    registered subagent, so it has something to run, and both surfaces
    share one registry and task manager. Berg keeps only the host pieces
    that the entry point cannot express - its deps, its model, its prompt,
    its capabilities, its file tools, the approval gate, the Postgres
    message bus, and the peer factory that builds a full berg agent.

    The deep agent's own todo, plan, filesystem, memory, skills, monitor,
    history, context-manager and thinking bundles stay OFF: berg has its
    own plans, shared context, workspace tools, compaction chain, guards
    and tool search. Checkpointing rides berg's own
    ``CheckpointMiddleware`` capability, so it is not enabled here a
    second time.

    :param agent_kwargs: The assembly's already-enumerated constructor
        arguments - every key is one the constructor names.
    :param profile: The agent profile, for its two retry budgets.
    :param session_id: The session this agent runs as.
    :param root_dir: Workspace root the project resolves from.
    :return: The configured deep agent.
    """
    from berg_agents.agents.monitor_queue import shared_message_queue
    from berg_agents.coordination.bus import BergMessageBus
    from berg_agents.coordination.subagents import (
        BergCoordinationRegistry,
        berg_default_model,
        berg_model_ids,
        berg_roster_configs,
        bind_team_shared_todo_list,
        peer_factory,
        remember_task_manager,
        shared_registry,
    )
    from berg_agents.plans.store import plans_dir
    from pydantic_deep import create_deep_agent
    from subagents_pydantic_ai.factory import create_agent_factory_toolset

    # One construction path, per-profile flags. A coordinating agent gets
    # the subagent engine and teams; a peer or a narrow agent gets neither.
    # That is what the flags are for - not a second Agent(...) branch.
    coordinating = profile.delegation and not inside_delegation

    # A coordinating agent gets the registry that upgrades a team member to a
    # berg peer; everything else keeps the process-wide one.
    registry = (
        BergCoordinationRegistry(session_id=session_id or "", root_dir=root_dir)
        if coordinating
        else shared_registry()
    )
    if coordinating:
        # Teams share berg's CollabTodo store, not the library's in-memory
        # list. The library builds AgentTeam without shared_todos; the one
        # seam is the AgentTeam symbol spawn_team resolves at call time,
        # swapped once per process (idempotent) and bound to this root.
        bind_team_shared_todo_list(root_dir)
        # The deep-todo toolset ships with subtasks off, dropping the
        # parent_id hierarchy in write_todos before berg's store ever
        # sees it. Force it on at the same kind of seam: berg's file
        # checklist is authoritative for todos.
        from berg_agents.plans.adapter import enable_deep_todo_subtasks

        enable_deep_todo_subtasks()
    factory = peer_factory(session_id or "", root_dir)
    toolsets = list(agent_kwargs.get("toolsets") or [])
    if coordinating:
        # The deep agent's subagent toolset runs in task-only mode, so it
        # does not expose create_agent. The separate factory toolset does -
        # and it shares the registry, so an agent created at runtime is
        # immediately addressable by task() and by team members.
        toolsets.append(
            create_agent_factory_toolset(
                registry=registry,
                allowed_models=berg_model_ids() or None,
                default_model=berg_default_model() or None,
                default_agent_factory=factory,
                id="berg-agent-factory",
            )
        )

    # Switch the workspace, do not remove it. Berg already built a real
    # LocalWorkspace for this run - file tools, commands, plans, memory and
    # uploads all resolve against it. Hand that exact capability to the
    # deep agent as its workspace, instead of letting it default to an
    # in-memory StateWorkspace or disabling it with False. It is removed
    # from the ordinary capability list only so it is attached once: two
    # capabilities that both select a workspace for a run are refused by
    # pydantic-ai ("for_run changed the workspace this run selected").
    from pydantic_ai.capabilities import LocalWorkspace

    capabilities = list(agent_kwargs.get("capabilities") or [])
    workspace = next(
        (c for c in capabilities if isinstance(c, LocalWorkspace)), None
    )
    if workspace is not None:
        capabilities.remove(workspace)

    from berg_agents.coordination.subagents import BergIdleTeamCapability

    if coordinating:
        # The deep agent builds its own team toolset in a closure; this
        # capability finds it on the first model request and arms spawn_team
        # to dissolve an idle team instead of refusing a new one.
        capabilities.append(BergIdleTeamCapability())

    # Price by the provider and model the user configured, not the wire
    # name pydantic-ai gives an OpenAI-compatible model. The library's
    # CostTracking is switched off for the deep agent and replaced with
    # berg's one subclass (same lifecycle, configured identity lookup);
    # this touches no endpoint, credentials or wire protocol.
    from berg_agents.providers.pricing import BergCostTracking
    from pydantic_ai_shields import CostTracking

    if not any(isinstance(c, CostTracking) for c in capabilities):
        capabilities.append(BergCostTracking())

    # The console capability parks on DeferredToolRequests, so the output
    # union is stated here for every agent it rides.
    from pydantic_ai.messages import DeferredToolRequests

    # Declared once, above the branches: the union carries types and the
    # deferred-request sentinel together, so the list is not narrowed to
    # whatever the first branch happened to build.
    types: list[Any]
    output_type = agent_kwargs.get("output_type")
    if isinstance(output_type, list):
        types = list(output_type)
    elif output_type is not None:
        types = [output_type]
    else:
        types = [str]
    if DeferredToolRequests not in types:
        types.append(DeferredToolRequests)
    output_type = types

    # ``end_strategy`` is not one of create_deep_agent's named params, but
    # the entry point forwards **agent_kwargs to the Agent constructor,
    # so a spec's declared end strategy crosses the same path rather than
    # being dropped.
    deep_extra: dict[str, Any] = {}
    if agent_kwargs.get("end_strategy") is not None:
        deep_extra["end_strategy"] = agent_kwargs["end_strategy"]

    instructions = agent_kwargs.get("system_prompt")
    if coordinating:
        # Keep the team's assignment and the lead's own task tool from
        # doing the same work twice. The structural guard in
        # CoordinationGate refuses an exact duplicate; the instruction
        # covers the near-duplicates a model would otherwise re-delegate.
        coordination_note = (
            "When you assign work to a team member with assign_task, that "
            "member is already running it in the background. Do not delegate "
            "the same work again with task or start another member for it: "
            "use check_teammates to follow the assignment, and wait for its "
            "result before deciding what comes next. read_todos takes no "
            "arguments (there is no status filter); the shared task list's "
            "status is what check_teammates reports."
        )
        instructions = (
            f"{instructions}\n\n{coordination_note}"
            if instructions
            else coordination_note
        )
    agent = create_deep_agent(
        model=agent_kwargs["model"],
        deps_type=agent_kwargs["deps_type"],
        instructions=instructions,
        output_type=output_type,
        model_settings=agent_kwargs.get("model_settings"),
        tool_timeout=agent_kwargs.get("tool_timeout"),
        tools=list(agent_kwargs.get("tools") or []),
        toolsets=toolsets,
        capabilities=capabilities,
        workspace=workspace,
        # The entry point binds ``retries`` to an int for its own console
        # toolset, which also sets both of the agent's retry budgets, so
        # only the tools channel crosses. A spec's declared budget lands
        # in agent_kwargs and wins; berg's profile channel is the default.
        retries=_retries_for_deep(agent_kwargs, profile),
        subagent_registry=registry,
        # The whole roster, including the agent doing the coordinating: a
        # coordinator asking for a peer of its own kind is normal, and
        # ``max_nesting_depth`` bounds the nesting. Configs go into the
        # toolset's own compiled namespace, so seven roster peers cost the
        # shared registry nothing and a user still gets the full agent cap.
        subagents=(
            berg_roster_configs(session_id or "", root_dir)
            if coordinating
            else None
        ),
        include_subagents=coordinating,
        include_teams=coordinating,
        include_checkpoints=False,
        # The one queue monitor events steer into; the turn's deps carry
        # the same instance (see agents/monitor_queue.py). Per session,
        # so one session's steering never lands in another's run.
        message_queue=shared_message_queue(session_id or ""),
        # No entry-point console: berg's ConsoleCapability owns the file
        # tools for every agent (see _assemble).
        include_filesystem=False,
        include_execute=False,
        interrupt_on={},
        # Teams coordinate over the shared todo list: assigning a task
        # creates a SharedTodoItem and finishing closes it, which is how
        # the lead can see member progress instead of losing the thread.
        include_todo=coordinating,
        include_plan=False,
        # Owned by berg's CollabTodo capability: plan documents land beside
        # the per-item todos, never in a library default workspace.
        plans_dir=str(plans_dir(root_dir)),
        include_memory=False,
        include_skills=False,
        include_current_todos=coordinating,
        include_improve=True,
        # Monitoring watches long-lived commands and steers their output
        # back into the run; only shell-spawning profiles get it.
        include_monitoring=bool(profile.allow_shell and not profile.read_only),
        include_builtin_subagents=False,
        include_history_archive=False,
        web_search=False,
        web_fetch=False,
        tool_search=False,
        eviction_token_limit=None,
        patch_tool_calls=False,
        stuck_loop_detection=False,
        # Both default to ON. Off because berg already has its own
        # compaction chain (FallbackCompaction/CompactOnRequest, plus the
        # report and warn capabilities), and a second one on the same
        # conversation is a duplicate; ``thinking`` is a budget nobody
        # configured.
        context_manager=False,
        thinking=False,
        # berg's BergCostTracking capability above replaces the library's
        # default one: it resolves prices from configured provider/model.
        cost_tracking=False,
        **deep_extra,
    )
    # The task manager is the one seam the library exposes for the bus
    # (``agent._task_manager``); a delegated peer registers on it as
    # ``subagent-{task_id}`` and steering is delivered through it.
    manager = getattr(agent, "_task_manager", None)
    if coordinating and manager is not None:
        manager.message_bus = BergMessageBus(root_dir=root_dir)
        remember_task_manager(session_id or "", manager)
    return agent


def build_agent(
    agent: str = DEFAULT_AGENT,
    *,
    model_id: str | None = None,
    cfg: dict[str, Any] | None = None,
    complexity: str | None = None,
    root_dir: str | Path | None = None,
    active_agent: str | None = None,
    active_agent_description: str | None = None,
    session_id: str | None = None,
    instructions: str | None = None,
    extra_instructions: str | None = None,
    spec: Any | None = None,
    plugin_tools: list[Any] | None = None,
    capabilities: list[Any] | None = None,
    agent_models: dict[str, str] | None = None,
    _card: Any | None = None,
    _inside_delegation: bool | None = None,
) -> Any:
    """Build one agent, whatever kind it is.

    :param agent: Roster name of the agent to build. Defaults to the
        generalist. A user-installed agent's name is just as valid.
    :param model_id: Model the agent runs on; the configured default when
        None.
    :param cfg: Plain configuration override for model resolution; the
        global settings when None.
    :param complexity: Drives tier selection for an agent that resolves its
        model from a complexity tier - used when no ``model_id`` is named.
    :param root_dir: Workspace root the agent's file tools bind to.
    :param active_agent: The agent the user has chosen to run as, which
        will be used to configure the agent's behavior.
    :param active_agent_description: The description of the agent the user has chosen to run as.
    :param session_id: The session this agent runs as. NOT optional for a
        coordinated run: the session-scoped capabilities - the runaway
        guard's counters, coordination's inbox - are per session, so the id
        is what makes a run separately owned rather than a child bound to
        whoever started it.
    :param instructions: Explicit instructions, replacing the agent's own.
    :param extra_instructions: APPENDED rather than replacing, for the one
        thing a caller needs to add - so it never has to restate the
        defaults to say so.
    :param spec: A user-installed agent's spec. Present means the spec's
        own assembly is used, so an installed agent and a built-in reach the
        same place by different data.
    :param plugin_tools: Plugin tools for this role, already session-bound.
    :param capabilities: Extra capabilities, merged rather than replacing
        the agent's own.
    :param agent_models: Per-agent model choices this session made; the
        agent reads its own row and falls back to the tier default.
    :param _card: The registry card that addressed this build, when one did.
        Its ``preferred_complexity`` is the agent's own default, so a caller
        that never named one still gets the card's.
    :param _inside_delegation: True when this build is a delegated subagent,
        so the delegation guard is not applied again. The guard is only for
        the first agent in a delegation tree, so a delegated peer does not
        pause for approval on its own delegated tasks.
    :return: A configured pydantic-ai ``Agent``.
    :raises TypeError: For a keyword this builder does not name - and that is
        the point. There is no catch-all: ``agent_kwargs`` below is assembled
        deliberately, so an unsupported keyword fails HERE, at the call that
        used it, instead of being dropped in construction. Two agents lost
        their own tools that way during the consolidation, which is why
        ``tests/test_build_agent_strictness.py`` guards it.
    :raises NotImplementedError: When the name is not a buildable agent.
    """
    if spec is not None:
        # A user-installed agent is built by the same assembly as a built-in
        # one - the spec is the source of its own choices and berg's
        # capabilities are merged with them, which is what makes an installed
        # agent just as valid as general.
        return _build_general(
            model_id,
            cfg=cfg,
            complexity=complexity,
            _inside_delegation=_inside_delegation,
            root_dir=root_dir,
            active_agent=active_agent,
            active_agent_description=active_agent_description,
            session_id=session_id,
            instructions=instructions,
            extra_instructions=extra_instructions,
            spec=spec,
            plugin_tools=plugin_tools,
            capabilities=capabilities,
            agent_models=agent_models,
            card=_card,
        )

    builder = _BUILDERS.get(agent or DEFAULT_AGENT)
    if builder is None:
        # Not a built-in. A user-installed agent is the remaining case, and
        # it is resolved by NAME through this same entry point - which is
        # what "an installed agent is just as valid as general" has to mean.
        # Without it the agent appeared in the roster and the selector, and
        # then failed here with "not a buildable agent": selectable, but not
        # buildable. Every path that reaches for an agent by name would hit
        # that wall.
        spec = _spec_for(agent)
        if spec is None:
            raise NotImplementedError(
                f"{agent!r} is not a buildable agent: known agents are "
                f"{', '.join(sorted(_BUILDERS))}"
            )
        return _build_general(
            model_id,
            cfg=cfg,
            complexity=complexity,
            _inside_delegation=_inside_delegation,
            root_dir=root_dir,
            active_agent=active_agent,
            active_agent_description=active_agent_description,
            session_id=session_id,
            instructions=instructions,
            extra_instructions=extra_instructions,
            spec=spec,
            plugin_tools=plugin_tools,
            capabilities=capabilities,
            agent_models=agent_models,
            card=_card,
        )
    return builder(
        model_id,
        cfg=cfg,
        complexity=complexity,
        # Forwarded, not dropped: this entry point used to accept it and
        # then never pass it on, so the delegate's build ran with the flag
        # unset and carried the coordination capability it exists to drop
        # - a delegation tree with no exit.
        _inside_delegation=_inside_delegation,
        root_dir=root_dir,
        active_agent=active_agent,
        active_agent_description=active_agent_description,
        session_id=session_id,
        instructions=instructions,
        plugin_tools=plugin_tools,
        capabilities=capabilities,
        agent_models=agent_models,
        card=_card,
    )


def _shared(**kwargs: Any) -> dict[str, Any]:
    """The kwargs every builder takes, from the ones build_agent was given.


    Five builders still have four different signatures - the fragmentation
    this whole module exists to remove. Until each is absorbed, the one
    entry point has to adapt, and it does so from their ACTUAL signatures
    rather than by passing everything and catching a TypeError: an unexpected
    keyword is a real bug, not a shape to guess at.
    """
    wanted = (
        "root_dir",
        "instructions",
        "extra_instructions",
        "session_id",
        "plugin_tools",
        "capabilities",
        "active_agent",
        "active_agent_description",
        "cfg",
        "complexity",
        # The delegation-cycle guard, forwarded from the delegate's build.
        "_inside_delegation",
        # A user-installed agent's own spec. Absent from this list, the
        # spec stopped here: _assemble never saw it, so Agent.from_spec
        # was never reached, and every field the spec declared beyond
        # name/model/instructions - retries, model_settings,
        # tool_timeout, end_strategy, output - was silently dropped.
        # That is the whole of why a spec agent felt vanilla.
        "spec",
    )
    return {
        name: kwargs[name] for name in wanted if kwargs.get(name) is not None
    }


def _assemble(
    profile: AgentProfile, model_id: str | None, **kwargs: Any
) -> Any:
    """The ONE assembly, driven by a profile.

    Resolve the model and its request options; build the prompt from
    settings (or the profile's own instructions) plus the tool inventory
    derived from the toolset actually built with; then construct the agent
    with berg's capability list - turn shape, context, skills, ask-user, the
    runaway and wall-clock guards, capability authoring behind a guardrail,
    tool search, retries, and the per-conversation model selector.

    Every difference between agents is a field on ``profile``, so the
    skeleton exists once. A persona rides as DATA too: ``active_agent`` and
    its description shape the prompt, so an agent with no persona is simply
    the generalist.

    ``model_id`` leads as a positional parameter because every caller used
    to pass one positionally; the rest arrive by keyword.
    """
    root_dir = kwargs.get("root_dir") or "."
    plugin_tools = kwargs.get("plugin_tools")
    active_agent = kwargs.get("active_agent")
    active_agent_description = kwargs.get("active_agent_description")
    session_id = kwargs.get("session_id")
    instructions = kwargs.get("instructions")
    spec = kwargs.get("spec")
    if instructions is None and spec is not None:
        # A spec's own instructions replace the configured base prompt,
        # exactly as an explicit instructions kwarg does - the file is
        # the agent's own voice. The by-name path resolves the spec
        # itself and passes no instructions kwarg, so without this the
        # spec's prompt would never reach the prompt.
        instructions = getattr(spec, "instructions", None)
    # Peers keep ``ask_user``: a park inside a delegated run is raised in
    # the parent's run by the library (``_execution._suspension_signal``),
    # so it reaches the same approval card. The library's injected
    # ``ask_parent`` covers a clarification the delegating agent can answer
    # itself; this covers one it cannot.
    inside_delegation = kwargs.get("_inside_delegation")
    ask_user = profile.ask_user
    # An explicit append wins over the profile's own instructions, because
    # the caller is adding to what THIS agent would say, not to the base.
    extra = kwargs.get("extra_instructions")
    if extra:
        base = (
            instructions if instructions is not None else profile.instructions
        )
        instructions = f"{base}\n\n{extra}" if base else extra
    capabilities = kwargs.get("capabilities")
    cfg = kwargs.get("cfg")
    # Set when this build is the DELEGATE inside a delegation. It drops the
    # delegation capability, so a delegate whose profile carries it builds
    # nothing further. The keyword keeps its underscore (a caller outside
    # berg cannot set it by accident).

    from pathlib import Path

    from berg_agents.capabilities.ask_user_repair import AskUserRepair
    from berg_agents.capabilities.authoring_gate import authoring_gate
    from berg_agents.capabilities.context_capabilities import (
        build_context_capabilities,
    )
    from berg_agents.capabilities.runaway_guard import RunawayGuard
    from berg_agents.capabilities.shared_context_tools import SharedContextTools
    from berg_agents.capabilities.tool_argument_correction import (
        ToolArgumentCorrection,
    )
    from berg_agents.capabilities.tool_search import tool_search_capability
    from berg_agents.capabilities.turn_shape import build_turn_shape_capability
    from berg_agents.capabilities.wall_clock_guard import WallClockGuard
    from berg_agents.capabilities.web_backends import (
        make_web_fetch,
        make_web_search,
    )
    from berg_agents.config.paths import skills_dirs
    from berg_agents.config.settings import get_settings
    from berg_agents.core.shared_context import SharedContext
    from berg_agents.plans.adapter import PlanTodoSync
    from berg_agents.plans.capability import PlanTools
    from berg_agents.providers.models import resolve_agent_model
    from berg_agents.tools.mcp_toolsets import build_mcp_toolsets
    from berg_agents.tools.tool_spec import specs_from_toolset
    from pydantic_ai.capabilities import (
        CombinedCapability,
        HandleDeferredToolCalls,
        LocalWorkspace,
        SelectModel,
        WebFetch,
        WebSearch,
    )
    from pydantic_ai.messages import DeferredToolRequests
    from pydantic_ai_harness import LabelCrossModelHistory
    from pydantic_ai_harness.ask_user import AskUser
    from pydantic_ai_harness.capability_creation import CapabilityCreation
    from pydantic_ai_harness.skills import Skills

    # One call resolves the model AND its per-model request options:
    # resolve_agent_model reads bergagents.jsonc and returns a
    # fully-configured OpenAIChatModel alongside the options (a
    # chat_template override for strict templates, for example) that ride
    # the request as extra_body - request payload, not client
    # construction, so they cannot live on the model.
    model, extra_body = resolve_agent_model(model_id or "", cfg)

    # Build the system prompt from settings (config-driven, not hardcoded).
    settings = get_settings()
    # An explicit instructions string replaces the configured base prompt:
    # a spec-defined agent carries its own, and the operational blocks
    # below (shared context, ask_user contract) still apply to it.
    system_prompt = (
        instructions
        if instructions is not None
        else (
            profile.instructions
            if profile.instructions is not None
            else (
                settings.system_prompt.format(root_dir=root_dir)
                if f"{root_dir}" in settings.system_prompt
                else settings.system_prompt
            )
        )
    )
    # The console capability is built BEFORE the prompt, because the tool
    # inventory is derived from it: the specs THIS agent is actually built
    # with, so the prompt cannot name a tool or a parameter the toolset does
    # not have. Generated, never hand-maintained — a hand-written list goes
    # stale, and a stale list makes the model send keys the tools reject,
    # which is the stall this replaced. (The file and shell tools are the
    # console capability's; see agents/console_gate.py.)
    # Plan tools are a capability (berg_agents/plans.PlanTools), attached
    # to the capability list below.
    from berg_agents.agents.console_gate import (
        ChangeLedger,
        berg_console_capability,
    )

    console_capability = berg_console_capability(profile)

    from berg_agents.tools.tool_spec import fill_tool_inventory

    inventory = [*specs_from_toolset(console_capability.get_toolset())]
    system_prompt = fill_tool_inventory(system_prompt, inventory)

    # Active agent routing: when the user has chosen an agent (via
    # /api/agents/active), this turn runs as that agent - its persona
    # and preferred complexity shape the prompt. Mirrors model selection.
    active_agent = (active_agent or "").strip() or None
    if active_agent:
        persona = f"You are acting as the '{active_agent}' agent."
        if active_agent_description:
            persona = f"{persona} {active_agent_description}"
        system_prompt = (
            f"{persona}\n\n{system_prompt}" if system_prompt else persona
        )

    # Shared Context: the shared foundation this agent leverages.
    # Rendered fresh per request (this builder runs per /api/chat/stream),
    # project scope shadowing global. The block below is the read path;
    # the two tools are the contribution path (author + why recorded).
    # ``root_dir`` arrives as a str (it is interpolated into the prompt
    # above); the resolver takes a Path, so convert once here rather than
    # rely on the callee tolerating either.
    shared_context = SharedContext.resolve(Path(root_dir))
    rendered_context = shared_context.render()
    if rendered_context:
        system_prompt += (
            "\n\n# Shared context (shared knowledge with the user; project "
            "shadows global)\n"
            f"{rendered_context}\n\n"
            "This is shared working context, kept as plain files that both "
            "you and the user read and contribute to. Read it first; it "
            "holds preferences, knowledge, research, work-notes, task-state, "
            "files, notes and learnings. Keep it current: use "
            "write_shared_context / append_shared_context to record durable "
            "facts, preferences, knowledge, research findings, work notes, "
            "and what/why learnings (always say why). When something durable "
            "turns out to be true, write it here instead of establishing "
            "it again later."
        )

    # The ask_user_question schema is strict (extra fields are rejected) and
    # its limits are short, but nothing in the model's context states them:
    # an underspecified call fails validation, is retried verbatim, and the
    # run dies at the retry limit. State the contract explicitly, taken from
    # the harness constants so the text cannot drift from what is enforced.
    #
    # Only for agents that carry the tool: naming a contract an agent has
    # no way to honour invites a call that cannot exist.
    try:
        if not ask_user:
            raise RuntimeError("ask_user is off for this profile")
        # Private module: these constants are not re-exported publicly, and
        # binding the prompt to them is what stops the text drifting from what
        # the harness actually enforces.
        from pydantic_ai_harness.ask_user._types import (  # ruff: ignore[import-private-name]
            MAX_HEADER_LENGTH,
            MAX_OPTIONS,
            MAX_QUESTION_LENGTH,
            MIN_OPTIONS,
        )

        system_prompt += (
            "\n\n# ask_user_question\n"
            "Call `ask_user_question` only when you genuinely cannot proceed "
            "without an answer, and keep the call strictly to this shape:\n"
            "`ask_user_question(questions=[{header, question, options, "
            "multi_select}])`\n"
            "Each question object has exactly these keys:\n"
            f"- header: short label, at most {MAX_HEADER_LENGTH} characters, "
            "must be unique within the call (it is the answer's key).\n"
            f"- question: the full question text, at most "
            f"{MAX_QUESTION_LENGTH} characters.\n"
            f"- options: {MIN_OPTIONS} to {MAX_OPTIONS} choices, each "
            "{label, description}; labels must be unique and at most 50 "
            "characters.\n"
            "- multi_select: true or false.\n"
            "Do NOT add any other key (for example `id` or `tool`); unknown "
            "keys are rejected. Ask in prose instead of calling the tool when "
            "a short clarifying sentence would do."
        )
    except Exception as exc:  # NOTE: never let prompt text break agent build.
        # Logged, not swallowed in silence: a silent failure here leaves the
        # model with no ask_user contract and no sign of why.
        logger.warning("ask_user contract unavailable: {}", exc)

    # A spec agent is assembled by pydantic-ai's own from_spec, so its
    # declared capabilities (WebSearch, Thinking, an MCP server, ...) are
    # built by the library and MERGED with berg's list below - one
    # assembly path, with the spec as the source of the agent's own
    # choices. Everything berg needs stays identical: the model always
    # comes from berg's provider registry, never a provider-name string
    # pydantic-ai would have to guess.
    # ``output_type``, ``usage_limits`` and the deferred-tool output are
    # NOT set here: the chat endpoint passes them per run, and from_spec
    # accepts no such keyword.
    # Every key below is one the constructor accepts AND that this assembly
    # reasons about. The set is deliberately enumerated rather than a
    # ``**kwargs`` passthrough: a keyword nobody named is how an agent's own
    # tools vanished during the consolidation. Adding a constructor parameter
    # means adding it here, where it can be seen, not forwarding a dict
    # through. `tests/test_build_agent_strictness.py` guards the rule.
    agent_kwargs: dict[str, Any] = {
        "model": model,
        "deps_type": profile.deps_type,
        "system_prompt": system_prompt,
        # A profile that can park on a deferred call must be able to end
        # on one. ``create_deep_agent`` unions the library's
        # ``DeferredToolRequests`` into the output type, but only when the
        # agent has interrupt tools - and the read-only profiles (the
        # planner, the guardian) have none, so a peer built from one that
        # called ``ask_user`` died with "A deferred tool call was
        # present, but DeferredToolRequests is not among output types".
        # The union is what makes parking an end state instead of an
        # error, and it costs nothing on the normal path: a run that
        # finishes normally still returns its own output type.
        "output_type": (
            [profile.output_type, DeferredToolRequests]
            if ask_user
            else profile.output_type
        ),
        "tool_timeout": 30,
        # Two output retries so one malformed tool call gets a
        # recovery chance instead of failing the whole turn.
        # NOTE: no approval-handling capability here on purpose.
        # Tools flagged requires_approval (execute, edit_file,
        # write_file, implement_task) pause the run as
        # DeferredToolRequests; the chat endpoint declares that
        # output type so the VercelAIAdapter streams an approval
        # request, and the frontend answers it with an approval
        # response. Every approval is collected through the UI.
        # Output retries cover malformed final answers. Tool retries get
        # their own, larger budget: a wrong tool call is usually a schema
        # mistake the model can fix when it sees the validation error, and
        # the library default of 1 kills the whole run on the first miss.
        "retries": dict(profile.retries),
        # Per-model request options as extra_body (e.g. a strict chat
        # template override). None when the model declares none, so the
        # provider's own defaults apply byte-for-byte.
        "model_settings": {"extra_body": extra_body} if extra_body else None,
        # NOTE: Enabled plugin tools. Empty by default — low-risk tools
        # need no HITL approval.
        "tools": [*(plugin_tools or [])],
        "toolsets": [*(build_mcp_toolsets() if profile.mcp_toolsets else [])],
        "capabilities": [
            # Turn-shape normalizer: one user turn per request. Strict
            # chat templates (Mistral/Devstral's Unsloth template) reject
            # two user turns in a row with a Jinja 500, and the memory
            # snapshot plus steering text produce exactly that shape.
            # Registered first so every later capability — compaction
            # included — sees the normalized history.
            *([cap] if (cap := build_turn_shape_capability()) else []),
            # Provider-adaptive web tools: provider-native first where
            # the model supports it, local implementation otherwise.
            # The local side tries the configured web backends in
            # order (settings.web_search_backends, default
            # duckduckgo → direct).
            *(
                [
                    # The two web tools as ONE loadable bundle. They
                    # always travel together - a search result is a URL,
                    # and a URL is a fetch - so collapsing them to one
                    # catalog entry means one load brings both, and the
                    # whole pair stops riding every request. The local
                    # backends are a callable chain a spec file cannot
                    # hold, which is why this stays berg's construction
                    # and the file never names it: the bundle rides in
                    # the assembly, not in the spec.
                    CombinedCapability(
                        [
                            WebSearch(
                                local=make_web_search(
                                    settings.web_search_backends
                                ),
                                id="chat-web_search",
                            ),
                            WebFetch(
                                local=make_web_fetch(
                                    settings.web_search_backends
                                ),
                                id="chat-web_fetch",
                            )],
                        id="web-tools",
                        description=_WEB_TOOLS_CATALOG,
                        defer_loading=_defer_web_tools(),
                    )
                ]
                if profile.web_tools
                else []
            ),
            # NOTE: There is deliberately no ``Planning`` capability here.
            # The plan is owned by the plan store, whose tools are berg's
            # own and whose list the user can edit.
            # Context, memory, and recall: tiered compaction (keeps the
            # history inside the context window), a persistent Markdown
            # notebook, and step persistence + conversation search so
            # the model can recall what compaction or an earlier run
            # dropped. Compaction is registered before Memory because
            # compaction rewrites history persistently while Memory's
            # injected block is request-only.
            *(
                # The model this agent runs on, so compaction's fraction
                # triggers resolve against the window that model DECLARES
                # in config (providers.<name>.models.<id>.limit.context)
                # instead of the global fallback, which is wrong for
                # every model at once and leaves the gauge reporting
                # "resolved: false - this number is a guess".
                build_context_capabilities(Path(root_dir), model_id)
                if profile.context_capabilities
                else []
            ),
            # Skill libraries as deferred capabilities: the harness's own
            # Skills capability reads the search paths (global install
            # first, project after) and offers each SKILL.md to the model
            # until it loads one. Withheld skills come from settings
            # (``disabled_skills``), named as the catalog names them.
            *(
                [
                    Skills(
                        directories=skills_dirs(),
                        exclude=sorted(disabled_skills()),
                        missing_directories="skip",
                    )
                ]
                if profile.skills
                else []
            ),
            # Let the model ask the user a question mid-run. With no
            # answerer the call defers, so the run pauses as a
            # DeferredToolRequests and the answer comes back through the
            # same approval batch as every other user decision - one
            # HITL surface, not a second one.
            *(
                [
                    AskUser(answerer=None, id="chat-ask_user"),
                    # A local model writes headers the harness's
                    # 25-character limit rejects, and pydantic-ai's three
                    # retries all carry the same over-long header - so the
                    # turn dies as a tool retry error while the question
                    # itself was fine. This brings such a call inside the
                    # harness's own limits instead.
                    AskUserRepair(id="chat-ask_user_repair")]
                if ask_user
                else []
            ),
            # Two-stage check-in so a run cannot go on indefinitely
            # without the user having a say: an advisory reminder at the
            # configured limit, and a forced approval pause at twice it.
            # The count is persisted per session (the agent is rebuilt per
            # request) and is reset only when the agent yields control.
            *(
                [
                    RunawayGuard(
                        limit=settings.runaway_tool_call_limit,
                        session_id=session_id,
                        id="chat-runaway_guard",
                    )
                ]
                if profile.runaway_guard
                else []
            ),
            # Wall-clock ceiling: a run that has been executing past the
            # configured duration pauses on the next tool call, through the
            # same approval card as every other user decision. The count
            # guard above bounds *unattended tool calls*; this bounds *time*
            # (a slow provider, a tool that waits). Approving restarts the
            # clock, so a long session continues one stretch at a time.
            *(
                [
                    WallClockGuard(
                        limit_seconds=settings.run_max_duration_minutes * 60,
                        id="chat-wall_clock_guard",
                    )
                ]
                if profile.wall_clock_guard
                else []
            )]}
    # Runtime capability authoring. Three pieces, in this order:
    #   1. a writable LocalWorkspace, without which the harness refuses to
    #      start the run at all (it must know the code runs on this
    #      machine, not in a sandbox the model could escape);
    #   2. CapabilityCreation itself, whose tools let the model write,
    #      list and disable capabilities for the NEXT run;
    #   3. the authoring gate, which parks every authoring and disabling
    #      call on the user's approval card - model-written Python runs
    #      in this process, so nothing executes unseen.
    # The authored directory lives in the GLOBAL config dir on purpose:
    # it must sit outside the workspace, or the model could edit the
    # authored files and manifest with its own file tools and bypass
    # validation entirely.
    # Caller-supplied capabilities (the durable host's checkpointing and
    # recording), merged into berg's own list.
    if capabilities:
        agent_kwargs["capabilities"].extend(capabilities)

    agent_kwargs["capabilities"].extend([
        # The workspace every file tool acts on (the console capability's
        # tools resolve against it; containment and the operator-granted
        # authored-capabilities directory are enforced against it per call).
        # The authority entry grants the authored-capabilities
        # directory — outside the workspace on purpose — the 'operator'
        # authority CapabilityCreation demands, without loosening the
        # workspace root itself.
        LocalWorkspace(
            working_dir=root_dir,
            authority={
                ".": "operator",
                str(authored_capabilities_dir()): "operator"},
            defer_loading=False,
            read_only=profile.read_only,
        ),
        *(
            [
                CapabilityCreation(
                    directory=authored_capabilities_dir(),
                    id="chat-capability_creation",
                ),
                authoring_gate()]
            if profile.capability_authoring
            else []
        )])
    # Console tools through the capability, not the entry point's own
    # console: the compiled ruleset hides denied tools and checks per
    # path, and an "ask" verdict parks on the approval card (see
    # agents/console_gate.py). Attached here, in the one assembly, so a
    # spec-built agent carries it too. The change ledger rides along
    # only where the profile records its writes (the implementer).
    agent_kwargs["capabilities"].append(console_capability)
    if profile.record_changes:
        agent_kwargs["capabilities"].append(
            ChangeLedger(id="berg-change-ledger")
        )
    # Coordination: the one surface through which this agent reaches
    # another, built on subagents_pydantic_ai's SubAgentCapability. Every
    # agent carries it - coordination is a foundation, not a role - and
    # whether this profile reaches for it is its own flag. A DELEGATE
    # never carries it: its build drops the capability, because the
    # capability compiles its roster by calling this factory, and a
    # delegate that delegates rebuilds itself without exit.
    if profile.delegation and not inside_delegation:
        from berg_agents.coordination.gate import gate_capability

        # BergSubAgents is not attached here: the deep-agent construction
        # builds the subagent and team toolsets itself, on one registry and
        # one task manager. Attaching both would be two coordination
        # surfaces and a duplicate ``create_agent`` tool name. Its host
        # pieces - the peer factory, the bus and the live manager - are
        # wired by ``_deep_agent_for_coordination`` instead.
        #
        # The approval gate over the coordination tools, as a capability
        # rather than a wrapper around the toolset: a coordinating call
        # parks on the approval card and nothing answers it automatically.
        # Attached here because it is the agent's rule, not the toolset's -
        # and because a capability can gate toolsets berg did not build
        # (see coordination/gate.py).
        agent_kwargs["capabilities"].append(gate_capability())
    # Tool search over the whole inventory: this agent holds the workspace
    # tools, every skill, the MCP servers and the ask-user surface, and a
    # keyword search tool keeps that list from riding every request whole.
    # (Dropped from the list at construction when the spec declares a
    # ToolSearch of its own - see _spec_declared_names.)
    if profile.tool_search:
        agent_kwargs["capabilities"].append(tool_search_capability())
    # A transient model failure (rate limit, overload, 5xx, a dropped
    # connection) is the provider's hiccup, not the turn's: retry the same
    # model with backoff instead of ending the turn. RetryOnModelErrors is
    # an attempt inside the same request step, so the model never sees a
    # retry prompt and a ModelFallback would take over once these are used.
    agent_kwargs["capabilities"].extend(_config_gated_capabilities(profile))
    # Conversation checkpoints, over berg's Postgres, when config asks.
    agent_kwargs["capabilities"].extend(_checkpoint_capability(str(root_dir)))

    # The deferred-call handler. A run that parks on an approval ends with
    # DeferredToolRequests only if the schema it runs under admits them,
    # and a run whose deps carry an output_type that does not ends with
    # DeferredToolRequests, it ends instead
    # with "A deferred tool call was present, but DeferredToolRequests is
    # not among output types" - a turn that cannot park, so the approval
    # it was waiting for is never answered and the transcript dies there.
    # The capability is the library's own answer to that, and the handler
    # resolves NOTHING on purpose: berg's approvals are the user's to
    # give, through the HITL card, and a handler that answered them would
    # approve writes without her. The calls stay pending and bubble up as
    # the DeferredToolRequests the run loop already parks on.
    agent_kwargs["capabilities"].append(
        HandleDeferredToolCalls(
            handler=_defer_to_user, id="chat-handle_deferred_tool_calls"
        )
    )
    # The argument-correction guardrail: a tool call whose arguments fail
    # validation is answered with a retry naming the tool's expected
    # arguments and what the model sent, instead of the raw validation
    # dump the small local models read poorly. Fires at the first failure,
    # inside the retry budget, on every agent built here.
    agent_kwargs["capabilities"].append(ToolArgumentCorrection())
    # Shared context: the two tools that keep the shared sections current,
    # as a capability with a toolset of its own so they carry an id a
    # tool filter can name and appear in what this agent declares.
    defer = _defer_toolsets()
    if profile.share_context_tools:
        agent_kwargs["capabilities"].append(
            SharedContextTools(
                root_dir=root_dir,
                defer_loading=defer,
                description=_SHARED_CONTEXT_CATALOG,
            )
        )

    # The plan store's tools, as the same shape: a toolset with its own
    # id (``plan_tools``), so a tool filter can name the plan tools as a
    # unit and the agent's own list declares them. Bound to the project,
    # because the store's directory is resolved from it.
    #
    # A coordinating agent carries the deep-todo toolset instead (built by
    # create_deep_agent, subtasks enabled, synced by PlanTodoSync below):
    # two subtask surfaces on one agent collide on tool names
    # (``add_subtask``) and race on the same checklist. Peers, who get no
    # deep-todo toolset, keep the plan tools as their one todo surface.
    # The Todos panel reads the same files either way.
    if not (profile.delegation and not inside_delegation):
        agent_kwargs["capabilities"].append(
            PlanTools(
                root_dir=root_dir,
                defer_loading=defer,
                description=_PLAN_CATALOG,
            )
        )
    # Keep the coordinating agent's deep-todo list (and every peer's deps)
    # backed by the same Markdown files the Todos panel reads.
    agent_kwargs["capabilities"].append(PlanTodoSync(root_dir=root_dir))

    # The model this conversation runs under, answered per request step
    # rather than fixed at build time: a conversation records its choice,
    # and the picker can change it mid-conversation, so the next request
    # honours the new pick instead of the one the agent was built with.
    # An empty choice resolves to the configured default, exactly as a
    # build with no model_id does.
    agent_kwargs["capabilities"].append(
        SelectModel(selector=_select_conversation_model, id="chat-select_model")
    )
    # A conversation whose model was switched carries turns written by the
    # previous one. Without this the new model reads them as statements it
    # made itself; with it, it is told they are inherited context.
    agent_kwargs["capabilities"].append(
        LabelCrossModelHistory(id="chat-label_cross_model_history")
    )
    agent_kwargs["capabilities"].append(
        AnnounceCurrentTime(
            id="chat-announce_current_time",
            defer_loading=False,
            precision="date",
            timezone=UTC,
        )
    )
    agent_kwargs["capabilities"].append(
        ReportStaleFiles(id="chat-report_stale_files", defer_loading=False)
    )
    # A spec's declarations ride the ONE construction path. The declared
    # capabilities are resolved through the library's own resolver and
    # join berg's list - berg's own copies of the same name were dropped
    # by _apply_spec, because the library refuses two capabilities
    # sharing a native tool id - and the agent is built by the same deep
    # entry point as every other. The branch used to be pydantic-ai's
    # from_spec: a SECOND construction with no deep wiring, so a
    # user-installed agent had no subagent engine, no teams and no bus,
    # and was not the peer the roster promises it is.
    kwargs_for_construction = _apply_spec(spec, agent_kwargs)
    declared_capabilities = _spec_capability_instances(
        spec, kwargs_for_construction.get("deps_type")
    )
    _bind_session_scoped(declared_capabilities, session_id)
    kwargs_for_construction["capabilities"] = [
        *declared_capabilities,
        *(kwargs_for_construction.get("capabilities") or [])]
    agent = _deep_agent_for_one_path(
        kwargs_for_construction,
        profile=profile,
        session_id=session_id,
        root_dir=str(root_dir),
        inside_delegation=bool(inside_delegation),
    )

    # The agent's OWN tools, attached after construction so they can close
    # over it. Absent is the ordinary case: most agents add no tools of their
    # own beyond the ones berg and the toolset already contribute.
    if profile.tool_factory is not None:
        profile.tool_factory(agent)
    return agent


#: The fields berg always passes, and the spec field each one stands for.
#: The spec's own spelling wins when it declared the field; berg's value
#: is the default for every agent that declared none. Only fields berg
#: actually passes are listed - a field it never passes needs no guard,
#: and adding one would be a second place to keep in step.
_SPEC_FIELD_TO_BUILDER_ARG: dict[str, str] = {
    "retries": "retries",
    "model_settings": "model_settings",
    "tool_timeout": "tool_timeout",
    "end_strategy": "end_strategy",
    "deps_schema": "deps_type",
    "output_schema": "output_type",
    "instructions": "instructions"}


def _drop_spec_declared(
    spec: Any, agent_kwargs: dict[str, Any]
) -> dict[str, Any]:
    """The builder's kwargs, minus the ones this spec already declared.

    A spec that writes ``retries: 5`` means five. berg's ``retries`` is
    the default for agents with no opinion of their own, so it must not
    be passed over the top of a declared one - and it must still be
    passed for everything else, or berg's defaults stop applying to
    agents that never declared a field.

    :param spec: The spec being built from.
    :param agent_kwargs: The builder's kwargs, to be filtered.
    :return: The kwargs with the spec's declared fields removed.
    """
    try:
        # ``model_fields_set`` is the current name; the old
        # ``__fields_set__`` is deprecated and warned on every call, and
        # a deprecated attribute in the build path is a future breakage.
        declared = set(
            getattr(spec, "model_fields_set", None)
            or getattr(spec, "__fields_set__", None)
            or ()
        )
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - no fields, keep all
        return agent_kwargs
    drop = {
        arg
        for spec_field, arg in _SPEC_FIELD_TO_BUILDER_ARG.items()
        if spec_field in declared and arg in agent_kwargs
    }
    if not drop:
        return agent_kwargs
    return {
        key: value for key, value in agent_kwargs.items() if key not in drop
    }


def _spec_for(agent: str | None) -> Any | None:
    """A user-installed agent's spec, by name - or None for a built-in.

    Reads the spec directories the server reads, so the ONE entry point
    answers for a user's agent exactly as it does for a built-in: no
    second lookup, no caller that has to know which kind of agent it is
    holding.

    :param agent: The agent name to look up.
    :return: The ``AgentSpec``, or None when no spec declares this name.
    """
    if not agent:
        return None
    try:
        from berg_agents.agent_utilities import specs

        for spec_agent in specs.load_specs() + specs.load_profile_specs():
            if spec_agent.name == agent:
                return spec_agent.spec
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - naming only
        logger.debug("spec lookup for {} failed: {}", agent, exc)
    return None


#: The capability classes a user's spec may name beyond the library's
#: built-in declarable set.
#:
#: These are the LIBRARY classes berg constructs that are not in that
#: built-in list - the documented way to make a library capability usable
#: in a spec is exactly this parameter (see the Skills docs'
#: ``Agent.from_file(..., custom_capability_types=[Skills])``).
#:
#: Two classes are deliberately ABSENT, for two different reasons:
#:
#: * ``SubAgents`` — its ``get_serialization_name()`` returns None, the
#:   library stating it cannot be declared in a spec at all.
#: * berg's own ``RunawayGuard`` / ``WallClockGuard`` /
#:   ``DelegationApprovalGate`` — the spec registry requires
#:   ``@dataclass`` ("All custom capability classes must be decorated with
#:   ``@dataclass``"), and these three are plain classes with their own
#:   ``__init__``. Registering them as-is fails at the first spec build,
#:   so they are named here as the follow-up rather than included: making
#:   them dataclasses means moving ``RunawayGuard``'s ``max(1, int(limit))``
#:   clamp into ``__post_init__``, which is a behaviour change on the code
#:   that stops a runaway tool loop.
#:
#: Their ``from_spec`` classmethods are still added (taking only what a
#: spec can set, leaving ``session_id`` to berg), because that is the
#: other half and it is independent.
_SPEC_CAPABILITY_TYPES: Sequence[type[AbstractCapability[Any]]] = []
_SPEC_CAPABILITY_TYPES_READY = False


def _spec_capability_types() -> Sequence[type[AbstractCapability[Any]]]:
    """The capability types a spec may name, resolved once and cached.

    Imports are inside the function because ``berg_agents.agents`` is
    imported by these modules, so a module-level import would close a
    cycle - and because a missing optional dependency must leave the
    rest of the list usable rather than an import error at agent build.

    :return: The classes, in a stable order (the list is compared in
        tests, and an unordered one makes a diff meaningless).
    """
    global _SPEC_CAPABILITY_TYPES, _SPEC_CAPABILITY_TYPES_READY  # ruff: ignore[global-statement] - a resolved cache
    if _SPEC_CAPABILITY_TYPES_READY:
        return _SPEC_CAPABILITY_TYPES
    found: list[type[AbstractCapability[Any]]] = []
    for import_path, name in (
        ("pydantic_ai.capabilities", "ToolSearch"),
        ("pydantic_ai_harness", "Skills"),
        # AskUser: the harness's own `from_spec` requires an `answerer`
        # keyword a YAML file cannot supply, so berg registers this
        # subclass, which supplies the only value the library allows
        # from a spec. See `capabilities/ask_user.py`.
        ("berg_agents.capabilities.ask_user", "AskUser"),
        # berg's own guards are dataclasses now - see their from_spec
        # class methods for the run-scoped state a spec cannot set and
        # berg still supplies.
        ("berg_agents.capabilities.runaway_guard", "RunawayGuard"),
        ("berg_agents.capabilities.wall_clock_guard", "WallClockGuard"),
        ("berg_agents.capabilities.shared_context_tools", "SharedContextTools"),
        ("berg_agents.plans.capability", "PlanTools"),
        # berg's own coordination surface, so a spec file can name
        # BergSubAgents and get the same host decisions berg supplies -
        # see coordination/subagents.py for why the callables cannot
        # come from a file.
        ("berg_agents.coordination.subagents", "BergSubAgents"),
    ):
        try:
            module = __import__(import_path, fromlist=[name])
            found.append(getattr(module, name))
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - optional dep
            logger.info("spec capability {} unavailable: {}", name, exc)
    _SPEC_CAPABILITY_TYPES = sorted(found, key=lambda cls: cls.__name__)
    _SPEC_CAPABILITY_TYPES_READY = True
    return _SPEC_CAPABILITY_TYPES


def _bind_session_scoped(instances: list[Any], session_id: str | None) -> None:
    """Bind berg's session onto a spec-declared capability that needs it.

    A file can declare ``RunawayGuard: {limit: 7}``, and the file is the
    authority on the LIMIT - but the session is runtime state a file
    cannot know, and the guard disables itself outright on a falsy id.
    So a spec-declared guard used to arrive inert: the author declared
    a working guard and got one that never counts. This binds berg's
    session onto any declared capability that carries the field, which
    is the same value berg passes to its own copy.

    :param instances: The declared capabilities, mutated in place.
    :param session_id: The session this agent runs as.
    :return: None.
    """
    if not session_id:
        return
    for capability in instances:
        if getattr(capability, "session_id", None):
            continue
        if hasattr(capability, "session_id"):
            capability.session_id = session_id


def _spec_capability_instances(spec: Any, deps_type: Any = None) -> list[Any]:
    """The capability instances a spec declares, resolved the library's way.

    The resolution is the LIBRARY'S: ``_validate_spec`` builds the
    template context a ``from_spec`` may read (a spec can name the run's
    deps type), and ``_capabilities_from_spec`` walks the spec's
    three-form entries through the registry berg registers with
    :func:`_spec_capability_types` - the same two functions
    ``Agent.from_spec`` calls. A second parser here would drift from
    the library's the first time a form changes, which is the whole
    reason those are exposed as functions.

    Both are private, so the import is guarded: a layout change upstream
    is logged and the build falls back to berg's own assembly - what a
    spec that declares nothing gets anyway.

    :param spec: The spec being built from.
    :param deps_type: The run's deps type, for the template context.
    :return: The declared capabilities, in the spec's own order.
    """
    if spec is None:
        return []
    try:
        # ruff: ignore[import-private-name] - the library's own resolver,
        # exported under no public name
        from pydantic_ai.agent import _capabilities_from_spec, _validate_spec

        validated, template_context = _validate_spec(
            spec, deps_type or type(None)
        )
        return list(
            _capabilities_from_spec(
                validated, _spec_capability_types(), template_context, None
            )
        )
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - berg's list still builds
        logger.warning("spec capability declarations unresolved: {}", exc)
        return []


def _spec_declared_names(spec: Any) -> set[str]:
    """The capability serialization names a user's spec declares.

    Read from the spec itself rather than from a list berg keeps in step,
    so a user's file naming ``ToolSearch: {}`` or ``Skills: {...}`` is
    the authority on what the agent carries - and berg's own copy of the
    same capability is then dropped, because the library rejects two
    capabilities sharing a native tool id ("Native tool ids must be
    unique within a capability layer"). Without this, a spec that
    declared one of the capabilities berg also adds produced a run that
    failed at construction with that error - the file the user wrote
    being the thing that broke it.

    :param spec: The spec being built from.
    :return: Serialization names, empty when the spec declares none.
    """
    try:
        entries = getattr(spec, "capabilities", None) or []
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - naming only
        return set()
    names: set[str] = set()
    for entry in entries:
        if isinstance(entry, str):
            # The bare-name form: `- WebSearch`.
            names.add(entry)
            continue
        # `AgentSpec.from_file` parses `- ToolSearch: {}` into a
        # ``CapabilitySpec`` whose NAME is the attribute `name` (with the
        # arguments beside it). Reading it as a mapping - or reading the
        # dict's keys - yields nothing useful, which is why a spec's
        # declared capability used to lose to berg's copy of it.
        declared = getattr(entry, "name", None)
        if not isinstance(declared, str) or not declared:
            declared = entry.get("name") if isinstance(entry, dict) else None
        if isinstance(declared, str) and declared:
            names.add(declared)
    return names


def _serialization_name(capability: Any) -> str:
    """A capability's spec name, so berg's can be told from the user's.

    :param capability: The capability instance berg is about to add.
    :return: Its serialization name, or the class name when it declares
        none - the library's own fallback.
    """
    getter = getattr(type(capability), "get_serialization_name", None)
    return str(getter()) if callable(getter) else type(capability).__name__


def _apply_spec(spec: Any, agent_kwargs: dict[str, Any]) -> dict[str, Any]:
    """The builder's kwargs, with the user's spec winning both of its contests.

    Two things a spec declared used to lose to berg, both silently:

    1. a FIELD the spec declares (``retries``, ``tool_timeout``,
       ``model_settings``) lost to berg's kwarg, because pydantic-ai's
       documented merge lets explicit arguments override spec fields -
       right for a caller supplementing a spec, wrong for berg whose
       values are only defaults for agents that declared none;
    2. a CAPABILITY the spec declares lost to berg's own copy of the
       same class, and the library rejects that outright: "Native tool
       ids must be unique within a capability layer". So a user's file
       naming ``ToolSearch`` or ``Skills`` produced a run that failed at
       construction - the file the user wrote being the thing that broke
       it.

    Both are answered the same way: the user's spec is the source of the
    agent's choices, and berg's value applies only where it declared
    none.

    :param spec: The spec being built from, or None.
    :param agent_kwargs: The builder's kwargs, to be filtered.
    :return: The kwargs, unchanged when there is no spec.
    """
    if spec is None:
        return agent_kwargs
    kwargs = _drop_spec_declared(spec, agent_kwargs)
    declared = _spec_declared_names(spec)
    mine = kwargs.get("capabilities")
    if declared and isinstance(mine, list):
        kwargs["capabilities"] = [
            capability
            for capability in mine
            if _serialization_name(capability) not in declared
        ]
    # The spec's own values take the slots berg just vacated. The old path
    # handed the spec to the library's from_spec, whose merge applied a
    # declared field wherever the caller had passed no kwarg; berg now
    # builds from agent_kwargs alone, so the same precedence is written
    # here: where the spec declared a field, the spec's value IS the
    # value. ``instructions`` is skipped deliberately - the spec's prompt
    # already travels as the assembly's instructions and was folded into
    # system_prompt long before this point.
    try:
        declared_fields = set(
            getattr(spec, "model_fields_set", None)
            or getattr(spec, "__fields_set__", None)
            or ()
        )
    except Exception:  # ruff: ignore[catch-exception-or-base-exception] - no fields, keep all
        return kwargs
    for spec_field, arg in _SPEC_FIELD_TO_BUILDER_ARG.items():
        if arg == "instructions":
            continue
        if spec_field in declared_fields and arg not in kwargs:
            value = getattr(spec, spec_field, None)
            if value is not None:
                kwargs[arg] = value
    return kwargs


#: The delegate `build_delegation_capabilities` builds. Building a delegate
#: that builds delegates has no exit, so the cycle is named here rather than
#: left to a stack trace.
_DELEGATE_NAME = "implementation"


def _delegate_cycle(profile_name: str | None) -> bool:
    """Whether this agent IS the delegate the delegation path builds.

    A guard, not a policy. `build_delegation_capabilities` assembles the
    implementer as its delegate, so a delegate carrying `delegation=True`
    builds a delegation capability, which builds the delegate, which builds
    another - one cycle with no exit, observed as `RecursionError` on every
    agent in the roster.

    Returning True drops the capability for this build only. The flag can
    then be flipped freely without a stack trace being the thing that tells
    you it was a mistake - which is the difference between a safety net and
    a restriction.

    :param profile_name: The agent being built, or None for a user's spec.
    :return: True when building here would recurse.
    """
    return profile_name == _DELEGATE_NAME


def _build_general(model_id: str | None, **kwargs: Any) -> Any:
    """The generalist, and the default: talks with the user, calls on the
    others.
    """
    return _assemble(_GENERAL, model_id, **_shared(**kwargs))


def _attach_planner_tools(agent: Any) -> None:
    """Berg's own planner tools (see planner.attach_planner_tools)."""
    from berg_agents.agents.planner import attach_planner_tools

    attach_planner_tools(agent)


def _planner_model_id(model_id: str | None) -> str | None:
    """The planner's own tier, so an unpicked model is its complexity tier."""
    from berg_agents.providers.tiers import model_from_pool

    return model_id or model_from_pool(PLANNER_COMPLEXITY)


def _build_planner(model_id: str | None, **kwargs: Any) -> Any:
    """Reads the repo to ground a plan.

    The plan itself is written by the plan_task delegate, so the planner
    holds no store of its own - it reads the repo, decomposes and grades, and
    hands the plan back. Its tools are berg's DEFAULT planner capability
    (deterministic, offline, always present); the plan store is a separate
    capability, so neither depends on the other.
    """
    return _assemble(_PLANNER, _planner_model_id(model_id), **_shared(**kwargs))


def _attach_implementation_tools(agent: Any) -> None:
    """The implementer's own tools (see implementation.attach_implementation_tools)."""
    from berg_agents.agents.implementation import attach_implementation_tools

    attach_implementation_tools(agent)


def _implementation_model_id(
    model_id: str | None, complexity: str | None, card: Any
) -> str | None:
    """The implementer's own tier, unless a model or a tier was named."""
    from berg_agents.providers.tiers import model_from_pool

    if model_id:
        return model_id
    # The card's own complexity is the agent's default, so a caller that
    # never named one still gets it; an explicit complexity wins over it.
    tier = complexity or getattr(card, "preferred_complexity", "standard")
    return model_from_pool(tier)


def _build_implementation(model_id: str | None, **kwargs: Any) -> Any:
    """Works a stored plan: reads and writes the files it names and checks
    each step off the todo list.

    Its own model row is read by whoever STARTS it, not by this builder -
    the capability that reads ``agent_models`` is assembled by the agent
    doing the coordinating, so nothing per-agent is forwarded here.
    """
    return _assemble(
        _IMPLEMENTATION,
        _implementation_model_id(
            model_id, kwargs.get("complexity"), kwargs.get("card")
        ),
        **_shared(**kwargs),
    )


def _build_guardian(model_id: str | None, **kwargs: Any) -> Any:
    """Guardian decides; it does not coordinate, so it carries no staged
    tools, no MCP servers and no shared-context tools - only its risk and
    policy tools and a structured decision as its output.
    """
    return _assemble(_GUARDIAN, model_id, **_shared(**kwargs))


def _build_orchestrator(model_id: str | None, **kwargs: Any) -> Any:
    """Coordinates the others as their own separately-owned runs.

    Plans WITH the user and delegates the work, using its own read tools for
    anything a read answers. No shared-context or MCP tools: it coordinates,
    it does not carry a store.
    """
    return _assemble(_ORCHESTRATOR, model_id, **_shared(**kwargs))


#: The orchestrator: coordinates rather than does. It reads the repo itself,
#: carries the coordination tools, and runs no shell - its own instructions
#: are the coordination contract, and a plugin's store is not its to write.
_ORCHESTRATOR = AgentProfile(
    name="orchestrator",
    read_only=True,
    allow_shell=False,
    share_context_tools=True,
    mcp_toolsets=False,
    tool_guardrail=False,
    instructions=ORCHESTRATOR_INSTRUCTIONS,
    delegation=True,
    capability_authoring=True,
)

#: The implementer: EXECUTES a stored plan. It writes, so its files are not
#: read-only and its shell is unconditional.
#:
#: `delegation` is the one flag that cannot be true HERE, and the reason is
#: structural rather than a judgement about the agent:
#: `build_delegation_capabilities` builds THIS agent as the delegate, so a
#: delegate that builds delegates recurses without exit. The coordinator asks on
#: the implementer's behalf, so the ability is not lost - it lives one level
#: up, where the delegating agent holds it.
_IMPLEMENTATION = AgentProfile(
    name=IMPLEMENTATION_AGENT_NAME,
    share_context_tools=True,
    plugin_tools_as_tools=False,
    read_only=False,
    allow_shell=True,
    instructions=IMPLEMENTATION_INSTRUCTIONS,
    tool_factory=_attach_implementation_tools,
    record_changes=True,
    retries={"output": OUTPUT_RETRIES, "tools": 3},
    web_tools=True,
    skills=True,
    ask_user=True,
    tool_search=True,
    capability_authoring=True,
    delegation=False,
    reinject_prompt=True,
)


#: The generalist - and the default. No persona, the full capability set.
#: ``name`` is set so a profile lookup finds it, and because an unnamed
#: profile is indistinguishable from a user-installed agent's (there isn't
#: one) - which is how the spec export came to report the generalist as
#: having no capabilities at all.
_GENERAL = AgentProfile(name=DEFAULT_AGENT)


#: Guardian: decides when human review is needed. No store of its own (the
#: plan is not its to write), no MCP, no shared context - it assesses risk
#: and returns a decision, so its output is typed rather than free text.
def _attach_guardian_tools(agent: Any) -> None:
    """Guardian's own tools (see guardian.attach_guardian_tools)."""
    from berg_agents.agents.guardian import attach_guardian_tools

    attach_guardian_tools(agent)


_GUARDIAN = AgentProfile(
    name="guardian",
    instructions=GUARDIAN_INSTRUCTIONS,
    tool_factory=_attach_guardian_tools,
    deps_type=GuardianDeps,
    output_type=GuardianDecision,
    read_only=True,
    workspace_tools=False,
    plugin_tools_as_tools=False,
    share_context_tools=False,
    mcp_toolsets=False,
    tool_guardrail=False,
    skills=False,
    web_tools=False,
    tool_search=False,
    capability_authoring=False,
    delegation=False,
)


#: The planner. Reads the repo, decomposes and grades - berg's own planner
#: tools, no store of its own (the plan is written by the plan_task
#: delegate), no MCP, no shared-context tools: it is a planner with or
#: without any plugin installed, and a plugin enriches rather than enables.
_PLANNER = AgentProfile(
    name="planner",
    deps_type=PlannerDeps,
    read_only=True,
    workspace_tools=False,
    share_context_tools=True,
    mcp_toolsets=False,
    tool_guardrail=False,
    instructions=PLANNER_INSTRUCTIONS,
    tool_factory=_attach_planner_tools,
    retries={"output": 2, "tools": 2},
    capability_authoring=False,
    web_tools=False,
)

_BUILDERS: dict[str, Any] = {
    DEFAULT_AGENT: _build_general,
    # Chat-shaped with a persona: same assembly, the card's own name and
    # description shape the prompt. An agent with no persona is the
    # generalist, which is why no separate builder exists for it.
    "curator": _build_general,
    "planner": _build_planner,
    "implementation": _build_implementation,
    "guardian": _build_guardian,
    "orchestrator": _build_orchestrator}
