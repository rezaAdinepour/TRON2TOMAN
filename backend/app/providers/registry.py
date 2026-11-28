"""Central list of rate sources. Register new providers here."""

from __future__ import annotations

from app.providers.alanchand import AlanchandProvider
from app.providers.base import Market, RateProvider
from app.providers.bitpin import BitpinProvider
from app.providers.coinjar import CoinjarProvider
from app.providers.tgju import TgjuProvider

PROVIDERS: tuple[RateProvider, ...] = (
    TgjuProvider(),
    AlanchandProvider(),
    CoinjarProvider(),
    BitpinProvider(),
)

# The provider used for a market when the caller does not pick one.
DEFAULT_PROVIDER: dict[Market, str] = {
    Market.GBP_TOMAN: TgjuProvider.id,
    Market.TRX_GBP: CoinjarProvider.id,
    Market.TRX_TOMAN: BitpinProvider.id,
}


def get_provider(provider_id: str) -> RateProvider:
    for provider in PROVIDERS:
        if provider.id == provider_id:
            return provider
    raise KeyError(provider_id)


def providers_for(market: Market) -> list[RateProvider]:
    return [p for p in PROVIDERS if p.market is market]
