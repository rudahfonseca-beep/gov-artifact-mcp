from __future__ import annotations

import sqlite3

from gov_artifact_mcp.db import utcnow


def seed(conn: sqlite3.Connection) -> None:
    now = utcnow()
    principals = [
        ("analyst_A", "human", "Analista A", 0),
        ("analyst_B", "human", "Analista B", 0),
        ("md", "human", "Diretor", 0),
        ("compliance", "human", "Compliance", 1),
    ]
    for principal_id, kind, name, compliance in principals:
        conn.execute(
            """
            INSERT OR IGNORE INTO principals
            (principal_id, kind, display_name, is_compliance, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (principal_id, kind, name, compliance, now),
        )
    deals = [
        ("deal_atlas", "Atlas", "atlas", "11222333000181", "ma_sell_side", "active", "confidential"),
        ("deal_boreal", "Boreal", "boreal", "44555666000181", "ma_buy_side", "active", "confidential"),
    ]
    for deal in deals:
        conn.execute(
            """
            INSERT OR IGNORE INTO deals
            (deal_id, codename, issuer_key, issuer_cnpj, deal_type, status, classification, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*deal, now),
        )
    memberships = [
        ("deal_atlas", "analyst_A", "analyst_editor"),
        ("deal_boreal", "analyst_B", "analyst_editor"),
        ("deal_atlas", "md", "md_owner"),
        ("deal_boreal", "md", "md_owner"),
    ]
    for deal_id, principal_id, role in memberships:
        exists = conn.execute(
            """
            SELECT 1 FROM deal_memberships
            WHERE deal_id = ? AND principal_id = ? AND valid_to IS NULL
            """,
            (deal_id, principal_id),
        ).fetchone()
        if exists is None:
            conn.execute(
                """
                INSERT INTO deal_memberships
                (deal_id, principal_id, role, granted_by, valid_from)
                VALUES (?, ?, ?, 'seed', ?)
                """,
                (deal_id, principal_id, role, now),
            )


def revoke_membership(conn: sqlite3.Connection, deal_id: str, principal_id: str, revoked_by: str) -> None:
    conn.execute(
        """
        UPDATE deal_memberships
        SET valid_to = ?, revoked_by = ?, reason = 'revoked'
        WHERE deal_id = ? AND principal_id = ? AND valid_to IS NULL
        """,
        (utcnow(), revoked_by, deal_id, principal_id),
    )
