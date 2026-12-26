import type { ReliabilityBin } from "../api";
import { count, percent } from "../format";
import { type Axis, Plot, position } from "./plot";
import { Tooltip } from "./tooltip";

const SHARE = { min: 0, max: 1, ticks: [0, 0.25, 0.5, 0.75, 1], format: percent };
const PREDICTED: Axis = { ...SHARE, title: "Predicted chance of a return" };
const OBSERVED: Axis = { ...SHARE, title: "Orders that really came back" };

export function ReliabilityChart({ bins }: { bins: ReliabilityBin[] }) {
  return (
    <Plot x={PREDICTED} y={OBSERVED}>
      <svg
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        className="absolute inset-0 size-full"
        aria-hidden
      >
        <line
          x1="0"
          y1="100"
          x2="100"
          y2="0"
          className="stroke-muted stroke-[1.5]"
          strokeDasharray="6 4"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      <span className="absolute top-3 right-[12%]">Perfect prediction</span>
      {bins.map((bin) => {
        const value = `${percent(bin.observed_rate)} came back`;
        const label = `${percent(bin.mean_predicted)} predicted, ${count(bin.count)} orders`;
        return (
          <button
            key={bin.mean_predicted}
            type="button"
            aria-label={`${label}: ${value}`}
            className="group absolute grid size-6 -translate-x-1/2 translate-y-1/2 place-items-center hover:z-10 focus-visible:z-10"
            style={{
              left: `${position(PREDICTED, bin.mean_predicted)}%`,
              bottom: `${position(OBSERVED, bin.observed_rate)}%`,
            }}
          >
            <span className="size-2.5 rounded-full bg-accent ring-2 ring-panel transition-transform group-hover:scale-125" />
            <Tooltip
              value={value}
              label={label}
              className="bottom-full hidden group-hover:block group-focus-visible:block"
            />
          </button>
        );
      })}
    </Plot>
  );
}
