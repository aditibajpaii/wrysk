import { CircleCheck, CircleDashed, CircleX } from "lucide-react";
import type { Comparison, Evaluation, Interval } from "../api";
import { rupeeChange, rupees } from "../format";
import { Stat } from "../ui/stat";
import { POLICY } from "../wording";

const VERDICT = {
  better: { Icon: CircleCheck, color: "text-good", text: "Clearly better" },
  worse: { Icon: CircleX, color: "text-bad", text: "Clearly worse" },
  unclear: { Icon: CircleDashed, color: "text-muted", text: "Too close to call" },
};

function judge({ low, high }: Interval): keyof typeof VERDICT {
  if (low > 0) return "better";
  return high < 0 ? "worse" : "unclear";
}

export function Headline({ evaluation }: { evaluation: Evaluation }) {
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <Stat
        label="WRYSK earns, per order"
        value={rupees(evaluation.policies.wrysk.contribution_per_order)}
      >
        <p>Profit after shipping, fees, discounts and returns.</p>
      </Stat>
      <ComparisonStat comparison={evaluation.versus_always_cod} />
      <ComparisonStat comparison={evaluation.versus_best_simple} />
    </div>
  );
}

function ComparisonStat({ comparison }: { comparison: Comparison }) {
  const { baseline, improvement_per_order, interval_95 } = comparison;
  const { Icon, color, text } = VERDICT[judge(interval_95)];
  return (
    <Stat label={`Against “${POLICY[baseline]}”`} value={rupeeChange(improvement_per_order)}>
      <p className="flex items-center gap-1.5 text-ink">
        <Icon className={`size-4 ${color}`} aria-hidden />
        {text}
      </p>
      <p>
        95% range:{" "}
        <span className="whitespace-nowrap">
          {rupeeChange(interval_95.low)} to {rupeeChange(interval_95.high)}
        </span>
      </p>
    </Stat>
  );
}
