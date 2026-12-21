from __future__ import annotations

import json
from pathlib import Path

from agents.tester.catalog import load_generation, write_generation
from agents.tester.paths import IMPROVEMENTS, log_dir
from agents.tester.record import utcnow


def load_latest_log(generation: int, log_root: Path | None = None) -> dict:
    folder = log_root or log_dir(generation)
    path = folder / "uses.json"
    return json.loads(path.read_text(encoding="utf-8"))


def build_improvement(generation: int, report: dict, manifest: dict) -> dict:
    failed = [agent for agent in report["agents"] if not agent["result"]["ok"]]
    experience = []
    for agent in report["agents"]:
        for hint in agent.get("experience") or []:
            experience.append({"agent_id": agent["id"], "note": hint})
    proposals = []
    if failed:
        for agent in failed:
            proposals.append(
                {
                    "kind": "product_fix",
                    "agent_id": agent["id"],
                    "intent": agent["intent"],
                    "failure": agent["result"]["summary"],
                    "proposal": "Corrigir o produto para o plano deste agente passar. Não enfraquecer o teste.",
                }
            )
    for item in experience:
        proposals.append(
            {
                "kind": "experience",
                "agent_id": item["agent_id"],
                "proposal": item["note"],
            }
        )
    next_tests = list(manifest.get("next_tests") or [])
    if not failed:
        next_tests.append(
            {
                "id": f"g{generation + 1}-replay-generation-{generation}",
                "reason": "Manter cada agente da geração anterior como testador de regressão.",
            }
        )
    return {
        "generation": generation,
        "written_at": utcnow(),
        "passed": report["passed"],
        "total": report["total"],
        "failed_agents": [agent["id"] for agent in failed],
        "experience": experience,
        "proposals": proposals,
        "next_tests": next_tests,
    }


def render_improvement(brief: dict) -> str:
    lines = [
        f"# Parecer de melhoria da geração {brief['generation']}",
        "",
        f"- Resultado: {brief['passed']}/{brief['total']} agentes passaram",
        f"- Falhas: {', '.join(brief['failed_agents']) or 'nenhuma'}",
        "",
        "## Experiência",
        "",
    ]
    if brief["experience"]:
        for item in brief["experience"]:
            lines.append(f"- `{item['agent_id']}`: {item['note']}")
    else:
        lines.append("- Nenhum atrito extra registrado.")
    lines.extend(["", "## Propostas de produto", ""])
    for item in brief["proposals"]:
        lines.append(f"- ({item['kind']}) `{item.get('agent_id', '-')}`: {item['proposal']}")
    lines.extend(["", "## Próxima geração", ""])
    for item in brief["next_tests"]:
        lines.append(f"- `{item['id']}`: {item['reason']}")
    lines.append("")
    return "\n".join(lines)


def write_improvement(generation: int, brief: dict, dest: Path | None = None) -> Path:
    folder = dest or IMPROVEMENTS
    folder.mkdir(parents=True, exist_ok=True)
    json_path = folder / f"generation-{generation}.json"
    md_path = folder / f"generation-{generation}.md"
    json_path.write_text(json.dumps(brief, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(render_improvement(brief), encoding="utf-8")
    return md_path


def improve_generation(generation: int, log_root: Path | None = None, dest: Path | None = None) -> dict:
    report = load_latest_log(generation, log_root=log_root)
    manifest = load_generation(generation)
    brief = build_improvement(generation, report, manifest)
    write_improvement(generation, brief, dest=dest)
    return brief


def spawn_next_generation(generation: int, log_root: Path | None = None, dest: Path | None = None) -> dict:
    current = load_generation(generation)
    brief = improve_generation(generation, log_root=log_root, dest=dest)
    nxt = generation + 1
    agents = []
    for agent in current["agents"]:
        cloned = dict(agent)
        cloned["id"] = agent["id"].replace(f"g{generation}-", f"g{nxt}-", 1)
        cloned["origin"] = agent["id"]
        agents.append(cloned)
    existing = {agent["id"] for agent in agents}
    for spec in brief.get("next_tests") or []:
        agent_id = spec["id"]
        if agent_id in existing or agent_id.endswith(f"replay-generation-{generation}"):
            continue
        if "agent" in spec:
            agents.append(spec["agent"])
            existing.add(spec["agent"]["id"])
    manifest = {
        "generation": nxt,
        "parent": generation,
        "purpose": f"A geração {nxt} reexecuta a geração {generation} e acrescenta testes do parecer de melhoria.",
        "agents": agents,
        "next_tests": [],
    }
    write_generation(nxt, manifest)
    return manifest
