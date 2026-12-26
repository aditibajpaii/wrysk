import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from wrysk.domain.economics import (
    Action,
    MerchantEconomics,
    Odds,
    break_even_rto,
    discount_ceiling,
    expected_contribution,
    payoffs,
    smallest_profitable_order,
)

rates = st.floats(0.0, 1.0)
costs = st.floats(0.0, 300.0)
order_values = st.floats(200.0, 12_000.0)
odds = st.builds(Odds, conversion=rates, delivery=rates)
merchants = st.builds(
    MerchantEconomics,
    gross_margin_rate=rates,
    forward_shipping_cost=costs,
    reverse_shipping_cost=costs,
    packaging_cost=costs,
    other_fulfillment_cost=costs,
    cod_fee_rate=st.floats(0.0, 0.1),
    cod_fee_flat=costs,
    otp_verification_cost=costs,
    prepaid_fee_rate=st.floats(0.0, 0.1),
    prepaid_fee_flat=costs,
    prepaid_discount_rate=st.floats(0.001, 0.2),
    prepaid_refund_cost=costs,
    inventory_damage_rate=rates,
    damaged_inventory_recovery_rate=rates,
)

SHOP = MerchantEconomics(
    gross_margin_rate=0.40,
    forward_shipping_cost=50.0,
    reverse_shipping_cost=70.0,
    packaging_cost=10.0,
    other_fulfillment_cost=5.0,
    cod_fee_rate=0.02,
    cod_fee_flat=8.0,
    otp_verification_cost=3.0,
    prepaid_fee_rate=0.02,
    prepaid_fee_flat=1.0,
    prepaid_discount_rate=0.05,
    prepaid_refund_cost=4.0,
    inventory_damage_rate=0.10,
    damaged_inventory_recovery_rate=0.25,
)


@pytest.mark.parametrize(
    ("action", "lost", "delivered", "failed"),
    [
        (Action.COD, 0, 1000 - 600 - 65 - 28, -65 - 70 - 45),
        (Action.OTP, -3, 1000 - 600 - 65 - 28 - 3, -65 - 70 - 45 - 3),
        (Action.PREPAID, 0, 950 - 600 - 65 - 20, -65 - 20 - 70 - 4 - 45),
    ],
)
def test_payoffs_of_a_1000_rupee_order(
    action: Action, lost: float, delivered: float, failed: float
) -> None:
    assert payoffs(action, 1_000.0, SHOP) == pytest.approx((lost, delivered, failed))


@given(st.sampled_from(Action), order_values, odds, merchants)
def test_expected_contribution_lies_between_the_worst_and_best_payoff(
    action: Action, order_value: float, odds: Odds[float], merchant: MerchantEconomics
) -> None:
    possible = payoffs(action, order_value, merchant)

    expected = expected_contribution(action, order_value, odds, merchant)

    assert min(possible) - 1e-6 <= expected <= max(possible) + 1e-6


@given(order_values, merchants)
def test_cod_earns_nothing_at_its_break_even_rate(
    order_value: float, merchant: MerchantEconomics
) -> None:
    [rate] = break_even_rto(np.array([order_value]), merchant)

    earned = expected_contribution(Action.COD, order_value, Odds(1.0, 1.0 - rate), merchant)

    if rate > 0.0:
        assert earned == pytest.approx(0.0, abs=1e-6)
    else:
        assert earned <= 0.0


@given(merchants)
def test_smallest_profitable_order_earns_nothing_when_delivered(
    merchant: MerchantEconomics,
) -> None:
    value = smallest_profitable_order(merchant)

    if value is None or np.isinf(value):
        assert payoffs(Action.COD, 10_000.0, merchant).delivered <= 0.0
    else:
        rounding = 1e-6 + 1e-14 * value
        assert payoffs(Action.COD, value, merchant).delivered == pytest.approx(0.0, abs=rounding)


@given(order_values, odds, st.floats(-500.0, 3_000.0), merchants)
def test_no_discount_up_to_the_ceiling_earns_less_than_the_fallback(
    order_value: float, odds: Odds[float], fallback: float, merchant: MerchantEconomics
) -> None:
    ceiling = discount_ceiling(order_value, odds, fallback, merchant)

    assert 0.0 <= ceiling <= merchant.prepaid_discount_rate
    if ceiling > 0.0:
        at_ceiling = merchant.model_copy(update={"prepaid_discount_rate": ceiling})
        earned = expected_contribution(Action.PREPAID, order_value, odds, at_ceiling)
        assert earned >= max(fallback, 0.0) - 1e-6
