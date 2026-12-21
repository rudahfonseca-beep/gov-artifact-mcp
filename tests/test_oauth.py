import socket
import threading
import time

import httpx2
import pytest
import uvicorn
from fastmcp import Client
from fastmcp.server.auth.providers.jwt import RSAKeyPair

from gov_artifact_mcp.server import create_server

ISSUER = "https://idp.example"
AUDIENCE = "gov-artifact-mcp"


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


@pytest.fixture
def rsa_pair():
    return RSAKeyPair.generate()


@pytest.fixture
def oauth_http(tmp_path, monkeypatch, rsa_pair):
    monkeypatch.setenv("GOV_DEMO", "0")
    monkeypatch.setenv("GOV_SECRET_DATAROOM", "atlas-boreal-dataroom-secret")
    monkeypatch.setenv("GOV_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("GOV_OIDC_PUBLIC_KEY", rsa_pair.public_key)
    monkeypatch.setenv("GOV_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("GOV_OIDC_AUDIENCE", AUDIENCE)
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
    yield port, mcp, rsa_pair
    server.should_exit = True
    thread.join(timeout=5)


@pytest.mark.asyncio
async def test_jwt_auth_and_chinese_wall(oauth_http):
    port, mcp, rsa_pair = oauth_http
    token = rsa_pair.create_token(
        subject="analyst_A",
        issuer=ISSUER,
        audience=AUDIENCE,
        scopes=["gov:use"],
    )
    created = mcp._gov_service.create_artifact("analyst_B", "deal_boreal", "Boreal spread")
    async with Client(f"http://127.0.0.1:{port}/mcp", auth=token) as client:
        listed = await client.call_tool("list_deals", {})
        assert [d["deal_id"] for d in listed.data["deals"]] == ["deal_atlas"]
        with pytest.raises(Exception) as exc:
            await client.call_tool("get_artifact", {"artifact_id": created["artifact_id"]})
        assert "ARTIFACT_OR_DEAL_NOT_FOUND" in str(exc.value)


@pytest.mark.asyncio
async def test_invalid_jwt_rejected(oauth_http):
    port, _mcp, _rsa = oauth_http
    with pytest.raises(Exception):
        async with Client(f"http://127.0.0.1:{port}/mcp", auth="not-a-jwt") as client:
            await client.call_tool("list_deals", {})


@pytest.mark.asyncio
async def test_unknown_jwt_principal_fails_closed(oauth_http):
    port, _mcp, rsa_pair = oauth_http
    token = rsa_pair.create_token(
        subject="stranger",
        issuer=ISSUER,
        audience=AUDIENCE,
        scopes=["gov:use"],
    )
    async with Client(f"http://127.0.0.1:{port}/mcp", auth=token) as client:
        with pytest.raises(Exception) as exc:
            await client.call_tool("list_deals", {})
        assert "UNAUTHENTICATED" in str(exc.value)


@pytest.mark.asyncio
async def test_disabled_jwt_principal_fails_closed(oauth_http):
    port, mcp, rsa_pair = oauth_http
    mcp._gov_service.conn.execute(
        "UPDATE principals SET disabled_at = '2026-01-01T00:00:00+00:00' WHERE principal_id = ?",
        ("analyst_A",),
    )
    token = rsa_pair.create_token(
        subject="analyst_A",
        issuer=ISSUER,
        audience=AUDIENCE,
        scopes=["gov:use"],
    )
    async with Client(f"http://127.0.0.1:{port}/mcp", auth=token) as client:
        with pytest.raises(Exception) as exc:
            await client.call_tool("list_deals", {})
        assert "UNAUTHENTICATED" in str(exc.value)
