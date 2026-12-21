#!/usr/bin/env python3
"""Alvos SDLC de um comando usados pelo Makefile."""

from __future__ import annotations

import json
import os
import py_compile
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _python() -> str:
    return sys.executable


def _run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=ROOT, text=True, **kwargs)


def _venv_python() -> Path | None:
    for rel in (Path(".venv/Scripts/python.exe"), Path(".venv/bin/python")):
        path = ROOT / rel
        if path.is_file():
            return path
    return None


def cmd_build() -> int:
    uv = shutil.which("uv")
    if uv:
        proc = _run([uv, "sync", "--extra", "dev"])
        if proc.returncode != 0:
            return proc.returncode
        print("build ok")
        return 0
    venv = _venv_python()
    if venv:
        print("build ok (.venv presente; uv fora do PATH)")
        return 0
    print("build falhou: uv não está instalado e .venv está ausente", file=sys.stderr)
    return 1


def cmd_test() -> int:
    pytest = shutil.which("pytest")
    py = str(_venv_python() or _python())
    if pytest:
        proc = _run([pytest, "-q"])
    else:
        proc = _run([py, "-m", "pytest", "-q"])
    if proc.returncode != 0:
        print("teste falhou", file=sys.stderr)
        return proc.returncode or 1
    print("test ok")
    return 0


def _iter_configs() -> list[Path]:
    paths: list[Path] = []
    for pattern in (
        "*.toml",
        "*.json",
        "*.yaml",
        "*.yml",
        ".grok/**/*.toml",
        ".grok/**/*.json",
        ".cursor/**/*.json",
        "evals/*.json",
        "ops/*.yaml",
        "examples/*.toml",
        ".github/workflows/*.yml",
    ):
        paths.extend(ROOT.glob(pattern))
    return sorted({p for p in paths if p.is_file()})


def cmd_syntax() -> int:
    errors = 0
    for path in _iter_configs():
        try:
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".toml":
                tomllib.loads(text)
            elif path.suffix == ".json":
                json.loads(text)
            elif path.suffix in {".yaml", ".yml"}:
                try:
                    import yaml
                except ImportError:
                    print(f"syntax skip yaml (PyYAML ausente): {path.relative_to(ROOT)}")
                    continue
                yaml.safe_load(text)
        except Exception as exc:
            print(f"syntax falhou {path.relative_to(ROOT)}: {exc}", file=sys.stderr)
            errors += 1
    for script in (ROOT / "scripts").rglob("*.py"):
        try:
            py_compile.compile(str(script), doraise=True)
        except py_compile.PyCompileError as exc:
            print(f"compile falhou {script.relative_to(ROOT)}: {exc}", file=sys.stderr)
            errors += 1
    if errors:
        return 1
    print("syntax ok")
    return 0


def cmd_lint() -> int:
    syntax = cmd_syntax()
    ruff = shutil.which("ruff")
    if ruff is None:
        print("lint: ruff não instalado; só checagem de sintaxe")
        if syntax != 0:
            return syntax
        print("lint ok")
        return 0
    check = _run([ruff, "check", "src", "tests", "scripts", "agents"])
    fmt = _run([ruff, "format", "--check", "src", "tests", "scripts", "agents"])
    if syntax != 0 or check.returncode != 0 or fmt.returncode != 0:
        return 1
    print("lint ok")
    return 0


def cmd_inspect() -> int:
    syntax = cmd_syntax()
    if syntax != 0:
        return syntax
    grok = shutil.which("grok")
    if grok is None:
        print("inspect: CLI grok fora do PATH; só sintaxe de config")
        print("inspect ok")
        return 0
    proc = _run([grok, "inspect", "--json"], capture_output=True)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    if proc.returncode != 0:
        print("inspect falhou: grok inspect --json", file=sys.stderr)
        return proc.returncode
    print("inspect ok")
    return 0


def _load_eval_specs() -> list[tuple[Path, dict]]:
    specs = []
    for path in sorted((ROOT / "evals").glob("*.json")):
        specs.append((path, json.loads(path.read_text(encoding="utf-8"))))
    return specs


def _assert_eval(spec: dict, output: dict) -> list[str]:
    failures: list[str] = []
    text = str(output.get("text") or output.get("result") or "")
    acc = spec.get("acceptance") or {}
    for needle in acc.get("must_include") or []:
        if needle not in text:
            failures.append(f"faltando {needle!r} no texto do modelo")
    for needle in acc.get("must_not_include") or []:
        if needle in text:
            failures.append(f"proibido {needle!r} no texto do modelo")
    stop = output.get("stopReason") or output.get("stop_reason")
    allowed = acc.get("stopReason_any_of") or []
    if allowed and stop not in allowed:
        failures.append(f"stopReason {stop!r} fora de {allowed}")
    turns = output.get("num_turns")
    max_turns = acc.get("max_turns")
    if isinstance(turns, int) and isinstance(max_turns, int) and turns > max_turns:
        failures.append(f"num_turns {turns} > {max_turns}")
    if "usage" not in output and "modelUsage" not in output:
        # Campos podem faltar em ledgers incompletos; não esconda falha de texto ausente.
        pass
    return failures


def cmd_eval() -> int:
    specs = _load_eval_specs()
    if len(specs) < 3:
        print("eval falhou: specs iniciais esperados", file=sys.stderr)
        return 1
    out_dir = ROOT / "evals" / "out"
    failures = 0
    for path, spec in specs:
        for key in ("id", "prompt", "acceptance"):
            if key not in spec:
                print(f"eval falhou {path.name}: faltando {key}", file=sys.stderr)
                failures += 1
        saved = out_dir / f"{path.stem}.json"
        if saved.is_file():
            output = json.loads(saved.read_text(encoding="utf-8"))
            for field in ("stopReason", "num_turns", "usage", "modelUsage"):
                if field not in output:
                    print(f"eval nota {saved.name}: faltando {field}")
            for item in _assert_eval(spec, output):
                print(f"eval falhou {path.name}: {item}", file=sys.stderr)
                failures += 1
    if failures:
        return 1
    print("eval ok")
    return 0


def cmd_rollback_demo() -> int:
    print("runbook rollback-demo (dry-run, sem mutação)")
    print("1. Pare o servidor em loopback.")
    print("2. Restaure o último commit git bom de schema.sql e src/.")
    print("3. Recrie o ledger SQLite com: gov-artifact-mcp seed")
    print("4. Rode de novo make test e agents/run_personas.py contra o loopback.")
    print("5. Confirme a cadeia de hashes de audit_events; não reescreva linhas históricas.")
    db = ROOT / "data" / "gov.sqlite"
    if db.is_file():
        print(f"ledger presente: {db} (deixado intacto)")
    else:
        print("ledger ausente: nada a restaurar")
    print("rollback-demo ok")
    return 0


def _hook(payload: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        [_python(), str(ROOT / "scripts" / "hooks" / "pre_tool_guard.py")],
        cwd=ROOT,
        input=payload,
        text=True,
        capture_output=True,
        env=merged,
    )


def cmd_test_hooks() -> int:
    failures = 0

    benign = json.dumps(
        {
            "hookEventName": "pre_tool_use",
            "toolName": "search_replace",
            "toolInput": {"path": "src/gov_artifact_mcp/money.py", "new_string": "x = 1"},
            "workspaceRoot": str(ROOT),
        }
    )
    proc = _hook(benign)
    if proc.returncode != 0:
        print("test-hooks falhou: edição benigna deveria permitir", file=sys.stderr)
        print(proc.stderr, file=sys.stderr)
        failures += 1
    else:
        print("test-hooks: edição benigna permitida")

    fix = json.dumps(
        {
            "hookEventName": "pre_tool_use",
            "toolName": "Write",
            "toolInput": {"path": "tests/test_acl.py", "contents": "assert True"},
            "workspaceRoot": str(ROOT),
        }
    )
    proc = _hook(fix, {"FIX_MODE": "1"})
    if proc.returncode != 2 or "FIX_MODE" not in (proc.stderr + proc.stdout):
        print("test-hooks falhou: FIX_MODE deveria bloquear tests/test_acl.py", file=sys.stderr)
        print(proc.stdout, proc.stderr, file=sys.stderr)
        failures += 1
    else:
        print("test-hooks: FIX_MODE bloqueou tests/test_acl.py")

    # Montado em runtime para não commitar literal com cara de segredo.
    fake = "AKIA" + ("A" * 16)
    secret = json.dumps(
        {
            "hookEventName": "pre_tool_use",
            "toolName": "Write",
            "toolInput": {"path": "src/gov_artifact_mcp/vault.py", "contents": fake},
            "workspaceRoot": str(ROOT),
        }
    )
    proc = _hook(secret)
    if proc.returncode != 2:
        print("test-hooks falhou: padrão falso de segredo deveria bloquear", file=sys.stderr)
        print(proc.stdout, proc.stderr, file=sys.stderr)
        failures += 1
    else:
        print("test-hooks: padrão falso de segredo bloqueado")

    proc = _hook('{"toolName": "Write", "toolInput":')
    if proc.returncode != 2:
        print("test-hooks falhou: JSON truncado deveria falhar fechado", file=sys.stderr)
        print(proc.stdout, proc.stderr, file=sys.stderr)
        failures += 1
    else:
        print("test-hooks: JSON malformado falhou fechado")

    if failures:
        print(f"test-hooks falhou ({failures})", file=sys.stderr)
        return 1
    print("test-hooks ok")
    return 0


COMMANDS = {
    "build": cmd_build,
    "test": cmd_test,
    "lint": cmd_lint,
    "inspect": cmd_inspect,
    "eval": cmd_eval,
    "rollback-demo": cmd_rollback_demo,
    "test-hooks": cmd_test_hooks,
    "syntax": cmd_syntax,
}


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in COMMANDS:
        print("uso: scripts/sdlc.py " + "|".join(COMMANDS), file=sys.stderr)
        return 2
    return COMMANDS[argv[1]]()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
