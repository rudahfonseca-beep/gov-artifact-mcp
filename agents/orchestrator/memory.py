from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from agents.orchestrator.paths import MEMORY, MISSION, TRACES


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_memory() -> dict[str, Any]:
    if not MEMORY.exists():
        return {
            "goal_id": "UG-001",
            "updated_at": utcnow(),
            "facts": {},
            "tasks": {},
            "blockers": [],
        }
    return json.loads(MEMORY.read_text(encoding="utf-8"))


def save_memory(memory: dict[str, Any]) -> None:
    MISSION.mkdir(parents=True, exist_ok=True)
    memory["updated_at"] = utcnow()
    MEMORY.write_text(json.dumps(memory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def remember(memory: dict[str, Any], key: str, value: Any) -> None:
    memory.setdefault("facts", {})[key] = value
    save_memory(memory)


def trace(event: dict[str, Any]) -> None:
    TRACES.parent.mkdir(parents=True, exist_ok=True)
    payload = {"ts": utcnow(), **event}
    with TRACES.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
