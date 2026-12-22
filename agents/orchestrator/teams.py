"""Times independentes. Cada time so prova a sua faixa e devolve um AAR."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from agents.orchestrator.paths import ROOT

TEAM_PROOFS = {
    "wall": {
        "T-001": [sys.executable, "-m", "pytest", "-q", "tests/test_acl.py", "tests/test_http_bearer.py"],
        "T-002": [sys.executable, "-m", "pytest", "-q", "tests/test_scrubber.py"],
        "T-003": [sys.executable, "-m", "pytest", "-q", "tests/test_publish_audit.py"],
    },
    "protocol": {
        "T-004": [sys.executable, "-m", "pytest", "-q", "tests/test_hardening.py", "tests/test_http_auth.py"],
    },
    "identity": {
        "T-005": [sys.executable, "-m", "pytest", "-q", "tests/test_oauth.py"],
    },
    "ingest": {
        "T-006": [sys.executable, "-m", "pytest", "-q", "tests/test_cvm_ingest.py", "tests/test_spread.py"],
    },
    "comps": {
        "T-007": [sys.executable, "-m", "pytest", "-q", "tests/test_comps_debt.py"],
    },
    "debt": {
        "T-008": [sys.executable, "-m", "pytest", "-q", "tests/test_sgs.py", "tests/test_comps_debt.py"],
    },
    "wallcross": {
        "T-009": [sys.executable, "-m", "pytest", "-q", "tests/test_wall_cross.py"],
    },
    "analytics": {
        "T-010": [sys.executable, "-m", "pytest", "-q", "tests/test_analytics.py", "tests/test_tester_generation.py"],
    },
}


def run_cmd(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, output[-4000:]


def prove_sdlc() -> tuple[str, str, str]:
    chunks = []
    for target in ("lint", "test", "eval"):
        code, output = run_cmd([sys.executable, "scripts/sdlc.py", target])
        chunks.append(f"$ python scripts/sdlc.py {target}\nexit {code}\n{output}")
        if code != 0:
            return "FAIL", "\n\n".join(chunks), f"sdlc {target} falhou"
    return "PASS", "\n\n".join(chunks), "lint, test e eval verdes"


def prove_signoff() -> tuple[str, str, str]:
    drafts = []
    for path in sorted((ROOT / "intent").glob("*/intent.md")):
        if path.parent.name == "_templates":
            continue
        text = path.read_text(encoding="utf-8")
        if "Status: draft" in text:
            drafts.append(path.relative_to(ROOT).as_posix())
    if drafts:
        return "BLOCKED", "intents ainda draft:\n" + "\n".join(drafts), "assinatura humana pendente"
    return "PASS", "todos os intent.md sairam de draft", "signoff humano presente"


def _http_json(url: str, timeout: float = 2.0) -> dict:
    from urllib.request import urlopen

    with urlopen(url, timeout=timeout) as response:  # noqa: S310 - loopback do operador
        return json.loads(response.read().decode("utf-8"))


def _wait_http(url: str, timeout: float = 10.0) -> None:
    deadline = time.time() + timeout
    last_error = "timeout"
    while time.time() < deadline:
        try:
            _http_json(url)
            return
        except Exception as exc:  # noqa: BLE001 - prova operacional
            last_error = str(exc)
            time.sleep(0.1)
    raise RuntimeError(f"{url} indisponivel: {last_error}")


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def prove_idp() -> tuple[str, str, str]:
    config_path = ROOT / "ops" / "idp" / "config.json"
    if not config_path.is_file():
        return "BLOCKED", "ops/idp/config.json ausente", "operador precisa escolher o IdP e as vars GOV_OIDC_*"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    idp_script = ROOT / "scripts" / "local_idp.py"
    started: list[subprocess.Popen] = []
    evidence: list[str] = [f"idp pinado: {config['issuer']}"]
    try:
        try:
            jwks = _http_json(config["jwks_uri"])
        except Exception:
            proc = subprocess.Popen(
                [sys.executable, str(idp_script), "serve"],
                cwd=ROOT,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            started.append(proc)
            _wait_http(config["jwks_uri"])
            jwks = _http_json(config["jwks_uri"])
        if not jwks.get("keys"):
            return "FAIL", "JWKS vazio", "IdP sem chave publica"
        evidence.append(f"jwks keys={len(jwks['keys'])}")

        mcp_port = _free_port()
        env = os.environ.copy()
        env.update(
            {
                "GOV_DEMO": "0",
                "GOV_OIDC_JWKS_URI": config["jwks_uri"],
                "GOV_OIDC_ISSUER": config["issuer"],
                "GOV_OIDC_AUDIENCE": config["audience"],
                "GOV_OIDC_SSRF_SAFE": "0",
                "GOV_PORT": str(mcp_port),
                "GOV_DATA_DIR": str(ROOT / "data" / "idp-proof"),
                "GOV_DB_PATH": str(ROOT / "data" / "idp-proof" / "gov.sqlite"),
                "GOV_SECRET_DATAROOM": env.get("GOV_SECRET_DATAROOM") or "local-dataroom-secret",
                "GOV_MARKET_SOURCE": "fixture",
            }
        )
        mcp = subprocess.Popen(
            [sys.executable, "-m", "gov_artifact_mcp", "serve"],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        started.append(mcp)
        mcp_url = f"http://127.0.0.1:{mcp_port}/mcp"
        deadline = time.time() + 15
        last_error = "timeout"
        while time.time() < deadline:
            try:
                from urllib.error import HTTPError, URLError
                from urllib.request import Request, urlopen

                try:
                    urlopen(Request(mcp_url, method="GET"), timeout=1)  # noqa: S310
                    last_error = "MCP aceitou pedido sem bearer"
                    break
                except HTTPError as exc:
                    evidence.append(f"serve sem GOV_DEMO=1 em {mcp_url} status={exc.code}")
                    return "PASS", "\n".join(evidence), "IdP local pinado e serve OIDC no ar"
            except URLError as exc:
                last_error = str(exc)
                time.sleep(0.15)
        return "FAIL", "\n".join(evidence + [last_error]), "serve OIDC nao subiu"
    except Exception as exc:  # noqa: BLE001 - prova operacional
        return "FAIL", "\n".join(evidence + [str(exc)]), "prova IdP falhou"
    finally:
        for proc in started:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


def prove_pstack() -> tuple[str, str, str]:
    home = Path.home()
    hits = []
    for folder in (
        home / ".cursor" / "plugins",
        home / ".cursor" / "plugins" / "local",
        home / ".cursor" / "plugins" / "cache",
        home / ".grok" / "plugins",
    ):
        if folder.exists():
            hits.extend(str(path) for path in folder.rglob("*pstack*"))
    models = home / ".cursor" / "rules" / "pstack-models.mdc"
    if hits or models.exists():
        return "PASS", "\n".join(hits) or str(models), "artefato pstack encontrado"
    return (
        "BLOCKED",
        "nenhum arquivo pstack em plugins/local/cache; grok CLI ausente; pstack-models.mdc ausente",
        "instalar o plugin oficial e recarregar a sessao",
    )


def execute_team(task: dict) -> tuple[str, str, str]:
    team = task["team"]
    task_id = task["id"]
    if task_id == "T-011":
        return prove_sdlc()
    if task_id == "T-012":
        return prove_signoff()
    if task_id == "T-013":
        return prove_idp()
    if task_id == "T-014":
        return prove_pstack()
    cmd = TEAM_PROOFS.get(team, {}).get(task_id)
    if cmd is None:
        return "FAIL", f"time {team} nao tem prova para {task_id}", "prova ausente"
    code, output = run_cmd(cmd)
    command = " ".join(cmd)
    if code == 0:
        return "PASS", f"$ {command}\n{output}", "prova verde"
    return "FAIL", f"$ {command}\nexit {code}\n{output}", "prova vermelha"
