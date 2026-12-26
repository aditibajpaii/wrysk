import { Suspense } from "react";
import { NavLink, Outlet, ScrollRestoration } from "react-router";

const SECTIONS = [
  { to: "/", label: "Results" },
  { to: "/economics", label: "Economics" },
  { to: "/orders", label: "Orders" },
  { to: "/agent", label: "Agent" },
];

export const Loading = () => <p className="text-muted">Loading…</p>;

export function Layout() {
  return (
    <div className="mx-auto flex min-h-dvh max-w-5xl flex-col px-5 sm:px-8">
      <a href="#content" className="sr-only focus:not-sr-only focus:py-2">
        Skip to content
      </a>
      <header className="flex flex-wrap items-baseline justify-between gap-x-8 gap-y-3 border-b border-line py-5">
        <NavLink to="/" className="font-semibold tracking-widest">
          WRYSK
        </NavLink>
        <nav aria-label="Main" className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
          {SECTIONS.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              className="text-muted hover:text-ink aria-[current]:text-accent"
            >
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main id="content" className="grow py-10 sm:py-14">
        <Suspense fallback={<Loading />}>
          <Outlet />
        </Suspense>
      </main>
      <footer className="border-t border-line py-6 text-sm text-muted">
        Every number here comes from simulated orders, not from a real shop.
      </footer>
      <ScrollRestoration />
    </div>
  );
}
