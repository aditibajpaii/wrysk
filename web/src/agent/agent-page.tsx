import { useMutation, useSuspenseQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useSearchParams } from "react-router";
import type { AgentStatus } from "../api";
import { getAgentStatusOptions, runAgentMutation } from "../api/@tanstack/react-query.gen";
import { Notice } from "../ui/notice";
import { Page } from "../ui/page";
import { Panel } from "../ui/panel";
import { explain } from "../ui/problem";
import { type Assignment, AssignmentForm } from "./assignment-form";
import { RunReport } from "./run-report";
import { SCENARIOS } from "./scenarios";

export function AgentPage() {
  const { data: status } = useSuspenseQuery(getAgentStatusOptions());
  const [params] = useSearchParams();
  const [assignment, setAssignment] = useState<Assignment>({
    orderId: params.get("order") ?? status.candidates[0]?.order_id ?? "",
    request: SCENARIOS[0].request,
  });
  const run = useMutation(runAgentMutation());
  return (
    <Page
      title="Let the agent save a risky order"
      lead="Claude can check the address, offer the buyer a discount for paying online and create the payment link. WRYSK's own code sets the discount and refuses any step that breaks a rule, whatever Claude asks for."
    >
      {!status.connected && (
        <Notice tone="info" title="The agent is not connected to Claude">
          Sign in with <code>ant auth login</code> or put an ANTHROPIC_API_KEY into the .env file,
          then start the server again. Everything else on this site works without it.
        </Notice>
      )}
      <Panel title="Pick an order and a situation" note={<LiveServices live={status.live} />}>
        <AssignmentForm
          assignment={assignment}
          candidates={status.candidates}
          canRun={status.connected && !run.isPending}
          onChange={setAssignment}
          onSubmit={() =>
            run.mutate({ path: { order_id: assignment.orderId }, body: assignment.request })
          }
        />
      </Panel>
      <div aria-live="polite">
        {run.isPending && <p className="text-muted">Claude is working on the order…</p>}
        {run.isError && (
          <Notice tone="error" title="The agent could not run">
            {explain(run.error)}
          </Notice>
        )}
        {run.isSuccess && <RunReport run={run.data} />}
      </div>
    </Page>
  );
}

function LiveServices({ live }: Pick<AgentStatus, "live">) {
  const services = [
    ["the map check", live.geocoding],
    ["WhatsApp", live.whatsapp],
    ["payment links", live.payments],
  ] as const;
  const names = services.filter(([, isLive]) => isLive).map(([name]) => name);
  return names.length === 0
    ? "The map check, WhatsApp and payment links are simulated. No real buyer gets a message."
    : `Live now: ${names.join(", ")}. The agent reaches real people through them.`;
}
