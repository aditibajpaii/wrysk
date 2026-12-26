import { useSuspenseQuery } from "@tanstack/react-query";
import { useDeferredValue, useState } from "react";
import type { BreakEvenPoint, MerchantEconomics } from "../api";
import { getBreakEvenCurveOptions, getEconomicsOptions } from "../api/@tanstack/react-query.gen";
import { LineChart } from "../charts/line-chart";
import { percent, tablePercent, wholeRupees } from "../format";
import { Button } from "../ui/button";
import { ChartPanel } from "../ui/chart-panel";
import { type Column, DataTable } from "../ui/data-table";
import { Page } from "../ui/page";
import { Slider } from "../ui/slider";

const COSTS = [
  {
    field: "gross_margin_rate",
    label: "Margin on the product",
    range: { min: 0.05, max: 0.8, step: 0.01, format: percent },
  },
  {
    field: "forward_shipping_cost",
    label: "Shipping to the buyer",
    range: { min: 0, max: 250, step: 5, format: wholeRupees },
  },
  {
    field: "reverse_shipping_cost",
    label: "Shipping a refused parcel back",
    range: { min: 0, max: 300, step: 5, format: wholeRupees },
  },
  {
    field: "inventory_damage_rate",
    label: "Returned products that are damaged",
    range: { min: 0, max: 0.8, step: 0.01, format: percent },
  },
] as const;

const COLUMNS: Column<BreakEvenPoint>[] = [
  { header: "Order value", cell: (point) => wholeRupees(point.order_value) },
  { header: "Returns it can survive", cell: (point) => tablePercent(point.cod_rto), numeric: true },
];

export function EconomicsPage() {
  const { data: actual } = useSuspenseQuery(getEconomicsOptions());
  const [merchant, setMerchant] = useState<MerchantEconomics>(actual);
  const body = useDeferredValue(merchant);
  const { data: curve } = useSuspenseQuery(getBreakEvenCurveOptions({ body }));
  const values = curve.points.map((point) => point.order_value);
  return (
    <Page
      title="When does cash on delivery stop paying?"
      lead="A refused parcel costs shipping both ways, and some products come back damaged. Small orders cannot carry that. Move the sliders to match a shop."
    >
      <div className="grid items-start gap-6 lg:grid-cols-[17rem_1fr]">
        <div className="space-y-6 lg:py-7">
          {COSTS.map(({ field, label, range }) => (
            <Slider
              key={field}
              label={label}
              value={merchant[field]}
              onChange={(value) => setMerchant({ ...merchant, [field]: value })}
              {...range}
            />
          ))}
          <Button onClick={() => setMerchant(actual)} disabled={merchant === actual}>
            Back to WRYSK's costs
          </Button>
        </div>
        <ChartPanel
          title={
            curve.smallest_profitable_order === null
              ? "At this margin no cash order makes money"
              : `Below ${wholeRupees(curve.smallest_profitable_order)}, cash always loses money`
          }
          note="The line shows how many returns an order of each size can survive. Below the line, cash still earns money. Above it, cash loses money."
          table={
            <DataTable
              label="Returns each order value can survive"
              columns={COLUMNS}
              rows={curve.points.filter((point) => point.order_value % 1_000 === 0)}
              keyOf={(point) => point.order_value}
            />
          }
        >
          <LineChart
            label="Order value"
            points={curve.points.map((point) => ({ x: point.order_value, y: point.cod_rto }))}
            x={{
              title: "Order value",
              min: Math.min(...values),
              max: Math.max(...values),
              ticks: [2_500, 5_000, 7_500, 10_000],
              format: wholeRupees,
            }}
            y={{
              title: "Share of cash orders that may come back",
              min: 0,
              max: 1,
              ticks: [0, 0.25, 0.5, 0.75, 1],
              format: percent,
            }}
            describe={({ x, y }) => ({
              value: `Up to ${percent(y)} may come back`,
              label: `Order of ${wholeRupees(x)}`,
            })}
          />
        </ChartPanel>
      </div>
    </Page>
  );
}
