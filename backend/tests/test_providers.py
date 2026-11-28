from decimal import Decimal as D

import httpx
import pytest
import respx

from app.providers.alanchand import parse_alanchand
from app.providers.base import ProviderError
from app.providers.bitpin import BitpinProvider, parse_bitpin_orderbook, parse_bitpin_ticker
from app.providers.coinjar import CoinjarProvider, parse_coinjar
from app.providers.tgju import TgjuProvider, parse_tgju

TGJU_HTML = """
<span class="title">نرخ فعلی::</span>
<span class="price" data-col="info.last_trade.PDrCotVal">3,917,100</span>
"""
ALAN_HTML = '<p class="v4-chero__price"><b data-live="c.gbp" data-f="s">3,889,000</b> <small>IRR</small></p>'
ALAN_LD_ONLY = '{"@type":"Offer","priceCurrency":"IRR","price":"3889000","availability":"x"}'


def test_parse_tgju():
    assert parse_tgju(TGJU_HTML) == 3_917_100


def test_parse_alanchand_live_and_fallback():
    assert parse_alanchand(ALAN_HTML) == 3_889_000
    assert parse_alanchand(ALAN_LD_ONLY) == 3_889_000


@pytest.mark.parametrize("parser", [parse_tgju, parse_alanchand])
def test_parsers_fail_loudly_on_layout_change(parser):
    with pytest.raises(ProviderError):
        parser("<html>redesigned</html>")


def test_parse_coinjar():
    quote = parse_coinjar({"last": "0.2331", "bid": "0.2267", "ask": "0.2381"})
    assert quote.last == D("0.2331")
    assert quote.price("best", "buy") == D("0.2381")
    assert quote.price("last", "buy") == D("0.2331")


def test_parse_bitpin():
    tickers = [{"symbol": "BTC_IRT", "price": "1"}, {"symbol": "TRX_IRT", "price": "90368"}]
    assert parse_bitpin_ticker(tickers) == D("90368")
    bid, ask = parse_bitpin_orderbook({"bids": [["90100", "1"], ["90300", "2"]], "asks": [["90368", "1"], ["90500", "1"]]})
    assert (bid, ask) == (D("90300"), D("90368"))


@respx.mock
async def test_tgju_converts_rial_to_toman():
    respx.get(TgjuProvider.url).respond(200, text=TGJU_HTML)
    async with httpx.AsyncClient() as client:
        quote = await TgjuProvider().fetch(client)
    assert quote.last == D("391710")


@respx.mock
async def test_bitpin_survives_missing_orderbook():
    respx.get(BitpinProvider.tickers_url).respond(200, json=[{"symbol": "TRX_IRT", "price": "89505"}])
    respx.get(BitpinProvider.orderbook_url).respond(500)
    async with httpx.AsyncClient() as client:
        quote = await BitpinProvider().fetch(client)
    assert quote.last == D("89505") and quote.bid is None


@respx.mock
async def test_http_errors_become_provider_errors():
    respx.get(CoinjarProvider.api_url).respond(503)
    async with httpx.AsyncClient() as client:
        with pytest.raises(ProviderError):
            await CoinjarProvider().fetch(client)
