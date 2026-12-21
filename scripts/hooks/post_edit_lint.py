#!/usr/bin/env python3
"""Lint pós-edição restrito ao arquivo editado. Pula em silêncio se ruff estiver ausente."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


def _payload() -> dict:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        sys.stderr.write("post_edit_lint: JSON malformado; pulando.\n")
        return {}
    return data if isinstance(data, dict) else {}


def _edited_py(data: dict) -> Path | None:
    tool_input = data.get("toolInput") or data.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        tool_input = {}
    root = Path(str(data.get("workspaceRoot") or data.get("cwd") or ".")).resolve()
    for key in ("path", "file_path", "filePath", "target_file", "targetFile"):
        value = tool_input.get(key)
        if isinstance(value, str) and value.endswith(".py"):
            path = Path(value)
            if not path.is_absolute():
                path = root / path
            return path
    return None


def main() -> None:
    data = _payload()
    path = _edited_py(data)
    if path is None:
        raise SystemExit(0)
    ruff = shutil.which("ruff")
    if ruff is None:
        sys.stderr.write("post_edit_lint: ruff não instalado; pulando.\n")
        raise SystemExit(0)
    check = subprocess.run([ruff, "check", str(path)], capture_output=True, text=True)
    fmt = subprocess.run(
        [ruff, "format", "--check", str(path)], capture_output=True, text=True
    )
    out = (check.stdout + check.stderr + fmt.stdout + fmt.stderr).strip()
    if out:
        sys.stderr.write(out + "\n")
    # PostToolUse com exit 2 manda stderr ao modelo; mantenha lint consultivo e saia 0.
    raise SystemExit(0)


if __name__ == "__main__":
    main()
