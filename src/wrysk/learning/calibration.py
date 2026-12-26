import numpy as np
from numpy.typing import NDArray
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from wrysk.domain.economics import Column

type Calibrator = IsotonicRegression | LogisticRegression | None


def fit_calibrators(raw: Column, labels: NDArray[np.int64], seed: int) -> dict[str, Calibrator]:
    isotonic = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
    sigmoid = LogisticRegression(random_state=seed)
    return {
        "identity": None,
        "isotonic": isotonic.fit(raw, labels),
        "sigmoid": sigmoid.fit(raw.reshape(-1, 1), labels),
    }


def calibrate(calibrator: Calibrator, raw: Column) -> Column:
    match calibrator:
        case None:
            return raw
        case IsotonicRegression():
            return calibrator.predict(raw)
        case LogisticRegression():
            return calibrator.predict_proba(raw.reshape(-1, 1))[:, 1]
