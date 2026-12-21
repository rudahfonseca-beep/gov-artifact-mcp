from __future__ import annotations

import argparse
import os

from gov_artifact_mcp.server import create_server, default_db_path, open_service


def main() -> None:
    parser = argparse.ArgumentParser(prog="gov-artifact-mcp")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("serve", help="Sobe Streamable HTTP em 127.0.0.1")
    sub.add_parser("seed", help="Cria ou atualiza o ledger SQLite local")
    args = parser.parse_args()
    cmd = args.cmd or "serve"
    if cmd == "seed":
        os.environ.setdefault("GOV_DEMO", "1")
        open_service(default_db_path())
        print(f"seed gravado em {default_db_path()}")
        return
    os.environ.setdefault("GOV_DEMO", os.environ.get("GOV_DEMO", "0"))
    mcp = create_server()
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=int(os.environ.get("GOV_PORT", "8765")),
        host_origin_protection=True,
    )


if __name__ == "__main__":
    main()
