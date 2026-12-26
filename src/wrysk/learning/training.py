from typing import NamedTuple

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from wrysk.data.dataset import Dataset, Split
from wrysk.domain.orders import FEATURES
from wrysk.domain.outcomes import PREREQUISITE, Outcome
from wrysk.learning.calibration import fit_calibrators
from wrysk.learning.estimators import ESTIMATORS
from wrysk.learning.models import OutcomeModel, OutcomeModels, model_inputs
from wrysk.learning.scoring import Scores, score
from wrysk.schema import Frozen
from wrysk.versions import Versions

TRAINING_SPLITS = (Split.TRAIN, Split.CALIBRATION, Split.VALIDATION)


class Candidate(Frozen):
    estimator: str
    calibration: str
    validation: Scores


class ModelCard(Frozen):
    trained_only_when: Outcome | None
    selected: Candidate
    candidates: list[Candidate]


class TrainingReport(Frozen):
    versions: Versions
    random_seed: int
    splits_used: tuple[Split, ...]
    features: tuple[str, ...]
    models: dict[Outcome, ModelCard]


class Examples(NamedTuple):
    orders: pd.DataFrame
    labels: NDArray[np.int64]


def examples(dataset: Dataset, outcome: Outcome) -> Examples:
    if outcome in PREREQUISITE:
        eligible = dataset.oracle[PREREQUISITE[outcome]] == 1
        dataset = Dataset(dataset.observable[eligible], dataset.oracle[eligible])
    return Examples(dataset.observable, dataset.oracle[outcome].to_numpy())


def train(dataset: Dataset, seed: int) -> tuple[OutcomeModels, TrainingReport]:
    models: dict[Outcome, OutcomeModel] = {}
    cards: dict[Outcome, ModelCard] = {}
    splits = [dataset.only(split) for split in TRAINING_SPLITS]
    for outcome in Outcome:
        models[outcome], cards[outcome] = _select(
            outcome, *(examples(split, outcome) for split in splits), seed=seed
        )
    report = TrainingReport(
        versions=Versions(),
        random_seed=seed,
        splits_used=TRAINING_SPLITS,
        features=FEATURES,
        models=cards,
    )
    return OutcomeModels(models), report


def _select(
    outcome: Outcome, train: Examples, calibration: Examples, validation: Examples, *, seed: int
) -> tuple[OutcomeModel, ModelCard]:
    fitted: list[tuple[Candidate, OutcomeModel]] = []
    for estimator_name, build in ESTIMATORS.items():
        estimator = build(seed).fit(model_inputs(train.orders), train.labels)
        raw = estimator.predict_proba(model_inputs(calibration.orders))[:, 1]
        for calibration_name, calibrator in fit_calibrators(raw, calibration.labels, seed).items():
            model = OutcomeModel(estimator, calibrator)
            candidate = Candidate(
                estimator=estimator_name,
                calibration=calibration_name,
                validation=score(validation.labels, model.predict(validation.orders)),
            )
            fitted.append((candidate, model))
    selected, model = min(
        fitted,
        key=lambda option: (
            option[0].validation.brier,
            option[0].estimator,
            option[0].calibration,
        ),
    )
    card = ModelCard(
        trained_only_when=PREREQUISITE.get(outcome),
        selected=selected,
        candidates=[candidate for candidate, _ in fitted],
    )
    return model, card
