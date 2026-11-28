"""Common contract for every live-rate source.

To add a new source:
  1. Subclass :class:`RateProvider` in a new module of this package.
  2. Implement :meth:`RateProvider.fetch`.
  3. Register an instance in :mod:`app.providers.registry`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

import httpx


class Market(str, Enum):
    """The three prices the transfer route depends on."""

    GBP_TOMAN = "gbp_toman"  # 1 GBP in Toman on Iran's open market (reference only)
    TRX_GBP = "trx_gbp"  # 1 TRX in GBP where TRX is bought
    TRX_TOMAN = "trx_toman"  # 1 TRX in Toman where TRX is sold


class ProviderError(RuntimeError):
    """Raised when a source is unreachable or its response cannot be parsed."""


@dataclass(frozen=True)
class RateQuote:
    provider_id: str
    market: Market
    last: Decimal
    bid: Decimal | None = None
    ask: Decimal | None = None
    fetched_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def price(self, basis: str = "last", side: str = "buy") -> Decimal:
        """Return the price for a pricing basis.

        ``basis="best"`` uses the order book: the ask when buying, the bid when selling.
        Falls back to the last traded price when the book side is unavailable.
        """
        if basis == "best":
            book = self.ask if side == "buy" else self.bid
            if book:
                return book
        return self.last


class RateProvider(ABC):
    id: str
    name: str
    url: str
    market: Market

    @abstractmethod
    async def fetch(self, client: httpx.AsyncClient) -> RateQuote:
        """Fetch the latest quote, already normalised to the market's units."""

    async def _get(self, client: httpx.AsyncClient, url: str) -> httpx.Response:
        try:
            response = await client.get(url)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"{self.name}: request failed ({exc.__class__.__name__})") from exc
        return response
