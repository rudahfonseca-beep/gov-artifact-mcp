import pytest

from agents.run_personas import run_agents
from gov_artifact_mcp.server import create_server

import socket
import threading
import time

import httpx2
import uvicorn


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


@pytest.mark.asyncio
async def test_persona_agents_against_live_http(tmp_path, monkeypatch):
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
    try:
        report = await run_agents(f"http://127.0.0.1:{port}/mcp")
        failed = [f"{check.name}: {check.detail}" for check in report.failed]
        assert not failed, failed
    finally:
        server.should_exit = True
        thread.join(timeout=5)
