import { useSuspenseQuery } from "@tanstack/react-query";
import { getEvidenceOptions } from "../api/@tanstack/react-query.gen";
import { count } from "../format";
import { Page } from "../ui/page";
import { AssumptionsPanel } from "./assumptions-panel";
import { ChecksPanel } from "./checks-panel";
import { Headline } from "./headline";
import { PoliciesPanel } from "./policies-panel";
import { PredictionsPanel } from "./predictions-panel";
import { WorldsPanel } from "./worlds-panel";

export function ResultsPage() {
  const { data } = useSuspenseQuery(getEvidenceOptions());
  const { evaluation, leakage, rate_cases } = data;
  return (
    <Page
      title="Does choosing per order earn more?"
      lead={`A cash order that comes back costs the shop money. WRYSK decides for every order whether to accept cash, confirm by OTP (a code sent to the buyer's phone) or ask for online payment. This is how it did on ${count(evaluation.test_orders)} simulated orders it had never seen.`}
    >
      <Headline evaluation={evaluation} />
      <PoliciesPanel policies={evaluation.policies} />
      <WorldsPanel cases={rate_cases.cases} />
      <PredictionsPanel model={evaluation.risk_model} />
      <AssumptionsPanel sensitivity={evaluation.sensitivity} />
      <ChecksPanel leakage={leakage} />
    </Page>
  );
}
