from enum import StrEnum
from typing import Annotated, NamedTuple

import numpy as np
from numpy.typing import NDArray
from pydantic import ConfigDict, Field

from wrysk.schema import Frozen, OneForEach

type Column = NDArray[np.float64]

Rate = Annotated[float, Field(ge=0, le=1)]
Rupees = Annotated[float, Field(ge=0)]


class Action(StrEnum):
    COD = "COD"
    OTP = "OTP"
    PREPAID = "PREPAID"


type ByAction[Value] = Annotated[dict[Action, Value], OneForEach(Action)]


class MerchantEconomics(Frozen):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    gross_margin_rate: Rate
    forward_shipping_cost: Rupees
    reverse_shipping_cost: Rupees
    packaging_cost: Rupees
    other_fulfillment_cost: Rupees
    cod_fee_rate: Rate
    cod_fee_flat: Rupees
    otp_verification_cost: Rupees
    prepaid_fee_rate: Rate
    prepaid_fee_flat: Rupees
    prepaid_discount_rate: Rate
    prepaid_refund_cost: Rupees
    inventory_damage_rate: Rate
    damaged_inventory_recovery_rate: Rate

    @property
    def fulfillment_cost(self) -> float:
        return self.forward_shipping_cost + self.packaging_cost + self.other_fulfillment_cost


class Odds[N: (float, Column)](NamedTuple):
    conversion: N | float
    delivery: N


class Payoffs[N: (float, Column)](NamedTuple):
    lost: float
    delivered: N
    failed: N


def payoffs[N: (float, Column)](
    action: Action, order_value: N, merchant: MerchantEconomics
) -> Payoffs[N]:
    product_cost = order_value * (1.0 - merchant.gross_margin_rate)
    inventory_loss = (
        product_cost
        * merchant.inventory_damage_rate
        * (1.0 - merchant.damaged_inventory_recovery_rate)
    )
    if action is Action.PREPAID:
        revenue = order_value * (1.0 - merchant.prepaid_discount_rate)
        processing = merchant.prepaid_fee_flat + merchant.prepaid_fee_rate * revenue
        shipped = merchant.fulfillment_cost + processing
        failure = merchant.reverse_shipping_cost + merchant.prepaid_refund_cost + inventory_loss
        return Payoffs(
            lost=0.0,
            delivered=-shipped + (revenue - product_cost),
            failed=-shipped - failure,
        )
    attempt = merchant.otp_verification_cost if action is Action.OTP else 0.0
    collection = merchant.cod_fee_flat + merchant.cod_fee_rate * order_value
    failure = merchant.reverse_shipping_cost + inventory_loss
    return Payoffs(
        lost=-attempt,
        delivered=-attempt - merchant.fulfillment_cost + (order_value - product_cost - collection),
        failed=-attempt - merchant.fulfillment_cost - failure,
    )


def expected_contribution[N: (float, Column)](
    action: Action, order_value: N, odds: Odds[N], merchant: MerchantEconomics
) -> N:
    payoff = payoffs(action, order_value, merchant)
    return (
        (1.0 - odds.conversion) * payoff.lost
        + odds.conversion * odds.delivery * payoff.delivered
        + odds.conversion * (1.0 - odds.delivery) * payoff.failed
    )


def break_even_rto(order_value: Column, merchant: MerchantEconomics) -> Column:
    _, delivered, failed = payoffs(Action.COD, order_value, merchant)
    never = np.zeros_like(order_value)
    return np.divide(delivered, delivered - failed, out=never, where=delivered > 0.0)


def smallest_profitable_order(merchant: MerchantEconomics) -> float | None:
    kept_rate = merchant.gross_margin_rate - merchant.cod_fee_rate
    if kept_rate <= 0.0:
        return None
    return (merchant.fulfillment_cost + merchant.cod_fee_flat) / kept_rate


def discount_ceiling(
    order_value: float, odds: Odds[float], fallback: float, merchant: MerchantEconomics
) -> float:
    cap = merchant.prepaid_discount_rate
    floor = max(fallback, 0.0)
    undiscounted = merchant.model_copy(update={"prepaid_discount_rate": 0.0})
    without_discount = expected_contribution(Action.PREPAID, order_value, odds, undiscounted)
    at_cap = expected_contribution(Action.PREPAID, order_value, odds, merchant)
    if without_discount < floor:
        return 0.0
    if at_cap >= floor:
        return cap
    return cap * (without_discount - floor) / (without_discount - at_cap)
