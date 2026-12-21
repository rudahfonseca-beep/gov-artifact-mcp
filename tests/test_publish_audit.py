import sqlite3

import pytest

from gov_artifact_mcp.errors import GovError


def _ready(service, principal="analyst_A", deal="deal_atlas"):
    created = service.create_artifact(principal, deal, "spread")
    service.compute_derived_cells(principal, created["artifact_id"], created["version_id"])
    return created


def test_four_eyes_publish(service):
    created = _ready(service)
    submitted = service.publish_artifact_version(
        "analyst_A", created["artifact_id"], created["version_id"]
    )
    assert submitted["status"] == "pending_review"
    with pytest.raises(GovError) as exc:
        service.publish_artifact_version("analyst_A", created["artifact_id"], created["version_id"])
    assert exc.value.reason_code == "PUBLISH_REQUIRES_CHECKER"
    published = service.publish_artifact_version("md", created["artifact_id"], created["version_id"])
    assert published["status"] == "published"
    with pytest.raises(sqlite3.DatabaseError):
        service.conn.execute(
            "UPDATE artifact_cells SET amount_text = '1.00' WHERE version_id = ?",
            (created["version_id"],),
        )


def test_md_cannot_approve_own_submit(service):
    created = _ready(service, principal="md", deal="deal_atlas")
    service.publish_artifact_version("md", created["artifact_id"], created["version_id"])
    with pytest.raises(GovError) as exc:
        service.publish_artifact_version("md", created["artifact_id"], created["version_id"])
    assert exc.value.reason_code == "FOUR_EYES_REQUIRED"


def test_audit_chain_and_immutability(service):
    created = _ready(service)
    service.publish_artifact_version("analyst_A", created["artifact_id"], created["version_id"])
    md_log = service.query_audit_log("md", deal_id="deal_atlas")
    assert md_log["chain_ok"] is True
    assert md_log["events"]
    with pytest.raises(sqlite3.DatabaseError):
        service.conn.execute("UPDATE audit_events SET decision = 'deny'")
    with pytest.raises(sqlite3.DatabaseError):
        service.conn.execute("DELETE FROM audit_events")


def test_compliance_projection_hides_mnpi(service):
    service.create_artifact("analyst_A", "deal_atlas", "Secret Atlas Title")
    log = service.query_audit_log("compliance")
    blob = str(log)
    assert log["projection"] == "compliance_metadata"
    assert "deal_atlas" not in blob
    assert "analyst_A" not in blob
    assert "Secret Atlas Title" not in blob
    assert "Atlas" not in blob
    for event in log["events"]:
        assert "principal_ref" in event
        assert "deal_id" not in event
        assert "codename" not in event


def test_analyst_cannot_query_audit(service):
    with pytest.raises(GovError) as exc:
        service.query_audit_log("analyst_A")
    assert exc.value.reason_code == "AUDIT_FORBIDDEN"
