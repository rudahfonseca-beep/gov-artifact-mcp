from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MISSION = ROOT / "ops" / "mission"
AAR_DIR = ROOT / "docs" / "aar"
MEMORY = MISSION / "memory.json"
ROADMAP = MISSION / "roadmap.json"
TRACES = MISSION / "traces" / "events.jsonl"
WAVES = MISSION / "waves"
