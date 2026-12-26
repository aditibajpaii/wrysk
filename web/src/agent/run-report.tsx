import { CircleCheck, CircleMinus, CircleX } from "lucide-react";
import type { ReactNode } from "react";
import type { AgentRun, Ending, Recovery, Step, ToolResult } from "../api";
import { rupees } from "../format";
import { Notice } from "../ui/notice";
import { Panel } from "../ui/panel";
import { ACTION, ADDRESS_PROBLEM, BUYER_ANSWER, NEXT_STEP, RULE, TOOL } from "../wording";

const PAISE_PER_RUPEE = 100;

const CUT_SHORT: Record<Exclude<Ending, "FINISHED">, string> = {
  TOOL_LIMIT: "The agent used all five of its tool calls and was stopped.",
  MODEL_STOPPED_EARLY: "Claude stopped before it was done. The finished steps still count.",
  MODEL_UNAVAILABLE: "Claude could not be reached. Any finished steps still count.",
};

export function RunReport({ run }: { run: AgentRun }) {
  return (
    <Panel title={NEXT_STEP[run.next_step]} note={compareWithPlan(run.recovery)}>
      {run.ending !== "FINISHED" && <Notice tone="info" title={CUT_SHORT[run.ending]} />}
      {run.steps.length === 0 && <p className="text-sm text-muted">Claude used no tools.</p>}
      <ol className="space-y-5">
        {Object.entries(run.steps).map(([place, step]) => (
          <StepItem key={place} step={step} />
        ))}
      </ol>
    </Panel>
  );
}

function compareWithPlan(recovery: Recovery): string {
  const { planned_action, planned_contribution, current_action, current_contribution } = recovery;
  const plan = `WRYSK planned “${ACTION[planned_action]}”, with an expected profit of ${rupees(planned_contribution)}.`;
  return current_contribution === planned_contribution
    ? plan
    : `${plan} Now it is “${ACTION[current_action]}”, with ${rupees(current_contribution)}.`;
}

function StepItem({ step }: { step: Step }) {
  const { Icon, color } = look(step.result);
  return (
    <li className="flex gap-3 text-sm">
      <Icon className={`size-5 shrink-0 ${color}`} aria-hidden />
      <div className="space-y-1.5">
        <p className="font-medium">{TOOL[step.tool]}</p>
        <div className="text-muted text-pretty">{describe(step.result)}</div>
        {step.reasoning && (
          <details className="text-muted">
            <summary>What Claude was thinking</summary>
            <p className="mt-2 border-l-2 border-line pl-3 whitespace-pre-line">{step.reasoning}</p>
          </details>
        )}
      </div>
    </li>
  );
}

function look(result: ToolResult) {
  if (result.kind === "refused" || result.kind === "failed") {
    return { Icon: CircleX, color: "text-bad" };
  }
  const isOpen =
    (result.kind === "address_checked" && !result.verified) ||
    (result.kind === "reply_read" && result.answer !== "AGREED");
  return isOpen
    ? { Icon: CircleMinus, color: "text-accent" }
    : { Icon: CircleCheck, color: "text-good" };
}

function describe(result: ToolResult): ReactNode {
  switch (result.kind) {
    case "address_checked":
      return result.verified
        ? "The address is complete, and the map confirms it."
        : `Not good enough to ship: ${result.problems.map((problem) => ADDRESS_PROBLEM[problem]).join(", ")}.`;
    case "offer_sent":
      return `Sent to the buyer: “${result.message}”`;
    case "reply_read":
      return BUYER_ANSWER[result.answer];
    case "link_created":
      return (
        <a href={result.url} className="text-accent hover:underline">
          Payment link for {rupees(result.amount_paise / PAISE_PER_RUPEE)}
        </a>
      );
    case "refused":
      return `Refused by WRYSK. ${RULE[result.rule]}`;
    case "failed":
      return `This step failed (${result.error}).`;
  }
}
