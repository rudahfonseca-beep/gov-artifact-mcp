from __future__ import annotations

import json
from pathlib import Path

from gov_artifact_mcp.errors import GovError, not_found
from gov_artifact_mcp.paths import data_dir


def parquet_dir() -> Path:
    path = data_dir() / "parquet"
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_published_snapshot(conn, deal_id: str, version_id: str) -> Path | None:
    try:
        import duckdb
    except ImportError:
        return None
    rows = conn.execute(
        """
        SELECT c.deal_id, a.artifact_id, a.artifact_type, v.version_id, v.as_of_date,
               c.row_key, c.col_key, c.amount_text, c.presence, c.value_type
        FROM artifact_cells c
        JOIN artifact_versions v ON v.version_id = c.version_id
        JOIN artifacts a ON a.artifact_id = v.artifact_id
        WHERE v.version_id = ? AND v.status = 'published'
        """,
        (version_id,),
    ).fetchall()
    folder = parquet_dir() / deal_id
    folder.mkdir(parents=True, exist_ok=True)
    json_path = folder / f"{version_id}.json"
    payload = [dict(row) for row in rows]
    json_path.write_text(json.dumps(payload), encoding="utf-8")
    parquet_path = folder / f"{version_id}.parquet"
    con = duckdb.connect(database=":memory:")
    try:
        con.execute("CREATE TABLE published AS SELECT * FROM read_json_auto(?)", [str(json_path)])
        con.execute("COPY published TO ? (FORMAT PARQUET)", [str(parquet_path)])
    finally:
        con.close()
    return parquet_path


def query_published(conn, policy, principal_id: str, deal_id: str) -> dict:
    policy.require_deal(principal_id, deal_id, {"viewer", "analyst_editor", "vp_reviewer", "md_owner"})
    try:
        import duckdb
    except ImportError as exc:
        raise GovError("ANALYTICS_UNAVAILABLE", "ANALYTICS_UNAVAILABLE", deal_id) from exc
    folder = parquet_dir() / deal_id
    files = sorted(folder.glob("*.parquet")) if folder.is_dir() else []
    if not files:
        return {"deal_id": deal_id, "rows": []}
    con = duckdb.connect(database=":memory:")
    try:
        con.execute("CREATE TABLE published AS SELECT * FROM read_parquet(?)", [[str(p) for p in files]])
        leaked = con.execute(
            "SELECT COUNT(*) FROM published WHERE deal_id != ?",
            [deal_id],
        ).fetchone()[0]
        if leaked:
            raise not_found(deal_id)
        result = con.execute(
            "SELECT artifact_id, artifact_type, version_id, row_key, col_key, amount_text, presence FROM published"
        ).fetchall()
    finally:
        con.close()
    rows = [
        {
            "artifact_id": str(row[0]),
            "artifact_type": str(row[1]),
            "version_id": str(row[2]),
            "row_key": str(row[3]),
            "col_key": str(row[4]),
            "amount": None if row[5] is None else str(row[5]),
            "presence": str(row[6]),
        }
        for row in result
    ]
    return {"deal_id": deal_id, "rows": rows}
