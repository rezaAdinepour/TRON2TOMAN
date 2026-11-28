// Mirrors backend/app/api/schemas.py — keep the two in sync.

export type Market = "gbp_toman" | "trx_gbp" | "trx_toman";
export type FiatUnit = "IRR" | "TOMAN";
export type PriceBasis = "last" | "best";

export interface Fees {
  coinjar_trade_pct: number;
  coinjar_withdrawal_trx: number;
  wallet_transfer_trx: number;
  bitpin_deposit_trx: number;
  bitpin_sell_pct: number;
}

export interface ProviderInfo {
  id: string;
  name: string;
  url: string;
  market: Market;
}

export interface AppConfig {
  version: string;
  fees: Fees;
  providers: ProviderInfo[];
  default_providers: Record<Market, string>;
}

export interface Rate {
  provider_id: string;
  name: string;
  url: string;
  market: Market;
  last: number | null;
  bid: number | null;
  ask: number | null;
  fetched_at: string | null;
  cached: boolean;
  error: string | null;
}

export type RateOverrides = Partial<Record<Market, number>>;

export interface QuoteRequest {
  amount: number;
  unit: FiatUnit;
  gbp_provider: string;
  price_basis: PriceBasis;
  fees: Fees;
  overrides: RateOverrides;
}

export interface Hop {
  id: string;
  title: string;
  detail: string;
  unit_in: string;
  unit_out: string;
  fee_kind: "percent" | "flat";
  fee_value: number;
  amount_in: number;
  amount_out: number;
  fee: number;
  fee_gbp: number;
}

export interface RateUsed {
  market: Market;
  value: number;
  source: string;
}

export interface Quote {
  target_toman: number;
  target_irr: number;
  gbp_to_spend: number;
  trx_to_buy: number;
  trx_to_sell: number;
  total_fees_gbp: number;
  effective_rate: number;
  route_rate: number;
  market_rate: number;
  market_gbp_equivalent: number;
  vs_market_pct: number;
  hops: Hop[];
  rates_used: RateUsed[];
  warnings: string[];
}
