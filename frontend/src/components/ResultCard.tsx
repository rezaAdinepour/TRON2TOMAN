import type { Quote } from "@/api/types";
import { ceilTo, formatGbp, formatNumber } from "@/lib/format";
import { CopyButton } from "./ui/CopyButton";
import { Icon } from "./ui/Icon";
import "./ResultCard.css";

interface ResultCardProps {
  quote: Quote | null;
  loading: boolean;
  error: string | null;
  gbpSourceName: string;
}

export function ResultCard({ quote, loading, error, gbpSourceName }: ResultCardProps) {
  if (error && !quote) {
    return (
      <section className="result result--empty">
        <Icon name="alert" size={22} />
        <p>{error}</p>
      </section>
    );
  }
  if (!quote) {
    return (
      <section className="result result--empty">
        <Icon name="swap" size={22} />
        <p>{loading ? "Checking live prices and working out your route…" : "Your transfer plan will appear here."}</p>
      </section>
    );
  }

  // Round up: sending a penny more is better than your father being a few Toman short.
  const gbp = ceilTo(quote.gbp_to_spend, 2);
  const trx = ceilTo(quote.trx_to_buy, 2);
  const extra = quote.vs_market_pct;

  return (
    <section className={`result ${loading ? "is-loading" : ""}`} aria-live="polite">
      <div className="result__figures">
        <div className="figure">
          <span className="figure__label">You spend on CoinJar</span>
          <div className="figure__row">
            <span className="figure__value">{formatGbp(gbp)}</span>
            <CopyButton value={gbp.toFixed(2)} label="Copy GBP amount" />
          </div>
        </div>
        <div className="figure figure--trx">
          <span className="figure__label">Which buys</span>
          <div className="figure__row">
            <span className="figure__value">
              {formatNumber(trx, 2)} <small>TRX</small>
            </span>
            <CopyButton value={trx.toFixed(2)} label="Copy TRX amount" />
          </div>
        </div>
      </div>

      <p className="result__sentence">
        Your father receives <strong>{formatNumber(quote.target_toman)} Toman</strong> after selling{" "}
        {formatNumber(quote.trx_to_sell, 2)} TRX on BitPin. Both amounts above are rounded up, so nothing
        comes up short.
      </p>
      {error && <p className="result__stale">Couldn't refresh: {error}</p>}

      <dl className="result__stats">
        <div>
          <dt>Total fees</dt>
          <dd>{formatGbp(quote.total_fees_gbp)}</dd>
        </div>
        <div>
          <dt>Your rate</dt>
          <dd>
            {formatNumber(quote.effective_rate)} <small>T/£</small>
          </dd>
        </div>
        <div>
          <dt>Market rate ({gbpSourceName})</dt>
          <dd>
            {formatNumber(quote.market_rate)} <small>T/£</small>
          </dd>
        </div>
        <div>
          <dt>vs. market</dt>
          <dd className={extra > 0 ? "is-worse" : "is-better"}>
            {extra > 0 ? "+" : ""}
            {extra.toFixed(2)}%
          </dd>
        </div>
      </dl>
      <p className="result__footnote">
        At the open-market rate, {formatNumber(quote.target_toman)} Toman is worth {formatGbp(quote.market_gbp_equivalent)}.
        {extra > 0
          ? ` Going through TRX costs you ${formatGbp(gbp - quote.market_gbp_equivalent)} more.`
          : ` Going through TRX saves you ${formatGbp(quote.market_gbp_equivalent - gbp)}.`}
      </p>
    </section>
  );
}
