"""Toolsets a capability rebuilds per run, stabilized for durable runs.

pydantic-ai's durable engine registers the toolsets an agent holds at
CONSTRUCTION, and it judges by instance identity. A capability whose
``for_run`` returns a copy — ``CompactOnRequest`` resets its per-run
counters with ``replace(self)`` — makes the engine re-collect every
capability contribution for the run, and a capability that builds its
toolset inside ``get_toolset`` then hands the run a FRESH instance the
construction registration does not cover. The run is refused: "cannot be
added at runtime with pgtask".

These subclasses hold one toolset per capability id. The id survives
``replace`` — the copy carries it — so the run-time re-collection returns
exactly the instance construction registered. The cache is keyed by the
durable id, which is already the engine's own registry key, so one
instance across an agent's rebuilds is the sharing model the engine
itself uses.

Berg's chat agent carries these six capabilities; the registry agents do
not, which is why a durable specialist turn needed none of this.
"""

from __future__ import annotations

from typing import Any, ClassVar

from pydantic_ai.capabilities.abstract import AbstractCapability


class _StableToolset(AbstractCapability[Any]):
    """Hold one toolset per capability id, so a per-run copy reuses it.

    Typed against the capability base so ``super().get_toolset()`` resolves
    against the real capability class it is mixed into — the runtime MRO
    already places that class after this mixin.
    """

    #: capability id -> the toolset built once for it. Class-level because
    #: ``dataclasses.replace`` copies fields, not attributes, so an
    #: instance-level cache would reset on the copy that needs it.
    _toolset_cache: ClassVar[dict[str, Any]] = {}

    def get_toolset(self) -> Any:
        """The capability's toolset, built once and reused by its copies.

        :return: The stable toolset instance, or ``None`` when the
            capability contributes none natively.
        """
        key = str(getattr(self, "id", None) or type(self).__name__)
        toolset = self._toolset_cache.get(key)
        if toolset is None:
            toolset = super().get_toolset()
            if toolset is not None:
                self._toolset_cache[key] = toolset
        return toolset


def _stable(base: type) -> type:
    """A capability class whose ``get_toolset`` returns a stable instance.

    :param base: The capability class to stabilize.
    :return: The subclass, in place of the base at construction sites.
    """
    return type(f"Stable{base.__name__}", (_StableToolset, base), {})


def _bases() -> dict[str, type]:
    """The six capability classes berg's chat agent carries.

    Imported here rather than at module level so a harness without one of
    them keeps this module importable — the chat agent degrades to the
    plain class, exactly as before.

    :return: The class by the name its stable subclass takes.
    """
    from pydantic_ai.capabilities import WebFetch, WebSearch
    from pydantic_ai_harness.ask_user import AskUser
    from pydantic_ai_harness.capability_creation import CapabilityCreation
    from pydantic_ai_harness.compaction import CompactOnRequest
    from pydantic_ai_harness.conversation_search import ConversationSearch

    return {
        "WebSearch": WebSearch,
        "WebFetch": WebFetch,
        "AskUser": AskUser,
        "CapabilityCreation": CapabilityCreation,
        "CompactOnRequest": CompactOnRequest,
        "ConversationSearch": ConversationSearch}


StableWebSearch: Any = _stable(_bases()["WebSearch"])
StableWebFetch: Any = _stable(_bases()["WebFetch"])
StableAskUser: Any = _stable(_bases()["AskUser"])
StableCapabilityCreation: Any = _stable(_bases()["CapabilityCreation"])
StableCompactOnRequest: Any = _stable(_bases()["CompactOnRequest"])
StableConversationSearch: Any = _stable(_bases()["ConversationSearch"])
