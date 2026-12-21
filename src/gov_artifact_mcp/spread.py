from __future__ import annotations

from decimal import Decimal

from gov_artifact_mcp.errors import GovError
from gov_artifact_mcp.money import parse_amount

REQUIRED = ("1", "2.01", "2.02", "2.03", "3.01", "3.11")
TOLERANCE = Decimal("0.01")


def balance_ok(amounts: dict[str, Decimal]) -> tuple[bool, str]:
    missing = [code for code in REQUIRED if code not in amounts]
    if missing:
        return False, "MISSING_ACCOUNTS"
    assets = amounts["1"]
    funding = amounts["2.01"] + amounts["2.02"] + amounts["2.03"]
    if abs(assets - funding) > TOLERANCE:
        return False, "BALANCE_SHEET_IDENTITY"
    if "2" in amounts and abs(amounts["2"] - assets) > TOLERANCE:
        return False, "PASSIVO_TOTAL_MISMATCH"
    if "1.01" in amounts and "1.02" in amounts:
        if abs((amounts["1.01"] + amounts["1.02"]) - assets) > TOLERANCE:
            return False, "ASSET_BREAKDOWN"
    if "3.02" in amounts and "3.03" in amounts:
        if abs((amounts["3.01"] + amounts["3.02"]) - amounts["3.03"]) > TOLERANCE:
            return False, "GROSS_PROFIT_SIGN"
    return True, "OK"


def amounts_from_cells(rows: list) -> dict[str, Decimal]:
    out: dict[str, Decimal] = {}
    for row in rows:
        if row["presence"] in {"VALUE", "ZERO"} and row["amount_text"] is not None:
            key = row["account_code"] or row["row_key"]
            out[key] = parse_amount(row["amount_text"])
    return out


def require_balanced(rows: list) -> None:
    ok, reason = balance_ok(amounts_from_cells(rows))
    if not ok:
        raise GovError(reason, reason)
