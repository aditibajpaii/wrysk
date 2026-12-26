import type { ReliabilityBin, RiskModelResult } from "../api";
import { ReliabilityChart } from "../charts/reliability-chart";
import { count, percent, tablePercent } from "../format";
import { ChartPanel } from "../ui/chart-panel";
import { type Column, DataTable } from "../ui/data-table";

const COLUMNS: Column<ReliabilityBin>[] = [
  { header: "Predicted chance", cell: (bin) => tablePercent(bin.mean_predicted) },
  { header: "Really came back", cell: (bin) => tablePercent(bin.observed_rate), numeric: true },
  { header: "Orders", cell: (bin) => count(bin.count), numeric: true },
];

export function PredictionsPanel({ model }: { model: RiskModelResult }) {
  return (
    <ChartPanel
      title="Can the predicted risk be trusted?"
      note={`If orders with a 40% risk really come back 40% of the time, the dots sit on the line. When every order above ${percent(model.threshold)} counts as risky, the model finds ${percent(model.recall)} of all returns (recall), and ${percent(model.precision)} of the orders it flags do come back (precision).`}
      table={
        <DataTable
          label="Predicted and real returns"
          columns={COLUMNS}
          rows={model.reliability}
          keyOf={(bin) => bin.mean_predicted}
        />
      }
    >
      <ReliabilityChart bins={model.reliability} />
    </ChartPanel>
  );
}
