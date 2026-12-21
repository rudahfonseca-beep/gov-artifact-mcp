from __future__ import annotations

import json
import os
import socket
import threading
import time
from pathlib import Path
from typing import Any

import httpx2
import uvicorn
from fastmcp import Client

from agents.run_personas import TOKENS
from agents.tester.catalog import agent_by_id, load_generation
from agents.tester.record import utcnow, write_generation_log
from gov_artifact_mcp.server import create_server


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def _payload(result: Any) -> Any:
    data = getattr(result, "data", result)
    if isinstance(data, str):
        try:
            return json.loads(data)
        except json.JSONDecodeError:
            return data
    return data


def _error_text(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


def resolve(value: Any, saved: dict[str, Any]) -> Any:
    if isinstance(value, str) and value.startswith("$"):
        current: Any = saved
        for part in value[1:].split("."):
            current = current[part]
        return current
    if isinstance(value, dict):
        return {key: resolve(item, saved) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve(item, saved) for item in value]
    return value


def _contains(blob: str, needle: str) -> bool:
    return needle in blob


class LoopbackServer:
    def __init__(self, workdir: Path):
        self.workdir = workdir
        self.db_path = workdir / "gov.sqlite"
        self.port = _free_port()
        self.url = f"http://127.0.0.1:{self.port}/mcp"
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self.mcp = None

    def start(self) -> None:
        os.environ["GOV_DEMO"] = "1"
        os.environ.setdefault("GOV_SECRET_DATAROOM", "local-dataroom-secret")
        os.environ["GOV_DATA_DIR"] = str(self.workdir / "data")
        os.environ["GOV_MARKET_SOURCE"] = "fixture"
        self.mcp = create_server(self.db_path)
        app = self.mcp.http_app(host_origin_protection=True, stateless_http=True)
        config = uvicorn.Config(app, host="127.0.0.1", port=self.port, log_level="error")
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, daemon=True)
        self._thread.start()
        deadline = time.time() + 10
        while time.time() < deadline:
            try:
                httpx2.get(self.url, timeout=0.2)
                return
            except httpx2.HTTPError:
                time.sleep(0.05)
        raise RuntimeError("servidor de testadores não subiu")

    def stop(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=5)


async def _call(url: str, persona: str | None, tool: str, arguments: dict) -> Any:
    auth = None if persona in {None, "", "anonymous"} else TOKENS[persona]
    async with Client(url, auth=auth) as client:
        result = await client.call_tool(tool, arguments)
        if getattr(result, "is_error", False):
            raise RuntimeError(str(result))
        return _payload(result)


def _header_mismatch(url: str) -> dict:
    token = TOKENS["analyst_A"]
    response = httpx2.post(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2026-07-28",
            "Mcp-Method": "tools/list",
        },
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
    body = response.json()
    return {"status_code": response.status_code, "error_code": (body.get("error") or {}).get("code")}


def _expire_wall_cross(db_path: Path, principal_id: str, deal_id: str) -> None:
    import sqlite3

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "UPDATE deal_memberships SET valid_to = '2000-01-01T00:00:00+00:00' WHERE principal_id = ? AND deal_id = ?",
            (principal_id, deal_id),
        )
        conn.commit()
    finally:
        conn.close()


async def run_agent(server: LoopbackServer, agent: dict) -> dict:
    saved: dict[str, Any] = {}
    execution: list[dict] = []
    experience = list(agent.get("improve_hints") or [])
    ok = True
    summary = "todos os passos planejados conferiram"
    for step in agent["steps"]:
        action = step.get("tool") or step.get("harness") or "unknown"
        persona = step.get("as", "harness")
        record = {"action": action, "as": persona, "ok": True, "detail": ""}
        try:
            if step.get("harness") == "header_mismatch":
                observed = _header_mismatch(server.url)
                record["detail"] = json.dumps(observed)
                expect = step.get("expect") or {}
                for key, value in expect.items():
                    if observed.get(key) != value:
                        raise AssertionError(f"{key}={observed.get(key)!r} esperado {value!r}")
            elif step.get("harness") == "expire_membership":
                args = resolve(step.get("args") or {}, saved)
                _expire_wall_cross(server.db_path, args["principal_id"], args["deal_id"])
                record["detail"] = "harness expirou a membership"
                experience.append(
                    "A expiração de wall-cross exigiu um relógio de harness no SQLite; a superfície MCP não tem controle de tempo para testadores."
                )
            else:
                args = resolve(step.get("args") or {}, saved)
                try:
                    payload = await _call(server.url, persona, step["tool"], args)
                except Exception as exc:
                    text = _error_text(exc)
                    needle = step.get("expect_error")
                    if needle == "*" or (needle and needle in text):
                        record["detail"] = f"erro esperado {needle}"
                        execution.append(record)
                        continue
                    raise
                if step.get("expect_error"):
                    raise AssertionError(f"{step['tool']} teve sucesso; esperado {step['expect_error']}")
                if step.get("save"):
                    saved[step["save"]] = payload
                blob = json.dumps(payload, default=str)
                expect = resolve(step.get("expect") or {}, saved)
                for key, value in expect.items():
                    actual = payload.get(key) if isinstance(payload, dict) else None
                    if actual != value:
                        raise AssertionError(f"{key}={actual!r} esperado {value!r}")
                for needle in step.get("expect_contains") or []:
                    resolved = resolve(needle, saved) if isinstance(needle, str) else needle
                    if not _contains(blob, str(resolved)):
                        raise AssertionError(f"faltando {resolved!r}")
                for needle in step.get("expect_not_contains") or []:
                    resolved = resolve(needle, saved) if isinstance(needle, str) else needle
                    if _contains(blob, str(resolved)):
                        raise AssertionError(f"proibido {resolved!r} presente")
                record["detail"] = blob[:240]
        except Exception as exc:
            ok = False
            record["ok"] = False
            record["detail"] = _error_text(exc)
            summary = record["detail"]
            execution.append(record)
            break
        execution.append(record)
    if ok and agent.get("expect_tools_used"):
        used = {item["action"] for item in execution}
        missing = [tool for tool in agent["expect_tools_used"] if tool not in used]
        if missing:
            ok = False
            summary = f"ferramentas planejadas não usadas: {missing}"
    return {
        "id": agent["id"],
        "intent": agent["intent"],
        "plan": agent["plan"],
        "execution": execution,
        "result": {"ok": ok, "summary": summary},
        "experience": experience,
    }


async def run_generation(
    generation: int,
    *,
    workdir: Path,
    agent_id: str | None = None,
    log_dest: Path | None = None,
) -> dict:
    manifest = load_generation(generation)
    agents = manifest["agents"]
    if agent_id:
        agents = [agent_by_id(manifest, agent_id)]
    server = LoopbackServer(workdir)
    started = utcnow()
    server.start()
    results = []
    try:
        for agent in agents:
            results.append(await run_agent(server, agent))
    finally:
        server.stop()
    report = {
        "generation": generation,
        "started_at": started,
        "finished_at": utcnow(),
        "total": len(results),
        "passed": sum(1 for item in results if item["result"]["ok"]),
        "agents": results,
    }
    write_generation_log(generation, report, dest=log_dest)
    return report
