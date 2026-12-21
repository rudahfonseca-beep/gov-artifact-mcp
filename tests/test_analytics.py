import pytest

from gov_artifact_mcp.errors import GovError, OPAQUE_NOT_FOUND
from gov_artifact_mcp.paths import data_dir

duckdb = pytest.importorskip("duckdb")


def _publish_spread(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    service.compute_derived_cells("analyst_A", created["artifact_id"], created["version_id"])
    service.publish_artifact_version("analyst_A", created["artifact_id"], created["version_id"])
    service.publish_artifact_version("md", created["artifact_id"], created["version_id"])
    return created


def test_analytics_membership_filter(service):
    _publish_spread(service)
    result = service.query_published_analytics("analyst_A", "deal_atlas")
    assert result["deal_id"] == "deal_atlas"
    assert result["rows"]
    assert all(isinstance(row["artifact_id"], str) and row["artifact_id"] for row in result["rows"])
    assert all(isinstance(row["version_id"], str) and row["version_id"] for row in result["rows"])
    import json

    json.dumps(result)
    with pytest.raises(GovError) as exc:
        service.query_published_analytics("analyst_A", "deal_boreal")
    assert exc.value.public_message == OPAQUE_NOT_FOUND


def test_lineage_export_writes_hashed_pack(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "lineage pack")
    service.get_cell_lineage("analyst_A", created["artifact_id"], created["version_id"], "1", "FY2024")
    packs = list((data_dir() / "lineage_packs").glob("*.json"))
    assert packs
    row = service.conn.execute("SELECT pack_sha256 FROM lineage_exports").fetchone()
    assert row is not None
    assert (data_dir() / "lineage_packs" / f"{row['pack_sha256']}.json").is_file()
