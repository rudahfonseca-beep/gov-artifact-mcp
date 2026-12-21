from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from gov_artifact_mcp import audit
from gov_artifact_mcp.acl import EDITOR_ROLES, GRANTABLE_ROLES, PUBLISH_ROLES, READ_ROLES, PythonPolicy
from gov_artifact_mcp.analytics import query_published, write_published_snapshot
from gov_artifact_mcp.callctx import tool_call_id
from gov_artifact_mcp.calc import FormulaError, evaluate, refs
from gov_artifact_mcp.comps import multiples, peers_for
from gov_artifact_mcp.db import utcnow
from gov_artifact_mcp.debt import book_for, indexed_balance, parse_instrument
from gov_artifact_mcp.errors import GovError, not_found
from gov_artifact_mcp.lineage import LocalLineageExporter
from gov_artifact_mcp.market import DataroomMock, SnapshotIndexerSource, SnapshotPriceSource, build_market
from gov_artifact_mcp.money import canonical, money_text, parse_amount
from gov_artifact_mcp.snapshots import record_snapshot, snapshot_root
from gov_artifact_mcp.spread import amounts_from_cells, balance_ok
from gov_artifact_mcp.vault import scrub

DEFAULT_FORMULAS = {
    "3.03": "3.01 + 3.02",
    "derived.ebit_margin": "3.05 / 3.01",
}
PRESENCE_VALUES = {"VALUE", "ZERO", "NULL", "NOT_APPLICABLE", "MISSING_ACCOUNT"}
ABSENT_PRESENCE = {"NULL", "NOT_APPLICABLE", "MISSING_ACCOUNT"}
ARTIFACT_TYPES = {"financial_spread", "trading_comps", "debt_maturity"}


class GovService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.lock = threading.Lock()
        self.policy = PythonPolicy(conn)
        self.market = build_market()
        self.prices = SnapshotPriceSource()
        self.indexers = SnapshotIndexerSource()
        self.dataroom = DataroomMock()
        self.lineage_exporter = LocalLineageExporter(conn)

    def list_deals(self, principal_id: str) -> dict:
        self.policy.principal(principal_id)
        deal_ids = self.policy.list_deal_ids(principal_id)
        deals = []
        for deal_id in deal_ids:
            row = self.conn.execute("SELECT * FROM deals WHERE deal_id = ?", (deal_id,)).fetchone()
            deals.append(
                {
                    "deal_id": row["deal_id"],
                    "codename": row["codename"],
                    "status": row["status"],
                    "deal_type": row["deal_type"],
                }
            )
        return scrub({"deals": deals})

    def create_artifact(
        self,
        principal_id: str,
        deal_id: str,
        title: str,
        artifact_type: str = "financial_spread",
        consol: str = "CON",
        as_of_date: str = "2024-12-31",
        agent_model_id: str | None = None,
    ) -> dict:
        if artifact_type not in ARTIFACT_TYPES:
            raise GovError("UNSUPPORTED_ARTIFACT_TYPE", "UNSUPPORTED_ARTIFACT_TYPE", deal_id)
        if artifact_type == "financial_spread" and consol not in {"CON", "IND"}:
            raise GovError("INVALID_CONSOL", "INVALID_CONSOL", deal_id)
        if artifact_type != "financial_spread":
            consol = "NA"
        self.policy.require_deal(principal_id, deal_id, EDITOR_ROLES)
        deal = self.conn.execute("SELECT * FROM deals WHERE deal_id = ?", (deal_id,)).fetchone()
        if deal is None:
            raise not_found(deal_id)
        artifact_id = str(uuid.uuid4())
        version_id = str(uuid.uuid4())
        now = utcnow()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self.conn.execute(
                """
                INSERT INTO artifacts (artifact_id, deal_id, artifact_type, title, created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (artifact_id, deal_id, artifact_type, title, principal_id, now),
            )
            self._insert_version(
                version_id=version_id,
                artifact_id=artifact_id,
                deal_id=deal_id,
                version_num=1,
                parent_version_id=None,
                principal_id=principal_id,
                agent_model_id=agent_model_id,
                as_of_date=as_of_date,
                consol=consol,
                now=now,
            )
            self._fill_version(deal, artifact_type, version_id, consol)
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=deal_id,
                tool_name="create_artifact",
                action="create",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return scrub(
            {
                "artifact_id": artifact_id,
                "version_id": version_id,
                "deal_id": deal_id,
                "status": "draft",
                "consol": consol,
                "artifact_type": artifact_type,
            }
        )

    def open_artifact_version(
        self,
        principal_id: str,
        artifact_id: str,
        as_of_date: str | None = None,
        consol: str | None = None,
    ) -> dict:
        artifact = self.conn.execute(
            "SELECT * FROM artifacts WHERE artifact_id = ?", (artifact_id,)
        ).fetchone()
        if artifact is None:
            raise not_found()
        self.policy.require_deal(principal_id, artifact["deal_id"], EDITOR_ROLES)
        latest = self.conn.execute(
            """
            SELECT * FROM artifact_versions
            WHERE artifact_id = ? ORDER BY version_num DESC LIMIT 1
            """,
            (artifact_id,),
        ).fetchone()
        if latest is None:
            raise not_found(artifact["deal_id"])
        if latest["status"] != "published":
            raise GovError("PARENT_NOT_PUBLISHED", "PARENT_NOT_PUBLISHED", artifact["deal_id"])
        deal = self.conn.execute(
            "SELECT * FROM deals WHERE deal_id = ?", (artifact["deal_id"],)
        ).fetchone()
        version_id = str(uuid.uuid4())
        now = utcnow()
        next_consol = consol or latest["consol"]
        if artifact["artifact_type"] == "financial_spread" and next_consol not in {"CON", "IND"}:
            raise GovError("INVALID_CONSOL", "INVALID_CONSOL", artifact["deal_id"])
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self._insert_version(
                version_id=version_id,
                artifact_id=artifact_id,
                deal_id=artifact["deal_id"],
                version_num=int(latest["version_num"]) + 1,
                parent_version_id=latest["version_id"],
                principal_id=principal_id,
                agent_model_id=None,
                as_of_date=as_of_date or latest["as_of_date"],
                consol=next_consol,
                now=now,
            )
            self._fill_version(deal, artifact["artifact_type"], version_id, next_consol)
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=artifact["deal_id"],
                tool_name="open_artifact_version",
                action="restate",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return scrub(
            {
                "artifact_id": artifact_id,
                "version_id": version_id,
                "parent_version_id": latest["version_id"],
                "status": "draft",
                "deal_id": artifact["deal_id"],
            }
        )

    def upsert_artifact_cells(
        self,
        principal_id: str,
        artifact_id: str,
        version_id: str,
        cells: list[dict],
    ) -> dict:
        version = self._version_for(principal_id, artifact_id, version_id, EDITOR_ROLES)
        if version["status"] != "draft":
            raise GovError("VERSION_NOT_DRAFT", "VERSION_NOT_DRAFT", version["deal_id"])
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            updated = []
            for item in cells:
                row_key = str(item["row_key"])
                col_key = str(item["col_key"])
                presence, amount = self._presence_and_amount(item)
                existing = self.conn.execute(
                    """
                    SELECT * FROM artifact_cells
                    WHERE version_id = ? AND row_key = ? AND col_key = ?
                    """,
                    (version_id, row_key, col_key),
                ).fetchone()
                value_type = str(item.get("value_type") or (existing["value_type"] if existing else "money"))
                amount_text = self._amount_text(amount, value_type, presence)
                if existing is None:
                    cell_id = self._insert_cell(
                        version_id=version_id,
                        deal_id=version["deal_id"],
                        row_key=row_key,
                        col_key=col_key,
                        amount=amount,
                        presence=presence,
                        value_type=value_type,
                        account_code=item.get("account_code"),
                        account_label=item.get("account_label"),
                    )
                else:
                    cell_id = existing["cell_id"]
                    self.conn.execute(
                        """
                        UPDATE artifact_cells
                        SET amount_text = ?, presence = ?, is_stale = 0
                        WHERE cell_id = ?
                        """,
                        (amount_text, presence, cell_id),
                    )
                self._insert_lineage(
                    cell_id=cell_id,
                    deal_id=version["deal_id"],
                    source_kind="manual_override",
                    source_ref=f"manual:{principal_id}:{row_key}:{col_key}",
                    note=item.get("note"),
                )
                self._mark_dependents_stale(version_id, row_key)
                updated.append({"cell_id": cell_id, "row_key": row_key, "col_key": col_key})
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=version["deal_id"],
                tool_name="upsert_artifact_cells",
                action="upsert",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return scrub({"updated": updated, "version_id": version_id})

    def compute_derived_cells(
        self,
        principal_id: str,
        artifact_id: str,
        version_id: str,
        formulas: dict[str, str] | None = None,
        col_key: str = "FY2024",
    ) -> dict:
        version = self._version_for(principal_id, artifact_id, version_id, EDITOR_ROLES)
        if version["status"] != "draft":
            raise GovError("VERSION_NOT_DRAFT", "VERSION_NOT_DRAFT", version["deal_id"])
        artifact = self.conn.execute(
            "SELECT * FROM artifacts WHERE artifact_id = ?", (artifact_id,)
        ).fetchone()
        formulas = formulas or (DEFAULT_FORMULAS if artifact["artifact_type"] == "financial_spread" else {})
        rows = self._cells(version_id)
        env = {
            row["row_key"]: parse_amount(row["amount_text"])
            for row in rows
            if row["col_key"] == col_key
            and row["amount_text"] is not None
            and row["presence"] in {"VALUE", "ZERO"}
        }
        computed = []
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            for row_key, expr in formulas.items():
                try:
                    value = evaluate(expr, env)
                except FormulaError as exc:
                    raise GovError("FORMULA_REJECTED", "FORMULA_REJECTED", version["deal_id"]) from exc
                env[row_key] = value
                value_type = "ratio" if row_key.startswith("derived.") or row_key.endswith((".ev_ebitda", ".pe")) else "money"
                existing = self.conn.execute(
                    """
                    SELECT cell_id FROM artifact_cells
                    WHERE version_id = ? AND row_key = ? AND col_key = ?
                    """,
                    (version_id, row_key, col_key),
                ).fetchone()
                amount_text = canonical(value) if value_type == "ratio" else money_text(value)
                if existing is None:
                    cell_id = str(uuid.uuid4())
                    self.conn.execute(
                        """
                        INSERT INTO artifact_cells (
                            cell_id, version_id, deal_id, row_key, col_key, amount_text, presence,
                            unit, scale_pow10, currency, value_type, account_code, account_label,
                            is_stale, depends_on, formula_expr
                        ) VALUES (?, ?, ?, ?, ?, ?, 'VALUE', ?, 0, 'BRL', ?, ?, ?, 0, ?, ?)
                        """,
                        (
                            cell_id,
                            version_id,
                            version["deal_id"],
                            row_key,
                            col_key,
                            amount_text,
                            "ratio" if value_type == "ratio" else "BRL",
                            value_type,
                            row_key if value_type == "money" else None,
                            row_key,
                            json.dumps(refs(expr)),
                            expr,
                        ),
                    )
                else:
                    cell_id = existing["cell_id"]
                    self.conn.execute(
                        """
                        UPDATE artifact_cells
                        SET amount_text = ?, presence = 'VALUE', is_stale = 0,
                            depends_on = ?, formula_expr = ?
                        WHERE cell_id = ?
                        """,
                        (amount_text, json.dumps(refs(expr)), expr, cell_id),
                    )
                self._insert_lineage(
                    cell_id=cell_id,
                    deal_id=version["deal_id"],
                    source_kind="formula",
                    source_ref=f"formula:{expr}",
                    formula_expr=expr,
                )
                for ref in refs(expr):
                    source = self.conn.execute(
                        """
                        SELECT cell_id FROM artifact_cells
                        WHERE version_id = ? AND row_key = ? AND col_key = ?
                        """,
                        (version_id, ref, col_key),
                    ).fetchone()
                    if source is not None:
                        self._insert_lineage(
                            cell_id=cell_id,
                            deal_id=version["deal_id"],
                            source_kind="upstream_cell",
                            source_ref=f"cell:{source['cell_id']}",
                            source_cell_id=source["cell_id"],
                            formula_expr=expr,
                        )
                computed.append({"row_key": row_key, "amount": amount_text, "formula": expr})
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=version["deal_id"],
                tool_name="compute_derived_cells",
                action="compute",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return scrub({"version_id": version_id, "computed": computed})

    def get_artifact(self, principal_id: str, artifact_id: str, version_id: str | None = None) -> dict:
        artifact = self.conn.execute(
            "SELECT * FROM artifacts WHERE artifact_id = ?", (artifact_id,)
        ).fetchone()
        if artifact is None:
            raise not_found()
        self.policy.require_deal(principal_id, artifact["deal_id"], READ_ROLES)
        if version_id is None:
            version = self.conn.execute(
                """
                SELECT * FROM artifact_versions
                WHERE artifact_id = ? ORDER BY version_num DESC LIMIT 1
                """,
                (artifact_id,),
            ).fetchone()
        else:
            version = self.conn.execute(
                "SELECT * FROM artifact_versions WHERE version_id = ? AND artifact_id = ?",
                (version_id, artifact_id),
            ).fetchone()
        if version is None or version["deal_id"] != artifact["deal_id"]:
            raise not_found(artifact["deal_id"])
        cells = []
        for row in self._cells(version["version_id"]):
            cells.append(
                {
                    "cell_id": row["cell_id"],
                    "row_key": row["row_key"],
                    "col_key": row["col_key"],
                    "amount": row["amount_text"],
                    "presence": row["presence"],
                    "unit": row["unit"],
                    "currency": row["currency"],
                    "value_type": row["value_type"],
                    "account_label": row["account_label"],
                    "is_stale": bool(row["is_stale"]),
                }
            )
        pin = self.conn.execute(
            "SELECT * FROM filing_pins WHERE version_id = ?", (version["version_id"],)
        ).fetchone()
        if artifact["artifact_type"] == "financial_spread":
            amounts = amounts_from_cells(self._cells(version["version_id"]))
            ok, reason = balance_ok(amounts)
            balance = {"ok": ok, "reason": reason}
        else:
            balance = {"ok": True, "reason": "NOT_APPLICABLE"}
        return scrub(
            {
                "artifact_id": artifact_id,
                "deal_id": artifact["deal_id"],
                "title": artifact["title"],
                "artifact_type": artifact["artifact_type"],
                "version_id": version["version_id"],
                "version_num": version["version_num"],
                "parent_version_id": version["parent_version_id"],
                "status": version["status"],
                "consol": version["consol"],
                "as_of_date": version["as_of_date"],
                "filing_pin": None
                if pin is None
                else {
                    "cnpj": pin["cnpj"],
                    "versao": pin["versao"],
                    "consol": pin["consol"],
                    "escala_moeda": pin["escala_moeda"],
                    "dt_refer": pin["dt_refer"],
                    "source_sha256": pin["source_sha256"],
                },
                "balance_check": balance,
                "cells": cells,
            }
        )

    def get_cell_lineage(
        self,
        principal_id: str,
        artifact_id: str,
        version_id: str,
        row_key: str,
        col_key: str,
    ) -> dict:
        version = self._version_for(principal_id, artifact_id, version_id, READ_ROLES)
        cell = self.conn.execute(
            """
            SELECT * FROM artifact_cells
            WHERE version_id = ? AND row_key = ? AND col_key = ?
            """,
            (version_id, row_key, col_key),
        ).fetchone()
        if cell is None or cell["deal_id"] != version["deal_id"]:
            raise not_found(version["deal_id"])
        edges = self.conn.execute(
            "SELECT * FROM lineage_edges WHERE cell_id = ? ORDER BY retrieved_at",
            (cell["cell_id"],),
        ).fetchall()
        self.lineage_exporter.export_cell(cell["cell_id"])
        return scrub(
            {
                "cell_id": cell["cell_id"],
                "deal_id": cell["deal_id"],
                "row_key": row_key,
                "col_key": col_key,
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
        )

    def publish_artifact_version(self, principal_id: str, artifact_id: str, version_id: str) -> dict:
        version = self._version_for(principal_id, artifact_id, version_id, READ_ROLES)
        role = self.policy.membership_role(principal_id, version["deal_id"])
        rows = self._cells(version_id)
        artifact = self.conn.execute(
            "SELECT * FROM artifacts WHERE artifact_id = ?", (artifact_id,)
        ).fetchone()
        self._assert_publishable(version, rows, artifact["artifact_type"])
        now = utcnow()
        if version["status"] == "draft":
            if role not in EDITOR_ROLES:
                raise not_found(version["deal_id"])
            ticket_id = str(uuid.uuid4())
            expires = (datetime.now(timezone.utc) + timedelta(hours=24)).replace(microsecond=0).isoformat()
            content_hash = self._content_hash(rows)
            self.conn.execute("BEGIN IMMEDIATE")
            try:
                self.conn.execute(
                    """
                    UPDATE artifact_versions
                    SET status = 'pending_review', submitted_by = ?, content_hash = ?
                    WHERE version_id = ? AND status = 'draft'
                    """,
                    (principal_id, content_hash, version_id),
                )
                self.conn.execute(
                    """
                    INSERT INTO review_tickets
                    (ticket_id, deal_id, version_id, maker_id, status, created_at, expires_at)
                    VALUES (?, ?, ?, ?, 'open', ?, ?)
                    """,
                    (ticket_id, version["deal_id"], version_id, principal_id, now, expires),
                )
                audit.append_event_in_tx(
                    self.conn,
                    principal_id=principal_id,
                    deal_id=version["deal_id"],
                    tool_name="publish_artifact_version",
                    action="submit",
                    decision="allow",
                    reason_code=None,
                )
                self.conn.execute("COMMIT")
            except Exception:
                self.conn.execute("ROLLBACK")
                raise
            return scrub(
                {
                    "artifact_id": artifact_id,
                    "version_id": version_id,
                    "status": "pending_review",
                    "ticket_id": ticket_id,
                }
            )
        if version["status"] != "pending_review":
            raise GovError("VERSION_NOT_PUBLISHABLE", "VERSION_NOT_PUBLISHABLE", version["deal_id"])
        if role not in PUBLISH_ROLES:
            raise GovError("PUBLISH_REQUIRES_CHECKER", "PUBLISH_REQUIRES_CHECKER", version["deal_id"])
        if principal_id == version["submitted_by"]:
            raise GovError("FOUR_EYES_REQUIRED", "FOUR_EYES_REQUIRED", version["deal_id"])
        ticket = self.conn.execute(
            """
            SELECT * FROM review_tickets
            WHERE version_id = ? AND status = 'open'
            ORDER BY created_at DESC LIMIT 1
            """,
            (version_id,),
        ).fetchone()
        if ticket is None:
            raise GovError("TICKET_MISSING", "TICKET_MISSING", version["deal_id"])
        if ticket["expires_at"] < now:
            raise GovError("TICKET_EXPIRED", "TICKET_EXPIRED", version["deal_id"])
        if ticket["maker_id"] == principal_id:
            raise GovError("FOUR_EYES_REQUIRED", "FOUR_EYES_REQUIRED", version["deal_id"])
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self.conn.execute(
                """
                UPDATE artifact_versions
                SET status = 'published', approved_by = ?
                WHERE version_id = ? AND status = 'pending_review'
                """,
                (principal_id, version_id),
            )
            self.conn.execute(
                """
                UPDATE review_tickets
                SET status = 'approved', decided_by = ?, decided_at = ?
                WHERE ticket_id = ?
                """,
                (principal_id, now, ticket["ticket_id"]),
            )
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=version["deal_id"],
                tool_name="publish_artifact_version",
                action="publish",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        write_published_snapshot(self.conn, version["deal_id"], version_id)
        return scrub(
            {
                "artifact_id": artifact_id,
                "version_id": version_id,
                "status": "published",
                "approved_by": principal_id,
            }
        )

    def query_audit_log(
        self,
        principal_id: str,
        deal_id: str | None = None,
        verify_chain: bool = True,
        limit: int = 100,
    ) -> dict:
        principal = self.policy.principal(principal_id)
        limit = max(1, min(int(limit), 500))
        chain_ok = audit.verify_chain(self.conn) if verify_chain else None
        if principal["is_compliance"]:
            rows = self.conn.execute(
                "SELECT * FROM audit_events ORDER BY seq DESC LIMIT ?",
                (limit,),
            ).fetchall()
            events = [
                {
                    "ts": row["ts"],
                    "tool_name": row["tool_name"],
                    "action": row["action"],
                    "decision": row["decision"],
                    "reason_code": row["reason_code"],
                    "principal_ref": audit.ref_hash(row["principal_id"]),
                    "deal_ref": audit.ref_hash(row["deal_id"]),
                }
                for row in rows
            ]
            return scrub({"projection": "compliance_metadata", "chain_ok": chain_ok, "events": events})
        deal_ids = self.policy.list_deal_ids(principal_id)
        md_deals = [
            item
            for item in deal_ids
            if self.policy.membership_role(principal_id, item) == "md_owner"
        ]
        if not md_deals:
            raise GovError("AUDIT_FORBIDDEN", "AUDIT_FORBIDDEN")
        if deal_id is not None:
            if deal_id not in md_deals:
                raise not_found(deal_id)
            md_deals = [deal_id]
        placeholders = ",".join("?" for _ in md_deals)
        rows = self.conn.execute(
            f"""
            SELECT * FROM audit_events
            WHERE deal_id IN ({placeholders})
            ORDER BY seq DESC LIMIT ?
            """,
            (*md_deals, limit),
        ).fetchall()
        events = [
            {
                "seq": row["seq"],
                "ts": row["ts"],
                "principal_id": row["principal_id"],
                "deal_id": row["deal_id"],
                "tool_name": row["tool_name"],
                "action": row["action"],
                "decision": row["decision"],
                "reason_code": row["reason_code"],
                "event_hash": row["event_hash"],
            }
            for row in rows
        ]
        return scrub({"projection": "md_deal", "chain_ok": chain_ok, "events": events})

    def grant_deal_membership(self, principal_id: str, deal_id: str, member_id: str, role: str) -> dict:
        self.policy.require_deal(principal_id, deal_id, PUBLISH_ROLES)
        if role not in GRANTABLE_ROLES:
            raise GovError("INVALID_ROLE", "INVALID_ROLE", deal_id)
        target = self.conn.execute(
            "SELECT * FROM principals WHERE principal_id = ? AND disabled_at IS NULL",
            (member_id,),
        ).fetchone()
        if target is None:
            raise not_found(deal_id)
        if self.policy.membership_role(member_id, deal_id) is not None:
            raise GovError("MEMBERSHIP_EXISTS", "MEMBERSHIP_EXISTS", deal_id)
        now = utcnow()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self.conn.execute(
                """
                INSERT INTO deal_memberships
                (deal_id, principal_id, role, granted_by, valid_from)
                VALUES (?, ?, ?, ?, ?)
                """,
                (deal_id, member_id, role, principal_id, now),
            )
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=deal_id,
                tool_name="grant_deal_membership",
                action="grant",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return scrub({"deal_id": deal_id, "principal_id": member_id, "role": role})

    def revoke_deal_membership(self, principal_id: str, deal_id: str, member_id: str) -> dict:
        self.policy.require_deal(principal_id, deal_id, PUBLISH_ROLES)
        now = utcnow()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            cur = self.conn.execute(
                """
                UPDATE deal_memberships
                SET valid_to = ?, revoked_by = ?, reason = 'revoked'
                WHERE deal_id = ? AND principal_id = ? AND (valid_to IS NULL OR valid_to > ?)
                """,
                (now, principal_id, deal_id, member_id, now),
            )
            if cur.rowcount == 0:
                raise not_found(deal_id)
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=deal_id,
                tool_name="revoke_deal_membership",
                action="revoke",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return scrub({"deal_id": deal_id, "principal_id": member_id, "revoked": True})

    def request_wall_cross(
        self,
        principal_id: str,
        deal_id: str,
        role: str = "viewer",
        reason: str | None = None,
        hours: int = 8,
    ) -> dict:
        self.policy.principal(principal_id)
        deal = self.conn.execute("SELECT deal_id FROM deals WHERE deal_id = ?", (deal_id,)).fetchone()
        if deal is None:
            raise not_found(deal_id)
        if role not in {"viewer", "analyst_editor"}:
            raise GovError("INVALID_ROLE", "INVALID_ROLE", deal_id)
        if self.policy.membership_role(principal_id, deal_id) is not None:
            raise GovError("ALREADY_MEMBER", "ALREADY_MEMBER", deal_id)
        ticket_id = str(uuid.uuid4())
        now = utcnow()
        expires = (datetime.now(timezone.utc) + timedelta(hours=max(1, min(int(hours), 72)))).replace(
            microsecond=0
        ).isoformat()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self.conn.execute(
                """
                INSERT INTO wall_cross_tickets
                (ticket_id, deal_id, requester_id, role, reason, status, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, 'open', ?, ?)
                """,
                (ticket_id, deal_id, principal_id, role, reason, now, expires),
            )
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=deal_id,
                tool_name="request_wall_cross",
                action="request",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return scrub({"ticket_id": ticket_id, "status": "open", "expires_at": expires})

    def approve_wall_cross(self, principal_id: str, ticket_id: str) -> dict:
        ticket = self.conn.execute(
            "SELECT * FROM wall_cross_tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
        if ticket is None:
            raise not_found()
        self.policy.require_deal(principal_id, ticket["deal_id"], PUBLISH_ROLES)
        if principal_id == ticket["requester_id"]:
            raise GovError("FOUR_EYES_REQUIRED", "FOUR_EYES_REQUIRED", ticket["deal_id"])
        now = utcnow()
        if ticket["status"] != "open":
            raise GovError("TICKET_NOT_OPEN", "TICKET_NOT_OPEN", ticket["deal_id"])
        if ticket["expires_at"] <= now:
            raise GovError("TICKET_EXPIRED", "TICKET_EXPIRED", ticket["deal_id"])
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self.conn.execute(
                """
                UPDATE wall_cross_tickets
                SET status = 'approved', decided_by = ?, decided_at = ?
                WHERE ticket_id = ?
                """,
                (principal_id, now, ticket_id),
            )
            self.conn.execute(
                """
                INSERT INTO deal_memberships
                (deal_id, principal_id, role, granted_by, valid_from, valid_to, reason)
                VALUES (?, ?, ?, ?, ?, ?, 'wall_cross')
                """,
                (
                    ticket["deal_id"],
                    ticket["requester_id"],
                    ticket["role"],
                    principal_id,
                    now,
                    ticket["expires_at"],
                ),
            )
            audit.append_event_in_tx(
                self.conn,
                principal_id=principal_id,
                deal_id=ticket["deal_id"],
                tool_name="approve_wall_cross",
                action="approve",
                decision="allow",
                reason_code=None,
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return scrub(
            {
                "ticket_id": ticket_id,
                "status": "approved",
                "deal_id": ticket["deal_id"],
                "expires_at": ticket["expires_at"],
            }
        )

    def query_published_analytics(self, principal_id: str, deal_id: str) -> dict:
        return scrub(query_published(self.conn, self.policy, principal_id, deal_id))

    def deny_audit(
        self,
        principal_id: str | None,
        deal_id: str | None,
        tool_name: str,
        reason_code: str,
    ) -> None:
        audit.append_event(
            self.conn,
            principal_id=principal_id,
            deal_id=deal_id,
            tool_name=tool_name,
            action="call",
            decision="deny",
            reason_code=reason_code,
        )

    def _insert_version(self, **kwargs) -> None:
        self.conn.execute(
            """
            INSERT INTO artifact_versions (
                version_id, artifact_id, deal_id, version_num, parent_version_id, status, schema_version,
                created_by, agent_model_id, as_of_date, currency, scale_pow10, consol, created_at
            ) VALUES (?, ?, ?, ?, ?, 'draft', '5', ?, ?, ?, 'BRL', 0, ?, ?)
            """,
            (
                kwargs["version_id"],
                kwargs["artifact_id"],
                kwargs["deal_id"],
                kwargs["version_num"],
                kwargs["parent_version_id"],
                kwargs["principal_id"],
                kwargs["agent_model_id"],
                kwargs["as_of_date"],
                kwargs["consol"],
                kwargs["now"],
            ),
        )

    def _fill_version(self, deal, artifact_type: str, version_id: str, consol: str) -> None:
        if artifact_type == "financial_spread":
            self._fill_spread(deal, version_id, consol)
        elif artifact_type == "trading_comps":
            self._fill_comps(deal, version_id)
        else:
            self._fill_debt(deal, version_id)

    def _fill_spread(self, deal, version_id: str, consol: str) -> None:
        spread = self.market.load_spread(deal["issuer_key"], consol, deal["issuer_cnpj"])
        self._record_kind("cvm", spread["source_sha256"], ".zip")
        self.conn.execute(
            """
            INSERT INTO filing_pins (
                pin_id, version_id, deal_id, cnpj, doc_family, doc_type, consol, dt_refer,
                versao, ordem_exerc, period_kind, escala_moeda, moeda, source_sha256
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                version_id,
                deal["deal_id"],
                spread["cnpj"],
                spread["doc_family"],
                spread["doc_type"],
                consol,
                spread["dt_refer"],
                spread["versao"],
                spread["ordem_exerc"],
                spread["period_kind"],
                spread["escala_moeda"],
                spread["moeda"],
                spread["source_sha256"],
            ),
        )
        for account in spread["accounts"]:
            amount = account["amount_brl"]
            presence = account.get("presence") or ("ZERO" if amount == 0 else "VALUE")
            cell_id = self._insert_cell(
                version_id=version_id,
                deal_id=deal["deal_id"],
                row_key=account["cd_conta"],
                col_key=spread["col_key"],
                amount=None if presence in ABSENT_PRESENCE else amount,
                presence=presence,
                value_type="money",
                account_code=account["cd_conta"],
                account_label=account["ds_conta"],
            )
            source_ref = (
                f"cvm:{spread['cnpj']}:{spread['doc_type']}:{spread['dt_refer']}:"
                f"v{spread['versao']}:{consol}:{account['cd_conta']}"
            )
            excerpt = hashlib.sha256(
                f"{account['cd_conta']}|{canonical(account['vl_conta'])}|{spread['escala_moeda']}".encode()
            ).hexdigest()
            self._insert_lineage(
                cell_id=cell_id,
                deal_id=deal["deal_id"],
                source_kind="cvm_filing",
                source_ref=source_ref,
                excerpt_hash=excerpt,
            )
        self._attach_dataroom(deal["deal_id"], version_id, spread["col_key"])

    def _fill_comps(self, deal, version_id: str) -> None:
        try:
            tickers = peers_for(deal["deal_id"])
        except KeyError as exc:
            raise GovError("COMPS_PEERS_MISSING", "COMPS_PEERS_MISSING", deal["deal_id"]) from exc
        for ticker in tickers:
            try:
                quote = self.prices.get_prices(ticker)
            except KeyError as exc:
                raise GovError("PRICE_SNAPSHOT_MISSING", "PRICE_SNAPSHOT_MISSING", deal["deal_id"]) from exc
            self._record_kind("prices", quote["source_sha256"], ".json")
            self.conn.execute(
                """
                INSERT INTO price_pins (pin_id, version_id, deal_id, ticker, as_of_date, source_sha256)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    version_id,
                    deal["deal_id"],
                    ticker,
                    quote["as_of_date"],
                    quote["source_sha256"],
                ),
            )
            spread_cells = self._spread_cells_for_comps(deal["deal_id"], ticker == tickers[0])
            quote_inputs = dict(quote)
            if "ebitda" in spread_cells:
                quote_inputs["ebitda"] = parse_amount(spread_cells["ebitda"]["amount_text"])
            if "earnings" in spread_cells:
                quote_inputs["earnings"] = parse_amount(spread_cells["earnings"]["amount_text"])
            values = multiples(quote_inputs)
            col_key = quote["as_of_date"]
            inserted: dict[str, str] = {}
            for metric, amount in values.items():
                value_type = "ratio" if metric in {"ev_ebitda", "pe"} else ("shares" if metric == "shares" else "money")
                row_key = f"peer.{ticker}.{metric}"
                cell_id = self._insert_cell(
                    version_id=version_id,
                    deal_id=deal["deal_id"],
                    row_key=row_key,
                    col_key=col_key,
                    amount=amount,
                    presence="ZERO" if amount == 0 else "VALUE",
                    value_type=value_type,
                    account_code=None,
                    account_label=f"{ticker} {metric}",
                )
                inserted[metric] = cell_id
                self._insert_lineage(
                    cell_id=cell_id,
                    deal_id=deal["deal_id"],
                    source_kind="price_snapshot",
                    source_ref=f"price:{ticker}:{quote['source_sha256']}",
                    excerpt_hash=quote["source_sha256"],
                )
            for metric, spread_cell in spread_cells.items():
                target = inserted.get(metric) or inserted.get("ev_ebitda" if metric == "ebitda" else "pe")
                if target is None:
                    continue
                self._insert_lineage(
                    cell_id=target,
                    deal_id=deal["deal_id"],
                    source_kind="spread_cell",
                    source_ref=f"cell:{spread_cell['cell_id']}",
                    source_cell_id=spread_cell["cell_id"],
                )
                multiple_metric = "ev_ebitda" if metric == "ebitda" else "pe"
                multiple_id = inserted.get(multiple_metric)
                if multiple_id and multiple_id != target:
                    self._insert_lineage(
                        cell_id=multiple_id,
                        deal_id=deal["deal_id"],
                        source_kind="spread_cell",
                        source_ref=f"cell:{spread_cell['cell_id']}",
                        source_cell_id=spread_cell["cell_id"],
                    )

    def _fill_debt(self, deal, version_id: str) -> None:
        try:
            book = book_for(deal["deal_id"])
        except KeyError as exc:
            raise GovError("DEBT_BOOK_MISSING", "DEBT_BOOK_MISSING", deal["deal_id"]) from exc
        for raw in book:
            inst = parse_instrument(raw)
            self.conn.execute(
                """
                INSERT INTO debt_instruments
                (instrument_id, version_id, deal_id, name, indexer, principal_text, maturity_date, spread_text)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    version_id,
                    deal["deal_id"],
                    inst["name"],
                    inst["indexer"],
                    money_text(inst["principal"]),
                    inst["maturity_date"],
                    canonical(inst["spread"]),
                ),
            )
            if inst["indexer"] == "PRE":
                rate = Decimal("0")
                pin = {
                    "series_code": "PRE",
                    "valor": rate,
                    "as_of_date": inst["maturity_date"],
                    "source_sha256": hashlib.sha256(b"PRE").hexdigest(),
                }
            else:
                try:
                    pin = self.indexers.load(inst["indexer"])
                except KeyError as exc:
                    raise GovError(
                        "INDEXER_SNAPSHOT_MISSING",
                        "INDEXER_SNAPSHOT_MISSING",
                        deal["deal_id"],
                    ) from exc
                rate = pin["valor"]
                self._record_kind("sgs", pin["source_sha256"], ".json")
            self.conn.execute(
                """
                INSERT INTO indexer_pins
                (pin_id, version_id, deal_id, indexer, series_code, as_of_date, value_text, source_sha256)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    version_id,
                    deal["deal_id"],
                    inst["indexer"],
                    pin["series_code"],
                    pin["as_of_date"],
                    canonical(pin["valor"]),
                    pin["source_sha256"],
                ),
            )
            outstanding = indexed_balance(inst["principal"], rate, inst["spread"])
            col_key = inst["maturity_date"][:4]
            cells = {
                f"inst.{inst['name']}.principal": (inst["principal"], "money"),
                f"inst.{inst['name']}.indexed": (outstanding, "money"),
                f"inst.{inst['name']}.rate": (rate, "ratio"),
            }
            for row_key, (amount, value_type) in cells.items():
                cell_id = self._insert_cell(
                    version_id=version_id,
                    deal_id=deal["deal_id"],
                    row_key=row_key,
                    col_key=f"FY{col_key}",
                    amount=amount,
                    presence="ZERO" if amount == 0 else "VALUE",
                    value_type=value_type,
                    account_code=None,
                    account_label=row_key,
                )
                self._insert_lineage(
                    cell_id=cell_id,
                    deal_id=deal["deal_id"],
                    source_kind="indexer_series",
                    source_ref=f"sgs:{inst['indexer']}:{pin['source_sha256']}",
                    excerpt_hash=pin["source_sha256"],
                )
        self._fill_debt_ladder(deal["deal_id"], version_id)

    def _record_kind(self, kind: str, digest: str, suffix: str) -> None:
        path = snapshot_root(kind) / f"{digest}{suffix}"
        if path.exists():
            record_snapshot(self.conn, kind, digest, path)

    def _spread_cells_for_comps(self, deal_id: str, is_subject: bool) -> dict[str, sqlite3.Row]:
        if not is_subject:
            return {}
        rows = self.conn.execute(
            """
            SELECT c.* FROM artifact_cells c
            JOIN artifact_versions v ON v.version_id = c.version_id
            JOIN artifacts a ON a.artifact_id = v.artifact_id
            WHERE a.deal_id = ? AND a.artifact_type = 'financial_spread'
              AND c.row_key IN ('3.05', '3.11') AND c.presence IN ('VALUE', 'ZERO')
            ORDER BY v.version_num DESC
            """,
            (deal_id,),
        ).fetchall()
        found: dict[str, sqlite3.Row] = {}
        mapping = {"3.05": "ebitda", "3.11": "earnings"}
        for row in rows:
            key = mapping[row["row_key"]]
            if key not in found and row["amount_text"] is not None:
                found[key] = row
        return found

    def _fill_debt_ladder(self, deal_id: str, version_id: str) -> None:
        instruments = self.conn.execute(
            "SELECT * FROM debt_instruments WHERE version_id = ? ORDER BY maturity_date, name",
            (version_id,),
        ).fetchall()
        by_year: dict[str, list] = {}
        for inst in instruments:
            by_year.setdefault(inst["maturity_date"][:4], []).append(inst)
        for year, rows in by_year.items():
            outstanding = sum((parse_amount(row["principal_text"]) for row in rows), Decimal("0"))
            indexed = Decimal("0")
            source_ids = []
            for row in rows:
                cell = self.conn.execute(
                    """
                    SELECT * FROM artifact_cells
                    WHERE version_id = ? AND row_key = ?
                    """,
                    (version_id, f"inst.{row['name']}.indexed"),
                ).fetchone()
                if cell is None or cell["amount_text"] is None:
                    continue
                indexed += parse_amount(cell["amount_text"])
                source_ids.append(cell)
            col_key = f"FY{year}"
            for suffix, amount in (("outstanding", outstanding), ("indexed", indexed)):
                row_key = f"ladder.{year}.{suffix}"
                cell_id = self._insert_cell(
                    version_id=version_id,
                    deal_id=deal_id,
                    row_key=row_key,
                    col_key=col_key,
                    amount=amount,
                    presence="ZERO" if amount == 0 else "VALUE",
                    value_type="money",
                    account_code=None,
                    account_label=row_key,
                )
                for source in source_ids:
                    self._insert_lineage(
                        cell_id=cell_id,
                        deal_id=deal_id,
                        source_kind="upstream_cell",
                        source_ref=f"cell:{source['cell_id']}",
                        source_cell_id=source["cell_id"],
                    )

    def _presence_and_amount(self, item: dict) -> tuple[str, Decimal | None]:
        presence = str(item.get("presence") or "").upper()
        if presence and presence not in PRESENCE_VALUES:
            raise GovError("INVALID_PRESENCE", "INVALID_PRESENCE")
        if presence in ABSENT_PRESENCE:
            return presence, None
        amount = parse_amount(item.get("amount"))
        if presence == "ZERO" and amount != 0:
            raise GovError("INVALID_PRESENCE", "INVALID_PRESENCE")
        if not presence:
            presence = "ZERO" if amount == 0 else "VALUE"
        return presence, amount

    def _amount_text(self, amount: Decimal | None, value_type: str, presence: str) -> str | None:
        if presence in ABSENT_PRESENCE or amount is None:
            return None
        return canonical(amount) if value_type in {"ratio", "shares"} else money_text(amount)

    def _version_for(self, principal_id: str, artifact_id: str, version_id: str, roles: set[str]):
        version = self.conn.execute(
            "SELECT * FROM artifact_versions WHERE version_id = ? AND artifact_id = ?",
            (version_id, artifact_id),
        ).fetchone()
        if version is None:
            raise not_found()
        artifact = self.conn.execute(
            "SELECT * FROM artifacts WHERE artifact_id = ?", (artifact_id,)
        ).fetchone()
        if artifact is None or artifact["deal_id"] != version["deal_id"]:
            raise not_found()
        self.policy.require_deal(principal_id, version["deal_id"], roles)
        return version

    def _cells(self, version_id: str):
        return self.conn.execute(
            "SELECT * FROM artifact_cells WHERE version_id = ? ORDER BY row_key, col_key",
            (version_id,),
        ).fetchall()

    def _insert_cell(
        self,
        *,
        version_id: str,
        deal_id: str,
        row_key: str,
        col_key: str,
        amount: Decimal | None,
        presence: str,
        value_type: str,
        account_code: str | None,
        account_label: str | None,
    ) -> str:
        cell_id = str(uuid.uuid4())
        amount_text = self._amount_text(amount, value_type, presence)
        unit = "BRL" if value_type == "money" else value_type
        self.conn.execute(
            """
            INSERT INTO artifact_cells (
                cell_id, version_id, deal_id, row_key, col_key, amount_text, presence,
                unit, scale_pow10, currency, value_type, account_code, account_label, is_stale
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 'BRL', ?, ?, ?, 0)
            """,
            (
                cell_id,
                version_id,
                deal_id,
                row_key,
                col_key,
                amount_text,
                presence,
                unit,
                value_type,
                account_code,
                account_label,
            ),
        )
        return cell_id

    def _insert_lineage(
        self,
        *,
        cell_id: str,
        deal_id: str,
        source_kind: str,
        source_ref: str,
        source_cell_id: str | None = None,
        formula_expr: str | None = None,
        excerpt_hash: str | None = None,
        note: str | None = None,
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO lineage_edges (
                edge_id, cell_id, deal_id, source_kind, source_ref, source_cell_id,
                tool_call_id, formula_expr, excerpt_hash, retrieved_at, note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                cell_id,
                deal_id,
                source_kind,
                source_ref,
                source_cell_id,
                tool_call_id.get(),
                formula_expr,
                excerpt_hash,
                utcnow(),
                note,
            ),
        )

    def _attach_dataroom(self, deal_id: str, version_id: str, col_key: str) -> None:
        try:
            payload = self.dataroom.load(deal_id)
        except RuntimeError:
            return
        for doc in payload["docs"]:
            for adj in doc["adjustments"]:
                amount = parse_amount(adj["amount"])
                cell_id = self._insert_cell(
                    version_id=version_id,
                    deal_id=deal_id,
                    row_key=adj["row_key"],
                    col_key=adj.get("col_key") or col_key,
                    amount=amount,
                    presence="VALUE",
                    value_type="money",
                    account_code=None,
                    account_label=doc["label"],
                )
                self._insert_lineage(
                    cell_id=cell_id,
                    deal_id=deal_id,
                    source_kind="dataroom_doc",
                    source_ref=f"dataroom:{doc['doc_id']}",
                    note=adj.get("note"),
                )

    def _mark_dependents_stale(self, version_id: str, row_key: str) -> None:
        rows = self.conn.execute(
            "SELECT cell_id, depends_on FROM artifact_cells WHERE version_id = ?",
            (version_id,),
        ).fetchall()
        for row in rows:
            if not row["depends_on"]:
                continue
            deps = json.loads(row["depends_on"])
            if row_key in deps:
                self.conn.execute(
                    "UPDATE artifact_cells SET is_stale = 1 WHERE cell_id = ?",
                    (row["cell_id"],),
                )

    def _assert_publishable(self, version, rows, artifact_type: str) -> None:
        if any(row["is_stale"] for row in rows):
            raise GovError("STALE_CELLS", "STALE_CELLS", version["deal_id"])
        for row in rows:
            edge = self.conn.execute(
                "SELECT 1 FROM lineage_edges WHERE cell_id = ? LIMIT 1",
                (row["cell_id"],),
            ).fetchone()
            if edge is None:
                raise GovError("LINEAGE_REQUIRED", "LINEAGE_REQUIRED", version["deal_id"])
        if artifact_type == "financial_spread":
            ok, reason = balance_ok(amounts_from_cells(rows))
            if not ok:
                raise GovError(reason, reason, version["deal_id"])
        currencies = {row["currency"] for row in rows}
        if currencies != {"BRL"}:
            raise GovError("UNIT_MISMATCH", "UNIT_MISMATCH", version["deal_id"])

    def _content_hash(self, rows) -> str:
        payload = [
            [row["row_key"], row["col_key"], row["amount_text"], row["presence"]]
            for row in rows
        ]
        blob = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()
