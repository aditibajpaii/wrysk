from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
import pandas as pd

from wrysk.domain.choices import of_chosen
from wrysk.domain.economics import Action, Column
from wrysk.domain.orders import PlacedOrder
from wrysk.domain.outcomes import Outcome, OutcomeProbabilities

START = pd.Timestamp("2024-01-01")
SECONDS_BETWEEN_ORDERS = 3_240
PINCODES = 120
MINUTES_PER_DAY = 24 * 60
FESTIVAL_MONTHS = (10, 11)
WEEKEND = (5, 6)
DAYTIME = range(7, 22)
ORDER_COLUMNS = list(
    dict.fromkeys(["order_id", "ordered_at", "customer_id", *PlacedOrder.model_fields])
)
HIGH_RISK_LOOKING = "legitimate_high_risk_looking"


class Archetype(NamedTuple):
    share: float
    intent: float
    availability: float
    address_quality: float
    abuse: float
    price_sensitivity: float


class Category(NamedTuple):
    share: float
    value: float
    risk: float


ARCHETYPES = {
    "customer_refusal": Archetype(0.28, 0.52, 0.72, 0.78, 0.12, 0.78),
    "unavailability": Archetype(0.20, 0.76, 0.38, 0.82, 0.08, 0.42),
    "address_failure": Archetype(0.15, 0.82, 0.72, 0.34, 0.08, 0.34),
    "serial_abuse": Archetype(0.12, 0.34, 0.62, 0.62, 0.88, 0.66),
    HIGH_RISK_LOOKING: Archetype(0.25, 0.94, 0.90, 0.90, 0.03, 0.18),
}
TRAITS = list(Archetype._fields[1:])
CATEGORIES = {
    "fashion": Category(share=0.28, value=1.00, risk=0.25),
    "electronics": Category(share=0.20, value=1.75, risk=0.15),
    "home": Category(share=0.20, value=1.15, risk=0.00),
    "beauty": Category(share=0.17, value=0.65, risk=0.10),
    "grocery": Category(share=0.15, value=0.45, risk=-0.15),
}


@dataclass(frozen=True, slots=True)
class OutcomeRates:
    cod_rto: float = 0.242
    otp_completion: float = 0.93
    otp_rto_reduction: float = 0.35
    prepaid_conversion: float = 0.71
    prepaid_failure: float = 0.08


class World(NamedTuple):
    orders: pd.DataFrame
    oracle: pd.DataFrame


def simulate_world(seed: int, size: int, rates: OutcomeRates) -> World:
    rng = np.random.default_rng(seed)
    customers = _customers(rng, count=max(2_500, size // 5))
    orders = _orders(rng, customers, size)
    probabilities = _probabilities(rng, orders, rates)
    outcomes = OutcomeProbabilities(
        *((rng.random(size) < getattr(probabilities, name)).astype(float) for name in Outcome)
    )
    log = _log(rng, orders, outcomes)
    oracle = pd.DataFrame(
        {
            "order_id": orders["order_id"],
            **{f"p_{name}": getattr(probabilities, name).round(8) for name in Outcome},
            **{name.value: getattr(outcomes, name).astype(int) for name in Outcome},
        }
    )
    observed = orders[ORDER_COLUMNS].round({"address_quality_signal": 6})
    return World(orders=observed, oracle=pd.concat([oracle, log], axis=1))


def _customers(rng: np.random.Generator, count: int) -> pd.DataFrame:
    archetype = rng.choice(
        list(ARCHETYPES), size=count, p=[profile.share for profile in ARCHETYPES.values()]
    )
    means = np.array([ARCHETYPES[name][1:] for name in archetype])
    traits = np.clip(means + rng.normal(0.0, 0.08, size=means.shape), 0.01, 0.99)
    looks_risky = archetype == HIGH_RISK_LOOKING
    typical_value = rng.lognormal(mean=np.log(1_250), sigma=0.55, size=count)
    activity = rng.lognormal(mean=0.0, sigma=0.8, size=count)
    return pd.DataFrame(traits, columns=TRAITS).assign(
        customer_id=[f"CUST-{index:05d}" for index in range(count)],
        looks_risky=looks_risky,
        typical_value=typical_value * np.where(looks_risky, 1.45, 1.0),
        activity=activity / activity.sum(),
    )


def _orders(rng: np.random.Generator, customers: pd.DataFrame, size: int) -> pd.DataFrame:
    chosen = rng.choice(len(customers), size=size, p=customers["activity"].to_numpy())
    customer = customers.iloc[chosen].reset_index(drop=True)
    ordered_at = pd.to_datetime(
        np.arange(size) * SECONDS_BETWEEN_ORDERS + rng.integers(0, 300, size=size),
        unit="s",
        origin=START,
    )
    category = rng.choice(
        list(CATEGORIES), size=size, p=[category.share for category in CATEGORIES.values()]
    )
    order_value = (
        customer["typical_value"]
        * np.array([CATEGORIES[name].value for name in category])
        * rng.lognormal(mean=0.0, sigma=0.32, size=size)
    )
    order_value = order_value.clip(200.0, 12_000.0).round(2)
    pincode = rng.integers(0, PINCODES, size=size)
    pincode_risk = rng.normal(0.0, 0.28, size=PINCODES)[pincode]
    address_quality_signal = (
        customer["address_quality"]
        - np.where(customer["looks_risky"], 0.28, 0.0)
        + rng.normal(0.0, 0.12, size=size)
    ).clip(0.0, 1.0)
    phone_verified = rng.random(size) < (
        0.45
        + 0.45 * customer["intent"]
        - 0.18 * customer["abuse"]
        - 0.12 * customer["looks_risky"].astype(float)
    ).clip(0.05, 0.98)
    return customer.assign(
        order_id=[f"ORDER-{index:06d}" for index in range(size)],
        ordered_at=ordered_at,
        category=category,
        pincode=[f"ZONE-{zone:03d}" for zone in pincode],
        order_value=order_value,
        order_hour=ordered_at.hour,
        day_of_week=ordered_at.day_of_week,
        month=ordered_at.month,
        is_weekend=ordered_at.day_of_week.isin(WEEKEND).astype(int),
        festival_period=ordered_at.month.isin(FESTIVAL_MONTHS).astype(int),
        phone_verified=phone_verified.astype(int),
        address_quality_signal=address_quality_signal,
        night=(~ordered_at.hour.isin(DAYTIME)).astype(float),
        value_ratio=order_value / customer["typical_value"],
        category_risk=[CATEGORIES[name].risk for name in category],
        pincode_risk=pincode_risk,
    )


def _probabilities(
    rng: np.random.Generator, orders: pd.DataFrame, rates: OutcomeRates
) -> OutcomeProbabilities[Column]:
    doubt = 1.0 - orders["intent"]
    absence = 1.0 - orders["availability"]
    overspend = np.maximum(orders["value_ratio"] - 1.0, 0.0)
    rto_logit = (
        1.55 * doubt
        + 1.45 * absence
        + 1.70 * (1.0 - orders["address_quality"])
        + 1.65 * orders["abuse"]
        + 0.24 * orders["night"]
        + 0.20 * overspend
        + orders["category_risk"]
        + orders["pincode_risk"]
        + 0.42 * orders["festival_period"]
        + rng.normal(0.0, 0.18, size=len(orders))
    )
    otp_completion = _at_rate(
        1.10 * orders["intent"]
        - 1.45 * orders["price_sensitivity"]
        + 0.35 * orders["phone_verified"]
        - 0.22 * orders["night"]
        - 0.10 * overspend,
        rates.otp_completion,
    )
    prepaid_conversion = _at_rate(
        0.95 * orders["intent"]
        - 1.85 * orders["price_sensitivity"]
        + 0.20 * orders["phone_verified"]
        - 0.20 * overspend
        - 0.18 * orders["festival_period"],
        rates.prepaid_conversion,
    )
    return OutcomeProbabilities(
        cod_rto=_at_rate(rto_logit, rates.cod_rto),
        otp_completion=otp_completion,
        otp_rto=_at_rate(
            rto_logit - 0.55 * doubt - 0.35 * absence,
            rates.cod_rto * (1.0 - rates.otp_rto_reduction),
            among=otp_completion,
        ),
        prepaid_conversion=prepaid_conversion,
        prepaid_failure=_at_rate(
            rto_logit - 0.25 * orders["intent"],
            rates.prepaid_failure,
            among=prepaid_conversion,
        ),
    )


def _at_rate(logit: pd.Series, rate: float, among: Column | None = None) -> Column:
    values = logit.to_numpy()
    low, high = -20.0, 20.0
    for _ in range(60):
        shift = (low + high) / 2.0
        if np.average(_sigmoid(values + shift), weights=among) < rate:
            low = shift
        else:
            high = shift
    return _sigmoid(values + shift)


def _sigmoid(value: Column) -> Column:
    return 1.0 / (1.0 + np.exp(-np.clip(value, -30.0, 30.0)))


def _log(
    rng: np.random.Generator, orders: pd.DataFrame, outcomes: OutcomeProbabilities[Column]
) -> pd.DataFrame:
    size = len(orders)
    apparent_risk = (
        0.35 * (1.0 - orders["address_quality_signal"])
        + 0.25 * (1.0 - orders["phone_verified"])
        + 0.15 * orders["night"]
        + 0.10 * orders["festival_period"]
        + 0.15 * (orders["value_ratio"] - 1.0).clip(0.0, 1.0)
    )
    prepaid_share = (0.06 + 0.12 * apparent_risk).clip(0.04, 0.20)
    otp_share = (0.12 + 0.28 * apparent_risk).clip(0.10, 0.42)
    draw = rng.random(size)
    action = np.select(
        [draw < prepaid_share, draw < prepaid_share + otp_share],
        [Action.PREPAID.value, Action.OTP.value],
        default=Action.COD.value,
    )
    odds = {action: outcomes.odds(action) for action in Action}
    converted = of_chosen(action, {name: odds[name].conversion for name in Action}).astype(bool)
    delivered = converted & of_chosen(
        action, {name: odds[name].delivery for name in Action}
    ).astype(bool)
    returned = converted & ~delivered
    minutes_when_lost = rng.integers(5, 121, size=size)
    minutes_when_delivered = rng.integers(2 * MINUTES_PER_DAY, 7 * MINUTES_PER_DAY + 1, size=size)
    minutes_when_returned = rng.integers(5 * MINUTES_PER_DAY, 12 * MINUTES_PER_DAY + 1, size=size)
    minutes = np.select(
        [delivered, returned],
        [minutes_when_delivered, minutes_when_returned],
        default=minutes_when_lost,
    )
    return pd.DataFrame(
        {
            "logged_action": action,
            "logged_converted": converted.astype(int),
            "logged_delivered": delivered.astype(int),
            "logged_rto": returned.astype(int),
            "outcome_observed_at": orders["ordered_at"] + pd.to_timedelta(minutes, unit="m"),
        }
    )
