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
"""Configured provider identity for cost tracking.

The model instance is deliberately an OpenAI-compatible one for every
non-Anthropic provider: changing it would change the wire. pydantic-ai
therefore reports a canonical ``openai:<model>`` name that is NOT the
provider the user configured, and price lookup by that name misses both
genai-prices and berg's own manual prices. This module carries the
resolved configuration identity on the model instance and prices usage
from it. Nothing here builds or changes a model connection.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from pydantic_ai_shields import CostTracking

logger = logging.getLogger(__name__)

#: Attribute carrying resolved config identity on a model instance.
IDENTITY_ATTR = "_berg_model_identity"


@dataclass(frozen=True)
class ModelIdentity:
    """Where a model was configured, and the prices declared for it.

    Both ``provider`` and ``model_id`` come straight from the resolved
    config entry, never from splitting a canonical ``provider:model``
    string: model ids themselves contain colons and slashes.
    """

    provider: str
    model_id: str
    base_url: str = ""
    input_price: float | None = None
    output_price: float | None = None
    price_context: dict[str, str] | None = None

    @classmethod
    def from_resolved(cls, resolved: dict[str, Any]) -> ModelIdentity:
        """Build the identity from :func:`registry.resolve_model`'s result."""
        context = resolved.get("price_context")
        return cls(
            provider=str(resolved.get("_provider") or ""),
            model_id=str(resolved.get("model") or ""),
            base_url=str(resolved.get("base_url") or ""),
            input_price=_price(resolved.get("input_price")),
            output_price=_price(resolved.get("output_price")),
            price_context=(
                {str(k): str(v) for k, v in context.items()}
                if isinstance(context, dict)
                else None
            ),
        )

    @property
    def label(self) -> str:
        """The configured ``provider:model`` identity for logs."""
        return f"{self.provider}:{self.model_id}"


def _price(raw: Any) -> float | None:
    """A configured unit price, or None. Zero is a real (free) price."""
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    return value if value >= 0 else None


def attach(model: Any, resolved: dict[str, Any]) -> None:
    """Stick the resolved identity on a model instance, without changing it."""
    setattr(model, IDENTITY_ATTR, ModelIdentity.from_resolved(resolved))


def identity_of(model: Any) -> ModelIdentity | None:
    """Read the identity through pydantic-ai model wrappers, if any."""
    seen: set[int] = set()
    current = model
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        identity = getattr(current, IDENTITY_ATTR, None)
        if isinstance(identity, ModelIdentity):
            return identity
        current = getattr(current, "wrapped", None)
    return None


class BergCostTracking(CostTracking):
    """Stock CostTracking with price resolution keyed by configured identity."""

    def _price_for(
        self,
        identity: ModelIdentity | None,
        model_name: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float | None:
        """Manual config prices win; then genai-prices by configured identity."""
        if identity is None or not identity.provider or not identity.model_id:
            # No configured identity (a test or a foreign model): keep the
            # library's existing best-effort path, warning included.
            return super()._calculate_cost(
                model_name, input_tokens, output_tokens
            )

        if (
            identity.input_price is not None
            and identity.output_price is not None
        ):
            # Unit prices are USD per token, the unit genai-prices uses too.
            # Both zero is a real answer: a local free model resolves cleanly.
            return (
                input_tokens * identity.input_price
                + output_tokens * identity.output_price
            )

        try:
            from genai_prices import calc_price
            from genai_prices.types import Usage

            usage = Usage(
                input_tokens=input_tokens, output_tokens=output_tokens
            )
            # Configured identity first; a provider name the price data
            # does not know can still be matched by its configured URL,
            # and finally by the model id alone. Nothing is invented.
            # Each attempt carries exactly one of calc_price's two
            # mutually-exclusive selector keywords, so the bag stays
            # unpacked rather than spelled out per call.
            attempts: tuple[dict[str, Any], ...] = (
                {"provider_id": identity.provider},
                {"provider_api_url": identity.base_url}
                if identity.base_url
                else {},
                {},
            )
            for lookup in attempts:
                try:
                    result = calc_price(
                        usage,
                        identity.model_id,
                        price_context=identity.price_context,
                        **lookup,
                    )
                    return float(result.total_price)
                except LookupError:
                    continue
            if self.strict:
                from pydantic_ai_shields import PricingError

                raise PricingError(identity.label)
            logger.warning(
                "CostTracking: failed to resolve price for configured model '%s'",
                identity.label,
            )
            return None
        except Exception:
            if self.strict:
                from pydantic_ai_shields import PricingError

                raise PricingError(identity.label) from None
            logger.warning(
                "CostTracking: failed to resolve price for configured model '%s'",
                identity.label,
            )
            return None

    async def after_run(self, ctx: Any, *, result: Any) -> Any:
        """Track usage, pricing the configured model rather than the wire name.

        Mirrors the library's ``after_run`` so the serving model is read from
        THIS run's context: a shared capability serving concurrent sessions
        must not hold the model on instance state.
        """
        import inspect

        from pydantic_ai_shields import CostInfo

        usage = ctx.usage
        run_input = usage.input_tokens or 0
        run_output = usage.output_tokens or 0

        self._total_request_tokens += run_input
        self._total_response_tokens += run_output
        self._run_count += 1

        model_id = getattr(ctx.model, "model_id", None)
        model_name = str(model_id) if model_id else str(self.model_name or "")
        run_cost = (
            self._price_for(
                identity_of(ctx.model), model_name, run_input, run_output
            )
            if model_name
            else None
        )
        if run_cost is not None:
            self._total_cost_usd += run_cost

        if self.on_cost_update is not None:
            info = CostInfo(
                run_cost_usd=run_cost,
                total_cost_usd=(
                    self._total_cost_usd if run_cost is not None else None
                ),
                run_request_tokens=run_input,
                run_response_tokens=run_output,
                total_request_tokens=self._total_request_tokens,
                total_response_tokens=self._total_response_tokens,
                run_count=self._run_count,
            )
            cb_result = self.on_cost_update(info)
            if inspect.isawaitable(cb_result):
                await cb_result

        if (
            self.budget_usd is not None
            and self._total_cost_usd >= self.budget_usd
        ):
            from pydantic_ai_shields import BudgetExceededError

            raise BudgetExceededError(self._total_cost_usd, self.budget_usd)

        return result
