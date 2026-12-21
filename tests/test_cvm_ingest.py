import zipfile

from gov_artifact_mcp.cvm import CvmMarketData
from gov_artifact_mcp.paths import data_dir, fixture_dir


def test_snapshot_spread_scales_and_splits_consol(tmp_path, monkeypatch):
    monkeypatch.setenv("GOV_DATA_DIR", str(tmp_path / "data"))
    market = CvmMarketData(live=False, zip_path=fixture_dir() / "cvm_dfp_mini.zip")
    con = market.load_spread("atlas", "CON", "11222333000181")
    ind = market.load_spread("atlas", "IND", "11222333000181")
    con_assets = next(a["amount_brl"] for a in con["accounts"] if a["cd_conta"] == "1")
    ind_assets = next(a["amount_brl"] for a in ind["accounts"] if a["cd_conta"] == "1")
    assert str(con_assets) == "100000000"
    assert con_assets != ind_assets
    assert con["escala_moeda"] == "MIL"
    assert con["versao"] == 1
    assert con["source_sha256"]
    stored = data_dir() / "cvm_snapshots" / f"{con['source_sha256']}.zip"
    assert stored.is_file()


def test_service_snapshot_source(service, monkeypatch):
    monkeypatch.setenv("GOV_MARKET_SOURCE", "snapshot")
    monkeypatch.setenv("GOV_CVM_SNAPSHOT", str(fixture_dir() / "cvm_dfp_mini.zip"))
    service.market = CvmMarketData(live=False)
    created = service.create_artifact("analyst_A", "deal_atlas", "snapshot spread")
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    assert artifact["filing_pin"]["source_sha256"]
    assert artifact["balance_check"]["ok"] is True


def test_restatement_does_not_mutate_published(service, tmp_path, monkeypatch):
    src = fixture_dir() / "cvm_dfp_mini.zip"
    bumped = tmp_path / "restated.zip"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(bumped, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.endswith(".csv"):
                text = data.decode("latin-1").replace("2024-12-31;1;", "2024-12-31;2;")
                data = text.encode("latin-1")
            zout.writestr(info, data)
    monkeypatch.setenv("GOV_CVM_SNAPSHOT", str(src))
    service.market = CvmMarketData(live=False, zip_path=src)
    created = service.create_artifact("analyst_A", "deal_atlas", "v1")
    service.compute_derived_cells("analyst_A", created["artifact_id"], created["version_id"])
    service.publish_artifact_version("analyst_A", created["artifact_id"], created["version_id"])
    service.publish_artifact_version("md", created["artifact_id"], created["version_id"])
    service.market = CvmMarketData(live=False, zip_path=bumped)
    opened = service.open_artifact_version("analyst_A", created["artifact_id"])
    published = service.get_artifact("analyst_A", created["artifact_id"], created["version_id"])
    draft = service.get_artifact("analyst_A", created["artifact_id"], opened["version_id"])
    assert published["filing_pin"]["versao"] == 1
    assert published["status"] == "published"
    assert draft["status"] == "draft"
    assert draft["filing_pin"]["versao"] == 2
