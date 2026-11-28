"""The transfer-route engine.

Given how many Toman should arrive in the father's BitPin account, work backwards
through every hop and its fee to find how much TRX to buy and how many GBP to spend.

Route (forward direction)::

    GBP --(CoinJar trade, % fee)--> TRX on CoinJar
        --(CoinJar withdrawal, TRX fee)--> my Trust Wallet
        --(TRON transfer, TRX fee)--> father's Trust Wallet
        --(TRON transfer, TRX fee)--> father's BitPin
        --(BitPin sell, % fee)--> Toman

Each hop is a :class:`Hop`. To model a new route (another exchange, an extra wallet),
build a different list of hops; the solver and the UI work off that list.

The module is pure: no I/O, Decimal maths only, so it is trivial to unit test.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

HUNDRED = Decimal(100)


class FeeKind(str, Enum):
    PERCENT = "percent"  # a share of the amount that goes through the hop
    FLAT = "flat"  # a fixed amount charged on top, in the hop's input unit


@dataclass(frozen=True)
class Hop:
    id: str
    title: str
    detail: str
    unit_in: str
    unit_out: str
    fee_kind: FeeKind
    fee_value: Decimal  # percent for PERCENT, absolute amount (in unit_in) for FLAT
    rate: Decimal = Decimal(1)  # unit_out per unit_in once fees are removed

    def required_input(self, output: Decimal) -> tuple[Decimal, Decimal]:
        """Return ``(input_needed, fee_in_input_unit)`` to deliver ``output``."""
        gross = output / self.rate
        if self.fee_kind is FeeKind.PERCENT:
            share = self.fee_value / HUNDRED
            if share >= 1:
                raise ValueError(f"Fee for '{self.title}' must be below 100 %")
            needed = gross / (1 - share)
            return needed, needed - gross
        return gross + self.fee_value, self.fee_value


@dataclass(frozen=True)
class Fees:
    coinjar_trade_pct: Decimal
    coinjar_withdrawal_trx: Decimal
    wallet_transfer_trx: Decimal
    bitpin_deposit_trx: Decimal
    bitpin_sell_pct: Decimal


@dataclass(frozen=True)
class Rates:
    gbp_toman: Decimal  # open-market reference (tgju / alanchand)
    trx_gbp: Decimal  # buy price on CoinJar
    trx_toman: Decimal  # sell price on BitPin


@dataclass
class HopResult:
    hop: Hop
    amount_in: Decimal
    amount_out: Decimal
    fee: Decimal
    fee_gbp: Decimal


@dataclass
class TransferPlan:
    target_toman: Decimal
    gbp_to_spend: Decimal
    trx_to_buy: Decimal
    trx_to_sell: Decimal
    hops: list[HopResult] = field(default_factory=list)
    total_fees_gbp: Decimal = Decimal(0)
    effective_rate: Decimal = Decimal(0)  # Toman delivered per GBP spent
    route_rate: Decimal = Decimal(0)  # Toman per GBP implied by the two TRX prices, before fees
    market_rate: Decimal = Decimal(0)  # Toman per GBP on the open market
    market_gbp_equivalent: Decimal = Decimal(0)  # GBP the target is worth at the market rate
    vs_market_pct: Decimal = Decimal(0)  # +ve: the route costs more than the market rate


def build_route(fees: Fees, rates: Rates) -> list[Hop]:
    return [
        Hop(
            id="coinjar_buy",
            title="Buy TRX on CoinJar",
            detail="Exchange order paid with GBP (funded by FPS, free)",
            unit_in="GBP",
            unit_out="TRX",
            fee_kind=FeeKind.PERCENT,
            fee_value=fees.coinjar_trade_pct,
            rate=1 / rates.trx_gbp,
        ),
        Hop(
            id="coinjar_withdraw",
            title="Withdraw to your Trust Wallet",
            detail="CoinJar network fee, charged on top of the amount sent",
            unit_in="TRX",
            unit_out="TRX",
            fee_kind=FeeKind.FLAT,
            fee_value=fees.coinjar_withdrawal_trx,
        ),
        Hop(
            id="wallet_transfer",
            title="Send to father's Trust Wallet",
            detail="TRON network fee (free while daily bandwidth lasts)",
            unit_in="TRX",
            unit_out="TRX",
            fee_kind=FeeKind.FLAT,
            fee_value=fees.wallet_transfer_trx,
        ),
        Hop(
            id="bitpin_deposit",
            title="Deposit to BitPin",
            detail="TRON network fee from father's wallet",
            unit_in="TRX",
            unit_out="TRX",
            fee_kind=FeeKind.FLAT,
            fee_value=fees.bitpin_deposit_trx,
        ),
        Hop(
            id="bitpin_sell",
            title="Sell TRX on BitPin",
            detail="BitPin trading fee, taken from the Toman proceeds",
            unit_in="TRX",
            unit_out="TOMAN",
            fee_kind=FeeKind.PERCENT,
            fee_value=fees.bitpin_sell_pct,
            rate=rates.trx_toman,
        ),
    ]


def _fee_to_gbp(fee: Decimal, unit: str, rates: Rates) -> Decimal:
    if unit == "GBP":
        return fee
    if unit == "TRX":
        return fee * rates.trx_gbp
    if unit == "TOMAN":
        return fee / rates.gbp_toman
    raise ValueError(f"Unknown unit {unit}")


def plan_transfer(target_toman: Decimal, fees: Fees, rates: Rates) -> TransferPlan:
    if target_toman <= 0:
        raise ValueError("Amount must be greater than zero")
    for name, value in vars(rates).items():
        if value <= 0:
            raise ValueError(f"Rate '{name}' must be greater than zero")

    hops = build_route(fees, rates)

    # Walk backwards from the Toman target to the GBP we need to spend.
    results: list[HopResult] = []
    needed_out = target_toman
    for hop in reversed(hops):
        needed_in, fee = hop.required_input(needed_out)
        results.append(
            HopResult(hop, amount_in=needed_in, amount_out=needed_out, fee=fee, fee_gbp=_fee_to_gbp(fee, hop.unit_in, rates))
        )
        needed_out = needed_in
    results.reverse()

    gbp_to_spend = results[0].amount_in
    total_fees_gbp = sum((r.fee_gbp for r in results), Decimal(0))
    market_gbp = target_toman / rates.gbp_toman

    return TransferPlan(
        target_toman=target_toman,
        gbp_to_spend=gbp_to_spend,
        trx_to_buy=results[0].amount_out,
        trx_to_sell=results[-1].amount_in,
        hops=results,
        total_fees_gbp=total_fees_gbp,
        effective_rate=target_toman / gbp_to_spend,
        route_rate=rates.trx_toman / rates.trx_gbp,
        market_rate=rates.gbp_toman,
        market_gbp_equivalent=market_gbp,
        vs_market_pct=(gbp_to_spend / market_gbp - 1) * HUNDRED,
    )
