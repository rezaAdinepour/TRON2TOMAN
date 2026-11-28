"""Fetches live quotes from every provider concurrently, with a short in-memory cache."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Iterable

import httpx

from app.providers.base import ProviderError, RateProvider, RateQuote

log = logging.getLogger(__name__)


@dataclass
class ProviderResult:
    provider: RateProvider
    quote: RateQuote | None = None
    error: str | None = None
    cached: bool = False


class RateService:
    def __init__(
        self,
        providers: Iterable[RateProvider],
        *,
        ttl_seconds: int = 60,
        timeout_seconds: float = 12.0,
        user_agent: str = "TRON2TOMAN",
    ) -> None:
        self._providers = {p.id: p for p in providers}
        self._ttl = ttl_seconds
        self._cache: dict[str, tuple[float, RateQuote]] = {}
        self._lock = asyncio.Lock()
        self._client = httpx.AsyncClient(
            timeout=timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": user_agent, "Accept-Language": "en-GB,en;q=0.9"},
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def get_all(self, *, refresh: bool = False) -> dict[str, ProviderResult]:
        async with self._lock:  # Avoid hammering sources with duplicate parallel refreshes.
            results = await asyncio.gather(
                *(self._get_one(p, refresh) for p in self._providers.values())
            )
        return {r.provider.id: r for r in results}

    async def _get_one(self, provider: RateProvider, refresh: bool) -> ProviderResult:
        cached = self._cache.get(provider.id)
        if cached and not refresh and time.monotonic() - cached[0] < self._ttl:
            return ProviderResult(provider, quote=cached[1], cached=True)
        try:
            quote = await provider.fetch(self._client)
        except ProviderError as exc:
            log.warning("Rate fetch failed: %s", exc)
            # Serve the last good value if we have one, but still surface the error.
            return ProviderResult(provider, quote=cached[1] if cached else None, error=str(exc), cached=bool(cached))
        except Exception as exc:  # noqa: BLE001 - a broken parser must never crash the API
            log.exception("Unexpected error from %s", provider.id)
            return ProviderResult(provider, quote=cached[1] if cached else None, error=f"{provider.name}: {exc}", cached=bool(cached))
        self._cache[provider.id] = (time.monotonic(), quote)
        return ProviderResult(provider, quote=quote)
