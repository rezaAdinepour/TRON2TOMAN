import type { Fees } from "@/api/types";
import { Card } from "./ui/Card";
import { Icon } from "./ui/Icon";
import { NumberField } from "./ui/NumberField";
import "./FeesPanel.css";

interface FeeMeta {
  key: keyof Fees;
  title: string;
  hint: string;
  suffix: "%" | "TRX";
}

// Order follows the route. Add a row here when a new fee is added to the backend.
const FEE_FIELDS: FeeMeta[] = [
  { key: "coinjar_trade_pct", title: "CoinJar exchange fee", hint: "Buying TRX with GBP on the exchange", suffix: "%" },
  {
    key: "coinjar_withdrawal_trx",
    title: "CoinJar withdrawal",
    hint: "Dynamic — check the fee CoinJar shows before you confirm",
    suffix: "TRX",
  },
  {
    key: "wallet_transfer_trx",
    title: "Trust Wallet → father",
    hint: "Free while you have daily bandwidth, ~0.27 TRX otherwise",
    suffix: "TRX",
  },
  { key: "bitpin_deposit_trx", title: "Father → BitPin", hint: "Same TRON network fee as above", suffix: "TRX" },
  { key: "bitpin_sell_pct", title: "BitPin selling fee", hint: "Usually 0.2% – 0.35% depending on your level", suffix: "%" },
];

interface FeesPanelProps {
  fees: Fees;
  defaults: Fees;
  onChange: (fees: Fees) => void;
  onReset: () => void;
}

export function FeesPanel({ fees, defaults, onChange, onReset }: FeesPanelProps) {
  const changed = FEE_FIELDS.some((f) => fees[f.key] !== defaults[f.key]);

  return (
    <Card
      title="Fees"
      subtitle="Tweak these to match what the apps actually show you. Saved on this computer."
      actions={
        changed && (
          <button type="button" className="text-btn" onClick={onReset}>
            <Icon name="undo" size={14} /> Defaults
          </button>
        )
      }
    >
      <ul className="fees">
        {FEE_FIELDS.map((f) => (
          <li key={f.key} className="fee">
            <div>
              <span className="fee__title">{f.title}</span>
              <span className="fee__hint">{f.hint}</span>
            </div>
            <NumberField
              label={f.title}
              value={fees[f.key]}
              suffix={f.suffix}
              onChange={(v) => onChange({ ...fees, [f.key]: f.suffix === "%" ? Math.min(v, 99) : v })}
            />
          </li>
        ))}
      </ul>
      <p className="fees__note">FPS deposits into CoinJar are free, so they aren't listed.</p>
    </Card>
  );
}
