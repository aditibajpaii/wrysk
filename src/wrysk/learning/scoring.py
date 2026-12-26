import numpy as np
from numpy.typing import NDArray
from sklearn.metrics import average_precision_score, brier_score_loss

from wrysk.domain.economics import Column
from wrysk.schema import Frozen

RELIABILITY_BINS = 10


class ReliabilityBin(Frozen):
    count: int
    mean_predicted: float
    observed_rate: float


class Scores(Frozen):
    brier: float
    pr_auc: float
    ece: float


def reliability(labels: NDArray[np.int64], probabilities: Column) -> list[ReliabilityBin]:
    edges = np.linspace(0.0, 1.0, RELIABILITY_BINS + 1)[1:-1]
    bins = np.digitize(probabilities, edges)
    return [
        ReliabilityBin(
            count=int((bins == index).sum()),
            mean_predicted=float(probabilities[bins == index].mean()),
            observed_rate=float(labels[bins == index].mean()),
        )
        for index in np.unique(bins)
    ]


def expected_calibration_error(labels: NDArray[np.int64], probabilities: Column) -> float:
    return sum(
        row.count / len(labels) * abs(row.mean_predicted - row.observed_rate)
        for row in reliability(labels, probabilities)
    )


def score(labels: NDArray[np.int64], probabilities: Column) -> Scores:
    return Scores(
        brier=brier_score_loss(labels, probabilities),
        pr_auc=average_precision_score(labels, probabilities),
        ece=expected_calibration_error(labels, probabilities),
    )
