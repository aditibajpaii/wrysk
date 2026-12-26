import json
from collections import Counter
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

import typer
import uvicorn

from wrysk.agent.audit_log import AuditLog, TamperedLogError
from wrysk.agent.records import DecisionRecord, Replay, replay
from wrysk.api.app import app as api
from wrysk.domain.policy import PolicyConfig
from wrysk.evaluation.rate_cases import evaluate_rate_cases
from wrysk.pipeline import load_engine, run_pipeline
from wrysk.workspace import NotReadyError, Workspace, read_json, write_json

app = typer.Typer(no_args_is_help=True, add_completion=False, pretty_exceptions_enable=False)


@contextmanager
def explained_errors() -> Generator[None]:
    try:
        yield
    except (NotReadyError, TamperedLogError) as error:
        typer.echo(error, err=True)
        raise typer.Exit(code=1) from error


@app.command(help="Create the data, train the models, freeze the policy and score it once.")
def pipeline() -> None:
    evaluation = run_pipeline(Workspace(Path.cwd()))
    for name, policy in evaluation.policies.items():
        typer.echo(f"{name:<15} ₹{policy.contribution_per_order:.2f} per order")


@app.command(help="Repeat the evaluation for 12 sets of rates in 5 simulated worlds each.")
def rate_cases() -> None:
    workspace = Workspace(Path.cwd())
    report = evaluate_rate_cases(read_json(workspace.policy, PolicyConfig))
    write_json(workspace.rate_cases, report)
    for name, case in report.cases.items():
        typer.echo(
            f"{name:<22} {case.improvement_per_order:+7.2f} ₹ per order against "
            f"{case.best_simple_baseline}, "
            f"ahead in {case.worlds_ahead} of {len(case.improvement_by_seed)}"
        )


@app.command(help="Check the audit log for changes and repeat every recorded decision.")
def verify() -> None:
    workspace = Workspace(Path.cwd())
    with explained_errors():
        records = list(AuditLog(workspace.audit_log))
        engine = load_engine(workspace)
    replays = Counter(
        replay(record, engine) for record in records if isinstance(record, DecisionRecord)
    )
    typer.echo(f"{len(records)} records, none changed")
    for result, count in replays.items():
        typer.echo(f"{count} decisions repeated: {result}")
    if replays[Replay.MISMATCH]:
        raise typer.Exit(code=1)


@app.command(help="Start the API and the web app on this computer.")
def serve(port: int = 8000) -> None:
    with explained_errors():
        Workspace(Path.cwd()).require_frozen()
    uvicorn.run(api, host="127.0.0.1", port=port)


@app.command(help="Write the API description that the web app's types come from.")
def openapi() -> None:
    description = json.dumps(api.openapi(), indent=2) + "\n"
    Workspace(Path.cwd()).api_description.write_text(description)
