import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import type { AgentRun, AgentStatus } from "../api";
import { openPage } from "../testing";

const STATUS: AgentStatus = {
  connected: true,
  live: { geocoding: false, whatsapp: false, payments: false },
  candidates: [
    {
      order_id: "ORDER-1",
      category: "home",
      order_value: 800,
      cod_rto: 0.6,
      action: "PREPAID",
      expected_contribution: 46,
    },
  ],
};

const RUN: AgentRun = {
  run_id: "run-1",
  decision: {
    kind: "priced",
    decision_id: "decision-1",
    order_id: "ORDER-1",
    action: "PREPAID",
    expected_contributions: { COD: -75, OTP: 29, PREPAID: 46 },
    probabilities: {
      cod_rto: 0.6,
      otp_completion: 0.9,
      otp_rto: 0.3,
      prepaid_conversion: 0.6,
      prepaid_failure: 0.1,
    },
    signals: ["HIGH_COD_RTO_RISK"],
    versions: { model: "1", calibration: "1", economics: "1", policy: "1" },
    config_version: "1",
  },
  offer: null,
  steps: [
    {
      tool: "create_payment_link",
      result: { kind: "refused", rule: "BUYER_HAS_NOT_AGREED" },
      reasoning: "",
    },
  ],
  ending: "FINISHED",
  next_step: "VERIFY_OTP",
  recovery: {
    planned_action: "PREPAID",
    planned_contribution: 46,
    current_action: "OTP",
    current_contribution: 29,
  },
};

const RUN_ADDRESS = "POST /api/orders/ORDER-1/agent-runs";
const findRunButton = () => screen.findByRole("button", { name: "Run the agent" });

test("the agent cannot be started without Claude", async () => {
  openPage("/agent", { "GET /api/agent": Response.json({ ...STATUS, connected: false }) });

  expect(await findRunButton()).toHaveProperty("disabled", true);
});

test("a buyer who has not replied is not sent as an empty reply", async () => {
  const requests = openPage("/agent", {
    "GET /api/agent": Response.json(STATUS),
    [RUN_ADDRESS]: Response.json(RUN),
  });
  const user = userEvent.setup();

  const run = await findRunButton();
  await user.clear(screen.getByLabelText(/reply/));
  await user.click(run);

  await screen.findByText(/^Refused/);
  expect(await requests.at(-1)?.json()).toMatchObject({ buyer_reply: null });
});

test("the order from the address bar is the one the agent works on", async () => {
  const requests = openPage("/agent?order=ORDER-7", { "GET /api/agent": Response.json(STATUS) });

  await userEvent.click(await findRunButton());

  expect(requests.at(-1)?.url).toContain("/orders/ORDER-7/agent-runs");
});

test("a failed run tells the reason", async () => {
  openPage("/agent", {
    "GET /api/agent": Response.json(STATUS),
    [RUN_ADDRESS]: Response.json({ detail: "Claude is not connected." }, { status: 503 }),
  });

  await userEvent.click(await findRunButton());

  expect((await screen.findByRole("alert")).textContent).toContain("Claude is not connected.");
});
