"""The one process-wide registry, and the one place it is built.

Two modules used to build their own ``Harness(enable_inference=False)`` and
cache it under their own name: the chat routes cached one, the agent-run
tools cached another. One app therefore held two agent lists, so a plugin
toggled in one place looked unchanged in the other - two rosters disagreeing
about what agents exist.

This is that single cache. Inference-free, because a registry here exists to
ADDRESS agents (build one, read its catalog entry), never to run a model
itself: a turn resolves its own model from the conversation's record.
"""

from __future__ import annotations

from typing import Any

from berg_agents.core.harness.harness import Harness

#: The one inference-free registry this process shares.
_SHARED: dict[str, Any] = {}


def shared_harness() -> Harness:
    """The one inference-free registry, built once per process.

    :return: The shared registry.
    """
    registry = _SHARED.get("registry")
    if registry is None:
        registry = Harness(enable_inference=False)
        _SHARED["registry"] = registry
    return registry
