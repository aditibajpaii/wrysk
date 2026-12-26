import shutil
from pathlib import Path
from typing import NamedTuple

import pandas as pd
import pytest

from wrysk.data.dataset import Split
from wrysk.domain.orders import Order
from wrysk.domain.policy import PolicyConfig
from wrysk.engine import DecisionEngine
from wrysk.evaluation.held_out import Evaluation
from wrysk.pipeline import load_engine, run_pipeline
from wrysk.workspace import Workspace, read_json

ROOT = Path(__file__).parent.parent


class FreshRun(NamedTuple):
    workspace: Workspace
    evaluation: Evaluation


@pytest.fixture(scope="session")
def fresh_run(tmp_path_factory: pytest.TempPathFactory) -> FreshRun:
    root = tmp_path_factory.mktemp("workspace")
    workspace = Workspace(root)
    for committed in ("configs/policy.json", "results/rate_cases.json"):
        (root / committed).parent.mkdir()
        shutil.copy(ROOT / committed, root / committed)
    return FreshRun(workspace, run_pipeline(workspace))


@pytest.fixture
def workspace(fresh_run: FreshRun, tmp_path: Path) -> Workspace:
    root = fresh_run.workspace.policy.parent.parent
    return Workspace(shutil.copytree(root, tmp_path / "copy"))


@pytest.fixture(scope="session")
def engine(fresh_run: FreshRun) -> DecisionEngine:
    return load_engine(fresh_run.workspace)


@pytest.fixture(scope="session")
def orders(fresh_run: FreshRun) -> list[Order]:
    rows = pd.read_csv(fresh_run.workspace.orders)
    held_out = rows[rows["split"] == Split.TEST].head(300)
    return [Order.model_validate(row) for row in held_out.to_dict("records")]


@pytest.fixture(scope="session")
def config() -> PolicyConfig:
    return read_json(Workspace(ROOT).policy, PolicyConfig)
