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

import logging
from typing import Any

from berg_agents.core.harness.harness import Harness

#: The one inference-free registry this process shares.
_SHARED: dict[str, Any] = {}

logger = logging.getLogger(__name__)


def shared_harness(**options: Any) -> Harness:
    """The one registry this process shares, built once.

    :param options: Forwarded to :class:`Harness` on the FIRST call that
        builds it — ``enable_inference``, ``enable_router_stats``,
        ``hitl_gates``, ``model_cfg``. Later calls get the built object
        back and their options are IGNORED, which is the point: one
        registry, so the app's configuration is applied once and every
        reader sees the same object. A caller that needs different
        options is asking for a second registry, and a second registry is
        the bug this module exists to prevent.
    :return: The shared registry.
    """
    registry = _SHARED.get("registry")
    if registry is None:
        registry = Harness(**options)
        _SHARED["registry"] = registry
    elif options:
        logger.debug(
            "shared_harness already built; ignoring %s", sorted(options)
        )
    return registry
