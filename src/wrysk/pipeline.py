from wrysk.data.dataset import Split, build_dataset
from wrysk.domain.policy import PolicyConfig
from wrysk.engine import DecisionEngine
from wrysk.evaluation.freeze import choose_thresholds
from wrysk.evaluation.held_out import Evaluation, evaluate
from wrysk.evaluation.policies import average_rates
from wrysk.learning.leakage import check_leakage
from wrysk.learning.models import OutcomeModels
from wrysk.learning.training import train
from wrysk.workspace import FrozenPolicy, Workspace, read_json, write_json

RANDOM_SEED = 2026
ISO_SECONDS = "%Y-%m-%dT%H:%M:%S"


def run_pipeline(workspace: Workspace) -> Evaluation:
    config = read_json(workspace.policy, PolicyConfig)
    dataset = build_dataset(RANDOM_SEED)
    workspace.orders.parent.mkdir(parents=True, exist_ok=True)
    dataset.observable.to_csv(workspace.orders, index=False, date_format=ISO_SECONDS)
    dataset.oracle.to_csv(workspace.oracle, index=False, date_format=ISO_SECONDS)

    write_json(workspace.leakage, check_leakage(dataset, RANDOM_SEED))

    models, training_report = train(dataset, RANDOM_SEED)
    models.save(workspace.models)
    write_json(workspace.training, training_report)

    thresholds = choose_thresholds(
        models, dataset.only(Split.VALIDATION), config.merchant_economics
    )
    write_json(
        workspace.frozen_policy,
        FrozenPolicy(thresholds=thresholds, fingerprint=workspace.fingerprint()),
    )

    test = dataset.only(Split.TEST)
    averages = average_rates(dataset.only(Split.TRAIN), len(test.observable))
    evaluation = evaluate(models, averages, test, config, thresholds)
    write_json(workspace.evaluation, evaluation)
    return evaluation


def load_engine(workspace: Workspace) -> DecisionEngine:
    workspace.require_frozen()
    return DecisionEngine(
        models=OutcomeModels.load(workspace.models),
        config=read_json(workspace.policy, PolicyConfig),
    )
