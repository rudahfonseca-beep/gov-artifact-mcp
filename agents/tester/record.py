from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from agents.tester.paths import log_dir


def _secret_markers() -> tuple[str, ...]:
    from agents.run_personas import TOKENS
    import os

    values = list(TOKENS.values())
    for name in ("GOV_SECRET_DATAROOM",):
        item = os.environ.get(name)
        if item:
            values.append(item)
    values.extend(["atlas-boreal-dataroom-secret", "local-dataroom-secret"])
    return tuple(dict.fromkeys(values))


def scrub(value: object) -> object:
    text = json.dumps(value, ensure_ascii=False, default=str)
    for marker in _secret_markers():
        if marker:
            text = text.replace(marker, "[redacted]")
    return json.loads(text)


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def write_generation_log(generation: int, report: dict, dest: Path | None = None) -> Path:
    folder = dest or log_dir(generation)
    folder.mkdir(parents=True, exist_ok=True)
    clean = scrub(report)
    json_path = folder / "uses.json"
    md_path = folder / "uses.md"
    json_path.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(clean), encoding="utf-8")
    jsonl_path = folder / "uses.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as handle:
        for agent in clean["agents"]:
            handle.write(json.dumps(agent, ensure_ascii=False) + "\n")
    return md_path


def render_markdown(report: dict) -> str:
    lines = [
        f"# Log de uso da geração {report['generation']}",
        "",
        f"- Início: {report['started_at']}",
        f"- Fim: {report['finished_at']}",
        f"- Resultado: {report['passed']}/{report['total']} agentes passaram",
        "",
    ]
    for agent in report["agents"]:
        status = "PASSOU" if agent["result"]["ok"] else "FALHOU"
        lines.extend(
            [
                f"## {agent['id']} ({status})",
                "",
                f"**Intenção.** {agent['intent']}",
                "",
                "**Plano.**",
                "",
            ]
        )
        for index, item in enumerate(agent["plan"], start=1):
            lines.append(f"{index}. {item}")
        lines.extend(["", "**Execução.**", ""])
        for step in agent["execution"]:
            mark = "ok" if step.get("ok") else "error"
            detail = step.get("detail") or ""
            lines.append(f"- `{step.get('action')}` como `{step.get('as', 'harness')}` — {mark}. {detail}".rstrip())
        lines.extend(
            [
                "",
                f"**Resultado.** {agent['result']['summary']}",
                "",
            ]
        )
        hints = agent.get("experience") or []
        if hints:
            lines.append("**Experiência.**")
            lines.append("")
            for hint in hints:
                lines.append(f"- {hint}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"
