"""TRX/GBP price from CoinJar.

Primary source is CoinJar PriceHub, the same feed that powers
https://www.coinjar.com/uk/buy/tron. Its ``reference`` price is what the buy page
shows and is updated continuously.

The CoinJar Exchange ticker is kept only as a fallback: the TRX/GBP order book
there is thin, so its "last" price can be hours or days old.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.currency import to_decimal
from app.providers.base import Market, ProviderError, RateProvider, RateQuote

PAIR_ID = "TRX-GBP"


def _optional(value: Any):
    return to_decimal(value) if value not in (None, "") and to_decimal(value) > 0 else None


def parse_pricehub(payload: dict[str, Any]) -> RateQuote:
    for rate in payload.get("rates") or []:
        if rate.get("id") == PAIR_ID:
            try:
                reference = to_decimal(rate["reference"])
            except (KeyError, TypeError, ArithmeticError) as exc:
                raise ProviderError("coinjar: TRX-GBP rate has no reference price") from exc
            return RateQuote(
                CoinjarProvider.id,
                CoinjarProvider.market,
                last=reference,
                bid=_optional(rate.get("bid")),
                ask=_optional(rate.get("ask")),
            )
    raise ProviderError(f"coinjar: {PAIR_ID} not found in PriceHub rates")


def parse_exchange_ticker(payload: dict[str, Any]) -> RateQuote:
    try:
        last = to_decimal(payload["last"])
    except (KeyError, TypeError, ArithmeticError) as exc:
        raise ProviderError("coinjar: unexpected exchange ticker format") from exc
    return RateQuote(
        CoinjarProvider.id,
        CoinjarProvider.market,
        last=last,
        bid=_optional(payload.get("bid")),
        ask=_optional(payload.get("ask")),
    )


class CoinjarProvider(RateProvider):
    id = "coinjar"
    name = "CoinJar"
    url = "https://www.coinjar.com/uk/buy/tron"
    pricehub_url = "https://api.pricehub.coinjar.com/rates/GBP"
    exchange_url = "https://data.exchange.coinjar.com/products/TRXGBP/ticker"
    market = Market.TRX_GBP

    async def fetch(self, client: httpx.AsyncClient) -> RateQuote:
        try:
            response = await self._get(client, self.pricehub_url)
            return parse_pricehub(response.json())
        except (ProviderError, ValueError) as primary:
            try:
                response = await self._get(client, self.exchange_url)
                return parse_exchange_ticker(response.json())
            except (ProviderError, ValueError):
                raise ProviderError(f"coinjar: price unavailable ({primary})") from primary
