import { CircleCheck } from "lucide-react";
import type { LeakageReport } from "../api";
import { Panel } from "../ui/panel";
import { GATE } from "../wording";

export function ChecksPanel({ leakage }: { leakage: LeakageReport }) {
  return (
    <Panel
      title="Nothing leaked from the answers"
      note={`A model that peeks at the answers looks great and fails in a real shop. These checks run before every training. On shuffled answers the model scores ${leakage.shuffled_auc.toFixed(2)}, and 0.50 is a coin flip.`}
    >
      <ul className="space-y-3 text-sm">
        {leakage.gates_passed.map((gate) => (
          <li key={gate} className="flex gap-3">
            <CircleCheck className="size-5 shrink-0 text-good" aria-label="Passed:" />
            {GATE[gate]}
          </li>
        ))}
      </ul>
    </Panel>
  );
}
