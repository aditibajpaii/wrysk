import type { ReactNode } from "react";

type StatProps = { label: string; value: string; children?: ReactNode };

export function Stat({ label, value, children }: StatProps) {
  return (
    <div className="space-y-1.5 rounded-xl border border-line bg-panel p-5">
      <p className="text-sm text-muted">{label}</p>
      <p className="text-3xl font-semibold tracking-tight">{value}</p>
      {children && <div className="space-y-1 text-sm text-muted">{children}</div>}
    </div>
  );
}
