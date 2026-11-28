import type { AppConfig, Quote, QuoteRequest, Rate } from "./types";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch {
    throw new ApiError("Can't reach the TRON2TOMAN server. Is it still running?", 0);
  }
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail)) message = body.detail[0]?.msg ?? message;
    } catch {
      /* keep the generic message */
    }
    throw new ApiError(message, res.status);
  }
  return res.json() as Promise<T>;
}

export const api = {
  config: () => request<AppConfig>("/api/config"),
  rates: (refresh = false) =>
    request<{ rates: Rate[] }>(`/api/rates${refresh ? "?refresh=true" : ""}`).then((r) => r.rates),
  quote: (body: QuoteRequest, signal?: AbortSignal) =>
    request<Quote>("/api/quote", { method: "POST", body: JSON.stringify(body), signal }),
};
