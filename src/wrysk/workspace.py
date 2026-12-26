from pathlib import Path

from pydantic import BaseModel

from wrysk.canonical import sha256
from wrysk.evaluation.freeze import Thresholds
from wrysk.schema import Frozen
from wrysk.versions import Versions


class NotReadyError(RuntimeError):
    pass


class Fingerprint(Frozen):
    versions: Versions
    policy: str
    orders: str
    models: str


class FrozenPolicy(Frozen):
    thresholds: Thresholds
    fingerprint: Fingerprint


class Workspace:
    def __init__(self, root: Path) -> None:
        self.policy = root / "configs" / "policy.json"
        artifacts = root / "artifacts"
        self.orders = artifacts / "orders.csv"
        self.oracle = artifacts / "oracle.csv"
        self.models = artifacts / "models.skops"
        self.frozen_policy = artifacts / "frozen_policy.json"
        self.audit_log = artifacts / "audit.db"
        results = root / "results"
        self.leakage = results / "leakage.json"
        self.training = results / "training.json"
        self.evaluation = results / "evaluation.json"
        self.rate_cases = results / "rate_cases.json"
        self.api_description = root / "web" / "openapi.json"

    def fingerprint(self) -> Fingerprint:
        return Fingerprint(
            versions=Versions(),
            policy=sha256(self.policy.read_bytes()),
            orders=sha256(self.orders.read_bytes()),
            models=sha256(self.models.read_bytes()),
        )

    def require_frozen(self) -> None:
        missing = [
            path.name
            for path in (self.orders, self.models, self.frozen_policy)
            if not path.exists()
        ]
        if missing:
            raise NotReadyError(f"Missing {', '.join(missing)}. Run `wrysk pipeline` first.")
        if read_json(self.frozen_policy, FrozenPolicy).fingerprint != self.fingerprint():
            raise NotReadyError(
                "The code, policy, orders or models changed after the policy was frozen. "
                "Run `wrysk pipeline` again."
            )


def read_json[Content: BaseModel](path: Path, content_type: type[Content]) -> Content:
    return content_type.model_validate_json(path.read_bytes())


def write_json(path: Path, content: BaseModel) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.model_dump_json(indent=2) + "\n", encoding="utf-8")
