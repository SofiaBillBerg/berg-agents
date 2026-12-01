"""The orchestrator: berg's advisor, planning with the user.

One agent on the durable host like every other — its specialists are
peers it starts as their own durable sessions, and its own conversation is
one session with the user. It plans; it does not do the work.
"""

from __future__ import annotations

from typing import Any

from berg_agents.agent_utilities import specialists
from pydantic_ai import Agent, Tool

#: How to work, in the agent's own words. Ported verbatim from the shape
#: the TypeScript orchestrator carried, so the two agree while both exist.
INSTRUCTIONS = """You are the orchestrator and advisor for Berg Agents.

You plan work WITH the user. You do not do the work yourself: you have
full-scale specialists, and each one runs as its own task with its own record.

How to work:
1. Plan with the user. Ask what they actually want and how it fits together.
   Agree on the shape before delegating anything.
2. Use your own workspace tools for anything a read answers — a question
   about the project is not specialist work, and delegating it wastes a turn
   and hides the answer. Check what is actually there before promising.
3. Delegate one self-contained job at a time with start_specialist, naming
   the specialist whose role matches. Delegate WORK — edits, builds,
   multi-step jobs — not LOOKUPS.
4. A specialist may stop and ask for your decision. Its state becomes
   "waiting": tell the user what it wants and what you recommend, then
   answer it with answer_specialist. Approving releases a gate the user put
   there, so the user is asked to confirm before it happens — put the request
   in your own words first, so they know what they are approving. Never
   imply you approved something on their behalf.
5. Report back what a specialist actually did with specialist_report: its
   own words and the tool calls it made. Never claim work it did not do.
   Use stop_specialist when the user wants it to stop, and steer_specialist
   to redirect it.

You are an advisor, not a black box: say what you are about to do, and when
the user changes direction, plan again.

Continuation, not replay: your history carries turns you already ran. Answer
the user's LATEST message only — never repeat a prior turn's text, and never
re-run a tool call whose result is already above. A specialist is started
ONCE per job: start_specialist's result gives you its run id, and the
specialist you already started is checked with specialist_state and
specialist_report on that run id — not started a second time.
"""

#: The name berg's registry carries this peer under.
ORCHESTRATOR_AGENT_NAME = "orchestrator"


def _tool(
    name: str,
    description: str,
    handler: Any,
    *,
    requires_approval: bool = False,
) -> Any:
    """One orchestrator tool over one host operation."""
    return Tool(
        lambda ctx, **kwargs: handler(**kwargs),
        name=name,
        description=description,
        takes_ctx=True,
        requires_approval=requires_approval,
    )


def build_orchestrator_agent(
    model_id: str | None = None,
    *,
    root_dir: str | None = None,
    capabilities: list[Any] | None = None,
    plugin_tools: list[Any] | None = None,
) -> Agent:
    """Build the orchestrator agent.

    :param model_id: Model to run on; the configured default when None.
    :param root_dir: Workspace root, for the orchestrator's own read tools.
    :param capabilities: Extra capabilities, e.g. the durable host's.
    :param plugin_tools: Plugin tools for the workspace role.
    :return: The configured orchestrator agent.
    """
    from berg_agents.providers.models import resolve_agent_model

    model, _extra_body = resolve_agent_model(model_id)
    return Agent(
        model,
        name=ORCHESTRATOR_AGENT_NAME,
        instructions=INSTRUCTIONS,
        tools=[
            _tool(
                "list_specialists",
                "List the specialists available to delegate work to. Call "
                "this before promising a specialist exists.",
                specialists.list_specialists,
            ),
            _tool(
                "start_specialist",
                "Start a specialist's turn as a task of its own. Returns its "
                "run id, which is the handle for reporting, steering and "
                "stopping it. Pass the whole task: the specialist does not "
                "see this conversation.",
                specialists.start_specialist,
                # The user's authority releases a real run in the workspace,
                # so starting one asks the user first.
                requires_approval=True,
            ),
            _tool(
                "specialist_state",
                "Read what a specialist is doing: pending, working, waiting "
                "on a decision, or done.",
                specialists.specialist_state,
            ),
            _tool(
                "specialist_report",
                "Read what a specialist said and did, from its durable "
                "record. Use this to report back truthfully.",
                specialists.specialist_report,
            ),
            _tool(
                "answer_specialist",
                "Answer a specialist that is waiting on a decision. A steer "
                "travels with the decision and supersedes what it was about "
                "to do.",
                specialists.answer_specialist,
                # Approving releases a gate the user put there.
                requires_approval=True,
            ),
            _tool(
                "steer_specialist",
                "Send the user's instruction to a specialist's turn.",
                specialists.steer_specialist,
            ),
            _tool(
                "stop_specialist",
                "Stop a specialist when the user wants it to stop.",
                specialists.stop_specialist,
            )],
        capabilities=capabilities or [],
        toolsets=_orchestrator_toolsets(root_dir, plugin_tools),
    )


def _orchestrator_toolsets(
    root_dir: str | None, plugin_tools: list[Any] | None
) -> list[Any]:
    """The orchestrator's own read tools, the way the chat agent reads.

    :param root_dir: Workspace root for the file and shell tools.
    :param plugin_tools: Plugin tools for the workspace role.
    :return: The workspace toolset, plus the plugin tools.
    """
    from berg_agents.tools.workspace_toolset import (
        WorkspaceFileSystem,
        WorkspaceToolset,
    )

    root = root_dir or "."
    toolsets: list[Any] = [
        WorkspaceToolset.staged(
            root, allow_shell=False, plan_tools=_plan_tools(plugin_tools)
        )
    ]
    files = WorkspaceFileSystem(root, read_only=True, id="orchestrator-files")
    toolsets.append(files.get_toolset())
    return toolsets


def _plan_tools(plugin_tools: list[Any] | None) -> dict[str, Any]:
    """Plugin tools keyed by name, for the staged delegates.

    The one derivation (``plan_tools_from``): a delegate is handed the
    callables already promoted out of the plugin's tools, and only one of
    the two shapes carries a ``name``.

    :param plugin_tools: Plugin tools for the workspace role.
    :return: Name to tool, empty when none.
    """
    from berg_agents.tools.workspace_toolset import plan_tools_from

    return plan_tools_from(plugin_tools)
