from decimal import Decimal
from pathlib import Path

from gov_artifact_mcp.market import SnapshotIndexerSource
from gov_artifact_mcp.paths import fixture_dir
from gov_artifact_mcp.sgs import parse_sgs_payload


def test_recorded_sgs_percent_becomes_decimal_rate():
    raw = (fixture_dir() / "sgs_cdi_last.json").read_bytes()
    parsed = parse_sgs_payload(raw, "CDI")
    assert parsed["valor"] == Decimal("0.1215")
    assert parsed["as_of_date"] == "2024-12-31"
    assert parsed["series_code"] == "12"


def test_fixture_indexer_snapshot_hashes(tmp_path, monkeypatch):
    monkeypatch.setenv("GOV_DATA_DIR", str(tmp_path / "data"))
    pin = SnapshotIndexerSource(live=False).load("CDI")
    assert pin["valor"] == Decimal("0.1215")
    stored = list((tmp_path / "data" / "sgs_snapshots").glob("*.json"))
    assert stored
    assert stored[0].stem == pin["source_sha256"]


def test_operator_sgs_snapshot_path(tmp_path, monkeypatch):
    src = tmp_path / "sgs.json"
    src.write_bytes((fixture_dir() / "sgs_indexers.json").read_bytes())
    monkeypatch.setenv("GOV_SGS_SNAPSHOT", str(src))
    monkeypatch.setenv("GOV_DATA_DIR", str(tmp_path / "data"))
    pin = SnapshotIndexerSource(live=False).load("IPCA")
    assert pin["series_code"] == "433"
    assert Path(tmp_path / "data" / "sgs_snapshots" / f"{pin['source_sha256']}.json").is_file()
