"""Agentes persona MCP determinísticos para gov-artifact-mcp.

São clientes roteirizados, não bots LLM. Cada persona autentica com o
próprio bearer token e exercita Chinese Wall, spread, publicação four-eyes
e projeção de auditoria contra um servidor Streamable HTTP ao vivo.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from dataclasses import dataclass, field
from typing import Any

from fastmcp import Client

DEFAULT_URL = "http://127.0.0.1:8765/mcp"
TOKENS = {
    "analyst_A": os.environ.get("GOV_TOKEN_ANALYST_A", "demo-analyst-a-token"),
    "analyst_B": os.environ.get("GOV_TOKEN_ANALYST_B", "demo-analyst-b-token"),
    "md": os.environ.get("GOV_TOKEN_MD", "demo-md-token"),
    "compliance": os.environ.get("GOV_TOKEN_COMPLIANCE", "demo-compliance-token"),
}


@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


@dataclass
class Report:
    checks: list[Check] = field(default_factory=list)

    def add(self, name: str, ok: bool, detail: str = "") -> None:
        self.checks.append(Check(name, ok, detail))

    @property
    def failed(self) -> list[Check]:
        return [check for check in self.checks if not check.ok]


def _payload(result: Any) -> Any:
    data = getattr(result, "data", result)
    if isinstance(data, str):
        try:
            return json.loads(data)
        except json.JSONDecodeError:
            return data
    return data


def _error_text(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


async def call(client: Client, tool: str, arguments: dict | None = None) -> Any:
    result = await client.call_tool(tool, arguments or {})
    if getattr(result, "is_error", False):
        raise RuntimeError(str(result))
    return _payload(result)


async def expect_error(client: Client, tool: str, arguments: dict | None, needle: str) -> str:
    try:
        data = await call(client, tool, arguments)
    except Exception as exc:
        text = _error_text(exc)
        if needle not in text:
            raise AssertionError(f"esperado {needle!r} em {text}") from exc
        return text
    raise AssertionError(f"{tool} teve sucesso inesperado: {data}")


async def run_agents(url: str) -> Report:
    report = Report()
    secret = os.environ.get("GOV_SECRET_DATAROOM", "local-dataroom-secret")

    try:
        async with Client(url) as bare:
            await call(bare, "list_deals")
        report.add("unauthenticated_list_deals", False, "chamada teve sucesso sem token")
    except Exception as exc:
        report.add("unauthenticated_list_deals", True, _error_text(exc))

    async with Client(url, auth=TOKENS["analyst_A"]) as analyst_a:
        deals = await call(analyst_a, "list_deals")
        ids = [row["deal_id"] for row in deals["deals"]]
        report.add("analyst_A_lists_atlas_only", ids == ["deal_atlas"], str(ids))

        created_a = await call(
            analyst_a,
            "create_artifact",
            {"deal_id": "deal_atlas", "title": "Spread persona Atlas"},
        )
        report.add(
            "analyst_A_creates_atlas_spread",
            created_a.get("status") == "draft" and created_a.get("deal_id") == "deal_atlas",
            json.dumps(created_a),
        )

        computed = await call(
            analyst_a,
            "compute_derived_cells",
            {"artifact_id": created_a["artifact_id"], "version_id": created_a["version_id"]},
        )
        report.add("analyst_A_computes_derived", bool(computed.get("computed")), json.dumps(computed))

        artifact = await call(
            analyst_a,
            "get_artifact",
            {"artifact_id": created_a["artifact_id"], "version_id": created_a["version_id"]},
        )
        blob = json.dumps(artifact)
        report.add("spread_balances", artifact.get("balance_check", {}).get("ok") is True, blob[:300])
        report.add("secret_absent_from_artifact", secret not in blob, "valor do vault vazou" if secret in blob else "limpo")

        lineage = await call(
            analyst_a,
            "get_cell_lineage",
            {
                "artifact_id": created_a["artifact_id"],
                "version_id": created_a["version_id"],
                "row_key": "1",
            },
        )
        kinds = [edge["source_kind"] for edge in lineage.get("lineage", [])]
        report.add("cell_has_cvm_lineage", "cvm_filing" in kinds, str(kinds))

        submitted = await call(
            analyst_a,
            "publish_artifact_version",
            {"artifact_id": created_a["artifact_id"], "version_id": created_a["version_id"]},
        )
        report.add("analyst_A_submits_pending_review", submitted.get("status") == "pending_review", json.dumps(submitted))

        try:
            await expect_error(
                analyst_a,
                "publish_artifact_version",
                {"artifact_id": created_a["artifact_id"], "version_id": created_a["version_id"]},
                "PUBLISH_REQUIRES_CHECKER",
            )
            report.add("analyst_A_cannot_self_publish", True)
        except Exception as exc:
            report.add("analyst_A_cannot_self_publish", False, _error_text(exc))

        try:
            await expect_error(
                analyst_a,
                "create_artifact",
                {"deal_id": "deal_boreal", "title": "cross deal"},
                "ARTIFACT_OR_DEAL_NOT_FOUND",
            )
            report.add("analyst_A_cannot_create_on_boreal", True)
        except Exception as exc:
            report.add("analyst_A_cannot_create_on_boreal", False, _error_text(exc))

        try:
            await expect_error(analyst_a, "query_audit_log", {}, "AUDIT_FORBIDDEN")
            report.add("analyst_A_cannot_query_audit", True)
        except Exception as exc:
            report.add("analyst_A_cannot_query_audit", False, _error_text(exc))

    async with Client(url, auth=TOKENS["analyst_B"]) as analyst_b:
        deals = await call(analyst_b, "list_deals")
        ids = [row["deal_id"] for row in deals["deals"]]
        report.add("analyst_B_lists_boreal_only", ids == ["deal_boreal"], str(ids))

        created_b = await call(
            analyst_b,
            "create_artifact",
            {"deal_id": "deal_boreal", "title": "Boreal persona spread"},
        )
        report.add("analyst_B_creates_boreal_spread", created_b.get("deal_id") == "deal_boreal", json.dumps(created_b))

        try:
            await expect_error(
                analyst_b,
                "get_artifact",
                {"artifact_id": created_a["artifact_id"]},
                "ARTIFACT_OR_DEAL_NOT_FOUND",
            )
            report.add("analyst_B_cannot_read_atlas_artifact", True)
        except Exception as exc:
            report.add("analyst_B_cannot_read_atlas_artifact", False, _error_text(exc))

    async with Client(url, auth=TOKENS["analyst_A"]) as analyst_a:
        try:
            await expect_error(
                analyst_a,
                "get_artifact",
                {"artifact_id": created_b["artifact_id"]},
                "ARTIFACT_OR_DEAL_NOT_FOUND",
            )
            report.add("analyst_A_cannot_read_boreal_artifact", True)
        except Exception as exc:
            report.add("analyst_A_cannot_read_boreal_artifact", False, _error_text(exc))

    async with Client(url, auth=TOKENS["md"]) as md:
        deals = await call(md, "list_deals")
        ids = sorted(row["deal_id"] for row in deals["deals"])
        report.add("md_lists_both_deals", ids == ["deal_atlas", "deal_boreal"], str(ids))

        published = await call(
            md,
            "publish_artifact_version",
            {"artifact_id": created_a["artifact_id"], "version_id": created_a["version_id"]},
        )
        report.add("md_publishes_atlas_after_analyst_submit", published.get("status") == "published", json.dumps(published))

        audit = await call(md, "query_audit_log", {"deal_id": "deal_atlas", "verify_chain": True})
        report.add(
            "md_audit_chain_ok",
            audit.get("chain_ok") is True and audit.get("projection") == "md_deal",
            json.dumps({"chain_ok": audit.get("chain_ok"), "n": len(audit.get("events", []))}),
        )

    async with Client(url, auth=TOKENS["compliance"]) as compliance:
        deals = await call(compliance, "list_deals")
        report.add("compliance_lists_no_deals", deals.get("deals") == [], json.dumps(deals))

        audit = await call(compliance, "query_audit_log", {"verify_chain": True})
        blob = json.dumps(audit)
        hidden = all(token not in blob for token in ("deal_atlas", "deal_boreal", "analyst_A", "Atlas persona"))
        report.add(
            "compliance_audit_is_metadata_only",
            audit.get("projection") == "compliance_metadata" and hidden,
            blob[:400],
        )

        try:
            await expect_error(
                compliance,
                "get_artifact",
                {"artifact_id": created_a["artifact_id"]},
                "ARTIFACT_OR_DEAL_NOT_FOUND",
            )
            report.add("compliance_cannot_read_artifact", True)
        except Exception as exc:
            report.add("compliance_cannot_read_artifact", False, _error_text(exc))

    return report


def print_report(report: Report) -> None:
    for check in report.checks:
        mark = "PASSOU" if check.ok else "FALHOU"
        suffix = f" — {check.detail}" if check.detail and not check.ok else ""
        print(f"{mark}  {check.name}{suffix}")
    print(f"{len(report.checks) - len(report.failed)}/{len(report.checks)} passaram")


def main() -> int:
    parser = argparse.ArgumentParser(description="Roda agentes persona contra o gov-artifact-mcp")
    parser.add_argument("--url", default=os.environ.get("GOV_MCP_URL", DEFAULT_URL))
    args = parser.parse_args()
    report = asyncio.run(run_agents(args.url))
    print_report(report)
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
