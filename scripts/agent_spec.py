"""Write an agent's spec file, for ANY agent.

Run it against a berg built-in, a user-installed agent, or a spec you wrote
yourself - the same utility covers all three, because a built-in and a
user-installed agent are the same thing:

    # Berg's generalist, with the JSON schema beside it
    python -m scripts.agent_spec general agent_specs/general/agent.yaml

    # An agent from the roster, pointed at a specific model
    python -m scripts.agent_spec planner agent_specs/planner/planner.yaml --model sofia/logfare

    # An installed or authored agent, by its roster name
    python -m scripts.agent_spec reviewer agent_specs/reviewer/reviewer.yaml

    # From your own spec, written by hand, so you keep what you wrote
    python -m scripts.agent_spec --from mine.yaml agent_specs/mine/mine.yaml

The spec is written in pydantic-ai's own AgentSpec format, and the companion
JSON schema beside it is what gives a YAML editor autocompletion - so the file
you get back is one you can EDIT by hand, not a snapshot you re-generate.

This file is the CLI and nothing else. The export logic - which fields are
written, which capabilities a spec can declare, what berg adds as kwargs -
lives in ``berg_agents/agent_utilities/spec_export.py``, so a command run from here and
the library used by anything else cannot drift apart. They did once: this
module carried its own private copy of that logic, and a fix to the library
left the CLI writing the old, thinner files.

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
import sys

from pathlib import Path
from typing import Any


def _load_spec(path: str) -> dict[str, Any]:
    """Read a spec the user wrote, so THEIR version is what goes back out.

    The capability entries are normalised to the spec's own bare-name form
    (a string, not a mapping): model_dump emits {'name': X}, which is
    the pydantic DICT shape, not the SPEC syntax. Writing that back out would
    hand the user a file the library reads back differently.

    :param path: The spec file to read.
    :return: The spec as a dict, capabilities normalised.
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


def _report(agent: str, spec: dict[str, Any]) -> str:
    """What was declared, and what the user must turn off to avoid a double.

    Built from the library's ``exportable`` rather than a second copy of
    the capability table - which is how the CLI came to disagree with the
    library about what a spec can carry.

    :param agent: Roster name, for the header.
    :param spec: The spec just written.
    :return: The report as text.
    """
    from berg_agents.agent_utilities.spec_export import exportable

    lines = [f"{agent}:"]
    declared = [
        entry if isinstance(entry, str) else next(iter(entry))
        for entry in (spec.get("capabilities") or [])
    ]
    lines.append(f"  declared in the file: {', '.join(declared) or '(none)'}")
    if not spec.get("instructions"):
        lines.append(
            "  instructions: (none) - this agent's prompt comes from berg's "
            "configuration, so write what you want"
        )
    report = exportable(agent)
    if report.get("own_tools"):
        lines.append(
            "  tools of its own (a spec cannot carry them): "
            + ", ".join(report["own_tools"])
        )
    if report.get("withheld"):
        lines.append(
            "  capability flags this agent turns OFF (its own choices): "
            + ", ".join(report["withheld"])
        )
    if report.get("python_only"):
        lines.append(
            "  berg supplies from Python, not from this file: "
            + ", ".join(f"{k}={v}" for k, v in report["python_only"].items())
        )
    if report.get("as_kwargs"):
        lines.append(
            "  berg's assembly adds these as well (merged after the spec's): "
            + ", ".join(report["as_kwargs"])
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
    # ``None`` when the flag is absent, so the agent's OWN instructions
    # are exported; an empty string is a real choice the user made to
    # export none. An empty default made every export write no
    # instructions, which is why the file lost the implementation agent's
    # whole prompt while the console claimed it had none to write.
    parser.add_argument(
        "--instructions", default=None, help="Instructions to write."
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

    # The library owns the export, so the CLI hands it a name and the two
    # overrides the command line can carry.
    from berg_agents.agent_utilities.spec_export import spec_dict

    if args.source:
        # With --from there is no agent name to give, so the single
        # positional is the destination - and the spec supplies the name.
        destination = args.out or args.agent
        if not destination:
            parser.error("--from needs a destination")
        loaded = _load_spec(args.source)
        agent = str(loaded.get("name") or "agent")
        # The user's own file is the source of every field, including the
        # overrides the command line would otherwise supply.
        spec = loaded
        target = Path(destination)
        if args.schema:
            from pydantic_ai import AgentSpec

            AgentSpec.from_dict(spec).to_file(target)
        else:
            from pydantic_ai import AgentSpec

            AgentSpec.from_dict(spec).to_file(target, schema_path=None)
        print(_report(agent, spec))
        print(f"  wrote {target}" + (" + schema" if args.schema else ""))
        return 0

    if not args.agent or not args.out:
        parser.error("needs an agent name and a destination")
    agent = args.agent
    target = Path(args.out)
    # ONE dict, written and reported. The CLI used to compute its own
    # copy for the report and let the library compute the file's, so the
    # report described a different file from the one on disk: it said
    # "instructions: (none)" about a file full of the agent's prompt,
    # because argparse hands back "" where the library reads None.
    if args.schema:
        from berg_agents.agent_utilities.spec_export import write_spec

        _target, spec = write_spec(
            agent, target, model=args.model, instructions=args.instructions
        )
    else:
        from pydantic_ai import AgentSpec

        from berg_agents.agent_utilities.spec_export import spec_dict

        spec = spec_dict(
            agent, model=args.model, instructions=args.instructions
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        AgentSpec.from_dict(spec).to_file(target, schema_path=None)
    print(_report(agent, spec))
    print(f"  wrote {target}" + (" + schema" if args.schema else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
