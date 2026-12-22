from __future__ import annotations

import argparse
import json
import sys

from agents.orchestrator.harness import dispatch, loop, run_task, status
from agents.orchestrator.memory import load_memory, remember


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Harness do orquestrador UG-001")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("dispatch")
    run = sub.add_parser("run")
    run.add_argument("task_id")
    loop_cmd = sub.add_parser("loop")
    loop_cmd.add_argument("--max-loops", type=int, default=2, help="Retries maximos por tarefa")
    mem = sub.add_parser("remember")
    mem.add_argument("key")
    mem.add_argument("value")
    args = parser.parse_args(argv)

    if args.cmd == "status":
        print(json.dumps(status(), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "dispatch":
        packets = dispatch()
        print(json.dumps(packets, indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "run":
        print(json.dumps(run_task(args.task_id), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "loop":
        roadmap = loop(args.max_loops)
        print(f"{roadmap['done']}/{roadmap['total']} PASS; blockers={roadmap['blockers']}")
        return 0 if not roadmap["blockers"] else 1
    if args.cmd == "remember":
        memory = load_memory()
        remember(memory, args.key, args.value)
        print("memory ok")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
