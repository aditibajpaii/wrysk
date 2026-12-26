import type { CSSProperties } from "react";

type TooltipProps = { value: string; label: string; className?: string; style?: CSSProperties };

export function Tooltip({ value, label, className = "", style }: TooltipProps) {
  return (
    <span
      className={`pointer-events-none absolute z-10 rounded-md border border-line bg-raised px-3 py-2 text-left text-xs whitespace-nowrap shadow-lg ${className}`}
      style={style}
      aria-hidden
    >
      <span className="block font-medium text-ink">{value}</span>
      <span className="block text-muted">{label}</span>
    </span>
  );
}
