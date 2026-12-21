from __future__ import annotations

import json
from decimal import Decimal
from urllib.request import urlopen

from gov_artifact_mcp.money import parse_amount
from gov_artifact_mcp.snapshots import assert_allowed_url, store_bytes

SERIES_CODES = {
    "CDI": "12",
    "SELIC": "11",
    "IPCA": "433",
    "TR": "226",
}


def _as_rate(valor: Decimal) -> Decimal:
    if valor.copy_abs() >= 1:
        return valor / Decimal("100")
    return valor


def parse_sgs_payload(raw: bytes, indexer: str) -> dict:
    payload = json.loads(raw.decode("utf-8"))
    if isinstance(payload, dict) and "series" in payload:
        row = payload["series"].get(indexer)
        if row is None:
            raise KeyError(indexer)
        return {
            "indexer": indexer,
            "series_code": str(row["code"]),
            "valor": parse_amount(row["valor"]),
            "as_of_date": payload["as_of_date"],
        }
    if not isinstance(payload, list) or not payload:
        raise ValueError("payload SGS deve ser uma lista não vazia")
    last = payload[-1]
    valor = parse_amount(str(last["valor"]).replace(",", "."))
    data = str(last.get("data") or "")
    if "/" in data:
        day, month, year = data.split("/")
        as_of = f"{year}-{month}-{day}"
    else:
        as_of = data or "1970-01-01"
    return {
        "indexer": indexer,
        "series_code": SERIES_CODES[indexer],
        "valor": _as_rate(valor),
        "as_of_date": as_of,
    }


def fetch_sgs_series(indexer: str) -> tuple[bytes, dict]:
    code = SERIES_CODES[indexer]
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados/ultimos/1?formato=json"
    assert_allowed_url(url)
    with urlopen(url, timeout=30) as response:  # noqa: S310 - host na allowlist
        raw = response.read()
    digest, _path = store_bytes("sgs", raw, ".json")
    parsed = parse_sgs_payload(raw, indexer)
    parsed["source_sha256"] = digest
    return raw, parsed
