import pandas as pd
import pytest
from pydantic import ValidationError

from wrysk.domain.choices import best_actions
from wrysk.domain.decisions import PricedDecision, ReviewDecision, price
from wrysk.domain.economics import Action
from wrysk.domain.orders import Order
from wrysk.domain.outcomes import OutcomeProbabilities
from wrysk.domain.policy import PolicyConfig
from wrysk.engine import DecisionEngine

FREE_OF_COSTS = dict.fromkeys(
    (
        "forward_shipping_cost",
        "reverse_shipping_cost",
        "packaging_cost",
        "other_fulfillment_cost",
        "cod_fee_rate",
        "cod_fee_flat",
        "otp_verification_cost",
        "prepaid_fee_rate",
        "prepaid_fee_flat",
        "prepaid_discount_rate",
        "prepaid_refund_cost",
        "inventory_damage_rate",
    ),
    0.0,
)


def test_the_most_profitable_action_is_chosen(engine: DecisionEngine, orders: list[Order]) -> None:
    for decision in engine.price_all(orders):
        assert decision.expected_contributions[decision.action] == max(
            decision.expected_contributions.values()
        )


@pytest.mark.parametrize("first", list(Action))
def test_a_tie_goes_to_the_action_the_shop_prefers(
    config: PolicyConfig, orders: list[Order], first: Action
) -> None:
    others = tuple(action for action in Action if action is not first)
    tied = config.with_economics(**FREE_OF_COSTS).model_copy(
        update={"tie_break_order": (first, *others)}
    )
    certain = OutcomeProbabilities(0.0, 1.0, 0.0, 1.0, 0.0)

    assert price(orders[0], certain, tied).action is first


def test_the_evaluation_and_the_engine_choose_alike(
    engine: DecisionEngine, orders: list[Order]
) -> None:
    frame = pd.DataFrame([order.model_dump() for order in orders])
    values = frame["order_value"].to_numpy()
    contributions = engine.models.predict(frame).contributions(
        values, engine.config.merchant_economics
    )

    in_bulk = best_actions(contributions, engine.config.tie_break_order)

    assert [decision.action for decision in engine.price_all(orders)] == in_bulk.tolist()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("order_value", -5.0),
        ("order_value", float("nan")),
        ("order_hour", 99),
        ("month", -3),
        ("customer_prior_rto_rate", 5.0),
        ("category", " "),
        ("pincode", None),
    ],
)
def test_an_impossible_order_goes_to_a_person(
    engine: DecisionEngine, orders: list[Order], field: str, value: object
) -> None:
    decision = engine.decide({**orders[0].model_dump(), field: value})

    assert isinstance(decision, ReviewDecision)
    assert decision.order_id == orders[0].order_id
    assert decision.invalid_fields == (field,)


def test_an_empty_order_goes_to_a_person(engine: DecisionEngine) -> None:
    decision = engine.decide({})

    assert isinstance(decision, ReviewDecision)
    assert decision.order_id is None


def test_a_category_the_models_never_saw_is_still_priced(
    engine: DecisionEngine, orders: list[Order]
) -> None:
    decision = engine.decide({**orders[0].model_dump(), "category": "toys", "pincode": "ZONE-999"})

    assert isinstance(decision, PricedDecision)


def test_the_decision_id_depends_on_the_order_and_the_economics(
    engine: DecisionEngine, orders: list[Order]
) -> None:
    pricier = DecisionEngine(engine.models, engine.config.with_economics(packaging_cost=16.0))
    record = orders[0].model_dump()

    decision = engine.decide(record)

    assert isinstance(decision, PricedDecision)
    assert decision == engine.decide(record)
    assert decision.decision_id != pricier.decide(record).decision_id
    assert decision.decision_id != engine.decide({**record, "order_value": 999.0}).decision_id


def test_a_policy_must_rank_every_action_once(config: PolicyConfig) -> None:
    with pytest.raises(ValidationError, match="every action exactly once"):
        PolicyConfig(
            config_version="v",
            merchant_economics=config.merchant_economics,
            tie_break_order=(Action.COD, Action.COD, Action.OTP),
        )
