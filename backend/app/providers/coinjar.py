"""TRX/GBP price from the CoinJar Exchange public market-data API."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.currency import to_decimal
from app.providers.base import Market, ProviderError, RateProvider, RateQuote


def parse_coinjar(payload: dict[str, Any]) -> RateQuote:
    try:
        last = to_decimal(payload["last"])
    except (KeyError, TypeError, ArithmeticError) as exc:
        raise ProviderError("coinjar: unexpected ticker format") from exc

    def optional(key: str):
        value = payload.get(key)
        return to_decimal(value) if value not in (None, "", "0", "0.00000000") else None

    return RateQuote(
        CoinjarProvider.id, CoinjarProvider.market, last=last, bid=optional("bid"), ask=optional("ask")
    )


class CoinjarProvider(RateProvider):
    id = "coinjar"
    name = "CoinJar"
    url = "https://www.coinjar.com/uk/buy/tron"
    api_url = "https://data.exchange.coinjar.com/products/TRXGBP/ticker"
    market = Market.TRX_GBP

    async def fetch(self, client: httpx.AsyncClient) -> RateQuote:
        response = await self._get(client, self.api_url)
        return parse_coinjar(response.json())
