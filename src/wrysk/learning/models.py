import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Self

import pandas as pd
import skops.io as sio
from sklearn.pipeline import Pipeline

from wrysk.domain.economics import Column
from wrysk.domain.orders import FEATURES, NUMERIC_FEATURES
from wrysk.domain.outcomes import Outcome, OutcomeProbabilities
from wrysk.learning.calibration import Calibrator, calibrate

TRUSTED_TYPES = [
    "numpy.dtype",
    "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor",
]


def model_inputs(orders: pd.DataFrame) -> pd.DataFrame:
    return orders[list(FEATURES)].astype(dict.fromkeys(NUMERIC_FEATURES, float))


@dataclass(frozen=True, slots=True)
class OutcomeModel:
    estimator: Pipeline
    calibrator: Calibrator

    def predict(self, orders: pd.DataFrame) -> Column:
        raw = self.estimator.predict_proba(model_inputs(orders))[:, 1]
        return calibrate(self.calibrator, raw)


@dataclass(frozen=True, slots=True)
class OutcomeModels:
    by_outcome: dict[Outcome, OutcomeModel]

    def predict(self, orders: pd.DataFrame) -> OutcomeProbabilities[Column]:
        return OutcomeProbabilities(*(self.by_outcome[name].predict(orders) for name in Outcome))

    def save(self, path: Path) -> None:
        content = {
            outcome.value: {"estimator": model.estimator, "calibrator": model.calibrator}
            for outcome, model in self.by_outcome.items()
        }
        sio.dump(content, path, compression=zipfile.ZIP_DEFLATED, compresslevel=9)

    @classmethod
    def load(cls, path: Path) -> Self:
        content = sio.load(path, trusted=TRUSTED_TYPES)
        return cls({outcome: OutcomeModel(**content[outcome]) for outcome in Outcome})
