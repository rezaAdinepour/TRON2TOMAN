// Number parsing/formatting helpers. Pure functions, unit tested in format.test.ts.

const PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
const ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩";

/** Convert Persian/Arabic digits to ASCII so pasted amounts like "۱۰٬۰۰۰٬۰۰۰" just work. */
export function normalizeDigits(input: string): string {
  return input.replace(/[۰-۹٠-٩]/g, (d) => {
    const i = PERSIAN_DIGITS.indexOf(d);
    return String(i >= 0 ? i : ARABIC_DIGITS.indexOf(d));
  });
}

/** Parse user input such as "10,000,000" or "۱۰۰۰" into a number; null when empty/invalid. */
export function parseAmount(input: string): number | null {
  const cleaned = normalizeDigits(input).replace(/[,\s٬_]/g, "").replace("٫", ".");
  if (!cleaned) return null;
  const value = Number(cleaned);
  return Number.isFinite(value) ? value : null;
}

/** Format while typing: group the integer part, keep a trailing decimal point. */
export function formatTyping(input: string): string {
  const cleaned = normalizeDigits(input).replace(/[^\d.]/g, "");
  const [int, ...rest] = cleaned.split(".");
  const grouped = int.replace(/^0+(?=\d)/, "").replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return rest.length ? `${grouped}.${rest.join("")}` : grouped;
}

export function formatNumber(value: number, digits = 0): string {
  return value.toLocaleString("en-GB", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

/** Round up so the amount you actually send is never short of the target. */
export function ceilTo(value: number, digits: number): number {
  const f = 10 ** digits;
  return Math.ceil(value * f - 1e-9) / f;
}

export function formatGbp(value: number, digits = 2): string {
  return `£${formatNumber(value, digits)}`;
}

/** Short human form for big Iranian amounts: 25,000,000 → "25 million". */
export function humanizeToman(value: number): string {
  const abs = Math.abs(value);
  if (abs >= 1e9) return `${trim(value / 1e9)} billion`;
  if (abs >= 1e6) return `${trim(value / 1e6)} million`;
  if (abs >= 1e3) return `${trim(value / 1e3)} thousand`;
  return formatNumber(value);
}

function trim(n: number): string {
  return Number(n.toFixed(2)).toString();
}

export function timeAgo(iso: string | null, now = Date.now()): string {
  if (!iso) return "never";
  const seconds = Math.max(0, Math.round((now - new Date(iso).getTime()) / 1000));
  if (seconds < 10) return "just now";
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  return `${Math.round(minutes / 60)} h ago`;
}
