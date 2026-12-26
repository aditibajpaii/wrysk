from dataclasses import asdict
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import ConfigDict, Field

from wrysk.canonical import canonical_json, sha256
from wrysk.domain.economics import Action, ByAction
from wrysk.domain.orders import Order
from wrysk.domain.outcomes import OutcomeProbabilities
from wrysk.domain.policy import PolicyConfig
from wrysk.schema import Frozen
from wrysk.versions import DecisionVersions

HIGH_COD_RTO = 0.50
LOW_CONVERSION = 0.60
DECISION_ID_LENGTH = 20


class Signal(StrEnum):
    HIGH_COD_RTO_RISK = "HIGH_COD_RTO_RISK"
    LOW_OTP_COMPLETION = "LOW_OTP_COMPLETION"
    LOW_PREPAID_CONVERSION = "LOW_PREPAID_CONVERSION"


class PricedDecision(Frozen):
    model_config = ConfigDict(allow_inf_nan=False)

    kind: Literal["priced"] = "priced"
    decision_id: str
    order_id: str
    action: Action
    expected_contributions: ByAction[float]
    probabilities: OutcomeProbabilities[float]
    signals: tuple[Signal, ...]
    versions: DecisionVersions
    config_version: str


class ReviewDecision(Frozen):
    kind: Literal["review"] = "review"
    decision_id: str
    order_id: str | None
    invalid_fields: tuple[str, ...]
    versions: DecisionVersions
    config_version: str


type Decision = Annotated[PricedDecision | ReviewDecision, Field(discriminator="kind")]


def price(
    order: Order, probabilities: OutcomeProbabilities[float], config: PolicyConfig
) -> PricedDecision:
    contributions = probabilities.contributions(order.order_value, config.merchant_economics)
    action = max(config.tie_break_order, key=lambda action: contributions[action])
    versions = DecisionVersions()
    decision_id = _decision_id(
        {
            "order_id": order.order_id,
            "order_value": order.order_value,
            "probabilities": asdict(probabilities),
            "economics": config.merchant_economics.model_dump(),
            "contributions": contributions,
            "selected_action": action,
            "versions": versions.model_dump(),
            "config_version": config.config_version,
        }
    )
    return PricedDecision(
        decision_id=decision_id,
        order_id=order.order_id,
        action=action,
        expected_contributions=contributions,
        probabilities=probabilities,
        signals=_signals(probabilities),
        versions=versions,
        config_version=config.config_version,
    )


def send_to_review(
    order_id: str | None, invalid_fields: tuple[str, ...], config: PolicyConfig
) -> ReviewDecision:
    versions = DecisionVersions()
    decision_id = _decision_id(
        {
            "order_id": order_id,
            "invalid_fields": invalid_fields,
            "versions": versions.model_dump(),
            "config_version": config.config_version,
        }
    )
    return ReviewDecision(
        decision_id=decision_id,
        order_id=order_id,
        invalid_fields=invalid_fields,
        versions=versions,
        config_version=config.config_version,
    )


def _signals(probabilities: OutcomeProbabilities[float]) -> tuple[Signal, ...]:
    raised = {
        Signal.HIGH_COD_RTO_RISK: probabilities.cod_rto >= HIGH_COD_RTO,
        Signal.LOW_OTP_COMPLETION: probabilities.otp_completion < LOW_CONVERSION,
        Signal.LOW_PREPAID_CONVERSION: probabilities.prepaid_conversion < LOW_CONVERSION,
    }
    return tuple(signal for signal, is_raised in raised.items() if is_raised)


def _decision_id(payload: dict[str, object]) -> str:
    return sha256(canonical_json(payload))[:DECISION_ID_LENGTH]
