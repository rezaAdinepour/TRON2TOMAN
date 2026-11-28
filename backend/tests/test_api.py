from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.providers.base import Market, RateQuote
from app.providers.registry import PROVIDERS
from app.services.rates import ProviderResult

LIVE = {
    "tgju": RateQuote("tgju", Market.GBP_TOMAN, last=D("391710")),
    "alanchand": RateQuote("alanchand", Market.GBP_TOMAN, last=D("388900")),
    "coinjar": RateQuote("coinjar", Market.TRX_GBP, last=D("0.2286"), bid=D("0.2267"), ask=D("0.2381")),
    "bitpin": RateQuote("bitpin", Market.TRX_TOMAN, last=D("89505"), bid=D("89400"), ask=D("89600")),
}


class FakeRateService:
    def __init__(self, quotes):
        self.quotes = quotes

    async def get_all(self, *, refresh=False):
        out = {}
        for p in PROVIDERS:
            q = self.quotes.get(p.id)
            out[p.id] = ProviderResult(p, quote=q, error=None if q else f"{p.name}: down")
        return out

    async def aclose(self):
        pass


@pytest.fixture
def client_factory(tmp_path):
    def make(quotes=LIVE):
        app = create_app(Settings(frontend_dist=tmp_path), rate_service=FakeRateService(quotes))
        return TestClient(app)

    return make


def test_config_lists_providers_and_fees(client_factory):
    with client_factory() as client:
        data = client.get("/api/config").json()
    assert {p["id"] for p in data["providers"]} == {"tgju", "alanchand", "coinjar", "bitpin"}
    assert data["fees"]["coinjar_trade_pct"] == 0.10


def test_rates_endpoint(client_factory):
    with client_factory() as client:
        rates = client.get("/api/rates").json()["rates"]
    assert next(r for r in rates if r["provider_id"] == "tgju")["last"] == 391710


def test_quote_accepts_rial_and_toman_equally(client_factory):
    with client_factory() as client:
        toman = client.post("/api/quote", json={"amount": 10_000_000, "unit": "TOMAN"}).json()
        rial = client.post("/api/quote", json={"amount": 100_000_000, "unit": "IRR"}).json()
    assert toman["gbp_to_spend"] == pytest.approx(rial["gbp_to_spend"])
    assert toman["target_irr"] == 100_000_000
    assert len(toman["hops"]) == 5


def test_quote_uses_selected_gbp_source_and_basis(client_factory):
    with client_factory() as client:
        res = client.post(
            "/api/quote", json={"amount": 1_000_000, "gbp_provider": "alanchand", "price_basis": "best"}
        ).json()
    used = {r["market"]: r for r in res["rates_used"]}
    assert used["gbp_toman"]["value"] == 388900
    assert used["trx_gbp"]["value"] == pytest.approx(0.2381)  # ask when buying
    assert used["trx_toman"]["value"] == 89400  # bid when selling


def test_manual_override_rescues_a_down_source(client_factory):
    quotes = {k: v for k, v in LIVE.items() if k != "bitpin"}
    with client_factory(quotes) as client:
        failed = client.post("/api/quote", json={"amount": 1_000_000})
        rescued = client.post("/api/quote", json={"amount": 1_000_000, "overrides": {"trx_toman": 90000}})
    assert failed.status_code == 503
    assert rescued.status_code == 200
    assert {"market": "trx_toman", "value": 90000, "source": "manual"} in rescued.json()["rates_used"]


def test_quote_validation(client_factory):
    with client_factory() as client:
        assert client.post("/api/quote", json={"amount": 0}).status_code == 422
        assert client.post("/api/quote", json={"amount": 5, "gbp_provider": "coinjar"}).status_code == 400
