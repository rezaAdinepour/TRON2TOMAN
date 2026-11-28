import { useMemo, useState } from "react";
import type { Fees, FiatUnit, PriceBasis, QuoteRequest, RateOverrides } from "@/api/types";
import { AmountCard } from "@/components/AmountCard";
import { FeesPanel } from "@/components/FeesPanel";
import { Header } from "@/components/Header";
import { RatesPanel } from "@/components/RatesPanel";
import { ResultCard } from "@/components/ResultCard";
import { RouteTimeline } from "@/components/RouteTimeline";
import { useAppConfig } from "@/hooks/useAppConfig";
import { usePersistentState } from "@/hooks/usePersistentState";
import { useQuote } from "@/hooks/useQuote";
import { useRates } from "@/hooks/useRates";
import { parseAmount } from "@/lib/format";
import "./App.css";

export default function App() {
  const { config, error: configError } = useAppConfig();
  const rates = useRates();

  // User preferences — remembered between visits.
  const [amountText, setAmountText] = usePersistentState("amount", "10,000,000");
  const [unit, setUnit] = usePersistentState<FiatUnit>("unit", "TOMAN");
  const [gbpProvider, setGbpProvider] = usePersistentState("gbpProvider", "tgju");
  const [basis, setBasis] = usePersistentState<PriceBasis>("basis", "last");
  const [customFees, setCustomFees] = usePersistentState<Fees | null>("fees", null);
  // Manual rates are deliberately *not* persisted: they'd silently go stale.
  const [overrides, setOverrides] = useState<RateOverrides>({});

  const fees = customFees ?? config?.fees ?? null;
  const amount = parseAmount(amountText);

  const request = useMemo<QuoteRequest | null>(
    () =>
      fees && amount && amount > 0
        ? { amount, unit, gbp_provider: gbpProvider, price_basis: basis, fees, overrides }
        : null,
    [amount, unit, gbpProvider, basis, fees, overrides],
  );
  const { quote, error: quoteError, loading: quoteLoading } = useQuote(request, rates.version);

  const gbpSourceName = config?.providers.find((p) => p.id === gbpProvider)?.name ?? gbpProvider;

  return (
    <div className="shell">
      <Header version={config?.version} />

      {configError && <div className="banner">{configError}</div>}

      <main className="layout">
        <div className="layout__main">
          <AmountCard text={amountText} unit={unit} onTextChange={setAmountText} onUnitChange={setUnit} />
          <ResultCard quote={request ? quote : null} loading={quoteLoading} error={quoteError} gbpSourceName={gbpSourceName} />
          <RouteTimeline quote={request ? quote : null} />
        </div>

        <aside className="layout__side">
          <RatesPanel
            rates={rates.rates}
            loading={rates.loading}
            error={rates.error}
            onRefresh={rates.refresh}
            gbpProvider={gbpProvider}
            onGbpProviderChange={setGbpProvider}
            basis={basis}
            onBasisChange={setBasis}
            overrides={overrides}
            onOverridesChange={setOverrides}
          />
          {fees && config && (
            <FeesPanel fees={fees} defaults={config.fees} onChange={setCustomFees} onReset={() => setCustomFees(null)} />
          )}
        </aside>
      </main>

      <footer className="footer">
        Rates are indicative and move constantly — always double-check the final numbers in CoinJar and BitPin before
        confirming. Not financial advice.
      </footer>
    </div>
  );
}
