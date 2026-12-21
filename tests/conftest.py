from __future__ import annotations

from pathlib import Path

import pytest

from gov_artifact_mcp.db import apply_schema, connect
from gov_artifact_mcp.seed import seed
from gov_artifact_mcp.service import GovService


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "gov.sqlite"


@pytest.fixture
def service(db_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GovService:
    monkeypatch.setenv("GOV_SECRET_DATAROOM", "atlas-boreal-dataroom-secret")
    monkeypatch.setenv("GOV_DEMO", "1")
    monkeypatch.setenv("GOV_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("GOV_MARKET_SOURCE", "fixture")
    conn = connect(db_path)
    apply_schema(conn)
    seed(conn)
    return GovService(conn)
