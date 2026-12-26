import type { Order } from "../api";

export function withOrderValue(order: Order, order_value: number): Order {
  const isFirstOrder = order.customer_prior_orders === 0;
  const usualValue = order.order_value / order.customer_order_value_ratio;
  return {
    ...order,
    order_value,
    customer_order_value_ratio: isFirstOrder ? 1 : order_value / usualValue,
  };
}

export function withReturns(order: Order, returned: number): Order {
  const earlierOrders = order.customer_prior_orders;
  return {
    ...order,
    customer_prior_rto_rate: returned / earlierOrders,
    customer_prior_delivery_rate: (earlierOrders - returned) / earlierOrders,
  };
}
