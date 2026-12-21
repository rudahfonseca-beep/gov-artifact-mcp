from __future__ import annotations

import hashlib
from pathlib import Path

from gov_artifact_mcp.db import utcnow
from gov_artifact_mcp.paths import data_dir


ALLOWED_HOSTS = {
    "dados.cvm.gov.br",
    "api.bcb.gov.br",
}

KIND_DIRS = {
    "cvm": "cvm_snapshots",
    "prices": "price_snapshots",
    "sgs": "sgs_snapshots",
}


def snapshot_root(kind: str | None = None) -> Path:
    if kind is None:
        path = data_dir() / "snapshots"
    else:
        path = data_dir() / KIND_DIRS.get(kind, f"{kind}_snapshots")
    path.mkdir(parents=True, exist_ok=True)
    return path


def store_bytes(kind: str, payload: bytes, suffix: str) -> tuple[str, Path]:
    digest = hashlib.sha256(payload).hexdigest()
    folder = snapshot_root(kind)
    path = folder / f"{digest}{suffix}"
    if not path.exists():
        path.write_bytes(payload)
    return digest, path


def record_snapshot(conn, kind: str, digest: str, path: Path) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO snapshot_objects (sha256, kind, relpath, fetched_at)
        VALUES (?, ?, ?, ?)
        """,
        (digest, kind, str(path), utcnow()),
    )


def assert_allowed_url(url: str) -> None:
    from urllib.parse import urlparse

    host = urlparse(url).hostname or ""
    if host not in ALLOWED_HOSTS:
        raise RuntimeError(f"host fora da allowlist: {host}")
