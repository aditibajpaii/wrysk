import type { Action, Decision, PricedDecision } from "../api";
import { Outcome } from "../api";
import { percent, rupees, tablePercent } from "../format";
import { ACTIONS, ActionLabel } from "../ui/action-label";
import { type Column, DataTable } from "../ui/data-table";
import { Notice } from "../ui/notice";
import { SIGNAL } from "../wording";

const OUTCOME: Record<Outcome, string> = {
  cod_rto: "A cash parcel comes back",
  otp_completion: "The buyer finishes the OTP",
  otp_rto: "The parcel comes back after an OTP",
  prepaid_conversion: "The buyer agrees to pay online",
  prepaid_failure: "The delivery fails after online payment",
};

export function DecisionView({ decision }: { decision: Decision }) {
  switch (decision.kind) {
    case "priced":
      return <Priced decision={decision} />;
    case "review":
      return (
        <Notice tone="info" title="A person has to look at this order">
          These details are missing or impossible: {decision.invalid_fields.join(", ")}.
        </Notice>
      );
  }
}

function Priced({ decision }: { decision: PricedDecision }) {
  const columns: Column<Action>[] = [
    {
      header: "Choice",
      cell: (action) => (
        <>
          <ActionLabel action={action} />
          {action === decision.action && " (chosen)"}
        </>
      ),
    },
    {
      header: "Expected profit",
      cell: (action) => rupees(decision.expected_contributions[action]),
      numeric: true,
    },
  ];
  return (
    <div className="space-y-6 text-sm" aria-live="polite">
      <DataTable
        label="Expected profit of each choice"
        columns={columns}
        rows={ACTIONS}
        keyOf={(action) => action}
        isMarked={(action) => action === decision.action}
      />
      <dl className="space-y-3">
        {Object.values(Outcome).map((outcome) => (
          <div key={outcome} className="grid grid-cols-[1fr_6rem_3.5rem] items-center gap-3">
            <dt className="text-muted">{OUTCOME[outcome]}</dt>
            <dd className="h-2 rounded-full bg-accent/20" aria-hidden>
              <span
                className="block h-full rounded-full bg-accent"
                style={{ width: percent(decision.probabilities[outcome]) }}
              />
            </dd>
            <dd className="text-right tabular-nums">
              {tablePercent(decision.probabilities[outcome])}
            </dd>
          </div>
        ))}
      </dl>
      {decision.signals.map((signal) => (
        <p key={signal} className="border-l-2 border-accent pl-3 text-muted">
          {SIGNAL[signal]}
        </p>
      ))}
    </div>
  );
}
