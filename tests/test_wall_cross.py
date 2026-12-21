from gov_artifact_mcp.errors import GovError, OPAQUE_NOT_FOUND


def test_wall_cross_grant_and_expiry(service):
    created = service.create_artifact("analyst_B", "deal_boreal", "Boreal spread")
    try:
        service.get_artifact("analyst_A", created["artifact_id"])
        raise AssertionError("expected opaque miss")
    except GovError as exc:
        assert exc.public_message == OPAQUE_NOT_FOUND
    ticket = service.request_wall_cross("analyst_A", "deal_boreal", hours=8)
    try:
        service.approve_wall_cross("analyst_A", ticket["ticket_id"])
        raise AssertionError("quem pediu não pode aprovar")
    except GovError as exc:
        assert exc.reason_code in {"FOUR_EYES_REQUIRED"} or exc.public_message == OPAQUE_NOT_FOUND
    approved = service.approve_wall_cross("md", ticket["ticket_id"])
    assert approved["status"] == "approved"
    artifact = service.get_artifact("analyst_A", created["artifact_id"])
    assert artifact["deal_id"] == "deal_boreal"
    service.conn.execute(
        "UPDATE deal_memberships SET valid_to = '2000-01-01T00:00:00+00:00' WHERE principal_id = ? AND deal_id = ?",
        ("analyst_A", "deal_boreal"),
    )
    try:
        service.get_artifact("analyst_A", created["artifact_id"])
        raise AssertionError("wall-cross expirado deveria negar")
    except GovError as exc:
        assert exc.public_message == OPAQUE_NOT_FOUND


def test_md_grant_revoke(service):
    service.grant_deal_membership("md", "deal_atlas", "analyst_B", "viewer")
    listed = service.list_deals("analyst_B")
    assert {d["deal_id"] for d in listed["deals"]} == {"deal_atlas", "deal_boreal"}
    service.revoke_deal_membership("md", "deal_atlas", "analyst_B")
    listed = service.list_deals("analyst_B")
    assert [d["deal_id"] for d in listed["deals"]] == ["deal_boreal"]


def test_compliance_still_hides_wall_cross_detail(service):
    ticket = service.request_wall_cross("analyst_A", "deal_boreal")
    service.approve_wall_cross("md", ticket["ticket_id"])
    log = service.query_audit_log("compliance")
    blob = str(log)
    assert "deal_boreal" not in blob
    assert "analyst_A" not in blob
    assert "Boreal" not in blob
