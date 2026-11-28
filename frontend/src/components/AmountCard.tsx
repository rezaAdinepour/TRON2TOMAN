import type { FiatUnit } from "@/api/types";
import { formatNumber, formatTyping, humanizeToman, parseAmount } from "@/lib/format";
import { Card } from "./ui/Card";
import { Segmented } from "./ui/Segmented";
import "./AmountCard.css";

const QUICK_TOMAN = [5_000_000, 10_000_000, 20_000_000, 50_000_000];

interface AmountCardProps {
  text: string;
  unit: FiatUnit;
  onTextChange: (text: string) => void;
  onUnitChange: (unit: FiatUnit) => void;
}

export function AmountCard({ text, unit, onTextChange, onUnitChange }: AmountCardProps) {
  const amount = parseAmount(text);
  const toman = amount === null ? null : unit === "IRR" ? amount / 10 : amount;

  // Switching unit keeps the *value* the same, so 10,000,000 Toman becomes 100,000,000 Rial.
  const switchUnit = (next: FiatUnit) => {
    if (next === unit) return;
    if (amount !== null) {
      const converted = next === "IRR" ? amount * 10 : amount / 10;
      onTextChange(formatTyping(String(Math.round(converted * 100) / 100)));
    }
    onUnitChange(next);
  };

  const setQuick = (t: number) => onTextChange(formatNumber(unit === "IRR" ? t * 10 : t));

  return (
    <Card title="How much should arrive in Iran?" subtitle="The amount your father ends up with in BitPin, after every fee.">
      <div className="amount">
        <input
          className="amount__input"
          inputMode="decimal"
          autoFocus
          placeholder="0"
          value={text}
          aria-label="Amount to receive"
          onChange={(e) => onTextChange(formatTyping(e.target.value))}
        />
        <Segmented<FiatUnit>
          label="Currency unit"
          value={unit}
          onChange={switchUnit}
          options={[
            { value: "TOMAN", label: "Toman" },
            { value: "IRR", label: "Rial" },
          ]}
        />
      </div>

      <p className="amount__echo">
        {toman ? (
          <>
            <strong>{humanizeToman(toman)} Toman</strong>
            <span className="dot">·</span>
            {formatNumber(toman * 10)} Rial
          </>
        ) : (
          "Type an amount, or pick one below."
        )}
      </p>

      <div className="amount__chips">
        {QUICK_TOMAN.map((t) => (
          <button key={t} type="button" className={`chip ${toman === t ? "is-active" : ""}`} onClick={() => setQuick(t)}>
            {humanizeToman(t)} T
          </button>
        ))}
      </div>
    </Card>
  );
}
