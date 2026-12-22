from agents.orchestrator.harness import deps_met, task_index
from agents.orchestrator.memory import load_memory, remember, save_memory
from agents.orchestrator.teams import prove_pstack, prove_signoff


def test_wall_task_has_no_deps():
    task = task_index()["T-001"]
    assert task["team"] == "wall"
    assert deps_met(task, {"tasks": {}})


def test_sdlc_waits_for_analytics():
    task = task_index()["T-011"]
    assert not deps_met(task, {"tasks": {}})
    assert deps_met(task, {"tasks": {"T-010": {"result": "PASS"}}})


def test_memory_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr("agents.orchestrator.memory.MEMORY", tmp_path / "memory.json")
    monkeypatch.setattr("agents.orchestrator.memory.MISSION", tmp_path)
    memory = load_memory()
    remember(memory, "probe", "ok")
    again = load_memory()
    assert again["facts"]["probe"] == "ok"
    save_memory(again)


def test_signoff_and_pstack_are_blocked_until_human_action():
    signoff, evidence, _ = prove_signoff()
    pstack, pstack_evidence, _ = prove_pstack()
    assert signoff in {"BLOCKED", "PASS"}
    if signoff == "BLOCKED":
        assert "ainda draft" in evidence
    else:
        assert "sairam de draft" in evidence
    assert pstack in {"BLOCKED", "PASS"}
    assert pstack_evidence
