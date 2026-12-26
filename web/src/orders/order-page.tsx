import { useSuspenseQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { useDeferredValue, useState } from "react";
import { Link, useParams } from "react-router";
import type { Order, PricedDecision } from "../api";
import { decideOptions, getOrderOptions } from "../api/@tanstack/react-query.gen";
import { count, monthName, percent, rupees, weekdayName, wholeRupees } from "../format";
import { Button, ButtonLink } from "../ui/button";
import { Page } from "../ui/page";
import { Panel } from "../ui/panel";
import { Slider } from "../ui/slider";
import { ACTION } from "../wording";
import { DecisionView } from "./decision-view";
import { withOrderValue, withReturns } from "./what-if";

export function OrderPage() {
  const { orderId = "" } = useParams();
  const { data } = useSuspenseQuery(getOrderOptions({ path: { order_id: orderId } }));
  return (
    <Page title={data.order.order_id} lead={summarize(data.decision)}>
      <WhatIf key={orderId} order={data.order} />
      <Facts order={data.order} />
      <div className="flex flex-wrap gap-3">
        <ButtonLink to="/orders">
          <ArrowLeft className="size-4" aria-hidden />
          All orders
        </ButtonLink>
        <ButtonLink to={`/agent?order=${orderId}`}>Give this order to the agent</ButtonLink>
      </div>
    </Page>
  );
}

function summarize({ action, expected_contributions }: PricedDecision): string {
  const best = expected_contributions[action];
  return best >= 0
    ? `“${ACTION[action]}” is the best of three choices, with an expected profit of ${rupees(best)}.`
    : `Every choice loses money on this order. “${ACTION[action]}” loses the least: ${rupees(best)}.`;
}

function WhatIf({ order }: { order: Order }) {
  const [changed, setChanged] = useState(order);
  const body = useDeferredValue(changed);
  const { data: decision } = useSuspenseQuery(decideOptions({ body }));
  const earlierOrders = order.customer_prior_orders;
  return (
    <Panel
      title="What if this order were different?"
      note="Move a slider and the models decide again."
      aside={
        <Button onClick={() => setChanged(order)} disabled={changed === order}>
          Reset
        </Button>
      }
    >
      <div className="grid gap-8 lg:grid-cols-[16rem_1fr]">
        <div className="space-y-6">
          <Slider
            label="Order value"
            value={changed.order_value}
            min={100}
            max={12_000}
            step={50}
            format={wholeRupees}
            onChange={(value) => setChanged(withOrderValue(changed, value))}
          />
          <Slider
            label="Quality of the address"
            value={changed.address_quality_signal}
            min={0}
            max={1}
            step={0.01}
            format={percent}
            onChange={(value) => setChanged({ ...changed, address_quality_signal: value })}
          />
          {earlierOrders > 0 && (
            <Slider
              label={`Returns in ${count(earlierOrders)} earlier orders`}
              value={Math.round(changed.customer_prior_rto_rate * earlierOrders)}
              min={0}
              max={earlierOrders}
              step={1}
              format={count}
              onChange={(value) => setChanged(withReturns(changed, value))}
            />
          )}
        </div>
        <DecisionView decision={decision} />
      </div>
    </Panel>
  );
}

function Facts({ order }: { order: Order }) {
  const facts = [
    ["Category", order.category],
    ["Phone verified", order.phone_verified ? "Yes" : "No"],
    ["Ordered on", `${weekdayName(order.day_of_week)}, ${order.order_hour}:00`],
    ["Month", `${monthName(order.month)}${order.festival_period ? ", festival season" : ""}`],
    ["Earlier orders of this buyer", count(order.customer_prior_orders)],
    ["Value compared with the buyer's usual", `× ${order.customer_order_value_ratio.toFixed(1)}`],
    ["Buyer's orders delivered so far", percent(order.customer_prior_delivery_rate)],
    ["Online payments the buyer tried", count(order.customer_prior_prepaid_attempts)],
    ["Online payments that worked", percent(order.customer_prior_prepaid_success_rate)],
    ["Area", order.pincode],
    ["Earlier orders in this area", count(order.pincode_prior_orders)],
    ["Orders in this area that came back", percent(order.pincode_prior_rto_rate)],
  ];
  return (
    <Panel title="What else the models see">
      <dl className="grid gap-x-10 gap-y-3 text-sm sm:grid-cols-2">
        {facts.map(([name, value]) => (
          <div key={name} className="flex justify-between gap-4 border-t border-line pt-3">
            <dt className="text-muted">{name}</dt>
            <dd className="text-right tabular-nums first-letter:uppercase">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="text-sm text-muted">
        WRYSK never sees what really happened to an order before it decides.{" "}
        <Link to="/" className="text-accent hover:underline">
          See how the decisions turned out
        </Link>
      </p>
    </Panel>
  );
}
