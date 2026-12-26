import numpy as np
import pandas as pd

from wrysk.domain.economics import Action

LOG_COLUMNS = [
    "order_id",
    "logged_action",
    "logged_converted",
    "logged_delivered",
    "logged_rto",
    "outcome_observed_at",
]


def with_prior_history(orders: pd.DataFrame, log: pd.DataFrame) -> pd.DataFrame:
    ordered = orders.sort_values(["ordered_at", "order_id"], ignore_index=True)
    events = ordered.merge(log[LOG_COLUMNS], on="order_id", validate="one_to_one")
    if (events["outcome_observed_at"] < events["ordered_at"]).any():
        raise ValueError("An outcome was observed before its order was placed.")
    prepaid = events["logged_action"] == Action.PREPAID
    events = events.assign(
        orders=1,
        prepaid_attempts=prepaid.astype(int),
        prepaid_successes=prepaid * events["logged_converted"],
    )
    customer_orders = _totals_before(
        events, "customer_id", "ordered_at", ["orders", "order_value", "prepaid_attempts"]
    )
    customer_outcomes = _totals_before(
        events,
        "customer_id",
        "outcome_observed_at",
        ["logged_rto", "logged_delivered", "prepaid_successes"],
    )
    pincode_orders = _totals_before(events, "pincode", "ordered_at", ["orders"])
    pincode_outcomes = _totals_before(events, "pincode", "outcome_observed_at", ["logged_rto"])
    average_value = (customer_orders["order_value"] / customer_orders["orders"]).fillna(
        events["order_value"]
    )
    return ordered.assign(
        customer_prior_orders=customer_orders["orders"],
        customer_prior_rto_rate=_rate(customer_outcomes["logged_rto"], customer_orders["orders"]),
        customer_prior_delivery_rate=_rate(
            customer_outcomes["logged_delivered"], customer_orders["orders"]
        ),
        customer_prior_prepaid_attempts=customer_orders["prepaid_attempts"],
        customer_prior_prepaid_success_rate=_rate(
            customer_outcomes["prepaid_successes"], customer_orders["prepaid_attempts"]
        ),
        customer_order_value_ratio=events["order_value"] / average_value,
        pincode_prior_orders=pincode_orders["orders"],
        pincode_prior_rto_rate=_rate(pincode_outcomes["logged_rto"], pincode_orders["orders"]),
    )


def _totals_before(
    events: pd.DataFrame, key: str, known_at: str, columns: list[str]
) -> pd.DataFrame:
    seen = events.sort_values(known_at, kind="stable")
    running = seen.groupby(key)[columns].transform(np.add.accumulate)
    totals = running.assign(**{key: seen[key], "known_at": seen[known_at]})
    joined = pd.merge_asof(
        events[[key, "ordered_at"]],
        totals,
        left_on="ordered_at",
        right_on="known_at",
        by=key,
        allow_exact_matches=False,
    )
    return joined[columns].fillna(0).astype(events[columns].dtypes)


def _rate(successes: pd.Series, attempts: pd.Series) -> pd.Series:
    return (successes / attempts).fillna(0.0)
