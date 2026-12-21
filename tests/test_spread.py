from decimal import Decimal

import pytest

from gov_artifact_mcp.errors import GovError
from gov_artifact_mcp.money import parse_amount


def test_create_spread_scales_mil_and_balances(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread", consol="CON")
    artifact = service.get_artifact("analyst_A", created["artifact_id"], created["version_id"])
    cells = {(c["row_key"], c["col_key"]): c for c in artifact["cells"]}
    assert cells[("1", "FY2024")]["amount"] == "100000000.00"
    assert artifact["filing_pin"]["escala_moeda"] == "MIL"
    assert artifact["filing_pin"]["versao"] == 1
    assert artifact["balance_check"]["ok"] is True
    lineage = service.get_cell_lineage(
        "analyst_A", created["artifact_id"], created["version_id"], "1", "FY2024"
    )
    assert lineage["lineage"][0]["source_kind"] == "cvm_filing"
    assert "atlas-boreal-dataroom-secret" not in str(artifact)


def test_ind_and_con_are_distinct(service):
    con = service.create_artifact("analyst_A", "deal_atlas", "CON", consol="CON")
    ind = service.create_artifact("analyst_A", "deal_atlas", "IND", consol="IND")
    con_art = service.get_artifact("analyst_A", con["artifact_id"])
    ind_art = service.get_artifact("analyst_A", ind["artifact_id"])
    con_assets = next(c["amount"] for c in con_art["cells"] if c["row_key"] == "1")
    ind_assets = next(c["amount"] for c in ind_art["cells"] if c["row_key"] == "1")
    assert con_assets != ind_assets


def test_float_amount_rejected():
    with pytest.raises(ValueError):
        parse_amount(1.23)


def test_derived_margin_and_stale(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    computed = service.compute_derived_cells(
        "analyst_A", created["artifact_id"], created["version_id"]
    )
    margin = next(item for item in computed["computed"] if item["row_key"] == "derived.ebit_margin")
    assert Decimal(margin["amount"]) == Decimal("16000000") / Decimal("80000000")
    service.upsert_artifact_cells(
        "analyst_A",
        created["artifact_id"],
        created["version_id"],
        [{"row_key": "3.05", "col_key": "FY2024", "amount": "15000000.00"}],
    )
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    stale = next(c for c in artifact["cells"] if c["row_key"] == "derived.ebit_margin")
    assert stale["is_stale"] is True
    with pytest.raises(GovError) as exc:
        service.publish_artifact_version("analyst_A", created["artifact_id"], created["version_id"])
    assert exc.value.reason_code == "STALE_CELLS"
