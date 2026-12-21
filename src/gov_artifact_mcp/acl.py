from __future__ import annotations

import sqlite3

from gov_artifact_mcp.db import utcnow
from gov_artifact_mcp.errors import GovError, not_found

EDITOR_ROLES = {"analyst_editor", "vp_reviewer", "md_owner"}
PUBLISH_ROLES = {"md_owner"}
READ_ROLES = {"viewer", "analyst_editor", "vp_reviewer", "md_owner"}
GRANTABLE_ROLES = {"viewer", "analyst_editor", "vp_reviewer", "md_owner"}


class PythonPolicy:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def principal(self, principal_id: str) -> sqlite3.Row:
        row = self.conn.execute(
            "SELECT * FROM principals WHERE principal_id = ? AND disabled_at IS NULL",
            (principal_id,),
        ).fetchone()
        if row is None:
            raise GovError("UNAUTHENTICATED", "UNAUTHENTICATED")
        return row

    def is_compliance(self, principal_id: str) -> bool:
        row = self.principal(principal_id)
        return bool(row["is_compliance"])

    def expire_due(self) -> None:
        now = utcnow()
        due = self.conn.execute(
            """
            SELECT membership_id, deal_id, principal_id FROM deal_memberships
            WHERE valid_to IS NOT NULL AND valid_to <= ? AND revoked_by IS NULL
            """,
            (now,),
        ).fetchall()
        for row in due:
            self.conn.execute(
                """
                UPDATE deal_memberships
                SET revoked_by = 'expiry', reason = 'expired'
                WHERE membership_id = ?
                """,
                (row["membership_id"],),
            )
        tickets = self.conn.execute(
            """
            SELECT ticket_id FROM wall_cross_tickets
            WHERE status IN ('open', 'approved') AND expires_at <= ?
            """,
            (now,),
        ).fetchall()
        for ticket in tickets:
            self.conn.execute(
                "UPDATE wall_cross_tickets SET status = 'expired' WHERE ticket_id = ?",
                (ticket["ticket_id"],),
            )

    def membership_role(self, principal_id: str, deal_id: str) -> str | None:
        self.expire_due()
        now = utcnow()
        row = self.conn.execute(
            """
            SELECT role FROM deal_memberships
            WHERE deal_id = ? AND principal_id = ?
              AND valid_from <= ?
              AND (valid_to IS NULL OR valid_to > ?)
            ORDER BY membership_id DESC LIMIT 1
            """,
            (deal_id, principal_id, now, now),
        ).fetchone()
        return None if row is None else row["role"]

    def require_deal(self, principal_id: str, deal_id: str, roles: set[str]) -> str:
        role = self.membership_role(principal_id, deal_id)
        if role is None or role not in roles:
            raise not_found(deal_id)
        return role

    def list_deal_ids(self, principal_id: str) -> list[str]:
        self.expire_due()
        now = utcnow()
        rows = self.conn.execute(
            """
            SELECT DISTINCT deal_id FROM deal_memberships
            WHERE principal_id = ?
              AND valid_from <= ?
              AND (valid_to IS NULL OR valid_to > ?)
            ORDER BY deal_id
            """,
            (principal_id, now, now),
        ).fetchall()
        return [row["deal_id"] for row in rows]
