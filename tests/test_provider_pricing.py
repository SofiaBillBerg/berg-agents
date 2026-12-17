# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.

"""Cost tracking resolves price by configured provider + model, not wire name.

The wire model stays an OpenAI-compatible one for every non-Anthropic
provider. These tests pin the seam that keeps price lookup honest:

* the resolved config identity is carried on the model instance;
* manual ``input_price`` / ``output_price`` win, including zero;
* a slash/colon model id is never split by hand;
* without manual prices genai-prices is asked by configured identity,
  and an unknown model keeps the existing best-effort warning path.
"""

from __future__ import annotations

import asyncio
import io

from collections.abc import Iterator
from types import SimpleNamespace

import pytest

from loguru import logger as loguru_logger
from pydantic_ai.usage import RequestUsage, RunUsage

from berg_agents.providers.models import resolve_model_instance
from berg_agents.providers.pricing import (
    BergCostTracking,
    ModelIdentity,
    attach,
    identity_of,
)
from berg_agents.ui.route_handlers.sessions import working_history_status


def _config() -> dict:
    """Synthetic multi-provider config with colons and slashes in model ids."""
    return {
        "providers": {
            "ollama": {
                "options": {"baseURL": "http://localhost:11434/v1"},
                "models": {
                    "bonsai-2:9b": {
                        "options": {"input_price": 0, "output_price": 0}
                    },
                    "byczech/qwen3.6-16G-UD-IQ3_S:35b": {
                        "options": {"input_price": 0, "output_price": 0}
                    }}},
            "paid": {
                "options": {"baseURL": "http://localhost:9999/v1"},
                "models": {
                    "team/model:v2": {
                        "options": {
                            "input_price": 0.0000025,
                            "output_price": 0.00001}
                    }
                }},
            "priced": {
                "options": {"baseURL": "https://api.openai.com/v1"},
                "models": {"gpt-4o": {}}},
            "free-unknown": {
                "options": {"baseURL": "http://localhost:1234/v1"},
                "models": {"unknown-local:9b": {}}}}
    }


def _ctx(
    model: object, input_tokens: int, output_tokens: int
) -> SimpleNamespace:
    usage = RunUsage()
    usage.incr(
        RequestUsage(input_tokens=input_tokens, output_tokens=output_tokens)
    )
    return SimpleNamespace(model=model, usage=usage)


def test_identity_comes_from_config_and_survives_a_wrapper() -> None:
    """A slash/colon id stays whole; provider is the configured one."""
    model = resolve_model_instance(
        "byczech/qwen3.6-16G-UD-IQ3_S:35b", _config()
    )
    identity = identity_of(model)
    assert identity is not None
    assert identity.provider == "ollama"
    assert identity.model_id == "byczech/qwen3.6-16G-UD-IQ3_S:35b"
    assert identity.input_price == 0
    assert identity_of(SimpleNamespace(wrapped=model)) == identity
    # The wire name is deliberately unchanged: price lookup uses identity.
    assert model.model_id == "openai:byczech/qwen3.6-16G-UD-IQ3_S:35b"


@pytest.fixture
def loguru_warnings() -> Iterator[io.StringIO]:
    """Loguru's warnings as text — what caplog gives stdlib logging.

    berg's modules log through loguru, so a caplog assertion sees an
    empty string however loud the run is. Two moves make the channel
    capturable: a sink at WARNING, and enabling the ``berg_agents``
    namespace, which the package's ``__init__`` disables for everything
    outside the app. The disable is restored afterwards so a suite that
    enabled it here does not leak berg's logging into later tests.
    """
    stream = io.StringIO()
    handler_id = loguru_logger.add(stream, level="WARNING", format="{message}")
    loguru_logger.enable("berg_agents")
    yield stream
    loguru_logger.remove(handler_id)
    loguru_logger.disable("berg_agents")


def test_manual_zero_prices_resolve_without_a_warning(
    loguru_warnings: io.StringIO,
) -> None:
    """A free local model is a real, clean zero — not a failed lookup."""
    model = resolve_model_instance("bonsai-2:9b", _config())
    tracker = BergCostTracking()
    result = asyncio.run(tracker.after_run(_ctx(model, 1000, 200), result=None))
    assert result is None
    assert tracker.total_cost == 0
    assert tracker._total_request_tokens == 1000
    assert "failed to resolve price" not in loguru_warnings.getvalue()


def test_manual_nonzero_prices_are_authoritative() -> None:
    """Configured per-token prices win over genai-prices."""
    model = resolve_model_instance("team/model:v2", _config())
    tracker = BergCostTracking()
    asyncio.run(tracker.after_run(_ctx(model, 1000, 200), result="ok"))
    assert tracker.total_cost == pytest.approx(1000 * 0.0000025 + 200 * 0.00001)


def test_fallback_prices_by_configured_provider_model() -> None:
    """Without manual prices genai-prices is asked with provider:model."""
    model = resolve_model_instance("gpt-4o", _config())
    tracker = BergCostTracking()
    asyncio.run(tracker.after_run(_ctx(model, 1000, 0), result=None))
    assert tracker.total_cost > 0


def test_unknown_model_uses_the_existing_warning_path(
    loguru_warnings: io.StringIO,
) -> None:
    """A model no price source knows keeps the library's best-effort path."""
    model = resolve_model_instance("unknown-local:9b", _config())
    tracker = BergCostTracking()
    asyncio.run(tracker.after_run(_ctx(model, 10, 2), result=None))
    assert tracker.total_cost == 0
    assert (
        "failed to resolve price for configured model"
        in loguru_warnings.getvalue()
    )


def test_no_identity_falls_back_to_the_library_path() -> None:
    """A foreign model keeps stock CostTracking behaviour."""
    foreign = SimpleNamespace(model_id="openai:bonsai-2:9b")
    tracker = BergCostTracking()
    asyncio.run(tracker.after_run(_ctx(foreign, 10, 2), result=None))
    assert tracker.total_cost == 0


def test_identity_from_resolved_preserves_context() -> None:
    """Price context is carried as plain strings for genai-prices variants."""
    identity = ModelIdentity.from_resolved({
        "_provider": "paid",
        "model": "team/model:v2",
        "base_url": "http://localhost:9999/v1",
        "input_price": 1,
        "output_price": 2,
        "price_context": {"service_tier": "priority"}})
    assert identity.price_context == {"service_tier": "priority"}
    assert identity.label == "paid:team/model:v2"


def test_attach_replaces_only_metadata() -> None:
    """Attaching the identity does not touch model behaviour or wire fields."""
    model = SimpleNamespace(model_id="x")
    resolved = {
        "_provider": "ollama",
        "model": "x",
        "base_url": "http://localhost:11434/v1",
        "input_price": 0,
        "output_price": 0}
    before = dict(vars(model))
    attach(model, resolved)
    after = dict(vars(model))
    after.pop("_berg_model_identity", None)
    assert after == before


def test_deep_agent_has_exactly_one_cost_tracking_capability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The built agent carries berg's cost cap, not a second library one."""
    from unittest.mock import patch

    from pydantic_ai.capabilities.abstract import leaf_capabilities
    from pydantic_ai.models.test import TestModel
    from pydantic_ai_shields import CostTracking

    from berg_agents.agents import build as build_module
    from berg_agents.providers import models as models_module

    with patch.object(
        models_module, "resolve_agent_model", return_value=(TestModel(), {})
    ):
        agent = build_module.build_agent(
            "general",
            model_id="bonsai-2:9b",
            root_dir="/home/sofiabillberg/code-projects/berg-agents",
            session_id="probe-costid-20261215__berg-agents",
        )
    cost_caps = [
        c
        for c in leaf_capabilities(agent.root_capability)
        if isinstance(c, CostTracking)
    ]
    assert len(cost_caps) == 1
    assert isinstance(cost_caps[0], BergCostTracking)


def test_qualified_id_selects_the_configured_provider_for_price() -> None:
    """A qualified id wins over a bare name shared by two providers."""
    cfg = {
        "providers": {
            "first": {
                "options": {"baseURL": "http://localhost:1111/v1"},
                "models": {
                    "shared/model:v2": {
                        "options": {
                            "input_price": 0.000001,
                            "output_price": 0.000002}
                    }
                }},
            "second": {
                "options": {"baseURL": "http://localhost:2222/v1"},
                "models": {
                    "shared/model:v2": {
                        "options": {
                            "input_price": 0.000003,
                            "output_price": 0.000004}
                    }
                }}}
    }
    from berg_agents.providers.registry import provider_for_model, resolve_model

    first = resolve_model_instance("first:shared/model:v2", cfg)
    second = resolve_model_instance("second:shared/model:v2", cfg)
    first_identity = identity_of(first)
    second_identity = identity_of(second)
    assert first_identity is not None
    assert second_identity is not None
    assert first_identity.provider == "first"
    assert second_identity.provider == "second"
    assert first_identity.input_price == pytest.approx(0.000001)
    assert second_identity.input_price == pytest.approx(0.000003)
    assert resolve_model("first:shared/model:v2", cfg)["_provider"] == "first"
    assert provider_for_model("second:shared/model:v2", cfg) == "second"
    # Bare ids still resolve by first declaration, unchanged.
    assert resolve_model("shared/model:v2", cfg)["_provider"] == "first"


def test_bare_id_with_colons_is_never_split() -> None:
    """A declared bare id containing colons stays one model key."""
    from berg_agents.providers.registry import resolve_model

    resolved = resolve_model("bonsai-2:9b", _config())
    assert resolved["model"] == "bonsai-2:9b"
    assert resolved["_provider"] == "ollama"


def test_unknown_qualified_id_raises_loudly() -> None:
    """A prefix that is no configured provider is not a guess."""
    from berg_agents.providers.registry import resolve_model

    with pytest.raises(KeyError, match="not declared"):
        resolve_model("nobody:bonsai-2:9b", _config())


def test_qualified_id_selects_the_right_declared_limit() -> None:
    """Two providers sharing a bare model name keep their own windows."""
    from berg_agents.capabilities.context_capabilities import (  # ruff: ignore[import-private-name]
        _lookup_model as lookup,  # ruff: ignore[import-private-name]
    )

    first = {"limit": {"context": 1000}}
    second = {"limit": {"context": 2000}}
    models = {"first/shared:v2": first, "second/shared:v2": second}
    assert lookup(models, "first:shared:v2") is first
    assert lookup(models, "second:shared:v2") is second
    assert lookup(models, "shared:v2") is None


def test_working_history_status_reports_only_stored_facts() -> None:
    """No covered count is invented; only view size vs record size."""
    assert working_history_status(None, 10) is None
    assert working_history_status([1, 2], 10) == {
        "present": True,
        "working_messages": 2,
        "authoritative_messages": 10,
        "compacted": True}
    status = working_history_status([1, 2], 2)
    assert status is not None
    assert status["compacted"] is False
