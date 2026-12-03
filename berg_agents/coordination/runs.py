"""The orchestrator's agent-run tools: runs this process owns.

An agent run is a delegated turn of its own — its own conversation, its
own run, addressable by the id the start returns. It runs here, under
the same live-run mechanics the chat surface uses, and its record lands
in the conversation store the same way, so a report reads what was
actually said rather than what the parent hoped.

These were the "specialist" tools, named for a roster that no longer
exists: every entry is an agent, `chat` among them, and this module
names the roster it actually reads rather than a hardcoded subset.

The delegation is peer-to-peer in the ordinary sense: the agent is built
from the registry and run. No task, no worker, no lease and no signal
occurrences stand between the orchestrator and it — that machinery
replays a run after a restart, which is not what a turn being watched
live needs.

The tool NAMES stay as they are on the wire, because a stored transcript
carries them and the chat UI renders them per name. What changed is
underneath: one roster, one registry, and the plan store every other
turn already carries.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def _run(run_id: str) -> Any:
    """The agent run this process owns, or ``None``.

    Imports sit inside the function: the chat surface owns the run
    registry, and this module is imported by an agent, so a module-level
    import would close a cycle through ``berg_agents.ui``.
    """
    from berg_agents.ui.live_run import get

    return get(run_id)


def _delegable_agents(registry: Any) -> list[str]:
    """The agents this orchestrator may delegate to.

    The registry's own roster, minus the orchestrator itself: delegating
    to it would loop. THE REGISTRY is the roster — a hardcoded subset
    here meant an installed or authored agent was invisible to the
    orchestrator until someone remembered this tuple.

    :param registry: The shared agent registry.
    :return: Agent names, in the registry's own order.
    """
    return [
        str(info.get("name") or "")
        for info in registry.get_agent_info()
        if info.get("name") and info.get("name") != "orchestrator"
    ]


def list_agents() -> list[dict[str, str]]:
    """The agents this orchestrator may delegate to."""
    from berg_agents.core.harness import shared_harness

    registry = shared_harness()
    out: list[dict[str, str]] = []
    for name in _delegable_agents(registry):
        try:
            info = registry.get_agent(name).get_info()
        except KeyError:
            continue
        out.append({
            "name": name,
            "description": str(info.get("description") or "")})
    return out


async def start_agent(
    agent: str, task: str, root_dir: str = "", model_id: str = ""
) -> str:
    """Start an agent's turn as a run of its own.

    :param agent: Registry name of the agent to delegate to.
    :param task: The whole task; the agent does not see this conversation.
    :param root_dir: Workspace root the agent's file tools bind to.
    :param model_id: Model override for the agent's turn.
    :return: The run id, the handle for reporting, steering and stopping.
    """
    from berg_agents.config.paths import project_root
    from berg_agents.core.harness import shared_harness
    from berg_agents.durable_management import conversation_store
    from berg_agents.ui.live_run import LiveRun, register

    root = str(project_root()) if project_root() is not None else "."
    root_dir = root_dir or root

    registry = shared_harness()
    if agent not in _delegable_agents(registry):
        raise ValueError(
            f"{agent!r} is not an agent this orchestrator may delegate to: "
            f"choose one of {', '.join(_delegable_agents(registry))}"
        )
    from plugin_system.chat_integration import (
        get_plan_store_tools,
        get_plugin_tools_for,
    )

    run_id = conversation_store.mint_session_id("agent")
    plugin_tools = await get_plugin_tools_for(
        "chat", root_dir=root_dir or None, session_id=run_id
    )
    # The plan store is core, not a role-gated membership: a delegated
    # agent reads and checks off the same list the user edits, so it gets
    # the same store the chat turn gets. Deduped BY NAME - both binds
    # produce distinct objects with one name.
    store_tools = await get_plan_store_tools(
        root_dir=root_dir or None, session_id=run_id
    )
    named = {getattr(tool, "name", "") for tool in plugin_tools}
    plugin_tools = [
        *plugin_tools,
        *[
            tool
            for tool in store_tools
            if getattr(tool, "name", "") not in named
        ]]
    built = registry.get_agent(agent).build_agent(
        model_id=model_id or None,
        root_dir=root_dir or ".",
        plugin_tools=plugin_tools,
    )
    run = register(LiveRun(run_id))
    run.start(agent=built, prompt=task, model_id=model_id)
    return run_id


def agent_state(run_id: str) -> dict[str, Any]:
    """What an agent run is doing: running, waiting, done or failed."""
    run = _run(run_id)
    if run is None:
        return {"state": "unknown", "detail": "no such run in this process"}
    return {
        "state": run.state,
        "detail": run.detail,
        "pending": [call["tool_call_id"] for call in run.pending]}


async def agent_report(run_id: str) -> dict[str, Any]:
    """What an agent run said and did, from its own record.

    :param run_id: The agent run's id.
    :return: Its outcome and the last assistant text it produced.
    """
    run = _run(run_id)
    if run is not None:
        text = _last_assistant_text(run.history)
        return {
            "state": run.state,
            "detail": run.detail,
            "text": text,
            "calls": len(run.history)}
    # A run another process owned, or one from before a restart: the
    # conversation record is the durable answer.
    from berg_agents.durable_management import conversation_store

    try:
        store = conversation_store.get_store()
        view = await store.get(conversation_id=run_id)
    except Exception:  # ruff: ignore[blind-except] - no record, no report
        return {"state": "unknown", "detail": "no record of that run"}
    return {
        "state": "recorded",
        "text": _last_assistant_text(view.messages),
        "calls": len(view.messages)}


def answer_agent(
    run_id: str, approved: bool = True, reason: str = "", steer: str = ""
) -> bool:
    """Answer an agent run parked on a decision.

    :param run_id: The agent run's id.
    :param approved: Whether the parked call may run.
    :param reason: What the agent is told about a denial.
    :param steer: An instruction that travels with the decision and
        supersedes what the agent was about to do.
    :return: Whether the run was parked and took the answer.
    """
    run = _run(run_id)
    if run is None or run.state != "waiting" or not run.pending:
        return False
    if steer:
        run.steer(steer)
    decisions = {
        call_id: {
            "approved": approved,
            "reason": reason
            or ("The user rejected this call." if not approved else None)}
        for call_id in run.pending
    }
    return run.answer(decisions)


def steer_agent(run_id: str, text: str) -> bool:
    """Send the user's instruction to an agent's turn."""
    run = _run(run_id)
    return bool(run is not None and run.steer(text))


def stop_agent(run_id: str) -> bool:
    """Stop an agent run when the user wants it to stop."""
    run = _run(run_id)
    if run is None:
        return False
    run.cancel("stopped by user")
    return True


def _last_assistant_text(messages: Any) -> str:
    """The newest assistant text in a message list, or ``""``."""
    for message in reversed(list(messages or [])):
        if getattr(message, "role", "") != "assistant":
            continue
        for part in reversed(getattr(message, "parts", []) or []):
            content = getattr(part, "content", None)
            if isinstance(content, str) and content.strip():
                return content.strip()
    return ""
