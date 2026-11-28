import { useEffect, useState } from "react";
import { api } from "@/api/client";
import type { Quote, QuoteRequest } from "@/api/types";
import { useDebounced } from "./useDebounced";

/**
 * Recalculates the transfer plan whenever the inputs change (debounced) or
 * fresh rates arrive (`ratesVersion`). Stale responses are aborted.
 */
export function useQuote(req: QuoteRequest | null, ratesVersion: number) {
  const [quote, setQuote] = useState<Quote | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const key = useDebounced(req ? JSON.stringify(req) : null, 250);

  useEffect(() => {
    if (!key) {
      setQuote(null);
      setError(null);
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    api
      .quote(JSON.parse(key) as QuoteRequest, controller.signal)
      .then((q) => {
        setQuote(q);
        setError(null);
      })
      .catch((e: Error) => {
        if (e.name !== "AbortError") setError(e.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [key, ratesVersion]);

  return { quote, error, loading };
}
