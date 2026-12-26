import { useState } from "react";
import { Assumption, type Evaluation, type Scenario } from "../api";
import { ActionSplit } from "../charts/action-split";
import { percent, rupees, wholeRupees } from "../format";
import { ACTIONS, ActionLabel } from "../ui/action-label";
import { type Column, DataTable } from "../ui/data-table";
import { Panel } from "../ui/panel";
import { Select } from "../ui/select";

const times = (value: number) => `× ${value}`;

const ASSUMPTION: Record<Assumption, { label: string; format: (value: number) => string }> = {
  prepaid_discount_rate: { label: "Discount for paying online", format: percent },
  reverse_shipping_cost: { label: "Cost of shipping a parcel back", format: wholeRupees },
  inventory_damage_rate: { label: "Returned products that are damaged", format: percent },
  damaged_inventory_recovery_rate: { label: "Value left in a damaged product", format: percent },
  prepaid_conversion_multiplier: { label: "Buyers who agree to pay online", format: times },
  otp_completion_multiplier: { label: "Buyers who finish the OTP", format: times },
};

const OPTIONS = Object.values(Assumption).map((value) => ({
  value,
  label: ASSUMPTION[value].label,
}));

export function AssumptionsPanel({ sensitivity }: Pick<Evaluation, "sensitivity">) {
  const [assumption, setAssumption] = useState<Assumption>(Assumption.PREPAID_DISCOUNT_RATE);
  const columns: Column<Scenario>[] = [
    { header: "Value", cell: ({ value }) => ASSUMPTION[assumption].format(value) },
    { header: "What WRYSK would choose", cell: ({ actions }) => <ActionSplit actions={actions} /> },
    {
      header: "Predicted profit per order",
      cell: (scenario) => rupees(scenario.predicted_contribution_per_order),
      numeric: true,
    },
  ];
  return (
    <Panel
      title="How the choices shift when costs change"
      note="These are predictions of the models, not measured results."
    >
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4 text-sm">
        <Select label="Change this" value={assumption} options={OPTIONS} onChange={setAssumption} />
        <ul className="flex flex-wrap gap-x-5 gap-y-2 text-muted">
          {ACTIONS.map((action) => (
            <li key={action}>
              <ActionLabel action={action} />
            </li>
          ))}
        </ul>
      </div>
      <DataTable
        label={ASSUMPTION[assumption].label}
        columns={columns}
        rows={sensitivity[assumption]}
        keyOf={({ value }) => value}
      />
    </Panel>
  );
}
