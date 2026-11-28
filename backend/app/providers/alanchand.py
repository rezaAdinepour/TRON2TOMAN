"""GBP open-market rate from alanchand.com (quoted in Rial)."""

from __future__ import annotations

import re

import httpx

from app.core.currency import FiatUnit, to_decimal, to_toman
from app.providers.base import Market, ProviderError, RateProvider, RateQuote

# Primary: the live price element. Fallback: the schema.org Offer embedded in the page.
_LIVE_RE = re.compile(r'data-live="c\.gbp"[^>]*>\s*([\d,]+)\s*<')
_OFFER_RE = re.compile(r'"priceCurrency"\s*:\s*"IRR"\s*,\s*"price"\s*:\s*"(\d+)"')


def parse_alanchand(html: str) -> int:
    for pattern in (_LIVE_RE, _OFFER_RE):
        match = pattern.search(html)
        if match:
            return int(match.group(1).replace(",", ""))
    raise ProviderError("alanchand: price element not found on page")


class AlanchandProvider(RateProvider):
    id = "alanchand"
    name = "AlanChand"
    url = "https://alanchand.com/en/currencies-price/gbp"
    market = Market.GBP_TOMAN

    async def fetch(self, client: httpx.AsyncClient) -> RateQuote:
        response = await self._get(client, self.url)
        rial = parse_alanchand(response.text)
        return RateQuote(self.id, self.market, last=to_toman(to_decimal(rial), FiatUnit.IRR))
