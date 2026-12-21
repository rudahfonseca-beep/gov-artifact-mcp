from __future__ import annotations

import hashlib
import json
from pathlib import Path

from gov_artifact_mcp.db import utcnow
from gov_artifact_mcp.paths import data_dir


class LocalLineageExporter:
    def __init__(self, conn):
        self.conn = conn

    def export_cell(self, cell_id: str) -> None:
        cell = self.conn.execute("SELECT * FROM artifact_cells WHERE cell_id = ?", (cell_id,)).fetchone()
        if cell is None:
            return
        edges = self.conn.execute(
            "SELECT * FROM lineage_edges WHERE cell_id = ? ORDER BY retrieved_at",
            (cell_id,),
        ).fetchall()
        pack = {
            "cell_id": cell["cell_id"],
            "deal_id": cell["deal_id"],
            "row_key": cell["row_key"],
            "col_key": cell["col_key"],
            "amount": cell["amount_text"],
            "presence": cell["presence"],
            "lineage": [
                {
                    "source_kind": edge["source_kind"],
                    "source_ref": edge["source_ref"],
                    "formula_expr": edge["formula_expr"],
                    "excerpt_hash": edge["excerpt_hash"],
                    "tool_call_id": edge["tool_call_id"],
                    "retrieved_at": edge["retrieved_at"],
                }
                for edge in edges
            ],
        }
        blob = json.dumps(pack, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(blob).hexdigest()
        folder = data_dir() / "lineage_packs"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{digest}.json"
        if not path.exists():
            path.write_bytes(blob)
        self.conn.execute(
            """
            INSERT OR IGNORE INTO lineage_exports
            (export_id, cell_id, deal_id, pack_sha256, relpath, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (digest, cell_id, cell["deal_id"], digest, str(path), utcnow()),
        )
