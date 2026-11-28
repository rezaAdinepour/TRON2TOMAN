import { useEffect, useState } from "react";
import { formatTyping, parseAmount } from "@/lib/format";
import "./ui.css";

interface NumberFieldProps {
  value: number;
  onChange: (value: number) => void;
  suffix?: string;
  label: string;
  min?: number;
}

/** Compact numeric input that keeps the user's text while typing and commits valid numbers. */
export function NumberField({ value, onChange, suffix, label, min = 0 }: NumberFieldProps) {
  const [text, setText] = useState(String(value));

  // Sync when the value changes from outside (e.g. "reset to defaults"), but not while it
  // already matches what the user typed — otherwise "0." would snap back to "0".
  useEffect(() => {
    setText((current) => (parseAmount(current) === value ? current : String(value)));
  }, [value]);

  return (
    <label className="number-field">
      <span className="sr-only">{label}</span>
      <input
        inputMode="decimal"
        value={text}
        aria-label={label}
        onChange={(e) => {
          const next = formatTyping(e.target.value).replace(/,/g, "");
          setText(next);
          const parsed = parseAmount(next);
          if (parsed !== null && parsed >= min) onChange(parsed);
        }}
        onBlur={() => setText(String(value))}
      />
      {suffix && <span className="number-field__suffix">{suffix}</span>}
    </label>
  );
}
