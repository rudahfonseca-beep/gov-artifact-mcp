from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GENERATIONS = ROOT / "agents" / "generations"
LOGS = ROOT / "agents" / "logs"
IMPROVEMENTS = ROOT / "agents" / "improvements"


def generation_dir(generation: int) -> Path:
    return GENERATIONS / str(generation)


def log_dir(generation: int) -> Path:
    return LOGS / f"generation-{generation}"
