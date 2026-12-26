from collections.abc import Callable

import pytest

from wrysk.data.dataset import Dataset, SplitSizes, build_dataset
from wrysk.learning.leakage import LeakageError, check_leakage


@pytest.fixture(scope="module")
def dataset() -> Dataset:
    return build_dataset(seed=7, sizes=SplitSizes(train=2_600, calibration=400, validation=400))


def _with_answer_column(dataset: Dataset) -> Dataset:
    return dataset._replace(observable=dataset.observable.assign(cod_rto=dataset.oracle["cod_rto"]))


def _with_shared_column(dataset: Dataset) -> Dataset:
    return dataset._replace(
        oracle=dataset.oracle.assign(order_value=dataset.observable["order_value"])
    )


def _with_an_answer_missing(dataset: Dataset) -> Dataset:
    return dataset._replace(oracle=dataset.oracle.iloc[1:])


def _with_shuffled_splits(dataset: Dataset) -> Dataset:
    splits = dataset.observable["split"].to_numpy()[::-1]
    return dataset._replace(observable=dataset.observable.assign(split=splits))


def _with_history_from_the_future(dataset: Dataset) -> Dataset:
    totals = dataset.oracle.groupby(dataset.observable["pincode"])["logged_rto"].transform("mean")
    return dataset._replace(observable=dataset.observable.assign(pincode_prior_rto_rate=totals))


def test_clean_data_passes(dataset: Dataset) -> None:
    assert check_leakage(dataset, seed=2026).shuffled_auc < 0.60


@pytest.mark.parametrize(
    ("leak", "message"),
    [
        (_with_answer_column, "Unexpected or missing columns"),
        (_with_shared_column, "Both files contain"),
        (_with_an_answer_missing, "do not describe the same orders"),
        (_with_shuffled_splits, "starts before the previous one ends"),
        (_with_history_from_the_future, "does not match the orders that came before"),
    ],
)
def test_planted_leaks_are_caught(
    dataset: Dataset, leak: Callable[[Dataset], Dataset], message: str
) -> None:
    with pytest.raises(LeakageError, match=message):
        check_leakage(leak(dataset), seed=2026)
