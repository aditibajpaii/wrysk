from enum import StrEnum
from typing import NamedTuple, Self

import numpy as np
import pandas as pd
from pydantic import PositiveInt

from wrysk.data.history import with_prior_history
from wrysk.data.world import OutcomeRates, simulate_world
from wrysk.domain.economics import Column
from wrysk.domain.outcomes import Outcome, OutcomeProbabilities
from wrysk.schema import Frozen


class Split(StrEnum):
    TRAIN = "train"
    CALIBRATION = "calibration"
    VALIDATION = "validation"
    TEST = "test"


class SplitSizes(Frozen):
    train: PositiveInt = 13_000
    calibration: PositiveInt = 2_000
    validation: PositiveInt = 2_000
    test: PositiveInt = 3_000


class Dataset(NamedTuple):
    observable: pd.DataFrame
    oracle: pd.DataFrame

    def only(self, *splits: Split) -> Self:
        observable = self.observable[self.observable["split"].isin(splits)]
        oracle = observable[["order_id"]].merge(self.oracle, on="order_id", validate="one_to_one")
        return self._replace(observable=observable.reset_index(drop=True), oracle=oracle)

    @property
    def order_values(self) -> Column:
        return self.observable["order_value"].to_numpy(dtype=float)

    @property
    def true_probabilities(self) -> OutcomeProbabilities[Column]:
        return OutcomeProbabilities(*(self.oracle[f"p_{name}"].to_numpy() for name in Outcome))

    @property
    def realized_outcomes(self) -> OutcomeProbabilities[Column]:
        return OutcomeProbabilities(*(self.oracle[name].to_numpy(dtype=float) for name in Outcome))


def build_dataset(
    seed: int, sizes: SplitSizes | None = None, rates: OutcomeRates | None = None
) -> Dataset:
    counts = (sizes or SplitSizes()).model_dump()
    world = simulate_world(seed, sum(counts.values()), rates or OutcomeRates())
    observable = with_prior_history(world.orders, world.oracle)
    return Dataset(
        observable=observable.assign(split=np.repeat(list(counts), list(counts.values()))),
        oracle=world.oracle,
    )
