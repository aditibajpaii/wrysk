import type { RateCase } from "../api";
import { WorldsChart } from "../charts/worlds-chart";
import { rupeeChange } from "../format";
import { ChartPanel } from "../ui/chart-panel";
import { type Column, DataTable } from "../ui/data-table";
import { POLICY } from "../wording";

const CASE: Record<string, string> = {
  published: "Published rates",
  version_2: "Rates of the previous version",
  "cod_rto_22.3": "22.3% of cash orders return",
  "cod_rto_37.5": "37.5% of cash orders return",
  otp_completion_79: "79% of buyers finish the OTP",
  otp_completion_98: "98% of buyers finish the OTP",
  otp_rto_reduction_20: "An OTP prevents 20% of returns",
  otp_rto_reduction_40: "An OTP prevents 40% of returns",
  prepaid_conversion_50: "50% agree to pay online",
  prepaid_conversion_80: "80% agree to pay online",
  "prepaid_failure_3.6": "3.6% of paid orders fail",
  prepaid_failure_9: "9% of paid orders fail",
};

type Row = { label: string; rival: string; average: number; worlds: number[] };

const isAhead = ({ average }: Row) => average > 0;

const COLUMNS: Column<Row>[] = [
  { header: "What we assume", cell: ({ label }) => label },
  { header: "Best simple rule", cell: ({ rival }) => rival },
  { header: "WRYSK's lead", cell: ({ average }) => rupeeChange(average), numeric: true },
  {
    header: "Worlds won",
    cell: ({ worlds }) => `${worlds.filter((lead) => lead > 0).length} of ${worlds.length}`,
    numeric: true,
  },
];

export function WorldsPanel({ cases }: { cases: Record<string, RateCase> }) {
  const rows = Object.entries(cases).map(([name, result]) => ({
    label: CASE[name] ?? name,
    rival: POLICY[result.best_simple_baseline],
    average: result.improvement_per_order,
    worlds: Object.values(result.improvement_by_seed),
  }));
  return (
    <ChartPanel
      title={`WRYSK wins in ${rows.filter(isAhead).length} of ${rows.length} situations`}
      note="Published reports disagree about how buyers behave. So the test was repeated with other rates, each in five simulated worlds. The 79%, the 80% and the previous version's rates come from no report. A small dot is WRYSK's lead over the best simple rule in one world, a large dot is the average."
      table={
        <DataTable
          label="WRYSK against the best simple rule"
          columns={COLUMNS}
          rows={rows}
          keyOf={({ label }) => label}
          isMarked={isAhead}
        />
      }
    >
      <WorldsChart comparisons={rows} />
    </ChartPanel>
  );
}
