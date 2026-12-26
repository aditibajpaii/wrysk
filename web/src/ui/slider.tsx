type SliderProps = {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  format: (value: number) => string;
  onChange: (value: number) => void;
};

export function Slider({ label, value, format, onChange, ...range }: SliderProps) {
  return (
    <label className="block space-y-2 text-sm">
      <span className="flex justify-between gap-4">
        <span className="text-muted">{label}</span>
        <span className="tabular-nums">{format(value)}</span>
      </span>
      <input
        type="range"
        className="w-full"
        value={value}
        aria-valuetext={format(value)}
        onChange={(event) => onChange(event.target.valueAsNumber)}
        {...range}
      />
    </label>
  );
}
