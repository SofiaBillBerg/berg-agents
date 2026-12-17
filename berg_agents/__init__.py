"""Berg Agents - framework-agnostic multi-agent system.

The main entry point is BergAgentsApp:

    from berg_agents import BergAgentsApp
    app = BergAgentsApp.create()
    app.serve()  # Start web server

Or via CLI:
    python -m berg_agents --web

**Importing a submodule must not import the application.** This package root is
deliberately lazy: importing ``berg_agents.<anything>`` used to run this file,
which imported ``berg_agents.app`` and the whole harness on the way. That is fine
for a user of the package and wrong for a consumer that imports *inside* it and
pays for the app before it asked — anything measuring or tracing import cost.

So the public names stay exactly as they were, but resolve on first use through
PEP 562 (``__getattr__``), and importing a submodule runs only this docstring.
``import berg_agents; berg_agents.BergAgentsApp`` behaves as before;
``from berg_agents.ui.route_handlers.chat import register_chat_routes`` no longer
drags the app in.
"""

from __future__ import annotations

from typing import Any

from loguru import logger

# Keep library silent by default until the host application enables it.
logger.disable("berg_agents")  # ruff: ignore[non-empty-init-module]

# Deliberately not a bare re-export list: the exports must resolve on first use
# (see the docstring), which PEP 562 puts in this file rather than in a helper
# module. The rule is waived with the reason kept beside it.
# ruff: ignore[non-empty-init-module]

_EXPORTS = {
    "AbstractAgent": "berg_agents.core",
    "AgentResult": "berg_agents.core",
    "BergAgentsApp": "berg_agents.app",
    "Harness": "berg_agents.core",
    "RiskLevel": "berg_agents.core",
    "RouterStats": "berg_agents.core",
    "TaskComplexity": "berg_agents.core",
    "TaskContext": "berg_agents.core",
    "configure_logger": "berg_agents.config.logging",
    "get_app": "berg_agents.app"}


def __getattr__(name: str) -> Any:
    """Resolve an export on first use, importing only its own module.

    :param name: The requested public name.
    :return: The attribute from its defining module.
    :raises AttributeError: For a name this package does not export.
    """
    module_path = _EXPORTS.get(name)
    if module_path is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    value = getattr(import_module(module_path), name)
    globals()[name] = value  # cache: the second lookup skips this function
    return value


def __dir__() -> list[str]:
    """The package's public names, for ``dir()`` and tab completion."""
    return sorted(set(globals()) | set(_EXPORTS))
