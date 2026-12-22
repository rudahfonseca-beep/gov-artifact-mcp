from __future__ import annotations

import json
from typing import Any

from agents.orchestrator.aar import write_aar
from agents.orchestrator.memory import load_memory, remember, save_memory, trace, utcnow
from agents.orchestrator.paths import MISSION, ROADMAP, ROOT, WAVES
from agents.orchestrator.teams import execute_team

MAX_LOOPS = 2


def load_json(name: str) -> dict[str, Any]:
    return json.loads((MISSION / name).read_text(encoding="utf-8"))


def task_index() -> dict[str, dict]:
    return {task["id"]: task for task in load_json("tasks.json")["tasks"]}


def deps_met(task: dict, memory: dict) -> bool:
    for dep in task.get("depends_on") or []:
        status = memory.get("tasks", {}).get(dep, {}).get("result")
        if status != "PASS":
            return False
    return True


def write_roadmap(memory: dict) -> dict:
    goal = load_json("goal.json")
    tasks = []
    for task in load_json("tasks.json")["tasks"]:
        state = memory.get("tasks", {}).get(task["id"], {})
        tasks.append(
            {
                **task,
                "result": state.get("result", "PENDING"),
                "aar": state.get("aar"),
                "loops": state.get("loops", 0),
                "ready": deps_met(task, memory) and state.get("result") != "PASS",
            }
        )
    done = sum(1 for task in tasks if task["result"] == "PASS")
    payload = {
        "goal": goal,
        "updated_at": utcnow(),
        "done": done,
        "total": len(tasks),
        "tasks": tasks,
        "blockers": [
            task["id"]
            for task in tasks
            if task["result"] in {"FAIL", "BLOCKED"} or (task["human_gate"] and task["result"] != "PASS")
        ],
    }
    ROADMAP.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload


def dispatch(memory: dict | None = None) -> list[dict]:
    memory = memory or load_memory()
    WAVES.mkdir(parents=True, exist_ok=True)
    packets = []
    wave_id = utcnow().replace(":", "")
    for task in load_json("tasks.json")["tasks"]:
        state = memory.get("tasks", {}).get(task["id"], {})
        if state.get("result") == "PASS":
            continue
        if not deps_met(task, memory):
            continue
        packet = {
            "wave_id": wave_id,
            "task_id": task["id"],
            "team_id": task["team"],
            "title": task["title"],
            "proof": task["proof"],
            "human_gate": task["human_gate"],
            "loop": int(state.get("loops", 0)) + 1,
            "catalog": "ops/mission/catalog.json",
            "memory": "ops/mission/memory.json",
            "aar_template": "docs/aar/TEMPLATE.md",
        }
        path = WAVES / f"{task['id']}.json"
        path.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        packets.append(packet)
        trace({"event": "dispatch", "task_id": task["id"], "team": task["team"], "packet": str(path)})
    return packets


def run_task(task_id: str, memory: dict | None = None) -> dict:
    memory = memory or load_memory()
    task = task_index()[task_id]
    if not deps_met(task, memory) and memory.get("tasks", {}).get(task_id, {}).get("result") != "PASS":
        raise RuntimeError(f"{task_id} bloqueada por dependencia")
    state = memory.setdefault("tasks", {}).setdefault(task_id, {"loops": 0})
    loop = int(state.get("loops", 0)) + 1
    started = utcnow()
    result, evidence, summary = execute_team(task)
    finished = utcnow()
    agent = f"{task['team']}-proof"
    report_id = f"AAR-{task_id}-L{loop}"
    planned_aar = f"docs/aar/{task_id}/{agent}-loop{loop}.md"
    aar_path = write_aar(
        {
            "report_id": report_id,
            "task_id": task_id,
            "team": task["team"],
            "agent": agent,
            "goal": load_json("goal.json")["user_goal"],
            "started": started,
            "finished": finished,
            "loop": loop,
            "result": result,
            "intent": task["title"],
            "execution": f"Time `{task['team']}` executou a prova `{task['proof']}` no loop {loop}.",
            "outcome": summary,
            "sustain": "Repetir a mesma prova depois de qualquer mudanca na faixa.",
            "improve": "none" if result == "PASS" else summary,
            "inputs": task["proof"],
            "outputs": planned_aar,
            "evidence": evidence.replace("\n", " | ")[:1500],
            "memory_keys": f"tasks.{task_id}",
            "next_action": "avancar dependentes" if result == "PASS" else "corrigir a faixa e relançar o loop",
        }
    )
    state.update(
        {
            "result": result,
            "loops": loop,
            "aar": str(aar_path.relative_to(ROOT).as_posix()),
            "summary": summary,
            "updated_at": finished,
        }
    )
    save_memory(memory)
    trace({"event": "aar", "task_id": task_id, "result": result, "aar": state["aar"]})
    write_roadmap(memory)
    return state


def loop(max_loops: int = MAX_LOOPS) -> dict:
    memory = load_memory()
    remember(memory, "catalog", "ops/mission/catalog.json")
    remember(memory, "goal", "ops/mission/goal.json")
    # max_loops limita retries por tarefa; a onda segue enquanto houver prova pronta.
    safety = max(max_loops * 8, 8)
    for _ in range(safety):
        packets = dispatch(memory)
        if not packets:
            break
        progressed = False
        for packet in packets:
            task_id = packet["task_id"]
            current = memory.get("tasks", {}).get(task_id, {})
            if current.get("result") == "PASS":
                continue
            if int(current.get("loops", 0)) >= max_loops and current.get("result") in {"FAIL", "BLOCKED"}:
                continue
            run_task(task_id, memory)
            progressed = True
        if not progressed:
            break
    return write_roadmap(memory)


def status() -> dict:
    memory = load_memory()
    return write_roadmap(memory)
