"""Request/response models for the HTTP API (the contract the frontend relies on)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.config import FeeDefaults
from app.core.currency import FiatUnit
from app.providers.base import Market

PriceBasis = Literal["last", "best"]


class RateOut(BaseModel):
    provider_id: str
    name: str
    url: str
    market: Market
    last: float | None
    bid: float | None
    ask: float | None
    fetched_at: datetime | None
    cached: bool
    error: str | None


class RatesResponse(BaseModel):
    rates: list[RateOut]


class ProviderInfo(BaseModel):
    id: str
    name: str
    url: str
    market: Market


class AppConfigResponse(BaseModel):
    version: str
    fees: FeeDefaults
    providers: list[ProviderInfo]
    default_providers: dict[Market, str]


class RateOverrides(BaseModel):
    """Manually typed rates; any value given here wins over the live rate."""

    gbp_toman: float | None = Field(None, gt=0)
    trx_gbp: float | None = Field(None, gt=0)
    trx_toman: float | None = Field(None, gt=0)


class QuoteRequest(BaseModel):
    amount: float = Field(..., gt=0, description="How much should arrive in Iran")
    unit: FiatUnit = FiatUnit.TOMAN
    gbp_provider: str = "tgju"
    price_basis: PriceBasis = "last"
    fees: FeeDefaults | None = None
    overrides: RateOverrides = RateOverrides()


class RateUsed(BaseModel):
    market: Market
    value: float
    source: str  # provider id, or "manual"


class HopOut(BaseModel):
    id: str
    title: str
    detail: str
    unit_in: str
    unit_out: str
    fee_kind: str
    fee_value: float
    amount_in: float
    amount_out: float
    fee: float
    fee_gbp: float


class QuoteResponse(BaseModel):
    target_toman: float
    target_irr: float
    gbp_to_spend: float
    trx_to_buy: float
    trx_to_sell: float
    total_fees_gbp: float
    effective_rate: float
    route_rate: float
    market_rate: float
    market_gbp_equivalent: float
    vs_market_pct: float
    hops: list[HopOut]
    rates_used: list[RateUsed]
    warnings: list[str]
