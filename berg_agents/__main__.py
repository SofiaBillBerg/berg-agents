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

"""Entry point: python -m berg_agents --web."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
import os
import sys
from typing import Any

from berg_agents.app import BergAgentsApp
from berg_agents.config.logging import configure_logger_from_env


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
    """Serve the web app."""
    opts = _parse_args(sys.argv[1:])
    effective_level = (
        "DEBUG"
        if opts.debug and opts.log_level == "info"
        else opts.log_level.upper()
    )
    os.environ["BERG_LOG_LEVEL"] = effective_level
    os.environ.setdefault("BERG_CONSOLE_LOG_LEVEL", opts.log_level.upper())
    configure_logger_from_env(default_level=effective_level)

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
