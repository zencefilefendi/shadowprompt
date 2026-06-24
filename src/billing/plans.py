"""
Purchasable plans → API key tiers.

A plan maps a price to a tier the key is upgraded to on successful payment. The
Stripe price id is read from the environment so the same code works across test
and live modes; it is only needed when the Stripe provider is active.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    id: str
    label: str
    tier: str            # the api-key tier granted on purchase
    price_usd: int       # monthly, in whole dollars (card / Stripe display)
    price_try: int       # monthly, in whole Turkish lira (bank transfer / EFT)
    rpm: int
    stripe_price_env: str  # env var holding the Stripe price id


PLANS: dict[str, Plan] = {
    "research": Plan(
        id="research", label="Research", tier="research",
        price_usd=29, price_try=999, rpm=600, stripe_price_env="STRIPE_PRICE_RESEARCH",
    ),
}


def get_plan(plan_id: str) -> Plan | None:
    return PLANS.get(plan_id)


def stripe_price_id(plan: Plan) -> str | None:
    return os.environ.get(plan.stripe_price_env)
