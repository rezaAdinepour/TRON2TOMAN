from decimal import Decimal as D

import pytest

from app.services.calculator import Fees, Rates, plan_transfer

RATES = Rates(gbp_toman=D("391710"), trx_gbp=D("0.2286"), trx_toman=D("89505"))
FEES = Fees(
    coinjar_trade_pct=D("0.10"),
    coinjar_withdrawal_trx=D("1.5"),
    wallet_transfer_trx=D("0.3"),
    bitpin_deposit_trx=D("0.3"),
    bitpin_sell_pct=D("0.35"),
)
NO_FEES = Fees(*(D(0) for _ in range(5)))


def test_without_fees_the_route_is_a_pure_price_conversion():
    plan = plan_transfer(D("10000000"), NO_FEES, RATES)
    trx = D("10000000") / RATES.trx_toman
    assert plan.trx_to_sell == trx
    assert plan.trx_to_buy == trx
    assert plan.gbp_to_spend == pytest.approx(trx * RATES.trx_gbp)
    assert plan.total_fees_gbp == 0


def test_backward_solution_delivers_exactly_the_target_when_replayed_forward():
    target = D("25000000")
    plan = plan_transfer(target, FEES, RATES)

    # Replay forward exactly as the money would move.
    trx = plan.gbp_to_spend * (1 - FEES.coinjar_trade_pct / 100) / RATES.trx_gbp
    trx -= FEES.coinjar_withdrawal_trx + FEES.wallet_transfer_trx + FEES.bitpin_deposit_trx
    toman = trx * RATES.trx_toman * (1 - FEES.bitpin_sell_pct / 100)

    assert toman == pytest.approx(target, rel=D("1e-20"))


def test_fees_make_the_route_more_expensive_and_add_up():
    plan = plan_transfer(D("25000000"), FEES, RATES)
    baseline = plan_transfer(D("25000000"), NO_FEES, RATES)
    assert plan.gbp_to_spend > baseline.gbp_to_spend
    assert sum(h.fee_gbp for h in plan.hops) == plan.total_fees_gbp
    assert [h.hop.id for h in plan.hops] == [
        "coinjar_buy",
        "coinjar_withdraw",
        "wallet_transfer",
        "bitpin_deposit",
        "bitpin_sell",
    ]


def test_hops_chain_together():
    plan = plan_transfer(D("5000000"), FEES, RATES)
    for prev, nxt in zip(plan.hops, plan.hops[1:]):
        assert prev.amount_out == nxt.amount_in
    assert plan.hops[-1].amount_out == D("5000000")


def test_market_comparison():
    plan = plan_transfer(D("3917100"), NO_FEES, RATES)
    assert plan.market_gbp_equivalent == pytest.approx(D("3917100") / RATES.gbp_toman)
    assert plan.route_rate == RATES.trx_toman / RATES.trx_gbp
    assert plan.effective_rate == pytest.approx(plan.route_rate)


@pytest.mark.parametrize("amount", [D(0), D(-5)])
def test_rejects_non_positive_amounts(amount):
    with pytest.raises(ValueError):
        plan_transfer(amount, FEES, RATES)


def test_rejects_100_percent_fee():
    fees = Fees(D(100), D(0), D(0), D(0), D(0))
    with pytest.raises(ValueError):
        plan_transfer(D(1000), fees, RATES)
