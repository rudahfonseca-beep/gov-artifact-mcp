from __future__ import annotations

import argparse
import asyncio
import sys
import tempfile
from pathlib import Path

from agents.tester.catalog import list_generations
from agents.tester.improve import improve_generation, spawn_next_generation
from agents.tester.runtime import run_generation


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Roda gerações iteráveis de agentes testadores")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="Roda uma geração de agentes testadores")
    run.add_argument("--generation", type=int, default=0)
    run.add_argument("--agent", default=None)
    run.add_argument("--workdir", default=None)
    improve = sub.add_parser("improve", help="Grava um parecer de melhoria a partir do log da geração")
    improve.add_argument("--generation", type=int, default=0)
    nxt = sub.add_parser("next", help="Gera a próxima geração a partir do parecer anterior")
    nxt.add_argument("--from", dest="parent", type=int, required=True)
    sub.add_parser("list", help="Lista as gerações disponíveis")
    args = parser.parse_args(argv)

    if args.cmd == "list":
        for item in list_generations():
            print(item)
        return 0
    if args.cmd == "improve":
        brief = improve_generation(args.generation)
        print(f"geração {args.generation}: {brief['passed']}/{brief['total']} passaram")
        return 0 if brief["passed"] == brief["total"] else 1
    if args.cmd == "next":
        manifest = spawn_next_generation(args.parent)
        print(f"geração {manifest['generation']} criada com {len(manifest['agents'])} agentes")
        return 0

    workdir = Path(args.workdir) if args.workdir else Path(tempfile.mkdtemp(prefix="gov-tester-"))
    report = asyncio.run(run_generation(args.generation, workdir=workdir, agent_id=args.agent))
    print(f"geração {args.generation}: {report['passed']}/{report['total']} passaram")
    for agent in report["agents"]:
        mark = "PASSOU" if agent["result"]["ok"] else "FALHOU"
        print(f"{mark}  {agent['id']} — {agent['result']['summary']}")
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
