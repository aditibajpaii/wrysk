from collections.abc import Iterator
from dataclasses import replace
from enum import StrEnum

import numpy as np

from wrysk.domain.choices import best_actions, distribution, of_chosen
from wrysk.domain.economics import ByAction, Column
from wrysk.domain.outcomes import OutcomeProbabilities
from wrysk.domain.policy import PolicyConfig
from wrysk.schema import Frozen


class Assumption(StrEnum):
    PREPAID_DISCOUNT_RATE = "prepaid_discount_rate"
    REVERSE_SHIPPING_COST = "reverse_shipping_cost"
    INVENTORY_DAMAGE_RATE = "inventory_damage_rate"
    DAMAGED_INVENTORY_RECOVERY_RATE = "damaged_inventory_recovery_rate"
    PREPAID_CONVERSION_MULTIPLIER = "prepaid_conversion_multiplier"
    OTP_COMPLETION_MULTIPLIER = "otp_completion_multiplier"


class Scenario(Frozen):
    value: float
    predicted_contribution_per_order: float
    actions: ByAction[int]


MERCHANT_VALUES = {
    Assumption.PREPAID_DISCOUNT_RATE: (0.0, 0.02, 0.05, 0.10),
    Assumption.REVERSE_SHIPPING_COST: (40.0, 80.0, 120.0, 180.0),
    Assumption.INVENTORY_DAMAGE_RATE: (0.0, 0.10, 0.25, 0.50),
    Assumption.DAMAGED_INVENTORY_RECOVERY_RATE: (0.0, 0.25, 0.50, 0.90),
}
BUYER_MULTIPLIERS = (0.60, 0.80, 1.00, 1.20)


def sensitivity(
    predicted: OutcomeProbabilities[Column], order_values: Column, config: PolicyConfig
) -> dict[Assumption, list[Scenario]]:
    scenarios: dict[Assumption, list[Scenario]] = {assumption: [] for assumption in Assumption}
    for assumption, value, probabilities, changed in _variants(predicted, config):
        contributions = probabilities.contributions(order_values, changed.merchant_economics)
        actions = best_actions(contributions, changed.tie_break_order)
        scenarios[assumption].append(
            Scenario(
                value=value,
                predicted_contribution_per_order=of_chosen(actions, contributions).mean(),
                actions=distribution(actions),
            )
        )
    return scenarios


def _variants(
    predicted: OutcomeProbabilities[Column], config: PolicyConfig
) -> Iterator[tuple[Assumption, float, OutcomeProbabilities[Column], PolicyConfig]]:
    for assumption, values in MERCHANT_VALUES.items():
        for value in values:
            yield assumption, value, predicted, config.with_economics(**{assumption: value})
    for value in BUYER_MULTIPLIERS:
        conversion = np.clip(predicted.prepaid_conversion * value, 0.0, 1.0)
        yield (
            Assumption.PREPAID_CONVERSION_MULTIPLIER,
            value,
            replace(predicted, prepaid_conversion=conversion),
            config,
        )
        completion = np.clip(predicted.otp_completion * value, 0.0, 1.0)
        yield (
            Assumption.OTP_COMPLETION_MULTIPLIER,
            value,
            replace(predicted, otp_completion=completion),
            config,
        )
