from __future__ import annotations

import json
from decimal import Decimal

from gov_artifact_mcp.money import parse_amount
from gov_artifact_mcp.paths import fixture_dir

INDEXERS = {"CDI", "IPCA", "SELIC", "TR", "PRE"}


def book_for(deal_id: str) -> list[dict]:
    payload = json.loads((fixture_dir() / "debt_books.json").read_text(encoding="utf-8"))
    rows = payload.get(deal_id)
    if not rows:
        raise KeyError(deal_id)
    return list(rows)


def indexed_balance(principal: Decimal, indexer_rate: Decimal, spread: Decimal) -> Decimal:
    return principal * (Decimal("1") + indexer_rate + spread)


def parse_instrument(row: dict) -> dict:
    indexer = str(row["indexer"]).upper()
    if indexer not in INDEXERS:
        raise ValueError(f"indexador não suportado: {indexer}")
    return {
        "name": str(row["name"]),
        "indexer": indexer,
        "principal": parse_amount(row["principal"]),
        "maturity_date": str(row["maturity_date"]),
        "spread": parse_amount(row["spread"]),
    }
