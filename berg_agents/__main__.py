# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
#
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.

"""Entry point: python -m berg_agents --web / --tui."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import uvicorn.config
import fastapi.params

import contextlib
import sys

from berg_agents.app import BergAgentsApp


import argparse
import sys

from berg_agents.app import BergAgentsApp


class _SplitListAction(argparse.Action):
    """Accept both `--flag a b` and `--flag=[a, b, c]` syntax."""

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: str | Sequence[Any] | None,
        option_string: str | None = None,
    ) -> None:
        raw_items = (
            [values]
            if isinstance(values, str)
            else [str(v) for v in (values or ())]
        )
        cleaned: list[str] = []
        for item in raw_items:
            for part in item.strip("[]").split(","):
                token = part.strip().strip("'\"")
                if token:
                    cleaned.append(token)
        setattr(namespace, self.dest, cleaned)


def _normalize_argv(argv: list[str]) -> list[str]:
    """Fold bracketed `--flag=[a, b, c]` tokens split by shell spaces."""
    out: list[str] = []
    i = 0
    while i < len(argv):
        tok = argv[i]
        if ("=[" in tok or tok.startswith("[")) and not tok.endswith("]"):
            buf = [tok]
            while i + 1 < len(argv):
                i += 1
                buf.append(argv[i])
                if argv[i].endswith("]"):
                    break
            out.append(" ".join(buf))
        else:
            out.append(tok)
        i += 1
    return out


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="berg-agents")
    parser.add_argument(
        "--web", action="store_true", help="Run web server (default)"
    )
    parser.add_argument(
        "--tui",
        "--cli",
        action="store_true",
        help="Run TUI instead of web server",
    )
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument(
        "--port", type=int, default=8001, help="Port to listen on"
    )
    parser.add_argument(
        "--debug", action="store_true", help="Enable debug/reload mode"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload on file changes",
    )
    parser.add_argument(
        "--include-dirs",
        nargs="+",
        action=_SplitListAction,
        default=[],
        help="Directories to watch for reload",
    )
    parser.add_argument(
        "--exclude-dirs",
        nargs="+",
        action=_SplitListAction,
        default=[],
        help="Patterns/directories to exclude from reload",
    )
    parser.add_argument(
        "--log-level",
        default="info",
        choices=["critical", "error", "warning", "info", "debug", "trace"],
        help="Uvicorn log level",
    )
    return parser.parse_args(_normalize_argv(argv))


def main() -> None:
    """Run web (default) or TUI based on args."""
    opts = _parse_args(sys.argv[1:])
    if opts.tui:
        from berg_agents.ui.cli_ui import run_tui

        run_tui()
        return

    BergAgentsApp.create().serve(
        host=opts.host,
        port=opts.port,
        debug=opts.debug,
        reload=opts.reload or opts.debug,
        include_dirs=opts.include_dirs,
        excluded_dirs=opts.exclude_dirs,
        log_level=opts.log_level,
    )


if __name__ == "__main__":
    main()
#
# def main() -> None:
#     """Run web (default) or TUI based on args."""
#     args = sys.argv[1:]
#     if "--tui" in args or "--cli" in args:
#         from berg_agents.ui.cli_ui import run_tui
#
#         run_tui()
#     else:
#         # Default: web server
#         host = "0.0.0.0"
#         port = 8001
#         if "--port" in args:
#             with contextlib.suppress(IndexError, ValueError):
#                 port = int(args[args.index("--port") + 1])
#         if "--host" in args:
#             with contextlib.suppress(IndexError):
#                 host = args[args.index("--host") + 1]
#         if args is not None:
#             debug="--debug" in args
#             include_dirs = [arg for arg in args if arg.startswith("--include-dirs")]
#             excluded_dirs = [arg for arg in args if arg.startswith("--exclude-dirs")]
#             reload = "--reload" in args
#             log_level = next((arg for arg in args if arg.startswith("--log-level")), "info")
#             BergAgentsApp.create().serve(host=host, port=port, args={
#                 "debug": debug,
#                 "include_dirs": include_dirs,
#                 "excluded_dirs": excluded_dirs,
#                 "reload": reload,
#                 "log_level": log_level
#             })
#
#         BergAgentsApp.create().serve(host=host, port=port)
#
#
# if __name__ == "__main__":
#     main()
