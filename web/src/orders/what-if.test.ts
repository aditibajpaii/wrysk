import { expect, test } from "vitest";
import type { Order } from "../api";
import { withOrderValue, withReturns } from "./what-if";

const ORDER: Order = {
  order_id: "ORDER-1",
  category: "home",
  pincode: "ZONE-001",
  order_value: 800,
  order_hour: 12,
  day_of_week: 2,
  month: 10,
  is_weekend: false,
  festival_period: true,
  phone_verified: true,
  address_quality_signal: 0.7,
  customer_prior_orders: 4,
  customer_prior_rto_rate: 0.5,
  customer_prior_delivery_rate: 0.25,
  customer_prior_prepaid_attempts: 0,
  customer_prior_prepaid_success_rate: 0,
  customer_order_value_ratio: 0.8,
  pincode_prior_orders: 128,
  pincode_prior_rto_rate: 0.26,
};

test("a higher value is also higher compared with the buyer's usual order", () => {
  expect(withOrderValue(ORDER, 1600).customer_order_value_ratio).toBeCloseTo(1.6);
});

test("a first order has nothing to be compared with", () => {
  const first = { ...ORDER, customer_prior_orders: 0, customer_order_value_ratio: 1 };

  expect(withOrderValue(first, 1600).customer_order_value_ratio).toBe(1);
});

test("an order that did not come back was delivered", () => {
  expect(withReturns(ORDER, 1)).toMatchObject({
    customer_prior_rto_rate: 0.25,
    customer_prior_delivery_rate: 0.75,
  });
});
