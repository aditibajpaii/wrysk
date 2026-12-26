import numpy as np
import pandas as pd

from wrysk.domain.economics import Column
from wrysk.schema import Frozen

RESAMPLES = 1_000


class Interval(Frozen):
    low: float
    high: float


def interval_95(differences: Column, customers: pd.Series, seed: int) -> Interval:
    by_customer = pd.Series(differences).groupby(customers).agg(["sum", "count"])
    totals = by_customer["sum"].to_numpy()
    orders = by_customer["count"].to_numpy(dtype=float)
    drawn = np.random.default_rng(seed).integers(
        0, len(by_customer), size=(RESAMPLES, len(by_customer))
    )
    low, high = np.quantile(totals[drawn].sum(axis=1) / orders[drawn].sum(axis=1), [0.025, 0.975])
    return Interval(low=low, high=high)
