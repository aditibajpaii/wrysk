import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

from wrysk.agent.records import AUDIT_RECORD, AuditRecord
from wrysk.canonical import sha256

GENESIS = "0" * 64
SCHEMA = """
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY,
    record TEXT NOT NULL,
    seal TEXT NOT NULL
) STRICT
"""


class TamperedLogError(ValueError):
    pass


class AuditLog:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._open() as database:
            database.execute(SCHEMA)

    def append(self, record: AuditRecord) -> None:
        content = record.model_dump_json()
        with self._open() as database:
            database.execute("BEGIN IMMEDIATE")
            last = database.execute("SELECT seal FROM audit ORDER BY id DESC LIMIT 1").fetchone()
            seal = _seal(last[0] if last else GENESIS, content)
            database.execute("INSERT INTO audit (record, seal) VALUES (?, ?)", (content, seal))
            database.execute("COMMIT")

    def __iter__(self) -> Iterator[AuditRecord]:
        previous = GENESIS
        with self._open() as database:
            for number, content, seal in database.execute(
                "SELECT id, record, seal FROM audit ORDER BY id"
            ):
                if seal != _seal(previous, content):
                    raise TamperedLogError(f"Audit record {number} was changed.")
                previous = seal
                yield AUDIT_RECORD.validate_json(content)

    def _open(self) -> closing[sqlite3.Connection]:
        return closing(sqlite3.connect(self._path, autocommit=True))


def _seal(previous: str, content: str) -> str:
    return sha256(f"{previous}{content}".encode())
