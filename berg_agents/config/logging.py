"""Logging configuration for berg_agents."""

from __future__ import annotations

from collections.abc import Sequence
import datetime
from datetime import time
import inspect
import json
import logging
import os
import pathlib
import sys
from typing import TYPE_CHECKING, Any, TextIO, cast, override
import warnings

from berg_agents.config.paths import (
    project_id_of,
    resolve_config_dir,
    resolve_data_dir,
)
from loguru import logger

if TYPE_CHECKING:
    from loguru import Record

_STATE: dict[str, bool] = {"warnings_hooked": False}


class InterceptHandler(logging.Handler):
    """Redirect standard library ``logging`` records into Loguru."""

    @override
    def emit(self, record: logging.LogRecord) -> None:
        """Emit a standard library record into Loguru.

        :param record: The standard library record.
        """
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = inspect.currentframe(), 0
        while frame:
            filename = frame.f_code.co_filename
            is_logging = filename == logging.__file__
            is_frozen = "importlib" in filename and "_bootstrap" in filename
            if depth > 0 and not (is_logging or is_frozen):
                break
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def json_serializer(record: Record) -> str:
    """Serialize a Loguru record into a compact JSON line."""
    subset: dict[str, object] = {
        "time": record["time"].timestamp(),
        "iso_time": record["time"].isoformat(),
        "level": record["level"].name,
        "name": record["name"],
        "function": record["function"],
        "line": record["line"],
        "message": record["message"],
        "context": {
            k: v for k, v in record["extra"].items() if k != "json_output"
        }}
    if record["exception"] is not None:
        subset["exception"] = str(record["exception"])
    return json.dumps(subset, default=str)


def add_serialization(record: Record) -> None:
    """Patcher that attaches serialized JSON to ``record['extra']``."""
    record["extra"]["json_output"] = json_serializer(record)


def _console_filter(record: Record) -> bool:
    """Strip ``json_output`` before rendering ``{extra}`` on the console."""
    record["extra"].pop("json_output", None)
    return True


def _console_formatter(record: Record) -> str:
    """Format console log line, omitting empty ``extra`` dicts."""
    extra = {k: v for k, v in record["extra"].items() if k != "json_output"}
    base = (
        "[<red>{time:HH:mm:ss}</red>] >> "
        "<yellow>{level}</yellow> "
        "(<magenta>{name}</magenta>:<magenta>{line}</magenta>): "
        "<cyan>{message}</cyan>"
    )
    if extra:
        record["extra"]["_display_extra"] = extra
        return f"{base} <green>{{extra[_display_extra]}}</green>\n"
    return f"{base}\n"


def _install_warnings_hook() -> None:
    """Redirect ``warnings.showwarning`` into Loguru once."""
    if _STATE["warnings_hooked"]:
        return

    orig_showwarning = warnings.showwarning

    def _showwarning(
        message: Warning | str,
        category: type[Warning],
        filename: str,
        lineno: int,
        file: TextIO | None = None,
        line: str | None = None,
    ) -> None:
        """Redirect a warning into Loguru."""
        formatted = warnings.formatwarning(
            message, category, filename, lineno, line
        ).strip()
        logger.opt(depth=2).warning(formatted)
        if file is not None:
            orig_showwarning(message, category, filename, lineno, file, line)

    warnings.showwarning = cast("Any", _showwarning)
    _STATE["warnings_hooked"] = True


def configure_logger(
    enable_logger: bool = False,
    logger_dir: pathlib.Path | None = None,
    level: str | int = "INFO",
    console_level: str | int | None = None,
    rotation: str | int | time | datetime.timedelta | None = "10 MB",
    retention: str | int | datetime.timedelta | None = "10 days",
    compression: str | None = "zip",
    intercept_stdlib: bool = True,
    capture_warnings: bool = True,
    intercepted_loggers: Sequence[str] = (
        "uvicorn",
        "uvicorn.error",
        "fastapi",
        "pydantic_ai",
        "a2a",
        "plugin_system",
        "pydantic_deep",
    ),
    noisy_loggers: Sequence[str] = (
        "httpx",
        "httpcore",
        # Per-request access lines: the UI polls every few seconds for
        # the life of a tab, and at INFO that buries everything else.
        "uvicorn.access",
        "a2a",
        "plugin_system",
        "watchfiles",
    ),
    noisy_level: str | int = "WARNING",
) -> tuple[int, int] | None:
    """Configure Loguru handlers for ``berg_agents``."""
    if not enable_logger:
        logger.disable("berg_agents")
        return None

    if logger_dir is None:
        logger_dir = resolve_data_dir(
            root=project_id_of(root_dir=resolve_config_dir()), subdir="logs"
        )
    logger.remove()
    logger.configure(patcher=add_serialization)
    logger.enable("berg_agents")

    timestamp = datetime.datetime.now(tz=datetime.UTC).strftime(
        "%Y-%m-%d_%H-%M-%S"
    )
    json_sink = logger.add(
        logger_dir / f"{timestamp}-log.json",
        format="{extra[json_output]}",
        level=level,
        rotation=rotation,
        retention=retention,
        compression=compression,
        enqueue=True,
    )

    stderr_stream: TextIO = (
        sys.__stderr__ if sys.__stderr__ is not None else sys.stderr
    )
    console_sink = logger.add(
        stderr_stream,
        level=console_level if console_level is not None else level,
        format=_console_formatter,
        colorize=True,
    )

    if intercept_stdlib:
        intercept_handler = InterceptHandler()
        logging.basicConfig(handlers=[intercept_handler], level=0, force=True)
        for name in intercepted_loggers:
            stdlib_logger = logging.getLogger(name)
            stdlib_logger.handlers = [intercept_handler]
            stdlib_logger.propagate = False
        for name in noisy_loggers:
            logging.getLogger(name).setLevel(noisy_level)

    if capture_warnings:
        _install_warnings_hook()

    return json_sink, console_sink


def configure_logger_from_env(
    default_level: str = "INFO",
) -> tuple[int, int] | None:
    """Configure Loguru from ``BERG_LOG_*`` environment variables."""

    def _as_bool(val: str | None, *, default: bool) -> bool:
        if val is None:
            return default
        return val.strip().lower() in {"1", "true", "yes", "on"}

    enabled = _as_bool(os.environ.get("BERG_LOG_ENABLED"), default=True)
    level = os.environ.get("BERG_LOG_LEVEL", default_level).upper()
    console_level = os.environ.get("BERG_CONSOLE_LOG_LEVEL", "INFO").upper()
    noisy_level = os.environ.get("BERG_NOISY_LOG_LEVEL", "WARNING").upper()
    intercept = _as_bool(os.environ.get("BERG_LOG_INTERCEPT"), default=True)
    capture_warn = _as_bool(os.environ.get("BERG_LOG_WARNINGS"), default=True)
    log_dir_raw = os.environ.get("BERG_LOG_DIR")
    log_dir = pathlib.Path(log_dir_raw) if log_dir_raw else None

    return configure_logger(
        enable_logger=enabled,
        logger_dir=log_dir,
        level=level,
        console_level=console_level,
        noisy_level=noisy_level,
        intercept_stdlib=intercept,
        capture_warnings=capture_warn,
    )
