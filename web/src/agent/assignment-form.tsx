import { type AgentRequest, type OrderSummary, PaymentMethod } from "../api";
import { percent, rupees } from "../format";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { Select } from "../ui/select";
import { SCENARIOS } from "./scenarios";

export type Assignment = { orderId: string; request: AgentRequest };

type AssignmentFormProps = {
  assignment: Assignment;
  candidates: OrderSummary[];
  canRun: boolean;
  onChange: (assignment: Assignment) => void;
  onSubmit: () => void;
};

const PAYMENT_METHOD: Record<PaymentMethod, string> = {
  COD: "Cash on delivery",
  PREPAID: "Already paid online",
};

const PAYMENT_METHODS = Object.values(PaymentMethod).map((value) => ({
  value,
  label: PAYMENT_METHOD[value],
}));

export function AssignmentForm(props: AssignmentFormProps) {
  const { assignment, candidates, canRun, onChange, onSubmit } = props;
  const { orderId, request } = assignment;
  const edit = (change: Partial<AgentRequest>) =>
    onChange({ orderId, request: { ...request, ...change } });
  const isSuggested = candidates.some(({ order_id }) => order_id === orderId);
  const suggested = candidates.map(({ order_id, order_value, cod_rto }) => ({
    value: order_id,
    label: `${order_id}, ${rupees(order_value)}, ${percent(cod_rto)} risk`,
  }));
  return (
    <form
      className="space-y-6 text-sm"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <fieldset className="flex flex-wrap gap-2">
        <legend className="sr-only">Situation</legend>
        {SCENARIOS.map(({ name, request: scenario }) => (
          <Button
            key={name}
            aria-pressed={scenario === request}
            onClick={() => onChange({ orderId, request: scenario })}
          >
            {name}
          </Button>
        ))}
      </fieldset>
      <div className="grid gap-5 sm:grid-cols-2">
        <Select
          label="Order"
          value={orderId}
          options={isSuggested ? suggested : [{ value: orderId, label: orderId }, ...suggested]}
          onChange={(chosen) => onChange({ orderId: chosen, request })}
        />
        <Select
          label="Payment chosen by the buyer"
          value={request.payment_method}
          options={PAYMENT_METHODS}
          onChange={(payment_method) => edit({ payment_method })}
        />
        <Field label="Delivery address">
          {(control) => (
            <textarea
              {...control}
              rows={2}
              required
              value={request.address}
              onChange={({ target }) => edit({ address: target.value })}
            />
          )}
        </Field>
        <Field label="Buyer's reply on WhatsApp (leave empty if there is none)">
          {(control) => (
            <textarea
              {...control}
              rows={2}
              value={request.buyer_reply ?? ""}
              onChange={({ target }) => edit({ buyer_reply: target.value || null })}
            />
          )}
        </Field>
        <Field label="Phone, with country code">
          {(control) => (
            <input
              {...control}
              type="tel"
              required
              pattern="\+[1-9][0-9]{7,14}"
              value={request.phone}
              onChange={({ target }) => edit({ phone: target.value })}
            />
          )}
        </Field>
      </div>
      <Button type="submit" look="primary" disabled={!canRun}>
        Run the agent
      </Button>
    </form>
  );
}
