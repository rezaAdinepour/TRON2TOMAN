import { useState } from "react";
import type { Market, PriceBasis, Rate, RateOverrides } from "@/api/types";
import { formatNumber, parseAmount, timeAgo } from "@/lib/format";
import { Card } from "./ui/Card";
import { Icon } from "./ui/Icon";
import { Segmented } from "./ui/Segmented";
import "./RatesPanel.css";

interface MarketMeta {
  market: Market;
  label: string;
  unit: string;
  digits: number;
  side: "buy" | "sell";
}

const MARKETS: MarketMeta[] = [
  { market: "gbp_toman", label: "1 GBP in Toman", unit: "T", digits: 0, side: "sell" },
  { market: "trx_gbp", label: "1 TRX in GBP", unit: "£", digits: 4, side: "buy" },
  { market: "trx_toman", label: "1 TRX in Toman", unit: "T", digits: 0, side: "sell" },
];

function priceOf(rate: Rate, basis: PriceBasis, side: "buy" | "sell"): number | null {
  if (basis === "best") return (side === "buy" ? rate.ask : rate.bid) ?? rate.last;
  return rate.last;
}

interface RatesPanelProps {
  rates: Rate[];
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
  gbpProvider: string;
  onGbpProviderChange: (id: string) => void;
  basis: PriceBasis;
  onBasisChange: (b: PriceBasis) => void;
  overrides: RateOverrides;
  onOverridesChange: (o: RateOverrides) => void;
}

export function RatesPanel(props: RatesPanelProps) {
  const { rates, loading, error, onRefresh, gbpProvider, basis, overrides } = props;
  const newest = rates.reduce<string | null>((acc, r) => (r.fetched_at && (!acc || r.fetched_at > acc) ? r.fetched_at : acc), null);

  return (
    <Card
      title="Live rates"
      subtitle={error ? <span className="rates__error">{error}</span> : `Updated ${timeAgo(newest)} · refreshes every minute`}
      actions={
        <button
          type="button"
          className={`icon-btn ${loading ? "is-spinning" : ""}`}
          onClick={onRefresh}
          disabled={loading}
          aria-label="Refresh rates now"
          title="Refresh rates now"
        >
          <Icon name="refresh" />
        </button>
      }
    >
      <div className="rates__controls">
        <div>
          <span className="rates__control-label">Price basis</span>
          <Segmented<PriceBasis>
            size="sm"
            label="Price basis"
            value={basis}
            onChange={props.onBasisChange}
            options={[
              { value: "last", label: "Market price", hint: "The price each site shows on its page (CoinJar reference price, BitPin last trade)" },
              { value: "best", label: "Order book", hint: "Best ask when buying, best bid when selling — what a market order gets" },
            ]}
          />
        </div>
      </div>

      <ul className="rates">
        {MARKETS.map((meta) => {
          const sources = rates.filter((r) => r.market === meta.market);
          return (
            <li key={meta.market} className="rates__market">
              <span className="rates__market-label">{meta.label}</span>
              {sources.map((rate) => {
                const selectable = meta.market === "gbp_toman";
                const selected = !selectable || rate.provider_id === gbpProvider;
                return (
                  <RateRow
                    key={rate.provider_id}
                    rate={rate}
                    meta={meta}
                    price={priceOf(rate, basis, meta.side)}
                    selectable={selectable}
                    selected={selected}
                    onSelect={() => props.onGbpProviderChange(rate.provider_id)}
                    override={selected ? overrides[meta.market] : undefined}
                    onOverride={(value) => {
                      const next = { ...overrides };
                      if (value === undefined) delete next[meta.market];
                      else next[meta.market] = value;
                      props.onOverridesChange(next);
                    }}
                  />
                );
              })}
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

interface RateRowProps {
  rate: Rate;
  meta: MarketMeta;
  price: number | null;
  selectable: boolean;
  selected: boolean;
  onSelect: () => void;
  override: number | undefined;
  onOverride: (value: number | undefined) => void;
}

function RateRow({ rate, meta, price, selectable, selected, onSelect, override, onOverride }: RateRowProps) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");

  const fmt = (v: number) => (meta.unit === "£" ? `£${formatNumber(v, meta.digits)}` : `${formatNumber(v, meta.digits)} ${meta.unit}`);

  const commit = () => {
    const v = parseAmount(draft);
    if (v && v > 0) onOverride(v);
    setEditing(false);
  };

  return (
    <div className={`rate ${selected ? "is-selected" : ""} ${selectable ? "is-selectable" : ""}`}>
      {selectable && (
        <button type="button" className="rate__radio" role="radio" aria-checked={selected} aria-label={`Use ${rate.name}`} onClick={onSelect}>
          <span />
        </button>
      )}
      <div className="rate__source" onClick={selectable ? onSelect : undefined}>
        <a href={rate.url} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()}>
          {rate.name}
          <Icon name="external" size={12} />
        </a>
        {rate.error && (
          <span className="badge badge--warn" title={rate.error}>
            <Icon name="alert" size={11} /> {rate.last === null ? "offline" : "stale"}
          </span>
        )}
        {override !== undefined && <span className="badge badge--accent">manual</span>}
      </div>

      {editing ? (
        <input
          className="rate__edit"
          autoFocus
          inputMode="decimal"
          value={draft}
          aria-label={`Manual ${meta.label}`}
          onChange={(e) => setDraft(e.target.value)}
          onBlur={commit}
          onKeyDown={(e) => {
            if (e.key === "Enter") commit();
            if (e.key === "Escape") setEditing(false);
          }}
        />
      ) : (
        <span className={`rate__value ${override !== undefined ? "is-overridden" : ""}`}>
          {override !== undefined ? fmt(override) : price !== null ? fmt(price) : "—"}
          {override !== undefined && price !== null && <s>{fmt(price)}</s>}
        </span>
      )}

      {selected &&
        (override !== undefined ? (
          <button type="button" className="icon-btn" onClick={() => onOverride(undefined)} aria-label="Use the live rate again" title="Use the live rate again">
            <Icon name="undo" size={15} />
          </button>
        ) : (
          <button
            type="button"
            className="icon-btn"
            onClick={() => {
              setDraft(price !== null ? String(price) : "");
              setEditing(true);
            }}
            aria-label="Type this rate yourself"
            title="Type this rate yourself"
          >
            <Icon name="edit" size={15} />
          </button>
        ))}
    </div>
  );
}
