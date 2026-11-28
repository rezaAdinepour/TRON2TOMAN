"""GBP open-market rate from tgju.org (quoted in Rial)."""

from __future__ import annotations

import re

import httpx

from app.core.currency import FiatUnit, to_decimal, to_toman
from app.providers.base import Market, ProviderError, RateProvider, RateQuote

_PRICE_RE = re.compile(r'data-col="info\.last_trade\.PDrCotVal"[^>]*>\s*([\d,]+)\s*<')


def parse_tgju(html: str) -> int:
    match = _PRICE_RE.search(html)
    if not match:
        raise ProviderError("tgju: price element not found on page")
    return int(match.group(1).replace(",", ""))


class TgjuProvider(RateProvider):
    id = "tgju"
    name = "TGJU"
    url = "https://www.tgju.org/profile/price_gbp"
    market = Market.GBP_TOMAN

    async def fetch(self, client: httpx.AsyncClient) -> RateQuote:
        response = await self._get(client, self.url)
        rial = parse_tgju(response.text)
        return RateQuote(self.id, self.market, last=to_toman(to_decimal(rial), FiatUnit.IRR))
