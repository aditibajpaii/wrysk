type Bar = { label: string; value: number; isMain: boolean };

export function Bars({ bars, format }: { bars: Bar[]; format: (value: number) => string }) {
  const longest = Math.max(...bars.map(({ value }) => value));
  return (
    <ul className="space-y-4 text-sm">
      {bars.map(({ label, value, isMain }) => (
        <li
          key={label}
          className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1.5 sm:grid-cols-[14rem_1fr_5rem]"
        >
          <span className={isMain ? "font-medium" : "text-muted"}>{label}</span>
          <span
            className={`order-last col-span-2 h-4 rounded-r sm:order-none sm:col-span-1 ${isMain ? "bg-accent" : "bg-muted/45"}`}
            style={{ width: `${(value / longest) * 100}%` }}
            aria-hidden
          />
          <span className={`text-right tabular-nums ${isMain ? "font-medium" : "text-muted"}`}>
            {format(value)}
          </span>
        </li>
      ))}
    </ul>
  );
}
