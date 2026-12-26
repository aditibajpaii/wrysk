import pandas as pd
import pytest

from wrysk.data.dataset import SplitSizes, build_dataset
from wrysk.data.history import with_prior_history
from wrysk.data.world import OutcomeRates, simulate_world
from wrysk.domain.orders import HISTORY_FEATURES

SMALL = SplitSizes(train=1_300, calibration=200, validation=200, test=300)


def test_the_world_reproduces_the_rates_it_was_given() -> None:
    rates = OutcomeRates(
        cod_rto=0.30,
        otp_completion=0.80,
        otp_rto_reduction=0.40,
        prepaid_conversion=0.60,
        prepaid_failure=0.10,
    )

    oracle = simulate_world(seed=7, size=5_000, rates=rates).oracle

    completed, converted = oracle["p_otp_completion"], oracle["p_prepaid_conversion"]
    assert oracle["p_cod_rto"].mean() == pytest.approx(0.30, abs=1e-6)
    assert completed.mean() == pytest.approx(0.80, abs=1e-6)
    assert converted.mean() == pytest.approx(0.60, abs=1e-6)
    assert (oracle["p_otp_rto"] * completed).sum() / completed.sum() == pytest.approx(0.18)
    assert (oracle["p_prepaid_failure"] * converted).sum() / converted.sum() == pytest.approx(0.10)


def _shop_day(outcomes_known_at: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    orders = pd.DataFrame(
        {
            "order_id": ["A", "B", "C"],
            "ordered_at": pd.to_datetime(["2026-01-01", "2026-01-05", "2026-01-09"]),
            "customer_id": "CUST-1",
            "pincode": "ZONE-1",
            "order_value": [100.0, 300.0, 400.0],
        }
    )
    log = pd.DataFrame(
        {
            "order_id": ["A", "B", "C"],
            "logged_action": ["COD", "PREPAID", "COD"],
            "logged_converted": [1, 1, 1],
            "logged_delivered": [0, 1, 1],
            "logged_rto": [1, 0, 0],
            "outcome_observed_at": pd.to_datetime(outcomes_known_at),
        }
    )
    return orders, log


def test_history_counts_only_what_was_known_before_the_order() -> None:
    history = with_prior_history(*_shop_day(["2026-01-05", "2026-01-08", "2026-01-20"]))

    assert history["customer_prior_orders"].tolist() == [0, 1, 2]
    assert history["customer_prior_rto_rate"].tolist() == [0.0, 0.0, 0.5]
    assert history["customer_prior_delivery_rate"].tolist() == [0.0, 0.0, 0.5]
    assert history["customer_prior_prepaid_attempts"].tolist() == [0, 0, 1]
    assert history["customer_prior_prepaid_success_rate"].tolist() == [0.0, 0.0, 1.0]
    assert history["customer_order_value_ratio"].tolist() == [1.0, 3.0, 2.0]
    assert history["pincode_prior_orders"].tolist() == [0, 1, 2]
    assert history["pincode_prior_rto_rate"].tolist() == [0.0, 0.0, 0.5]


def test_later_outcomes_never_change_earlier_history() -> None:
    orders, oracle = build_dataset(seed=7, sizes=SMALL)
    bare = orders.drop(columns=[*HISTORY_FEATURES, "split"])
    middle = orders["ordered_at"].iloc[1_000]
    later = oracle["outcome_observed_at"] >= middle
    rewritten = oracle.assign(
        logged_rto=oracle["logged_rto"].mask(later, 1),
        logged_delivered=oracle["logged_delivered"].mask(later, 0),
    )

    before = with_prior_history(bare, oracle).query("ordered_at <= @middle")
    after = with_prior_history(bare, rewritten).query("ordered_at <= @middle")

    pd.testing.assert_frame_equal(before, after)


def test_an_outcome_cannot_come_before_its_order() -> None:
    with pytest.raises(ValueError, match="before its order"):
        with_prior_history(*_shop_day(["2025-12-31", "2026-01-08", "2026-01-20"]))
