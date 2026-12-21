from __future__ import annotations

import socket
import threading
import time

import httpx2
import pytest
import uvicorn
from fastmcp import Client

from gov_artifact_mcp.server import create_server


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


@pytest.fixture
def http_server(tmp_path, monkeypatch):
    monkeypatch.setenv("GOV_DEMO", "1")
    monkeypatch.setenv("GOV_SECRET_DATAROOM", "atlas-boreal-dataroom-secret")
    monkeypatch.setenv("GOV_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("GOV_MARKET_SOURCE", "fixture")
    mcp = create_server(tmp_path / "gov.sqlite")
    app = mcp.http_app(host_origin_protection=True, stateless_http=True)
    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            httpx2.get(f"http://127.0.0.1:{port}/mcp", timeout=0.2)
            break
        except httpx2.HTTPError:
            time.sleep(0.05)
    else:
        raise RuntimeError("server did not start")
    yield port
    server.should_exit = True
    thread.join(timeout=5)


@pytest.mark.asyncio
async def test_missing_token_is_rejected(http_server):
    with pytest.raises(Exception):
        async with Client(f"http://127.0.0.1:{http_server}/mcp") as client:
            await client.call_tool("list_deals", {})


@pytest.mark.asyncio
async def test_analyst_token_lists_only_atlas(http_server):
    async with Client(
        f"http://127.0.0.1:{http_server}/mcp",
        auth="demo-analyst-a-token",
    ) as client:
        result = await client.call_tool("list_deals", {})
        deals = result.data["deals"]
        assert [deal["deal_id"] for deal in deals] == ["deal_atlas"]


def test_rebinding_host_is_rejected(http_server):
    response = httpx2.post(
        f"http://127.0.0.1:{http_server}/mcp",
        headers={
            "Host": "evil.example",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        timeout=2,
    )
    assert response.status_code in {400, 401, 421}


def _demo_auth_header() -> str:
    from agents.run_personas import TOKENS

    return "Bearer " + TOKENS["analyst_A"]


def _modern_headers(method: str, name: str | None = None) -> dict[str, str]:
    headers = {
        "Authorization": _demo_auth_header(),
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2026-07-28",
        "Mcp-Method": method,
    }
    if name:
        headers["Mcp-Name"] = name
    return headers


def test_header_method_mismatch_fails_closed(http_server):
    response = httpx2.post(
        f"http://127.0.0.1:{http_server}/mcp",
        headers=_modern_headers("tools/list"),
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "list_deals",
                "arguments": {},
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
            },
        },
        timeout=5,
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == -32020


def test_server_discover_is_private(http_server):
    response = httpx2.post(
        f"http://127.0.0.1:{http_server}/mcp",
        headers=_modern_headers("server/discover"),
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "server/discover",
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientCapabilities": {},
                }
            },
        },
        timeout=5,
    )
    assert response.status_code == 200
    result = (response.json() or {}).get("result") or {}
    scope = result.get("cacheScope") or result.get("cache_scope")
    assert scope == "private"


def test_tools_list_cache_scope_is_private(http_server):
    response = httpx2.post(
        f"http://127.0.0.1:{http_server}/mcp",
        headers=_modern_headers("tools/list"),
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/list",
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientCapabilities": {},
                }
            },
        },
        timeout=5,
    )
    assert response.status_code == 200
    result = (response.json() or {}).get("result") or {}
    scope = result.get("cacheScope") or result.get("cache_scope")
    assert scope == "private"


def test_legacy_initialize_still_works(http_server):
    init = httpx2.post(
        f"http://127.0.0.1:{http_server}/mcp",
        headers={
            "Authorization": _demo_auth_header(),
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "pytest", "version": "0"},
            },
        },
        timeout=5,
    )
    assert init.status_code in {200, 202}
