from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_access_token, get_context

from gov_artifact_mcp.auth import build_verifier, principal_from_access_token
from gov_artifact_mcp.callctx import tool_call_id
from gov_artifact_mcp.db import apply_schema, connect
from gov_artifact_mcp.errors import GovError
from gov_artifact_mcp.seed import seed
from gov_artifact_mcp.service import GovService
from gov_artifact_mcp.vault import scrub, scrub_text

READ_TOOLS = {
    "list_deals",
    "get_artifact",
    "get_cell_lineage",
    "query_audit_log",
    "query_published_analytics",
}


def default_db_path() -> Path:
    return Path(os.environ.get("GOV_DB_PATH", "data/gov.sqlite"))


def open_service(db_path: str | Path | None = None) -> GovService:
    conn = connect(db_path or default_db_path())
    apply_schema(conn)
    seed(conn)
    return GovService(conn)


def _request_id() -> str | None:
    try:
        return str(get_context().request_id)
    except RuntimeError:
        return None


def create_server(db_path: str | Path | None = None) -> FastMCP:
    service = open_service(db_path)
    mcp = FastMCP(
        name="gov-artifact-mcp",
        auth=build_verifier(),
        cache_ttl=60,
        cache_scope="private",
    )

    def principal() -> str:
        token = get_access_token()
        if token is None:
            raise ToolError("UNAUTHENTICATED")
        mapped = principal_from_access_token(token)
        with service.lock:
            service.policy.principal(mapped)
        return mapped

    def run(tool_name: str, fn, **kwargs: Any) -> dict:
        pid = None
        token = tool_call_id.set(_request_id())
        try:
            pid = principal()
            with service.lock:
                result = fn(pid, **kwargs)
            if tool_name in READ_TOOLS:
                deal_id = kwargs.get("deal_id")
                if deal_id is None and isinstance(result, dict):
                    deal_id = result.get("deal_id")
                from gov_artifact_mcp import audit

                with service.lock:
                    audit.append_event(
                        service.conn,
                        principal_id=pid,
                        deal_id=deal_id if isinstance(deal_id, str) else None,
                        tool_name=tool_name,
                        action="call",
                        decision="allow",
                        reason_code=None,
                    )
            return scrub(result)
        except GovError as exc:
            with service.lock:
                service.deny_audit(pid, exc.deal_id, tool_name, exc.reason_code)
            raise ToolError(scrub_text(exc.public_message)) from None
        except ToolError:
            raise
        except Exception:
            with service.lock:
                service.deny_audit(pid, kwargs.get("deal_id"), tool_name, "INTERNAL")
            raise ToolError(scrub_text("INTERNAL_ERROR")) from None
        finally:
            tool_call_id.reset(token)

    @mcp.tool
    def list_deals() -> dict:
        """Lista deals do principal autenticado. Membership é resolvida no servidor."""
        return run("list_deals", service.list_deals)

    @mcp.tool
    def create_artifact(
        deal_id: str,
        title: str,
        artifact_type: str = "financial_spread",
        consol: str = "CON",
        as_of_date: str = "2024-12-31",
    ) -> dict:
        """Cria um artefato rascunho. financial_spread carrega dados no formato CVM; comps e debt usam snapshots hasheados."""
        return run(
            "create_artifact",
            service.create_artifact,
            deal_id=deal_id,
            title=title,
            artifact_type=artifact_type,
            consol=consol,
            as_of_date=as_of_date,
        )

    @mcp.tool
    def open_artifact_version(
        artifact_id: str,
        as_of_date: str | None = None,
        consol: str | None = None,
    ) -> dict:
        """Abre um rascunho novo a partir de versão publicada. Linhas publicadas permanecem imutáveis."""
        return run(
            "open_artifact_version",
            service.open_artifact_version,
            artifact_id=artifact_id,
            as_of_date=as_of_date,
            consol=consol,
        )

    @mcp.tool
    def upsert_artifact_cells(artifact_id: str, version_id: str, cells: list[dict]) -> dict:
        """Upsert de células em rascunho. Valores devem ser strings decimais, nunca floats."""
        return run(
            "upsert_artifact_cells",
            service.upsert_artifact_cells,
            artifact_id=artifact_id,
            version_id=version_id,
            cells=cells,
        )

    @mcp.tool
    def compute_derived_cells(
        artifact_id: str,
        version_id: str,
        formulas: dict[str, str] | None = None,
        col_key: str = "FY2024",
    ) -> dict:
        """Calcula células derivadas com linguagem de fórmula Decimal em lista branca."""
        return run(
            "compute_derived_cells",
            service.compute_derived_cells,
            artifact_id=artifact_id,
            version_id=version_id,
            formulas=formulas,
            col_key=col_key,
        )

    @mcp.tool
    def get_artifact(artifact_id: str, version_id: str | None = None) -> dict:
        """Lê um artefato. deal_id é resolvido a partir da linha armazenada."""
        return run(
            "get_artifact",
            service.get_artifact,
            artifact_id=artifact_id,
            version_id=version_id,
        )

    @mcp.tool
    def get_cell_lineage(
        artifact_id: str,
        version_id: str,
        row_key: str,
        col_key: str = "FY2024",
    ) -> dict:
        """Devolve linhagem por célula depois de resolver o deal a partir da célula."""
        return run(
            "get_cell_lineage",
            service.get_cell_lineage,
            artifact_id=artifact_id,
            version_id=version_id,
            row_key=row_key,
            col_key=col_key,
        )

    @mcp.tool
    def publish_artifact_version(artifact_id: str, version_id: str) -> dict:
        """O analista submete pending_review. Um md distinto publica."""
        return run(
            "publish_artifact_version",
            service.publish_artifact_version,
            artifact_id=artifact_id,
            version_id=version_id,
        )

    @mcp.tool
    def query_audit_log(
        deal_id: str | None = None,
        verify_chain: bool = True,
        limit: int = 100,
    ) -> dict:
        """MD vê auditoria do deal. Compliance vê só metadados hasheados."""
        return run(
            "query_audit_log",
            service.query_audit_log,
            deal_id=deal_id,
            verify_chain=verify_chain,
            limit=limit,
        )

    @mcp.tool
    def grant_deal_membership(deal_id: str, member_id: str, role: str) -> dict:
        """MD concede membership. A identidade de quem chama vem do bearer token."""
        return run(
            "grant_deal_membership",
            service.grant_deal_membership,
            deal_id=deal_id,
            member_id=member_id,
            role=role,
        )

    @mcp.tool
    def revoke_deal_membership(deal_id: str, member_id: str) -> dict:
        """MD revoga membership. O próximo pedido é default-deny."""
        return run(
            "revoke_deal_membership",
            service.revoke_deal_membership,
            deal_id=deal_id,
            member_id=member_id,
        )

    @mcp.tool
    def request_wall_cross(
        deal_id: str,
        role: str = "viewer",
        reason: str | None = None,
        hours: int = 8,
    ) -> dict:
        """Pede acesso com prazo a um deal. Um MD distinto deve aprovar."""
        return run(
            "request_wall_cross",
            service.request_wall_cross,
            deal_id=deal_id,
            role=role,
            reason=reason,
            hours=hours,
        )

    @mcp.tool
    def approve_wall_cross(ticket_id: str) -> dict:
        """MD aprova um ticket de wall-cross. Quem pediu não pode aprovar o próprio ticket."""
        return run(
            "approve_wall_cross",
            service.approve_wall_cross,
            ticket_id=ticket_id,
        )

    @mcp.tool
    def query_published_analytics(deal_id: str) -> dict:
        """Lê snapshots Parquet publicados de um deal do qual o chamador participa."""
        return run(
            "query_published_analytics",
            service.query_published_analytics,
            deal_id=deal_id,
        )

    mcp._gov_service = service  # helper de teste; fora da superfície MCP
    return mcp
