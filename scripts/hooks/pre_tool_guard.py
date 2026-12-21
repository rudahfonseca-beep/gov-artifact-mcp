#!/usr/bin/env python3
"""Guarda pré-ferramenta. Só stdlib. Fail-closed em payload de hook malformado."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

WRITE_TOOLS = {
    "write",
    "edit",
    "multiedit",
    "search_replace",
    "apply_patch",
    "strreplace",
}
SHELL_TOOLS = {
    "bash",
    "shell",
    "run_terminal_cmd",
    "run_terminal_command",
}

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"xai-[A-Za-z0-9]{20,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]{20,}=*"),
]


def _deny(reason: str, remediation: str) -> None:
    payload = {
        "decision": "deny",
        "reason": reason,
        "permission": "deny",
        "user_message": reason,
        "agent_message": f"{reason} Remediação: {remediation}",
    }
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stderr.write(f"{reason}\nRemediação: {remediation}\n")
    raise SystemExit(2)


def _allow(extra: dict | None = None) -> None:
    payload = {"decision": "allow", "permission": "allow"}
    if extra:
        payload.update(extra)
    sys.stdout.write(json.dumps(payload) + "\n")
    raise SystemExit(0)


def _read_payload() -> dict:
    raw = sys.stdin.read()
    if not raw.strip():
        _deny("Payload de hook malformado: stdin vazio.", "Envie um evento JSON completo de hook.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        _deny("Payload de hook malformado: falha ao parsear JSON.", "Envie um evento JSON completo de hook.")
    if not isinstance(data, dict):
        _deny("Payload de hook malformado: esperado um objeto JSON.", "Envie um evento JSON completo de hook.")
    return data


def _tool_name(data: dict) -> str:
    name = data.get("toolName") or data.get("tool_name") or ""
    return str(name)


def _tool_input(data: dict) -> dict:
    raw = data.get("toolInput")
    if raw is None:
        raw = data.get("tool_input")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {"command": raw}
        if isinstance(parsed, dict):
            return parsed
    return {}


def _workspace(data: dict) -> Path:
    root = data.get("workspaceRoot") or data.get("cwd") or os.getcwd()
    return Path(str(root)).resolve()


def _norm(path: str, root: Path) -> str:
    p = Path(path)
    if not p.is_absolute():
        p = root / p
    try:
        rel = p.resolve().relative_to(root)
    except ValueError:
        rel = p
    return str(rel).replace("\\", "/")


def _paths_from_input(tool_input: dict, root: Path) -> list[str]:
    found: list[str] = []
    for key in ("path", "file_path", "filePath", "target_file", "targetFile"):
        value = tool_input.get(key)
        if isinstance(value, str) and value.strip():
            found.append(_norm(value, root))
    paths = tool_input.get("paths")
    if isinstance(paths, list):
        for item in paths:
            if isinstance(item, str) and item.strip():
                found.append(_norm(item, root))
    return found


def _content_blobs(data: dict, tool_input: dict) -> list[str]:
    blobs: list[str] = []
    for key in (
        "contents",
        "content",
        "new_string",
        "newString",
        "new_str",
        "command",
        "code_edit",
    ):
        value = tool_input.get(key)
        if isinstance(value, str):
            blobs.append(value)
    command = data.get("command")
    if isinstance(command, str):
        blobs.append(command)
    return blobs


def _is_write(tool: str) -> bool:
    lowered = tool.lower()
    return lowered in WRITE_TOOLS or lowered.endswith("write") or lowered.endswith("edit")


def _is_shell(tool: str, data: dict) -> bool:
    if tool.lower() in SHELL_TOOLS:
        return True
    return isinstance(data.get("command"), str) and not tool


def _under(path: str, prefix: str) -> bool:
    return path == prefix or path.startswith(prefix.rstrip("/") + "/")


def _active_plan(root: Path) -> bool:
    intent = root / "intent"
    if not intent.is_dir():
        return False
    for plan in intent.glob("*/plan.md"):
        if plan.parent.name.startswith("_"):
            continue
        if plan.is_file() and plan.stat().st_size > 0:
            return True
    return False


def main() -> None:
    data = _read_payload()
    tool = _tool_name(data)
    tool_input = _tool_input(data)
    root = _workspace(data)
    paths = _paths_from_input(tool_input, root)
    blobs = _content_blobs(data, tool_input)
    write = _is_write(tool)
    shell = _is_shell(tool, data)

    if not tool and not shell and "hookEventName" not in data and "hook_event_name" not in data:
        _deny(
            "Payload de hook desconhecido: falta nome da ferramenta e evento.",
            "Passe um evento PreToolUse com toolName/tool_name.",
        )

    if os.environ.get("FIX_MODE") == "1" and write:
        for path in paths:
            if _under(path, "tests"):
                _deny(
                    f"FIX_MODE=1 bloqueia gravações em tests/ ({path}).",
                    "Corrija o código do produto. Não enfraqueça testes adversariais durante um bugfix.",
                )

    freeze_schema = os.environ.get("FREEZE_SCHEMA") == "1"
    for path in paths:
        if write and (_under(path, "migrations/frozen") or _under(path, "data/cvm_snapshots")):
            _deny(
                f"Caminho congelado não pode ser editado: {path}.",
                "Deixe snapshots e migrations congelados inalterados.",
            )
        if write and freeze_schema and path.replace("\\", "/") in {"schema.sql", "./schema.sql"}:
            _deny(
                "FREEZE_SCHEMA=1 bloqueia edições em schema.sql.",
                "Só desative FREEZE_SCHEMA depois que uma mudança humana de schema for aprovada.",
            )

    if write or shell:
        haystack = "\n".join(blobs)
        for pattern in SECRET_PATTERNS:
            if pattern.search(haystack):
                _deny(
                    "Padrão parecido com segredo bloqueado para gravação ou execução.",
                    "Mantenha tokens e chaves no ambiente. Não os commite nem os imprima.",
                )

    src_touch = write and any(_under(path, "src") for path in paths)
    if src_touch and not _active_plan(root):
        message = "src/ mudou sem um intent/*/plan.md ativo."
        remediation = "Acrescente ou atualize intent/<slice>/plan.md, ou defina STRICT_PLAN_SYNC=0."
        if os.environ.get("STRICT_PLAN_SYNC") == "1":
            _deny(message, remediation)
        sys.stderr.write(f"aviso: {message} {remediation}\n")

    _allow()


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # fail-closed
        _deny(f"Hook falhou: {exc}", "Inspecione scripts/hooks/pre_tool_guard.py.")
