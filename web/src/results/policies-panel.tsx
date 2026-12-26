import { type ByPolicyPolicyResult, PolicyName, type PolicyResult } from "../api";
import { Bars } from "../charts/bars";
import { count, rupees, tablePercent } from "../format";
import { ChartPanel } from "../ui/chart-panel";
import { type Column, DataTable } from "../ui/data-table";
import { POLICY } from "../wording";

type Row = PolicyResult & { name: PolicyName };

const COLUMNS: Column<Row>[] = [
  { header: "Rule", cell: ({ name }) => POLICY[name] },
  {
    header: "Profit per order",
    cell: (row) => rupees(row.contribution_per_order),
    numeric: true,
  },
  {
    header: "Orders not on plain cash",
    cell: (row) => tablePercent(row.intervention_rate),
    numeric: true,
  },
  {
    header: "Of these, cash would have worked",
    cell: (row) => count(row.needless_interventions),
    numeric: true,
  },
];

export function PoliciesPanel({ policies }: { policies: ByPolicyPolicyResult }) {
  const rows = Object.values(PolicyName)
    .map((name) => ({ ...policies[name], name }))
    .sort((a, b) => b.contribution_per_order - a.contribution_per_order);
  const isWrysk = ({ name }: Row) => name === PolicyName.WRYSK;
  return (
    <ChartPanel
      title="Six ways to run the shop"
      note="Average profit per order when every rule handles the same test orders. A useful system has to beat the simple rules, not only plain cash. The price rule uses WRYSK's own formula with plain averages instead of the models, so only the price decides."
      table={
        <DataTable
          label="Profit of the six rules"
          columns={COLUMNS}
          rows={rows}
          keyOf={({ name }) => name}
          isMarked={isWrysk}
        />
      }
    >
      <Bars
        format={rupees}
        bars={rows.map((row) => ({
          label: POLICY[row.name],
          value: row.contribution_per_order,
          isMain: isWrysk(row),
        }))}
      />
    </ChartPanel>
  );
}
