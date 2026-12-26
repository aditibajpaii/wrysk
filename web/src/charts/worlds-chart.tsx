import { rupeeChange, wholeRupees } from "../format";
import { position } from "./plot";
import { Tooltip } from "./tooltip";

type Comparison = { label: string; average: number; worlds: number[] };

const ROW = "grid grid-cols-[1fr_auto] items-center gap-x-4 sm:grid-cols-[14rem_1fr_5rem]";
const LANE = "order-last col-span-2 sm:order-none sm:col-span-1";
const TICK_STEP = 5;

export function WorldsChart({ comparisons }: { comparisons: Comparison[] }) {
  const farthest = Math.max(...comparisons.flatMap(({ worlds }) => worlds.map(Math.abs)));
  const limit = Math.ceil(farthest / TICK_STEP) * TICK_STEP;
  const lane = { min: -limit, max: limit };
  return (
    <div className="text-sm">
      <ul>
        {comparisons.map(({ label, average, worlds }) => (
          <li key={label} className={ROW}>
            <span className="text-muted">{label}</span>
            <button
              type="button"
              aria-label={`${label}: ${rupeeChange(average)} on average`}
              className={`group relative h-9 w-full ${LANE}`}
            >
              <span className="absolute inset-y-0 left-1/2 border-l border-muted" />
              {worlds.map((world) => (
                <span
                  key={world}
                  className="absolute top-1/2 size-2 -translate-1/2 rounded-full bg-accent/40"
                  style={{ left: `${position(lane, world)}%` }}
                />
              ))}
              <span
                className="absolute top-1/2 size-3.5 -translate-1/2 rounded-full bg-accent ring-2 ring-panel"
                style={{ left: `${position(lane, average)}%` }}
              />
              <Tooltip
                value={`${rupeeChange(average)} per order on average`}
                label={`${rupeeChange(Math.min(...worlds))} to ${rupeeChange(Math.max(...worlds))} in ${worlds.length} worlds`}
                className="bottom-full left-1/2 hidden -translate-x-1/2 group-hover:block group-focus-visible:block"
              />
            </button>
            <span className="text-right tabular-nums">{rupeeChange(average)}</span>
          </li>
        ))}
      </ul>
      <div className={`${ROW} mt-2 text-xs text-muted tabular-nums`} aria-hidden>
        <p className={`flex justify-between sm:col-start-2 ${LANE}`}>
          <span>{wholeRupees(-limit)}, WRYSK earns less</span>
          <span>WRYSK earns more, {wholeRupees(limit)}</span>
        </p>
      </div>
    </div>
  );
}
