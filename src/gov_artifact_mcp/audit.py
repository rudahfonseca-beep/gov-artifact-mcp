from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
import uuid

from gov_artifact_mcp.db import utcnow

GENESIS = "0" * 64


def hmac_key() -> bytes:
    raw = os.environ.get("GOV_AUDIT_HMAC_KEY", "demo-audit-hmac-key-not-for-prod")
    return raw.encode("utf-8")


def ids_hmac(principal_id: str | None, deal_id: str | None) -> str:
    payload = f"{principal_id or ''}|{deal_id or ''}".encode("utf-8")
    return hmac.new(hmac_key(), payload, hashlib.sha256).hexdigest()


def ref_hash(value: str | None) -> str | None:
    if value is None:
        return None
    return hmac.new(hmac_key(), value.encode("utf-8"), hashlib.sha256).hexdigest()


def append_event(
    conn: sqlite3.Connection,
    *,
    principal_id: str | None,
    deal_id: str | None,
    tool_name: str,
    action: str,
    decision: str,
    reason_code: str | None,
) -> str:
    conn.execute("BEGIN IMMEDIATE")
    try:
        event_id = _insert_event(
            conn,
            principal_id=principal_id,
            deal_id=deal_id,
            tool_name=tool_name,
            action=action,
            decision=decision,
            reason_code=reason_code,
        )
        conn.execute("COMMIT")
        return event_id
    except Exception:
        conn.execute("ROLLBACK")
        raise


def append_event_in_tx(
    conn: sqlite3.Connection,
    *,
    principal_id: str | None,
    deal_id: str | None,
    tool_name: str,
    action: str,
    decision: str,
    reason_code: str | None,
) -> str:
    return _insert_event(
        conn,
        principal_id=principal_id,
        deal_id=deal_id,
        tool_name=tool_name,
        action=action,
        decision=decision,
        reason_code=reason_code,
    )


def _insert_event(
    conn: sqlite3.Connection,
    *,
    principal_id: str | None,
    deal_id: str | None,
    tool_name: str,
    action: str,
    decision: str,
    reason_code: str | None,
) -> str:
    prev = conn.execute(
        "SELECT event_hash FROM audit_events ORDER BY seq DESC LIMIT 1"
    ).fetchone()
    prev_hash = prev["event_hash"] if prev else GENESIS
    event_id = str(uuid.uuid4())
    ts = utcnow()
    body = {
        "event_id": event_id,
        "ts": ts,
        "principal_id": principal_id,
        "deal_id": deal_id,
        "tool_name": tool_name,
        "action": action,
        "decision": decision,
        "reason_code": reason_code,
        "ids_hmac": ids_hmac(principal_id, deal_id),
        "prev_hash": prev_hash,
    }
    event_hash = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    conn.execute(
        """
        INSERT INTO audit_events (
            event_id, ts, principal_id, deal_id, tool_name, action, decision,
            reason_code, ids_hmac, prev_hash, event_hash
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            event_id,
            ts,
            principal_id,
            deal_id,
            tool_name,
            action,
            decision,
            reason_code,
            body["ids_hmac"],
            prev_hash,
            event_hash,
        ),
    )
    return event_id


def verify_chain(conn: sqlite3.Connection) -> bool:
    prev = GENESIS
    rows = conn.execute("SELECT * FROM audit_events ORDER BY seq ASC").fetchall()
    for row in rows:
        if row["prev_hash"] != prev:
            return False
        body = {
            "event_id": row["event_id"],
            "ts": row["ts"],
            "principal_id": row["principal_id"],
            "deal_id": row["deal_id"],
            "tool_name": row["tool_name"],
            "action": row["action"],
            "decision": row["decision"],
            "reason_code": row["reason_code"],
            "ids_hmac": row["ids_hmac"],
            "prev_hash": row["prev_hash"],
        }
        expected = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if expected != row["event_hash"]:
            return False
        prev = row["event_hash"]
    return True
