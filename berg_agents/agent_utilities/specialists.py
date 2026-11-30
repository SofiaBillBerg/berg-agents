"""The orchestrator's specialist tools: runs this process owns.

A specialist is a delegated turn of its own — its own conversation, its
own run, addressable by the id the start returns. It runs here, under
the same live-run mechanics the chat surface uses, and its record lands
in the conversation store the same way, so a report reads what was
actually said rather than what the parent hoped.

The delegation is peer-to-peer in the ordinary sense: the specialist's
agent is built from the registry and run. No task, no worker, no lease
and no signal occurrences stand between the orchestrator and it — that
machinery replays a run after a restart, which is not what a turn being
watched live needs.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

#: Which specialist names may be delegated to. The registry's own
#: agents, minus the orchestrator itself: delegating to it would loop.
_SPECIALISTS = (
    "planner",
    "implementation",
    "guardian",
    "curator",
    "router_agent",
)


def _run(run_id: str) -> Any:
    """The specialist run this process owns, or ``None``.

    Imports sit inside the function: the chat surface owns the run
    registry, and this module is imported by an agent, so a module-level
    import would close a cycle through ``berg_agents.ui``.
    """
    from berg_agents.ui.live_run import get

    return get(run_id)


def list_specialists() -> list[dict[str, str]]:
    """The specialists this orchestrator may delegate to."""
    from berg_agents.core.harness import Harness

    registry = Harness(enable_inference=False)
    out: list[dict[str, str]] = []
    for name in _SPECIALISTS:
        try:
            info = registry.get_agent(name).get_info()
        except KeyError:
            continue
        out.append({
            "name": name,
            "description": str(info.get("description") or "")})
    return out


async def start_specialist(
    specialist: str, task: str, root_dir: str = "", model_id: str = ""
) -> str:
    """Start a specialist's turn as a run of its own.

    :param specialist: Registry name of the agent to delegate to.
    :param task: The whole task; the specialist does not see this
        conversation.
    :param root_dir: Workspace root the specialist's file tools bind to.
    :param model_id: Model override for the specialist's turn.
    :return: The run id, the handle for reporting, steering and stopping.
    """
    from berg_agents.durable_management import conversation_store
    from berg_agents.ui.live_run import LiveRun, register

    if specialist not in _SPECIALISTS:
        raise ValueError(
            f"{specialist!r} is not a specialist: choose one of "
            f"{', '.join(_SPECIALISTS)}"
        )
    from plugin_system.chat_integration import get_plugin_tools_for

    registry = _registry()
    run_id = conversation_store.mint_session_id("specialist")
    plugin_tools = await get_plugin_tools_for(
        "chat", root_dir=root_dir or None, session_id=run_id
    )
    agent = registry.get_agent(specialist).build_agent(
        model_id=model_id or None,
        root_dir=root_dir or ".",
        plugin_tools=plugin_tools,
    )
    run = register(LiveRun(run_id))
    run.start(agent=agent, prompt=task, model_id=model_id)
    return run_id


def specialist_state(run_id: str) -> dict[str, Any]:
    """What a specialist is doing: running, waiting, done or failed."""
    run = _run(run_id)
    if run is None:
        return {"state": "unknown", "detail": "no such run in this process"}
    return {
        "state": run.state,
        "detail": run.detail,
        "pending": [call["tool_call_id"] for call in run.pending]}


async def specialist_report(run_id: str) -> dict[str, Any]:
    """What a specialist said and did, from its own record.

    :param run_id: The specialist's run id.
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


def answer_specialist(
    run_id: str, approved: bool = True, reason: str = "", steer: str = ""
) -> bool:
    """Answer a specialist parked on a decision.

    :param run_id: The specialist's run id.
    :param approved: Whether the parked call may run.
    :param reason: What the specialist is told about a denial.
    :param steer: An instruction that travels with the decision and
        supersedes what the specialist was about to do.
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


def steer_specialist(run_id: str, text: str) -> bool:
    """Send the user's instruction to a specialist's turn."""
    run = _run(run_id)
    return bool(run is not None and run.steer(text))


def stop_specialist(run_id: str) -> bool:
    """Stop a specialist when the user wants it to stop."""
    run = _run(run_id)
    if run is None:
        return False
    run.cancel("stopped by user")
    return True


#: The one registry for this process, built on first use.
_REGISTRY: dict[str, Any] = {}


def _registry() -> Any:
    """The agent registry, once per process."""
    registry = _REGISTRY.get("registry")
    if registry is None:
        from berg_agents.core.harness import Harness

        registry = Harness(enable_inference=False)
        _REGISTRY["registry"] = registry
    return registry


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
