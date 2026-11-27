from pydantic_ai.capabilities import ToolSearch, ToolSearchLocalStrategy
from typing import Sequence

from pydantic_ai import RunContext, ToolDefinition, Capability


def search_tools(
    ctx: RunContext, queries: Sequence[str], tools: Sequence[ToolDefinition]
) -> list[str]:
    """Searches for tools that match the given queries.

    Strategy that can be used locally, and by provider-native "client-executed" modes when supported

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


def tool_search_capability() -> ToolSearch:
    """Returns a ToolSearch capability for searching tools based on their descriptions."""
    toolsearch_cap = ToolSearch(
        tools="all",
        strategy=search_tools,
        description="A capability for searching tools based on their descriptions.",
    )
    return toolsearch_cap
