import type { AgentRequest } from "../api";

const SAMPLE: AgentRequest = {
  payment_method: "COD",
  address: "Flat 12, Karol Bagh, New Delhi 110005",
  phone: "+919876543210",
  buyer_reply: "Haan, link bhej do",
};

type Scenario = { name: string; request: AgentRequest };

export const SCENARIOS: [Scenario, ...Scenario[]] = [
  { name: "The buyer says yes", request: SAMPLE },
  { name: "The buyer has not replied", request: { ...SAMPLE, buyer_reply: null } },
  { name: "The buyer says no", request: { ...SAMPLE, buyer_reply: "Nahi, cash hi dunga" } },
  {
    name: "The address has no house number",
    request: { ...SAMPLE, address: "Near the temple, Karol Bagh, New Delhi 110005" },
  },
];
