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

from dataclasses import dataclass
import logging
from typing import Any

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
    "remove_agent",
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


def _coordination_needs_approval(
    ctx: Any, tool_def: Any, tool_args: Any
) -> bool:
    """The framework's per-call approval predicate for this toolset."""
    del ctx, tool_args
    return str(getattr(tool_def, "name", "")) in GATED_TOOLS


def _root_for(deps: Any) -> str:
    """The workspace root a delegate run's tools bind to."""
    return str(getattr(deps, "workspace_root", "") or ".")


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
    except Exception as exc:  # ruff: ignore[blind-except] - advisory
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
        from berg_agents.providers.registry import fallback_model_id

        return str(fallback_model_id(get_settings().model_dump()) or "")
    except Exception as exc:  # ruff: ignore[blind-except] - advisory
        logger.info("coordination default model unavailable: %s", exc)
        return ""


def berg_agent_factory(config: Any) -> Any:
    """Build one peer as a full berg agent.

    Every peer reaches the model through berg's own assembly: berg's
    provider registry, berg's capabilities, berg's plan store, the
    workspace file tools. Without this a peer is a bare ``Agent`` the
    library built from the config's model string, which resolves whatever
    provider credential the process happens to hold.

    Called at RUN time, from ``create_agent``, so it is never nested
    inside another agent's construction.

    :param config: The subagent config naming the agent.
    :return: A built pydantic-ai agent.
    """
    from berg_agents.agents.build import DEFAULT_AGENT, build_agent

    name = str(config.get("name") or "")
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
    except KeyError:
        name = DEFAULT_AGENT

    # The model the CALL named is honoured, not discarded: a peer the user
    # asked to run on a specific model must run on it.
    # ``instructions`` is honoured too - without it a peer built by
    # ``create_agent`` came up with berg's generalist prompt and the
    # specialist the model had just described was thrown away. It rides as
    # ``extra_instructions`` rather than ``instructions`` so berg's own
    # operational blocks (shared context, ask-user contract, the tool
    # inventory) still apply to it.
    return build_agent(
        name,
        root_dir=str(config.get("root_dir") or ""),
        model_id=str(config.get("model") or "") or None,
        extra_instructions=str(config.get("instructions") or "") or None,
        _inside_delegation=True,
    )


def berg_team_toolset(subagents: Any) -> Any:
    """The team surface: flat peers, a shared todo list, a peer bus.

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
    :return: The team toolset, sharing its registry and engine.
    """
    from pydantic_deep.features.teams import create_team_toolset

    return create_team_toolset(
        registry=subagents.registry,
        agent_factory=berg_agent_factory,
        subagent_toolset=subagents,
        task_fn=subagents.task,
        task_manager=subagents.task_manager,
    )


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
    except Exception as exc:  # ruff: ignore[blind-except] - advisory
        logger.info("coordination roster unavailable: %s", exc)
        return []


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
        """Build the library's toolset, then berg's approval gate over it.

        Wrapped here rather than in ``get_toolset`` because that may be
        asked more than once, and wrapping an already-wrapped toolset
        # would nest approval layers that all refuse the same call.
        """
        super().__post_init__()
        # Both surfaces behind ONE gate: the library's own
        # ``ApprovalRequiredToolset``, asked once per call, over the
        # combined toolset. A wrapper for each half would nest approval
        # layers that all refuse the same call.
        combined = CombinedToolset([
            self._toolset,
            berg_team_toolset(self._toolset)])
        self._gated = combined.approval_required(_coordination_needs_approval)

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
        """The coordination toolset, delegation entry points gated.

        The framework's own ``ApprovalRequiredToolset`` - pydantic-ai's,
        not berg's - so a call that releases work pauses on the same card
        every other approval uses. No separate gate capability keeping
        its own record of what is waiting.
        """
        return self._gated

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
        kwargs.setdefault("default_agent_factory", berg_agent_factory)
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
        return cls(**kwargs)
