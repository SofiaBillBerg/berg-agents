"""Tool search for an agent whose inventory outgrew its request.

The chat agent carries the workspace tools, every skill, the MCP servers
and the ask-user surface in one list. pydantic-ai sends that whole
inventory with every model request, which is a real cost when the list is
long and a given turn touches three of it. This capability gives the model
one search tool over the deferred rest: it asks what it needs by keyword
and the capability resolves the names, so the request carries the search
tool plus whatever the search returned.

The strategy is deliberately LOCAL — a keyword match over tool names and
descriptions, no embeddings and no model call — because the point is to
spend less per request, and an embedding search would spend more. A query
splits into words and a tool matches when any word appears in its name or
description; ``max_results`` bounds what comes back.

Berg's baseline selector defers the MCP sprawl — every server's tools —
and leaves the workspace's own file and shell tools always on, so a
file-writing turn costs no search hop. Skills are deferred by their own
mechanism already (``skills.py`` builds them as deferred capabilities), so
they ride the same search. An agent spec can pass its own selector: a name
list, a predicate, or ``'all'``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from pydantic_ai import RunContext, ToolDefinition
from pydantic_ai.capabilities import ToolSearch


def search_tools(
    ctx: RunContext, queries: Sequence[str], tools: Sequence[ToolDefinition]
) -> list[str]:
    """Searches for tools that match the given queries.

    :param ctx: The run context.
    :param queries: A sequence of query strings to search for.
    :param tools: A sequence of tool definitions to search within.
    :return: A list of tool names that match the queries.
    """
    search_list = [n for q in queries for n in q.lower().split()]
    return [
        t.name
        for t in tools
        if any(
            n in t.name.lower() or n in (t.description or "").lower()
            for n in search_list
        )
    ]


def _defer_marked(ctx: RunContext, tool_def: ToolDefinition) -> bool:
    """Berg's baseline selector: defer exactly what a tool marked itself.

    The library's own rule. ``ToolDefinition`` carries ``defer_loading``,
    which every decorator and every toolset construction can set, and
    ``ToolSearch`` exists to discover the tools so marked. A hand-kept
    list of which MCP servers count as essential was a second copy of
    that decision, wrong the day a server was added, and it drifted from
    the library's mechanism - which is why it is gone. Mark a tool
    ``defer_loading=False`` and it rides every request; mark nothing and
    nothing waits for a search.

    :param ctx: The run context.
    :param tool_def: The tool being considered.
    :return: Whether this tool waits for a search before it is sent.
    """
    return bool(getattr(tool_def, "defer_loading", False))


def tool_search_capability(tools: Any = None) -> ToolSearch:
    """The tool-search capability berg's agents are built with.

    :param tools: Which tools wait for a search: berg's MCP baseline when
        omitted, or a spec's own selector — ``'all'``, a list of tool
        names, or a predicate over ``ToolDefinition``.
    :return: A ``ToolSearch`` capability with berg's id and strategy.
    """
    selector = _defer_marked if tools is None else tools
    capability: Any = ToolSearch(
        strategy=search_tools,
        tools=selector,
        id="chat-tool_search",
        description=(
            "Search this agent's tools by keyword. Name what you want to "
            "do and the matching tool names come back."
        ),
    )
    return capability
