from pathlib import Path

import pytest

from wrysk.pipeline import load_engine
from wrysk.workspace import NotReadyError, Workspace


@pytest.mark.parametrize("name", ["orders", "models", "frozen_policy"])
def test_a_missing_file_stops_the_start(workspace: Workspace, name: str) -> None:
    path: Path = getattr(workspace, name)
    path.unlink()

    with pytest.raises(NotReadyError, match=path.name):
        load_engine(workspace)


@pytest.mark.parametrize("name", ["policy", "orders", "models"])
def test_a_file_changed_after_the_freeze_stops_the_start(workspace: Workspace, name: str) -> None:
    path: Path = getattr(workspace, name)
    path.write_bytes(path.read_bytes() + b"\n")

    with pytest.raises(NotReadyError, match="changed after the policy was frozen"):
        load_engine(workspace)
