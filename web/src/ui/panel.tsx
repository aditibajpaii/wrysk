import type { ReactNode } from "react";

type PanelProps = { title: string; note?: ReactNode; aside?: ReactNode; children: ReactNode };

export function Panel({ title, note, aside, children }: PanelProps) {
  return (
    <section className="space-y-6 rounded-xl border border-line bg-panel p-5 sm:p-7">
      <header className="grid grid-cols-[1fr_auto] items-start gap-x-6 gap-y-1.5">
        <h2 className="text-lg font-medium text-balance">{title}</h2>
        {aside && <div className="sm:row-span-2">{aside}</div>}
        {note && (
          <p className="col-span-2 max-w-2xl text-sm text-muted text-pretty sm:col-span-1 sm:col-start-1">
            {note}
          </p>
        )}
      </header>
      {children}
    </section>
  );
}
