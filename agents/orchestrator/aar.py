from __future__ import annotations

from pathlib import Path

from agents.orchestrator.memory import utcnow
from agents.orchestrator.paths import AAR_DIR


def write_aar(report: dict) -> Path:
    folder = AAR_DIR / report["task_id"]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{report['agent']}-loop{report['loop']}.md"
    body = f"""# After Action Report

- Report id: {report['report_id']}
- Task id: {report['task_id']}
- Team: {report['team']}
- Agent: {report['agent']}
- Goal: {report['goal']}
- Started: {report['started']}
- Finished: {report['finished']}
- Loop: {report['loop']}
- Result: {report['result']}

## 1. Intent

{report['intent']}

## 2. Execution

{report['execution']}

## 3. Outcome

{report['outcome']}

## 4. Sustain

{report['sustain']}

## 5. Improve

{report['improve']}

## 6. Trace

- Inputs: {report['inputs']}
- Outputs: {report['outputs']}
- Evidence: {report['evidence']}
- Memory keys: {report['memory_keys']}
- Next action: {report['next_action']}
"""
    path.write_text(body, encoding="utf-8")
    index = AAR_DIR / "INDEX.md"
    line = f"- {utcnow()} `{report['report_id']}` {report['task_id']} {report['agent']} {report['result']} -> `{path.relative_to(AAR_DIR.parent.parent).as_posix()}`\n"
    if not index.exists():
        index.write_text("# AAR index\n\n", encoding="utf-8")
    with index.open("a", encoding="utf-8") as handle:
        handle.write(line)
    return path
