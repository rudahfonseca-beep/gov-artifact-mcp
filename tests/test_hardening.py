from gov_artifact_mcp.errors import GovError
from gov_artifact_mcp.callctx import tool_call_id


def _publish(service, created, maker="analyst_A"):
    service.compute_derived_cells(maker, created["artifact_id"], created["version_id"])
    service.publish_artifact_version(maker, created["artifact_id"], created["version_id"])
    service.publish_artifact_version("md", created["artifact_id"], created["version_id"])


def test_presence_na_is_not_zero(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    service.upsert_artifact_cells(
        "analyst_A",
        created["artifact_id"],
        created["version_id"],
        [{"row_key": "mgmt.na_item", "col_key": "FY2024", "presence": "NOT_APPLICABLE"}],
    )
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    cell = next(c for c in artifact["cells"] if c["row_key"] == "mgmt.na_item")
    assert cell["presence"] == "NOT_APPLICABLE"
    assert cell["amount"] is None


def test_null_and_missing_account_presence(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    service.upsert_artifact_cells(
        "analyst_A",
        created["artifact_id"],
        created["version_id"],
        [
            {"row_key": "mgmt.null_item", "col_key": "FY2024", "presence": "NULL"},
            {"row_key": "mgmt.missing", "col_key": "FY2024", "presence": "MISSING_ACCOUNT"},
        ],
    )
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    by_key = {c["row_key"]: c for c in artifact["cells"]}
    assert by_key["mgmt.null_item"]["presence"] == "NULL"
    assert by_key["mgmt.missing"]["amount"] is None


def test_restatement_opens_new_draft(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    _publish(service, created)
    opened = service.open_artifact_version("analyst_A", created["artifact_id"])
    assert opened["status"] == "draft"
    assert opened["parent_version_id"] == created["version_id"]
    published = service.get_artifact("analyst_A", created["artifact_id"], created["version_id"])
    assert published["status"] == "published"
    draft = service.get_artifact("analyst_A", created["artifact_id"], opened["version_id"])
    assert draft["version_num"] == 2
    assert draft["status"] == "draft"


def test_lineage_records_tool_call_id(service):
    token = tool_call_id.set("call-123")
    try:
        created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    finally:
        tool_call_id.reset(token)
    lineage = service.get_cell_lineage(
        "analyst_A", created["artifact_id"], created["version_id"], "1", "FY2024"
    )
    assert lineage["lineage"][0]["tool_call_id"] == "call-123"


def test_open_version_requires_published_parent(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    try:
        service.open_artifact_version("analyst_A", created["artifact_id"])
        raise AssertionError("pai em rascunho deveria falhar")
    except GovError as exc:
        assert exc.reason_code == "PARENT_NOT_PUBLISHED"
