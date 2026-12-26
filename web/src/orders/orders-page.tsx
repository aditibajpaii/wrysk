import { useSuspenseQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router";
import type { OrderSummary } from "../api";
import { listOrdersOptions } from "../api/@tanstack/react-query.gen";
import { count, rupees, tablePercent } from "../format";
import { ACTIONS, ActionLabel } from "../ui/action-label";
import { ButtonLink } from "../ui/button";
import { type Column, DataTable } from "../ui/data-table";
import { Page } from "../ui/page";
import { Panel } from "../ui/panel";
import { ACTION } from "../wording";

const PAGE_SIZE = 12;

const COLUMNS: Column<OrderSummary>[] = [
  {
    header: "Order",
    cell: ({ order_id }) => (
      <Link
        to={`/orders/${order_id}`}
        className="whitespace-nowrap font-mono text-accent hover:underline"
      >
        {order_id}
      </Link>
    ),
  },
  { header: "Category", cell: ({ category }) => <span className="capitalize">{category}</span> },
  { header: "Value", cell: ({ order_value }) => rupees(order_value), numeric: true },
  { header: "Return risk with cash", cell: ({ cod_rto }) => tablePercent(cod_rto), numeric: true },
  { header: "WRYSK's choice", cell: ({ action }) => <ActionLabel action={action} /> },
  {
    header: "Expected profit",
    cell: ({ expected_contribution }) => rupees(expected_contribution),
    numeric: true,
  },
];

export function OrdersPage() {
  const [params] = useSearchParams();
  const action = ACTIONS.find((name) => name === params.get("action"));
  const page = Math.max(Number.parseInt(params.get("page") ?? "1", 10) || 1, 1);
  const { data } = useSuspenseQuery(
    listOrdersOptions({ query: { action, offset: (page - 1) * PAGE_SIZE, limit: PAGE_SIZE } }),
  );
  const pages = Math.max(Math.ceil(data.total / PAGE_SIZE), 1);
  const linkTo = (target: { action?: string; page?: number }) =>
    `?${new URLSearchParams(Object.entries(target).map(([name, value]) => [name, String(value)]))}`;
  const keepAction = action ? { action } : {};
  return (
    <Page
      title="One decision for every order"
      lead="These are the test orders. WRYSK predicts how each one would go with cash, an OTP or online payment, and picks the choice with the highest expected profit."
    >
      <Panel title={`${count(data.total)} orders`}>
        <nav aria-label="Filter by choice" className="flex flex-wrap gap-2">
          <FilterLink to={linkTo({})} isActive={!action} label="All" />
          {ACTIONS.map((name) => (
            <FilterLink
              key={name}
              to={linkTo({ action: name })}
              isActive={name === action}
              label={ACTION[name]}
            />
          ))}
        </nav>
        <DataTable
          label="Orders"
          columns={COLUMNS}
          rows={data.orders}
          keyOf={({ order_id }) => order_id}
        />
        <nav aria-label="Pages" className="flex items-center justify-between gap-4 text-sm">
          {page > 1 ? (
            <ButtonLink to={linkTo({ ...keepAction, page: page - 1 })}>Previous</ButtonLink>
          ) : (
            <span />
          )}
          <span className="text-muted tabular-nums">
            Page {count(page)} of {count(pages)}
          </span>
          {page < pages ? (
            <ButtonLink to={linkTo({ ...keepAction, page: page + 1 })}>Next</ButtonLink>
          ) : (
            <span />
          )}
        </nav>
      </Panel>
    </Page>
  );
}

type FilterLinkProps = { to: string; isActive: boolean; label: string };

function FilterLink({ to, isActive, label }: FilterLinkProps) {
  return (
    <ButtonLink to={to} aria-current={isActive || undefined}>
      {label}
    </ButtonLink>
  );
}
