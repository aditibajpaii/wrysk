from enum import StrEnum

import numpy as np
from sklearn.metrics import roc_auc_score

from wrysk.data.dataset import Dataset, Split
from wrysk.data.history import with_prior_history
from wrysk.domain.orders import FEATURES, HISTORY_FEATURES
from wrysk.domain.outcomes import Outcome
from wrysk.learning.estimators import logistic_regression
from wrysk.learning.models import model_inputs
from wrysk.schema import Frozen
from wrysk.versions import Versions

MAX_SHUFFLED_AUC = 0.60
IDENTITY_COLUMNS = {"order_id", "ordered_at", "customer_id", "split"}


class LeakageError(ValueError):
    pass


class Gate(StrEnum):
    ONLY_ALLOWED_COLUMNS = "only_allowed_columns"
    ANSWERS_KEPT_APART = "answers_kept_apart"
    SPLITS_IN_TIME_ORDER = "splits_in_time_order"
    HISTORY_USES_ONLY_THE_PAST = "history_uses_only_the_past"
    SHUFFLED_ANSWERS_TEACH_NOTHING = "shuffled_answers_teach_nothing"


class LeakageReport(Frozen):
    versions: Versions
    gates_passed: tuple[Gate, ...]
    shuffled_auc: float


def check_leakage(dataset: Dataset, seed: int) -> LeakageReport:
    _require_only_allowed_columns(dataset)
    _require_answers_kept_apart(dataset)
    _require_splits_in_time_order(dataset)
    _require_history_from_the_past(dataset)
    auc = shuffled_auc(dataset, seed)
    if auc >= MAX_SHUFFLED_AUC:
        raise LeakageError(f"A model trained on shuffled answers still scores AUC {auc:.3f}.")
    return LeakageReport(versions=Versions(), gates_passed=tuple(Gate), shuffled_auc=auc)


def _require_only_allowed_columns(dataset: Dataset) -> None:
    unexpected = set(dataset.observable.columns) ^ IDENTITY_COLUMNS.union(FEATURES)
    if unexpected:
        raise LeakageError(f"Unexpected or missing columns: {sorted(unexpected)}")


def _require_answers_kept_apart(dataset: Dataset) -> None:
    observable, oracle = dataset
    shared = set(observable.columns) & set(oracle.columns)
    if shared != {"order_id"}:
        raise LeakageError(f"Both files contain: {sorted(shared - {'order_id'})}")
    if not oracle["order_id"].is_unique or set(observable["order_id"]) != set(oracle["order_id"]):
        raise LeakageError("The two files do not describe the same orders.")


def _require_splits_in_time_order(dataset: Dataset) -> None:
    window = dataset.observable.groupby("split")["ordered_at"].agg(["min", "max"]).loc[list(Split)]
    if (window["min"].iloc[1:].to_numpy() <= window["max"].iloc[:-1].to_numpy()).any():
        raise LeakageError("A split starts before the previous one ends.")


def _require_history_from_the_past(dataset: Dataset) -> None:
    history = list(HISTORY_FEATURES)
    recorded = dataset.observable.set_index("order_id")[history]
    recomputed = with_prior_history(dataset.observable.drop(columns=history), dataset.oracle)
    if not recomputed.set_index("order_id")[history].equals(recorded):
        raise LeakageError("Recorded history does not match the orders that came before.")


def shuffled_auc(dataset: Dataset, seed: int) -> float:
    training, validation = dataset.only(Split.TRAIN), dataset.only(Split.VALIDATION)
    shuffled = np.random.default_rng(seed).permutation(training.oracle[Outcome.COD_RTO].to_numpy())
    model = logistic_regression(seed).fit(model_inputs(training.observable), shuffled)
    scores = model.predict_proba(model_inputs(validation.observable))[:, 1]
    return float(roc_auc_score(validation.oracle[Outcome.COD_RTO], scores))
