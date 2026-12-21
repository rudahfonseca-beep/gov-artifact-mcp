import pytest
from fastmcp import Client

from gov_artifact_mcp.server import create_server


@pytest.mark.asyncio
async def test_inprocess_client_requires_auth_context(tmp_path, monkeypatch):
    monkeypatch.setenv("GOV_DEMO", "1")
    monkeypatch.setenv("GOV_SECRET_DATAROOM", "atlas-boreal-dataroom-secret")
    monkeypatch.setenv("GOV_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("GOV_MARKET_SOURCE", "fixture")
    mcp = create_server(tmp_path / "gov.sqlite")
    async with Client(mcp) as client:
        tools = await client.list_tools()
        names = {tool.name for tool in tools}
        assert names == {
            "list_deals",
            "create_artifact",
            "open_artifact_version",
            "upsert_artifact_cells",
            "compute_derived_cells",
            "get_artifact",
            "get_cell_lineage",
            "publish_artifact_version",
            "query_audit_log",
            "grant_deal_membership",
            "revoke_deal_membership",
            "request_wall_cross",
            "approve_wall_cross",
            "query_published_analytics",
        }
        with pytest.raises(Exception):
            await client.call_tool("list_deals", {})
