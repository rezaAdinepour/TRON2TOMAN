import type { Hop, Quote } from "@/api/types";
import { formatGbp, formatNumber } from "@/lib/format";
import { Card } from "./ui/Card";
import { Icon, type IconName } from "./ui/Icon";
import "./RouteTimeline.css";

// Presentation-only metadata per hop id. Unknown hops (added later in the backend) still render.
const HOP_ICONS: Record<string, IconName> = {
  coinjar_buy: "coin",
  coinjar_withdraw: "wallet",
  wallet_transfer: "send",
  bitpin_deposit: "bank",
  bitpin_sell: "home",
};

function formatAmount(value: number, unit: string): string {
  if (unit === "GBP") return formatGbp(value);
  if (unit === "TOMAN") return `${formatNumber(value)} T`;
  return `${formatNumber(value, 2)} ${unit}`;
}

function feeLabel(hop: Hop): string {
  if (hop.fee_value === 0) return "No fee";
  return hop.fee_kind === "percent" ? `${hop.fee_value}% fee` : `${hop.fee_value} ${hop.unit_in} fee`;
}

export function RouteTimeline({ quote }: { quote: Quote | null }) {
  return (
    <Card title="The route, step by step" subtitle="Exactly what moves at each hop, and what each fee costs you.">
      {!quote ? (
        <p className="route__empty">Enter an amount to see the full route.</p>
      ) : (
        <ol className="route">
          {quote.hops.map((hop, i) => (
            <li key={hop.id} className="route__step">
              <span className="route__node">
                <Icon name={HOP_ICONS[hop.id] ?? "pulse"} size={16} />
              </span>
              <div className="route__body">
                <div className="route__top">
                  <h3>
                    <span className="route__index">{i + 1}</span>
                    {hop.title}
                  </h3>
                  <span className={`badge ${hop.fee_value > 0 ? "" : "badge--accent"}`}>{feeLabel(hop)}</span>
                </div>
                <p className="route__detail">{hop.detail}</p>
                <div className="route__flow">
                  <span>{formatAmount(hop.amount_in, hop.unit_in)}</span>
                  <Icon name="arrow" size={13} className="route__arrow" />
                  <span>{formatAmount(hop.amount_out, hop.unit_out)}</span>
                  {hop.fee > 0 && (
                    <span className="route__cost">
                      − {formatAmount(hop.fee, hop.unit_in)} ≈ {formatGbp(hop.fee_gbp)}
                    </span>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}
