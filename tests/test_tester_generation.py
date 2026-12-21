import json
from pathlib import Path

import pytest

from agents.tester.improve import improve_generation
from agents.tester.runtime import run_generation


@pytest.mark.asyncio
async def test_generation_0_records_intent_plan_execution_result(tmp_path: Path):
    workdir = tmp_path / "work"
    logs = tmp_path / "logs"
    workdir.mkdir()
    report = await run_generation(0, workdir=workdir, log_dest=logs)
    failed = [f"{agent['id']}: {agent['result']['summary']}" for agent in report["agents"] if not agent["result"]["ok"]]
    assert not failed, failed
    payload = json.loads((logs / "uses.json").read_text(encoding="utf-8"))
    markdown = (logs / "uses.md").read_text(encoding="utf-8")
    assert payload["generation"] == 0
    assert payload["passed"] == payload["total"]
    first = payload["agents"][0]
    assert first["intent"]
    assert first["plan"]
    assert first["execution"]
    assert first["result"]["ok"] is True
    assert "**Intenção.**" in markdown
    assert "**Plano.**" in markdown
    assert "**Execução.**" in markdown
    assert "**Resultado.**" in markdown
    blob = json.dumps(payload)
    assert "demo-analyst-a-token" not in blob
    assert "local-dataroom-secret" not in blob


def test_improvement_brief_from_generation_log(tmp_path: Path):
    logs = tmp_path / "logs"
    improvements = tmp_path / "improvements"
    logs.mkdir()
    (logs / "uses.json").write_text(
        json.dumps(
            {
                "generation": 0,
                "passed": 1,
                "total": 1,
                "agents": [
                    {
                        "id": "g0-atlas-scope",
                        "intent": "scope",
                        "plan": ["list"],
                        "execution": [],
                        "result": {"ok": True, "summary": "ok"},
                        "experience": ["demo mode only"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    brief = improve_generation(0, log_root=logs, dest=improvements)
    assert brief["passed"] == 1
    assert (improvements / "generation-0.md").is_file()
    text = (improvements / "generation-0.md").read_text(encoding="utf-8")
    assert "demo mode only" in text


def test_next_generation_replays_parent_agents(tmp_path: Path, monkeypatch):
    generations = tmp_path / "generations"
    logs = tmp_path / "logs"
    improvements = tmp_path / "improvements"
    (generations / "0").mkdir(parents=True)
    logs.mkdir()
    (generations / "0" / "manifest.json").write_text(
        json.dumps(
            {
                "generation": 0,
                "agents": [{"id": "g0-atlas-scope", "intent": "scope", "plan": ["list"], "steps": []}],
                "next_tests": [
                    {
                        "id": "g1-oauth-jwt",
                        "reason": "jwt later",
                        "agent": {
                            "id": "g1-oauth-jwt",
                            "intent": "jwt",
                            "plan": ["list"],
                            "steps": [],
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (logs / "uses.json").write_text(
        json.dumps(
            {
                "generation": 0,
                "passed": 1,
                "total": 1,
                "agents": [
                    {
                        "id": "g0-atlas-scope",
                        "intent": "scope",
                        "plan": ["list"],
                        "execution": [],
                        "result": {"ok": True, "summary": "ok"},
                        "experience": [],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("agents.tester.paths.GENERATIONS", generations)
    monkeypatch.setattr("agents.tester.catalog.generation_dir", lambda generation: generations / str(generation))
    from agents.tester.improve import spawn_next_generation

    spawned = spawn_next_generation(0, log_root=logs, dest=improvements)
    assert spawned["generation"] == 1
    ids = [agent["id"] for agent in spawned["agents"]]
    assert ids == ["g1-atlas-scope", "g1-oauth-jwt"]
    assert (generations / "1" / "manifest.json").is_file()
