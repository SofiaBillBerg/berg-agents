"""Write an agent's spec file, for ANY agent.

Run it against a berg built-in, a user-installed agent, or a spec you wrote
yourself - the same utility covers all three, because a built-in and a
user-installed agent are the same thing:

    # Berg's generalist, with the JSON schema beside it
    python -m scripts.agent_spec general agent_spec/general/agent.yaml

    # An agent from the roster, pointed at a specific model
    python -m scripts.agent_spec planner agent_spec/planner/planner.yaml --model sofia/logfare

    # An installed or authored agent, by its roster name
    python -m scripts.agent_spec reviewer agent_spec/reviewer/reviewer.yaml

    # From your own spec, written by hand, so you keep what you wrote
    python -m scripts.agent_spec --from mine.yaml agent_spec/mine/mine.yaml

The spec is written in pydantic-ai's own AgentSpec format, and the companion
JSON schema beside it is what gives a YAML editor autocompletion - so the file
you get back is one you can EDIT by hand, not a snapshot you re-generate.

Two things it will not pretend:

* An agent whose prompt comes from berg's configuration rather than from the
  agent itself exports with empty ``instructions`` - there is nothing in berg
  to put in a file. That is the truth, and you write what you want.
* Capabilities are declared only when the agent is built with the LIBRARY's
  own class. A spec that declares one must ALSO turn off the flag that makes
  berg build it, or the capability arrives twice: once from the file and once
  from berg's kwargs. The report after each write says which is which.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Any

#: Capability names pydantic-ai accepts in a spec. From the documented list of
#: built-ins that "can be declared in specs"; the rest take callables or
#: toolset objects and live in Python only.
_DECLARABLE = frozenset({
    "Thinking",
    "Caching",
    "Instrumentation",
    "WebSearch",
    "WebFetch",
    "ImageGeneration",
    "XSearch",
    "MCP",
    "ToolSearch",
    "PrefixTools",
    "NativeTool",
    "IncludeToolReturnSchemas",
    "SetToolMetadata",
    "RaiseContentFilterError",
    "ReinjectSystemPrompt",
    "LocalWorkspace",
    "WindowsWorkspace",
    "ModelFallback",
    "RetryOnModelErrors",
    "BatchModelRequests"})

#: profile flag -> the capability berg's assembly adds for it, and whether a
#: spec can declare that capability instead. A spec that declares one must turn
#: the flag off, because ``from_spec`` merges the kwargs' capabilities after the
#: spec's - otherwise the agent carries it twice.
_FLAGS: dict[str, tuple[str, bool]] = {
    "web_tools": ("WebSearch", True),
    "skills": ("Skills", False),
    "ask_user": ("AskUser", True),
    "runaway_guard": ("RunawayGuard", False),
    "wall_clock_guard": ("WallClockGuard", False),
    "tool_search": ("ToolSearch", False),
    "delegation": ("SubAgents", False),
    "capability_authoring": ("CapabilityCreation", True),
    "reinject_prompt": ("ReinjectSystemPrompt", True),
    "model_retries": ("RetryOnModelErrors", True),
    "mcp_toolsets": ("MCP", True),
    "context_capabilities": ("CompactOnRequest", True)}


def _profile_for(agent: str) -> tuple[Any, Any] | None:
    """One agent's card and profile, when berg knows it.

    :param agent: Roster name.
    :return: ``(card, profile)``, or None when the name is not on the roster.
    """
    from berg_agents.agents import build as build_module
    from berg_agents.core.harness import shared_harness

    card = shared_harness().get_agent(agent)
    for profile in (
        build_module._GENERAL,
        build_module._PLANNER,
        build_module._GUARDIAN,
        build_module._IMPLEMENTATION,
        build_module._ORCHESTRATOR,
    ):
        if profile.name == agent:
            return card, profile
    # A user-installed agent has no berg profile - its own spec IS its
    # description, so there is nothing to add beyond the card.
    return card, None


def agent_spec(
    agent: str, *, model: str = "", instructions: str = ""
) -> dict[str, Any]:
    """One agent as a spec dictionary, whatever kind of agent it is.

    :param agent: Roster name - a berg built-in, a user-installed agent, or
        an authored one.
    :param model: Model id to write. Empty means "the configured default",
        the same meaning an absent model id carries at build time.
    :param instructions: Instructions to write. Empty leaves the agent's own
        out - and for an agent whose prompt comes from berg's configuration
        there are none to write, which is reported, not faked.
    :return: The dict to hand ``AgentSpec.from_dict`` / ``to_file``.
    """
    found = _profile_for(agent)
    if found is None:
        raise KeyError(f"{agent!r} is not a known agent")
    card, profile = found
    info = card.get_info()
    declarable = _declarable_capabilities(profile)
    return {
        "name": str(info.get("name") or agent),
        "description": str(info.get("description") or ""),
        "model": model,
        "instructions": instructions
        or (profile.instructions if profile else "")
        or "",
        "capabilities": declarable}


def _declarable_capabilities(profile: Any) -> list[str]:
    """The capabilities a spec for this agent can declare."""
    if profile is None:
        return []
    return sorted(
        name
        for flag, (name, declarable) in _FLAGS.items()
        if declarable and getattr(profile, flag, False)
    )


def report(agent: str, spec: dict[str, Any], profile: Any) -> str:
    """What was declared, and what the user must turn off to avoid a double.

    :param agent: Roster name, for the header.
    :param spec: The spec just written.
    :param profile: The agent's profile, or None for a user-installed one.
    :return: The report as text.
    """
    lines = [f"{agent}:"]
    declared = spec.get("capabilities") or []
    lines.append(f"  declared in the file: {', '.join(declared) or '(none)'}")
    if not spec.get("instructions"):
        lines.append(
            "  instructions: (none) - this agent's prompt comes from berg's "
            "configuration, so write what you want"
        )
    if profile is None:
        lines.append(
            "  no berg profile: a user-installed agent's spec IS its "
            "description, so nothing more is added"
        )
    double = sorted(
        name
        for flag, (name, declarable) in _FLAGS.items()
        if declarable and getattr(profile, flag, False)
    )
    if double:
        lines.append(
            "  turn these OFF in the agent's profile so the file is the only "
            f"source (berg would add a second otherwise): {', '.join(double)}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the utility.

    :param argv: Arguments, or ``sys.argv``.
    :return: Process exit code.
    """
    parser = argparse.ArgumentParser(
        description="Write an agent's spec file, for any agent."
    )
    parser.add_argument(
        "agent", nargs="?", help="Agent name; omitted with --from."
    )
    parser.add_argument("out", nargs="?", help="Where to write the spec.")
    parser.add_argument("--from", dest="source", help="Your own spec to load.")
    parser.add_argument("--model", default="", help="Model id to write.")
    parser.add_argument(
        "--instructions", default="", help="Instructions to write."
    )
    parser.add_argument(
        "--schema",
        dest="schema",
        action="store_true",
        default=True,
        help="Write the companion JSON schema (default on).",
    )
    parser.add_argument(
        "--no-schema", dest="schema", action="store_false", help="Skip it."
    )
    args = parser.parse_args(argv)

    if args.source:
        # With --from there is no agent name to give, so the single
        # positional is the destination - and the spec supplies the name.
        destination = args.out or args.agent
        if not destination:
            parser.error("--from needs a destination")
        spec = _load_spec(args.source)
        agent = str(spec.get("name") or "agent")
    else:
        if not args.agent or not args.out:
            parser.error("needs an agent name and a destination")
        spec = agent_spec(
            args.agent, model=args.model, instructions=args.instructions
        )
        agent = args.agent
        destination = args.out

    from pydantic_ai import AgentSpec

    target = Path(destination)
    spec_object = AgentSpec.from_dict(spec)
    if args.schema:
        # The library's default template writes ./{stem}_schema.json beside
        # the spec, which is what a YAML editor picks up.
        spec_object.to_file(target)
    else:
        spec_object.to_file(target, schema_path=None)
    profile = _profile_for(agent)[1] if not args.source else None
    print(report(agent, spec, profile))
    print(f"  wrote {target}" + (" + schema" if args.schema else ""))
    return 0


def _load_spec(path: str) -> dict[str, Any]:
    """Read a spec the user wrote, so THEIR version is what goes back out.

    The capability entries are normalised to the spec's own bare-name form
    (a string, not a mapping): model_dump emits {'name': X}, which is
    the pydantic DICT shape, not the SPEC syntax. Writing that back out would
    hand the user a file the library reads back differently.
    """
    from pydantic_ai import AgentSpec

    spec = AgentSpec.from_file(path)
    data = spec.model_dump(exclude_none=True)
    entries = data.get("capabilities") or []
    data["capabilities"] = [
        str(entry.get("name", "")) if isinstance(entry, dict) else str(entry)
        for entry in entries
        if (isinstance(entry, dict) and entry.get("name"))
        or isinstance(entry, str)
    ]
    return data


if __name__ == "__main__":
    sys.exit(main())
