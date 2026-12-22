"""Times independentes. Cada time so prova a sua faixa e devolve um AAR."""

from __future__ import annotations

import subprocess
import sys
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
        text = path.read_text(encoding="utf-8")
        if "Status: draft" in text:
            drafts.append(path.relative_to(ROOT).as_posix())
    if drafts:
        return "BLOCKED", "intents ainda draft:\n" + "\n".join(drafts), "assinatura humana pendente"
    return "PASS", "todos os intent.md sairam de draft", "signoff humano presente"


def prove_idp() -> tuple[str, str, str]:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    adr = (ROOT / "docs" / "adr" / "0002-oauth-loopback.md").read_text(encoding="utf-8")
    evidence = "ADR-0002 e auth.py descrevem JWTVerifier; nenhum IdP da boutique esta pinado no repo."
    if "GOV_OIDC_JWKS_URI" in adr and "GOV_OIDC" in readme:
        return "BLOCKED", evidence, "operador precisa escolher o IdP e as vars GOV_OIDC_*"
    return "BLOCKED", evidence, "faltam instrucoes de IdP no README/ADR"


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
