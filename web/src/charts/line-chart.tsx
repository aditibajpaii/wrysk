import { useState } from "react";
import { type Axis, Plot, position } from "./plot";
import { Tooltip } from "./tooltip";

type Point = { x: number; y: number };
type LineChartProps = {
  label: string;
  points: Point[];
  x: Axis;
  y: Axis;
  describe: (point: Point) => { value: string; label: string };
};

export function LineChart({ label, points, x, y, describe }: LineChartProps) {
  const [index, setIndex] = useState<number>();
  const last = points.length - 1;
  const point = index === undefined ? undefined : points[index];
  const line = points
    .map((each) => `${position(x, each.x)},${100 - position(y, each.y)}`)
    .join(" ");
  return (
    <Plot x={x} y={y}>
      <svg
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        className="absolute inset-0 size-full"
        aria-hidden
      >
        <polygon points={`0,100 ${line} 100,100`} className="fill-accent/10" />
        <polyline
          points={line}
          className="fill-none stroke-accent stroke-2"
          strokeLinejoin="round"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      {point && (
        <Crosshair at={position(x, point.x)} height={position(y, point.y)} {...describe(point)} />
      )}
      <input
        type="range"
        aria-label={label}
        aria-valuetext={point && `${describe(point).label}: ${describe(point).value}`}
        min={0}
        max={last}
        value={index ?? 0}
        className="absolute inset-0 size-full opacity-0"
        onChange={(event) => setIndex(event.target.valueAsNumber)}
        onPointerMove={({ nativeEvent, currentTarget }) => {
          const share = nativeEvent.offsetX / currentTarget.clientWidth;
          setIndex(Math.round(Math.min(Math.max(share, 0), 1) * last));
        }}
        onPointerLeave={() => setIndex(undefined)}
        onFocus={() => setIndex(index ?? 0)}
        onBlur={() => setIndex(undefined)}
      />
    </Plot>
  );
}

type CrosshairProps = { at: number; height: number; value: string; label: string };

function Crosshair({ at, height, value, label }: CrosshairProps) {
  const isOnRight = at > 50;
  return (
    <>
      <span
        className="absolute inset-y-0 border-l border-muted"
        style={{ left: `${at}%` }}
        aria-hidden
      />
      <span
        className="absolute size-2.5 -translate-x-1/2 translate-y-1/2 rounded-full bg-accent ring-2 ring-panel"
        style={{ left: `${at}%`, bottom: `${height}%` }}
        aria-hidden
      />
      <Tooltip
        value={value}
        label={label}
        className="top-0 mx-3"
        style={isOnRight ? { right: `${100 - at}%` } : { left: `${at}%` }}
      />
    </>
  );
}
