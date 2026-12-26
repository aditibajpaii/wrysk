import type { ReactNode } from "react";

export type Axis = {
  title: string;
  min: number;
  max: number;
  ticks: number[];
  format: (value: number) => string;
};

export const position = ({ min, max }: Pick<Axis, "min" | "max">, value: number) =>
  ((value - min) / (max - min)) * 100;

export function Plot({ x, y, children }: { x: Axis; y: Axis; children: ReactNode }) {
  return (
    <div className="space-y-3 text-xs text-muted tabular-nums">
      <p>{y.title}</p>
      <div className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-2">
        <div className="relative w-9" aria-hidden>
          {y.ticks.map((tick) => (
            <span
              key={tick}
              className="absolute right-0 translate-y-1/2"
              style={{ bottom: `${position(y, tick)}%` }}
            >
              {y.format(tick)}
            </span>
          ))}
        </div>
        <div className="relative h-72">
          {y.ticks.map((tick) => (
            <span
              key={tick}
              className="absolute inset-x-0 border-t border-line"
              style={{ bottom: `${position(y, tick)}%` }}
              aria-hidden
            />
          ))}
          {children}
        </div>
        <div className="relative col-start-2 h-4" aria-hidden>
          {x.ticks.map((tick) => (
            <span
              key={tick}
              className="absolute -translate-x-1/2 last:-translate-x-full"
              style={{ left: `${position(x, tick)}%` }}
            >
              {x.format(tick)}
            </span>
          ))}
        </div>
      </div>
      <p className="text-right">{x.title}</p>
    </div>
  );
}
