from enum import StrEnum
from typing import Annotated

import numpy as np

from wrysk.data.dataset import Dataset
from wrysk.domain.choices import Actions, always, best_actions
from wrysk.domain.economics import Action, Column
from wrysk.domain.outcomes import Outcome, OutcomeProbabilities
from wrysk.domain.policy import PolicyConfig
from wrysk.learning.training import examples
from wrysk.schema import OneForEach


class PolicyName(StrEnum):
    ALWAYS_COD = "always_cod"
    ALWAYS_OTP = "always_otp"
    ALWAYS_PREPAID = "always_prepaid"
    RISK_THRESHOLD = "risk_threshold"
    PRICE_RULE = "price_rule"
    WRYSK = "wrysk"


type ByPolicy[Value] = Annotated[dict[PolicyName, Value], OneForEach(PolicyName)]


SIMPLE_BASELINES = tuple(name for name in PolicyName if name is not PolicyName.WRYSK)


def otp_above(cutoff: float, cod_rto: Column) -> Actions:
    return np.where(cod_rto >= cutoff, Action.OTP.value, Action.COD.value)


def average_rates(past: Dataset, count: int) -> OutcomeProbabilities[Column]:
    return OutcomeProbabilities(
        *(np.full(count, examples(past, outcome).labels.mean()) for outcome in Outcome)
    )


def choose_actions(
    predicted: OutcomeProbabilities[Column],
    averages: OutcomeProbabilities[Column],
    order_values: Column,
    config: PolicyConfig,
    otp_cutoff: float,
) -> dict[PolicyName, Actions]:
    count = len(order_values)

    def most_profitable(chances: OutcomeProbabilities[Column]) -> Actions:
        contributions = chances.contributions(order_values, config.merchant_economics)
        return best_actions(contributions, config.tie_break_order)

    return {
        PolicyName.ALWAYS_COD: always(Action.COD, count),
        PolicyName.ALWAYS_OTP: always(Action.OTP, count),
        PolicyName.ALWAYS_PREPAID: always(Action.PREPAID, count),
        PolicyName.RISK_THRESHOLD: otp_above(otp_cutoff, predicted.cod_rto),
        PolicyName.PRICE_RULE: most_profitable(averages),
        PolicyName.WRYSK: most_profitable(predicted),
    }
