import { useCallback, useEffect, useState } from "react";
import { api } from "@/api/client";
import type { Rate } from "@/api/types";

const AUTO_REFRESH_MS = 60_000;

/** Live rates, refreshed every minute and on demand. */
export function useRates() {
  const [rates, setRates] = useState<Rate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0); // bumps whenever fresh rates land

  const load = useCallback(async (refresh: boolean) => {
    setLoading(true);
    try {
      setRates(await api.rates(refresh));
      setError(null);
      setVersion((v) => v + 1);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load(false);
    const id = setInterval(() => load(false), AUTO_REFRESH_MS);
    return () => clearInterval(id);
  }, [load]);

  return { rates, loading, error, version, refresh: () => load(true) };
}
