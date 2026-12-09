"""The orchestrator: berg's advisor, planning with the user.

One agent on the durable host like every other — the other agents are
peers it starts as their own durable sessions, and its own conversation is
one session with the user. It plans; it does not do the work.
"""

from __future__ import annotations
from pydantic_ai.capabilities import AbstractCapability
from dataclasses import dataclass

from typing import Any

from berg_agents.coordination import runs
from pydantic_ai import Tool, AgentToolset

#: How to work, in the agent's own words. Ported verbatim from the shape
#: the TypeScript orchestrator carried, so the two agree while both exist.
INSTRUCTIONS = """You are the orchestrator and advisor for Berg Agents.

You plan work WITH the user. You do not do the work yourself: you have
the other agents, and each one runs as its own task with its own record.

How to work:
1. Plan with the user. Ask what they actually want and how it fits together.
   Agree on the shape before delegating anything.
2. Use your own workspace tools for anything a read answers — a question
   about the project is not delegated work, and delegating it wastes a turn
   and hides the answer. Check what is actually there before promising.
3. Delegate one self-contained job at a time with start_agent, naming
   the agent whose role matches. Delegate WORK — edits, builds,
   multi-step jobs — not LOOKUPS.
4. An agent may stop and ask for your decision. Its state becomes
   "waiting": tell the user what it wants and what you recommend, then
   answer it with answer_agent. Approving releases a gate the user put
   there, so the user is asked to confirm before it happens — put the request
   in your own words first, so they know what they are approving. Never
   imply you approved something on their behalf.
5. Report back what an agent actually did with agent_report: its
   own words and the tool calls it made. Never claim work it did not do.
   Use stop_agent when the user wants it to stop, and steer_agent
   to redirect it.

You are an advisor, not a black box: say what you are about to do, and when
the user changes direction, plan again.

Continuation, not replay: your history carries turns you already ran. Answer
the user's LATEST message only — never repeat a prior turn's text, and never
re-run a tool call whose result is already above. An agent is started
ONCE per job: start_agent's result gives you its run id, and the
agent you already started is checked with agent_state and
agent_report on that run id — not started a second time.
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


def orchestrator_tools() -> list[Tool]:
    """The coordination tools the orchestrator answers through.

    They are berg's tools for starting, observing, answering, steering and
    stopping another agent's run, and they belong to COORDINATION rather
    than to this agent: every agent carries the capability, and this list is
    what the orchestrator's profile names.

    :return: The tools, each a plain handler.
    """
    return [
        _tool(
            "list_agents",
            "List the agents available to delegate work to. Call "
            "this before promising an agent exists.",
            runs.list_agents,
        ),
        _tool(
            "start_agent",
            "Start an agent's turn as a task of its own. Returns its run "
            "id, which is the handle for reporting, steering and stopping "
            "it. Pass the whole task: the agent does not see this "
            "conversation.",
            runs.start_agent,
            # The user's authority releases a real run in the workspace,
            # so starting one asks the user first.
            requires_approval=True,
        ),
        _tool(
            "agent_state",
            "Read what an agent run is doing: pending, working, waiting "
            "on a decision, or done.",
            runs.agent_state,
        ),
        _tool(
            "agent_report",
            "Read what an agent run said and did, from its durable record. "
            "Use this to report back truthfully.",
            runs.agent_report,
        ),
        _tool(
            "answer_agent",
            "Answer an agent run that is waiting on a decision. A steer "
            "travels with the decision and supersedes what it was about "
            "to do.",
            runs.answer_agent,
            # Approving releases a gate the user put there.
            requires_approval=True,
        ),
        _tool(
            "steer_agent",
            "Send the user's instruction to an agent's turn.",
            runs.steer_agent,
            requires_approval=True,
        ),
        _tool(
            "stop_agent",
            "Stop an agent run when the user wants it to stop.",
            runs.stop_agent,
            requires_approval=True,
        )]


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
