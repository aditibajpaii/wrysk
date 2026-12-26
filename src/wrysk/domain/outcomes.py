from collections.abc import Iterator
from dataclasses import astuple, dataclass
from enum import StrEnum

from wrysk.domain.economics import (
    Action,
    Column,
    MerchantEconomics,
    Odds,
    expected_contribution,
)


class Outcome(StrEnum):
    COD_RTO = "cod_rto"
    OTP_COMPLETION = "otp_completion"
    OTP_RTO = "otp_rto"
    PREPAID_CONVERSION = "prepaid_conversion"
    PREPAID_FAILURE = "prepaid_failure"


PREREQUISITE = {
    Outcome.OTP_RTO: Outcome.OTP_COMPLETION,
    Outcome.PREPAID_FAILURE: Outcome.PREPAID_CONVERSION,
}


@dataclass(frozen=True, slots=True)
class OutcomeProbabilities[N: (float, Column)]:
    cod_rto: N
    otp_completion: N
    otp_rto: N
    prepaid_conversion: N
    prepaid_failure: N

    def odds(self, action: Action) -> Odds[N]:
        match action:
            case Action.COD:
                return Odds(conversion=1.0, delivery=1.0 - self.cod_rto)
            case Action.OTP:
                return Odds(conversion=self.otp_completion, delivery=1.0 - self.otp_rto)
            case Action.PREPAID:
                return Odds(conversion=self.prepaid_conversion, delivery=1.0 - self.prepaid_failure)

    def contributions(self, order_value: N, merchant: MerchantEconomics) -> dict[Action, N]:
        return {
            action: expected_contribution(action, order_value, self.odds(action), merchant)
            for action in Action
        }


def by_order(columns: OutcomeProbabilities[Column]) -> Iterator[OutcomeProbabilities[float]]:
    for row in zip(*(column.tolist() for column in astuple(columns)), strict=True):
        yield OutcomeProbabilities(*row)
