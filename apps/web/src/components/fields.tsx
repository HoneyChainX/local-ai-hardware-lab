"use client";

import { useId, useState } from "react";
import { GiB, type ByteRange } from "@/lib/api";

export function TextField({
  label,
  value,
  onChange,
  required = false,
}: {
  label: string;
  value: string | null | undefined;
  onChange: (value: string | null) => void;
  required?: boolean;
}) {
  const id = useId();
  return (
    <label htmlFor={id}>
      {label}
      <input
        id={id}
        value={value ?? ""}
        required={required}
        maxLength={200}
        onChange={(event) => onChange(event.target.value || null)}
      />
    </label>
  );
}

export function NumberField({
  label,
  value,
  onChange,
  min = 0,
  step = 1,
  required = false,
}: {
  label: string;
  value: number | null | undefined;
  onChange: (value: number | null) => void;
  min?: number;
  step?: number | "any";
  required?: boolean;
}) {
  const id = useId();
  return (
    <label htmlFor={id}>
      {label}
      <input
        id={id}
        type="number"
        min={min}
        step={step}
        required={required}
        value={value ?? ""}
        onChange={(event) =>
          onChange(
            event.target.value === "" ? null : Number(event.target.value),
          )
        }
      />
    </label>
  );
}

export function SelectField({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: readonly string[];
}) {
  const id = useId();
  return (
    <label htmlFor={id}>
      {label}
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {option || "Unknown"}
          </option>
        ))}
      </select>
    </label>
  );
}

export function RangeField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: ByteRange | null | undefined;
  onChange: (value: ByteRange | null) => void;
}) {
  // Draft bounds remain visible while an incomplete range is sent as unknown.
  const [draft, setDraft] = useState([
    value ? String(value.lower / GiB) : "",
    value ? String(value.upper / GiB) : "",
  ]);
  const id = useId();
  function update(index: number, text: string) {
    const next = [...draft];
    next[index] = text;
    setDraft(next);
    onChange(
      next.every((item) => item !== "")
        ? {
            lower: Math.round(Number(next[0]) * GiB),
            upper: Math.round(Number(next[1]) * GiB),
          }
        : null,
    );
  }
  return (
    <fieldset className="range-field">
      <legend>{label} (GiB)</legend>
      <div className="range-inputs">
        {["Lower", "Upper"].map((bound, index) => (
          <label key={bound} htmlFor={`${id}-${index}`}>
            {bound}
            <input
              id={`${id}-${index}`}
              type="number"
              min="0"
              step="any"
              value={draft[index]}
              onChange={(event) => update(index, event.target.value)}
            />
          </label>
        ))}
      </div>
    </fieldset>
  );
}
