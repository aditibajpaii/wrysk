import type {
  Action,
  AddressProblem,
  BuyerAnswer,
  Gate,
  NextStep,
  PolicyName,
  Rule,
  Signal,
  Tool,
} from "./api";

export const ACTION: Record<Action, string> = {
  COD: "Accept cash",
  OTP: "Confirm by OTP",
  PREPAID: "Ask to pay online",
};

export const POLICY: Record<PolicyName, string> = {
  always_cod: "Cash for everyone",
  always_otp: "OTP for everyone",
  always_prepaid: "Online payment for everyone",
  risk_threshold: "OTP for risky orders only",
  price_rule: "Price rule, no AI",
  wrysk: "WRYSK, one choice per order",
};

export const SIGNAL: Record<Signal, string> = {
  HIGH_COD_RTO_RISK: "A cash parcel is more likely to come back than not.",
  LOW_OTP_COMPLETION: "Fewer than 60% of buyers like this one finish an OTP.",
  LOW_PREPAID_CONVERSION: "Fewer than 60% of buyers like this one agree to pay online.",
};

export const GATE: Record<Gate, string> = {
  only_allowed_columns: "The models see only what a shop knows at checkout.",
  answers_kept_apart: "What really happened is kept in a separate file.",
  splits_in_time_order: "Every training order is older than every test order.",
  history_uses_only_the_past: "A buyer's history uses only results that were already known.",
  shuffled_answers_teach_nothing: "Trained on shuffled answers, a model learns nothing.",
};

export const TOOL: Record<Tool, string> = {
  check_address: "Check the address",
  negotiate_prepaid: "Offer a discount for paying online",
  create_payment_link: "Create the payment link",
};

export const RULE: Record<Rule, string> = {
  ALREADY_DONE: "This step was already done for this order.",
  ORDER_ALREADY_PAID: "The order is already paid, so there is nothing to offer.",
  RISK_TOO_LOW: "The risk is below 50%, so no discount is offered.",
  NO_PROFITABLE_DISCOUNT: "Any discount would lose money or earn less than the plan.",
  BUYER_HAS_NOT_AGREED: "The buyer has not agreed, so no payment link is allowed.",
  ADDRESS_NOT_VERIFIED: "The address is not verified, so no payment link is allowed.",
};

export const ADDRESS_PROBLEM: Record<AddressProblem, string> = {
  NO_HOUSE_NUMBER: "no house number",
  NO_AREA: "no area",
  NO_CITY: "no city",
  NO_PINCODE: "no valid PIN code",
  NOT_ON_MAP: "the map does not confirm the PIN code",
};

export const BUYER_ANSWER: Record<BuyerAnswer, string> = {
  AGREED: "The buyer said yes.",
  DECLINED: "The buyer said no.",
  UNCLEAR: "The reply was unclear, so the buyer was asked again.",
};

export const NEXT_STEP: Record<NextStep, string> = {
  DISPATCH: "Ship the order",
  VERIFY_OTP: "Confirm by OTP, then ship",
  REQUEST_PREPAYMENT: "Ask the buyer to pay online",
  AWAIT_BUYER_REPLY: "Wait for the buyer's reply",
  AWAIT_PAYMENT: "Wait for the payment",
  REVIEW: "Let a person look at it",
};
