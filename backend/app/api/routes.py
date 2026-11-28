"""HTTP endpoints. Thin layer: validation in schemas, logic in services."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request

from app import __version__
from app.api.schemas import (
    AppConfigResponse,
    HopOut,
    ProviderInfo,
    QuoteRequest,
    QuoteResponse,
    RateOut,
    RatesResponse,
    RateUsed,
)
from app.core.config import Settings, get_settings
from app.core.currency import RIAL_PER_TOMAN, to_decimal, to_toman
from app.providers.base import Market
from app.providers.registry import DEFAULT_PROVIDER, PROVIDERS, get_provider
from app.services.calculator import Fees, Rates, plan_transfer
from app.services.rates import ProviderResult, RateService

router = APIRouter(prefix="/api")


def get_rate_service(request: Request) -> RateService:
    return request.app.state.rate_service


def _num(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/config", response_model=AppConfigResponse)
async def app_config(settings: Settings = Depends(get_settings)) -> AppConfigResponse:
    return AppConfigResponse(
        version=__version__,
        fees=settings.fees,
        providers=[ProviderInfo(id=p.id, name=p.name, url=p.url, market=p.market) for p in PROVIDERS],
        default_providers=DEFAULT_PROVIDER,
    )


def _rate_out(result: ProviderResult) -> RateOut:
    p, q = result.provider, result.quote
    return RateOut(
        provider_id=p.id,
        name=p.name,
        url=p.url,
        market=p.market,
        last=_num(q.last) if q else None,
        bid=_num(q.bid) if q else None,
        ask=_num(q.ask) if q else None,
        fetched_at=q.fetched_at if q else None,
        cached=result.cached,
        error=result.error,
    )


@router.get("/rates", response_model=RatesResponse)
async def rates(refresh: bool = False, service: RateService = Depends(get_rate_service)) -> RatesResponse:
    results = await service.get_all(refresh=refresh)
    return RatesResponse(rates=[_rate_out(r) for r in results.values()])


@router.post("/quote", response_model=QuoteResponse)
async def quote(
    body: QuoteRequest,
    service: RateService = Depends(get_rate_service),
    settings: Settings = Depends(get_settings),
) -> QuoteResponse:
    try:
        gbp_provider = get_provider(body.gbp_provider)
    except KeyError:
        raise HTTPException(400, f"Unknown provider '{body.gbp_provider}'") from None
    if gbp_provider.market is not Market.GBP_TOMAN:
        raise HTTPException(400, f"'{body.gbp_provider}' does not quote GBP")

    results = await service.get_all()
    warnings: list[str] = []
    used: list[RateUsed] = []

    def resolve(market: Market, provider_id: str, side: str, override: float | None) -> Decimal:
        if override is not None:
            used.append(RateUsed(market=market, value=override, source="manual"))
            return to_decimal(override)
        result = results[provider_id]
        if result.error:
            warnings.append(result.error)
        if result.quote is None:
            raise HTTPException(
                503, f"{result.provider.name} is unavailable right now. Enter its rate manually to continue."
            )
        value = result.quote.price(body.price_basis, side)
        used.append(RateUsed(market=market, value=float(value), source=provider_id))
        return value

    market_rates = Rates(
        gbp_toman=resolve(Market.GBP_TOMAN, gbp_provider.id, "sell", body.overrides.gbp_toman),
        trx_gbp=resolve(Market.TRX_GBP, DEFAULT_PROVIDER[Market.TRX_GBP], "buy", body.overrides.trx_gbp),
        trx_toman=resolve(Market.TRX_TOMAN, DEFAULT_PROVIDER[Market.TRX_TOMAN], "sell", body.overrides.trx_toman),
    )

    fee_cfg = body.fees or settings.fees
    fees = Fees(**{k: to_decimal(v) for k, v in fee_cfg.model_dump().items()})
    target = to_toman(to_decimal(body.amount), body.unit)

    try:
        plan = plan_transfer(target, fees, market_rates)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    return QuoteResponse(
        target_toman=float(plan.target_toman),
        target_irr=float(plan.target_toman * RIAL_PER_TOMAN),
        gbp_to_spend=float(plan.gbp_to_spend),
        trx_to_buy=float(plan.trx_to_buy),
        trx_to_sell=float(plan.trx_to_sell),
        total_fees_gbp=float(plan.total_fees_gbp),
        effective_rate=float(plan.effective_rate),
        route_rate=float(plan.route_rate),
        market_rate=float(plan.market_rate),
        market_gbp_equivalent=float(plan.market_gbp_equivalent),
        vs_market_pct=float(plan.vs_market_pct),
        hops=[
            HopOut(
                id=h.hop.id,
                title=h.hop.title,
                detail=h.hop.detail,
                unit_in=h.hop.unit_in,
                unit_out=h.hop.unit_out,
                fee_kind=h.hop.fee_kind.value,
                fee_value=float(h.hop.fee_value),
                amount_in=float(h.amount_in),
                amount_out=float(h.amount_out),
                fee=float(h.fee),
                fee_gbp=float(h.fee_gbp),
            )
            for h in plan.hops
        ],
        rates_used=used,
        warnings=sorted(set(warnings)),
    )
