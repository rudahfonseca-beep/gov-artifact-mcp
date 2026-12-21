from gov_artifact_mcp.errors import GovError, OPAQUE_NOT_FOUND
from gov_artifact_mcp.seed import revoke_membership


def test_list_deals_is_membership_scoped(service):
    atlas = service.list_deals("analyst_A")
    boreal = service.list_deals("analyst_B")
    compliance = service.list_deals("compliance")
    assert [d["deal_id"] for d in atlas["deals"]] == ["deal_atlas"]
    assert [d["deal_id"] for d in boreal["deals"]] == ["deal_boreal"]
    assert compliance["deals"] == []


def test_cross_deal_get_is_opaque(service):
    created = service.create_artifact("analyst_B", "deal_boreal", "Boreal spread")
    try:
        service.get_artifact("analyst_A", created["artifact_id"])
        raise AssertionError("leitura entre deals deveria falhar")
    except GovError as exc:
        assert exc.public_message == OPAQUE_NOT_FOUND


def test_missing_artifact_matches_cross_deal_error(service):
    try:
        service.get_artifact("analyst_A", "missing-artifact")
        raise AssertionError("artefato ausente deveria falhar")
    except GovError as exc:
        assert exc.public_message == OPAQUE_NOT_FOUND


def test_create_on_foreign_deal_is_opaque(service):
    try:
        service.create_artifact("analyst_A", "deal_boreal", "Should fail")
        raise AssertionError("criação em deal alheio deveria falhar")
    except GovError as exc:
        assert exc.public_message == OPAQUE_NOT_FOUND


def test_revoked_membership_denies_next_read(service):
    created = service.create_artifact("analyst_A", "deal_atlas", "Atlas spread")
    revoke_membership(service.conn, "deal_atlas", "analyst_A", "md")
    try:
        service.get_artifact("analyst_A", created["artifact_id"])
        raise AssertionError("membership revogada deveria falhar")
    except GovError as exc:
        assert exc.public_message == OPAQUE_NOT_FOUND
    assert service.list_deals("analyst_A")["deals"] == []
