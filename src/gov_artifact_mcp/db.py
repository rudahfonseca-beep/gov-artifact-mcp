from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from gov_artifact_mcp.paths import migrations_dir, schema_path

LATEST_SCHEMA = 5
_MIGRATIONS = {
    2: "002_artifact_types.sql",
    3: "003_debt_maturity.sql",
    4: "004_wall_cross.sql",
    5: "005_snapshots_lineage.sql",
}


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def connect(path: str | Path) -> sqlite3.Connection:
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # FastMCP roda tools síncronas numa worker thread; o acesso é serializado por GovService.lock.
    conn = sqlite3.connect(db_path, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def apply_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
        """
    )
    row = conn.execute("SELECT MAX(version) AS version FROM schema_migrations").fetchone()
    current = int(row["version"] or 0)
    if current == 0:
        conn.executescript(schema_path().read_text(encoding="utf-8"))
        now = utcnow()
        for version in range(1, LATEST_SCHEMA + 1):
            conn.execute(
                "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, now),
            )
        return
    for version in range(current + 1, LATEST_SCHEMA + 1):
        sql = (migrations_dir() / _MIGRATIONS[version]).read_text(encoding="utf-8")
        conn.executescript(sql)
        conn.execute(
            "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
            (version, utcnow()),
        )
