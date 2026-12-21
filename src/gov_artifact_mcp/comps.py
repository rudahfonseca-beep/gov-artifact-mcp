from __future__ import annotations

import json
from decimal import Decimal

from gov_artifact_mcp.money import parse_amount
from gov_artifact_mcp.paths import fixture_dir


def peers_for(deal_id: str) -> list[str]:
    payload = json.loads((fixture_dir() / "comps_peers.json").read_text(encoding="utf-8"))
    peers = payload.get(deal_id)
    if not peers:
        raise KeyError(deal_id)
    return list(peers)


def multiples(quote: dict) -> dict[str, Decimal]:
    price = parse_amount(quote["price"])
    shares = parse_amount(quote["shares"])
    net_debt = parse_amount(quote["net_debt"])
    ebitda = parse_amount(quote["ebitda"])
    earnings = parse_amount(quote["earnings"])
    equity = price * shares
    enterprise = equity + net_debt
    if ebitda == 0 or earnings == 0 or shares == 0:
        raise ValueError("insumos de comps não podem ser zero")
    return {
        "price": price,
        "shares": shares,
        "net_debt": net_debt,
        "ebitda": ebitda,
        "earnings": earnings,
        "equity_value": equity,
        "enterprise_value": enterprise,
        "ev_ebitda": enterprise / ebitda,
        "pe": equity / earnings,
    }
