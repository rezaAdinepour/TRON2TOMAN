"""TRX/Toman price from BitPin's public market API (quoted in Toman, symbol TRX_IRT)."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from app.core.currency import to_decimal
from app.providers.base import Market, ProviderError, RateProvider, RateQuote

SYMBOL = "TRX_IRT"


def parse_bitpin_ticker(tickers: list[dict[str, Any]]) -> Any:
    for ticker in tickers:
        if ticker.get("symbol") == SYMBOL:
            return to_decimal(ticker["price"])
    raise ProviderError(f"bitpin: {SYMBOL} not found in tickers")


def parse_bitpin_orderbook(book: dict[str, Any]) -> tuple[Any, Any]:
    """Return (best_bid, best_ask) or (None, None) when the book is empty."""
    bids = book.get("bids") or []
    asks = book.get("asks") or []
    best_bid = max((to_decimal(p) for p, _ in bids), default=None)
    best_ask = min((to_decimal(p) for p, _ in asks), default=None)
    return best_bid, best_ask


class BitpinProvider(RateProvider):
    id = "bitpin"
    name = "BitPin"
    url = "https://bitpin.ir/coin/TRX"
    tickers_url = "https://api.bitpin.org/api/v1/mkt/tickers/"
    orderbook_url = f"https://api.bitpin.ir/api/v1/mth/orderbook/{SYMBOL}/"
    market = Market.TRX_TOMAN

    async def fetch(self, client: httpx.AsyncClient) -> RateQuote:
        ticker_res, book_res = await asyncio.gather(
            self._get(client, self.tickers_url),
            self._get(client, self.orderbook_url),
            return_exceptions=True,
        )
        if isinstance(ticker_res, Exception):
            raise ticker_res
        last = parse_bitpin_ticker(ticker_res.json())

        bid = ask = None
        if not isinstance(book_res, Exception):
            try:
                bid, ask = parse_bitpin_orderbook(book_res.json())
            except (ValueError, TypeError, ArithmeticError):
                pass  # The order book is optional; the ticker price is enough.
        return RateQuote(self.id, self.market, last=last, bid=bid, ask=ask)
