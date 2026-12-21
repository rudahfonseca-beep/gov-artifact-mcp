from __future__ import annotations

import json
from pathlib import Path

from agents.tester.paths import generation_dir


def load_generation(generation: int) -> dict:
    path = generation_dir(generation) / "manifest.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    if int(payload.get("generation", -1)) != generation:
        raise ValueError(f"generation do manifesto não confere: {path}")
    agents = payload.get("agents") or []
    if not agents:
        raise ValueError(f"geração {generation} não tem agentes")
    return payload


def list_generations() -> list[int]:
    root = generation_dir(0).parent
    if not root.is_dir():
        return []
    found = []
    for child in root.iterdir():
        if child.is_dir() and child.name.isdigit() and (child / "manifest.json").is_file():
            found.append(int(child.name))
    return sorted(found)


def agent_by_id(manifest: dict, agent_id: str) -> dict:
    for agent in manifest["agents"]:
        if agent["id"] == agent_id:
            return agent
    raise KeyError(agent_id)


def write_generation(generation: int, manifest: dict) -> Path:
    folder = generation_dir(generation)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
