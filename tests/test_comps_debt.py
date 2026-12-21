from decimal import Decimal

import pytest

from gov_artifact_mcp.errors import GovError, OPAQUE_NOT_FOUND
from gov_artifact_mcp.money import parse_amount


def test_trading_comps_decimal_multiples(service):
    created = service.create_artifact(
        "analyst_A", "deal_atlas", "Atlas comps", artifact_type="trading_comps"
    )
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    cells = {c["row_key"]: c for c in artifact["cells"]}
    ev = parse_amount(cells["peer.ATLS3.enterprise_value"]["amount"])
    ebitda = parse_amount(cells["peer.ATLS3.ebitda"]["amount"])
    multiple = parse_amount(cells["peer.ATLS3.ev_ebitda"]["amount"])
    assert multiple == ev / ebitda
    lineage = service.get_cell_lineage(
        "analyst_A",
        created["artifact_id"],
        created["version_id"],
        "peer.ATLS3.ev_ebitda",
        artifact["cells"][0]["col_key"],
    )
    assert lineage["lineage"][0]["source_kind"] == "price_snapshot"


def test_cross_deal_comps_opaque(service):
    created = service.create_artifact(
        "analyst_B", "deal_boreal", "Boreal comps", artifact_type="trading_comps"
    )
    with pytest.raises(GovError) as exc:
        service.get_artifact("analyst_A", created["artifact_id"])
    assert exc.value.public_message == OPAQUE_NOT_FOUND


def test_float_price_rejected():
    with pytest.raises(ValueError):
        parse_amount(10.5)


def test_missing_price_snapshot_fails_closed(service, monkeypatch, tmp_path):
    missing = tmp_path / "empty_prices.json"
    missing.write_text('{"as_of_date":"2024-12-31","tickers":{}}', encoding="utf-8")
    monkeypatch.setenv("GOV_PRICE_SNAPSHOT", str(missing))
    with pytest.raises(GovError) as exc:
        service.create_artifact("analyst_A", "deal_atlas", "comps", artifact_type="trading_comps")
    assert exc.value.reason_code == "PRICE_SNAPSHOT_MISSING"


def test_debt_maturity_indexer_pin(service):
    created = service.create_artifact(
        "analyst_A", "deal_atlas", "Atlas debt", artifact_type="debt_maturity"
    )
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    cells = {c["row_key"]: c for c in artifact["cells"]}
    principal = parse_amount(cells["inst.atlas_cdb_cdi.principal"]["amount"])
    indexed = parse_amount(cells["inst.atlas_cdb_cdi.indexed"]["amount"])
    rate = parse_amount(cells["inst.atlas_cdb_cdi.rate"]["amount"])
    assert indexed == principal * (Decimal("1") + rate + Decimal("0.015"))
    lineage = service.get_cell_lineage(
        "analyst_A",
        created["artifact_id"],
        created["version_id"],
        "inst.atlas_cdb_cdi.indexed",
        cells["inst.atlas_cdb_cdi.indexed"]["col_key"],
    )
    assert lineage["lineage"][0]["source_kind"] == "indexer_series"


def test_cross_deal_debt_opaque(service):
    created = service.create_artifact(
        "analyst_B", "deal_boreal", "Boreal debt", artifact_type="debt_maturity"
    )
    with pytest.raises(GovError) as exc:
        service.get_artifact("analyst_A", created["artifact_id"])
    assert exc.value.public_message == OPAQUE_NOT_FOUND


def test_comps_lineage_includes_spread_cells(service):
    spread = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    created = service.create_artifact(
        "analyst_A", "deal_atlas", "Atlas comps", artifact_type="trading_comps"
    )
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    lineage = service.get_cell_lineage(
        "analyst_A",
        created["artifact_id"],
        created["version_id"],
        "peer.ATLS3.ev_ebitda",
        artifact["cells"][0]["col_key"],
    )
    kinds = {edge["source_kind"] for edge in lineage["lineage"]}
    assert "price_snapshot" in kinds
    assert "spread_cell" in kinds
    spread_art = service.get_artifact("analyst_A", spread["artifact_id"])
    ebit = next(c["amount"] for c in spread_art["cells"] if c["row_key"] == "3.05")
    comps_ebitda = next(c["amount"] for c in artifact["cells"] if c["row_key"] == "peer.ATLS3.ebitda")
    assert comps_ebitda == ebit


def test_debt_maturity_ladder(service):
    created = service.create_artifact(
        "analyst_A", "deal_atlas", "Atlas debt", artifact_type="debt_maturity"
    )
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    cells = {c["row_key"]: c for c in artifact["cells"]}
    assert "ladder.2026.outstanding" in cells
    principal = parse_amount(cells["inst.atlas_cdb_cdi.principal"]["amount"])
    assert parse_amount(cells["ladder.2026.outstanding"]["amount"]) == principal


def test_missing_indexer_snapshot_fails_closed(service, monkeypatch, tmp_path):
    missing = tmp_path / "empty_sgs.json"
    missing.write_text('{"as_of_date":"2024-12-31","series":{}}', encoding="utf-8")
    monkeypatch.setenv("GOV_SGS_SNAPSHOT", str(missing))
    service.indexers = __import__(
        "gov_artifact_mcp.market", fromlist=["SnapshotIndexerSource"]
    ).SnapshotIndexerSource(live=False)
    with pytest.raises(GovError) as exc:
        service.create_artifact("analyst_A", "deal_atlas", "debt", artifact_type="debt_maturity")
    assert exc.value.reason_code == "INDEXER_SNAPSHOT_MISSING"


def test_comps_publish_four_eyes(service):
    created = service.create_artifact(
        "analyst_A", "deal_atlas", "Atlas comps", artifact_type="trading_comps"
    )
    submitted = service.publish_artifact_version(
        "analyst_A", created["artifact_id"], created["version_id"]
    )
    assert submitted["status"] == "pending_review"
    published = service.publish_artifact_version("md", created["artifact_id"], created["version_id"])
    assert published["status"] == "published"
