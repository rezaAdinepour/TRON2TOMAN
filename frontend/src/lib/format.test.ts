import { describe, expect, it } from "vitest";
import { ceilTo, formatTyping, humanizeToman, parseAmount } from "./format";

describe("parseAmount", () => {
  it("handles separators and Persian digits", () => {
    expect(parseAmount("10,000,000")).toBe(10_000_000);
    expect(parseAmount("۱۰٬۰۰۰")).toBe(10_000);
    expect(parseAmount("")).toBeNull();
    expect(parseAmount("abc")).toBeNull();
  });
});

describe("formatTyping", () => {
  it("groups thousands as you type", () => {
    expect(formatTyping("1000000")).toBe("1,000,000");
    expect(formatTyping("1234.5")).toBe("1,234.5");
    expect(formatTyping("007")).toBe("7");
  });
});

describe("ceilTo", () => {
  it("rounds up without float noise", () => {
    expect(ceilTo(26.431, 2)).toBe(26.44);
    expect(ceilTo(26.44, 2)).toBe(26.44);
  });
});

describe("humanizeToman", () => {
  it("speaks like a person", () => {
    expect(humanizeToman(25_000_000)).toBe("25 million");
    expect(humanizeToman(1_500_000_000)).toBe("1.5 billion");
  });
});
