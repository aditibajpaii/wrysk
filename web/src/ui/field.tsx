import { type ReactNode, useId } from "react";

type Control = { id: string; className: string };
type FieldProps = { label: string; children: (control: Control) => ReactNode };

export function Field({ label, children }: FieldProps) {
  const id = useId();
  return (
    <div className="space-y-2">
      <label htmlFor={id} className="block text-muted">
        {label}
      </label>
      {children({ id, className: "w-full rounded-lg border border-line bg-raised px-3 py-2" })}
    </div>
  );
}
