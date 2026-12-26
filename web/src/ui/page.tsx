import type { ReactNode } from "react";

type PageProps = { title: string; lead: ReactNode; children?: ReactNode };

export function Page({ title, lead, children }: PageProps) {
  return (
    <div className="space-y-10">
      <title>{`${title} · WRYSK`}</title>
      <header className="max-w-2xl space-y-3">
        <h1 className="text-3xl font-semibold tracking-tight text-balance">{title}</h1>
        <div className="text-muted text-pretty">{lead}</div>
      </header>
      {children}
    </div>
  );
}
