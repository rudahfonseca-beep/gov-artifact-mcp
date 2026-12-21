from __future__ import annotations

import hashlib
import json
import os
from decimal import Decimal
from pathlib import Path

from gov_artifact_mcp.cvm import CvmMarketData
from gov_artifact_mcp.money import parse_amount, scale_factor
from gov_artifact_mcp.paths import fixture_dir
from gov_artifact_mcp.sgs import fetch_sgs_series, parse_sgs_payload
from gov_artifact_mcp.snapshots import store_bytes
from gov_artifact_mcp.vault import EnvVault


class FixtureMarketData:
    def load_spread(self, issuer_key: str, consol: str, cnpj: str | None = None) -> dict:
        path = fixture_dir() / "cvm_industrial_dfp.json"
        raw = path.read_bytes()
        payload = json.loads(raw.decode("utf-8"))
        issuer = payload["issuers"].get(issuer_key)
        if issuer is None:
            raise KeyError(issuer_key)
        rows = issuer["statements"].get(consol)
        if rows is None:
            raise KeyError(consol)
        factor = scale_factor(payload["escala_moeda"])
        accounts = []
        for row in rows:
            filed = parse_amount(row["vl_conta"])
            presence = row.get("presence") or ("ZERO" if filed == 0 else "VALUE")
            accounts.append(
                {
                    "cd_conta": row["cd_conta"],
                    "ds_conta": row["ds_conta"],
                    "vl_conta": filed,
                    "amount_brl": filed * factor,
                    "presence": presence,
                }
            )
        year = str(payload["dt_refer"])[:4]
        return {
            "issuer_key": issuer_key,
            "cnpj": issuer["cnpj"],
            "denom_cia": issuer["denom_cia"],
            "doc_family": payload["doc_family"],
            "doc_type": payload["doc_type"],
            "dt_refer": payload["dt_refer"],
            "ordem_exerc": payload["ordem_exerc"],
            "period_kind": payload["period_kind"],
            "escala_moeda": payload["escala_moeda"],
            "moeda": payload["moeda"],
            "versao": payload["versao"],
            "consol": consol,
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "accounts": accounts,
            "col_key": f"FY{year}",
        }

    def get_prices(self, ticker: str) -> dict:
        return SnapshotPriceSource().get_prices(ticker)


class SnapshotPriceSource:
    def load_spread(self, issuer_key: str, consol: str, cnpj: str | None = None) -> dict:
        raise NotImplementedError("fonte de preço não carrega spreads")

    def get_prices(self, ticker: str) -> dict:
        path = Path(os.environ.get("GOV_PRICE_SNAPSHOT", fixture_dir() / "prices.json"))
        raw = path.read_bytes()
        digest, _stored = store_bytes("prices", raw, ".json")
        payload = json.loads(raw.decode("utf-8"))
        row = payload["tickers"].get(ticker)
        if row is None:
            raise KeyError(ticker)
        parsed = {key: parse_amount(row[key]) for key in ("price", "shares", "net_debt", "ebitda", "earnings")}
        parsed.update(
            {
                "ticker": ticker,
                "as_of_date": payload["as_of_date"],
                "source_sha256": digest,
            }
        )
        return parsed


class SnapshotIndexerSource:
    def __init__(self, live: bool | None = None):
        if live is None:
            mode = os.environ.get("GOV_INDEXER_SOURCE", "").strip().lower()
            live = mode == "live" or (
                not mode and os.environ.get("GOV_MARKET_SOURCE", "fixture").strip().lower() == "live"
            )
        self.live = live

    def load(self, indexer: str) -> dict:
        env_path = os.environ.get("GOV_SGS_SNAPSHOT")
        if env_path:
            raw = Path(env_path).read_bytes()
        elif self.live:
            _raw, parsed = fetch_sgs_series(indexer)
            return parsed
        else:
            raw = (fixture_dir() / "sgs_indexers.json").read_bytes()
        digest, _stored = store_bytes("sgs", raw, ".json")
        parsed = parse_sgs_payload(raw, indexer)
        parsed["source_sha256"] = digest
        return parsed


class DataroomMock:
    def __init__(self, vault: EnvVault | None = None):
        self.vault = vault or EnvVault()

    def load(self, deal_id: str) -> dict:
        secret = self.vault.get("DATAROOM")
        if not secret:
            raise RuntimeError("segredo de dataroom ausente")
        name = "dataroom_atlas.json" if deal_id == "deal_atlas" else "dataroom_boreal.json"
        payload = json.loads((fixture_dir() / name).read_text(encoding="utf-8"))
        if payload["deal_id"] != deal_id:
            raise RuntimeError("deal do dataroom não confere")
        # O segredo é checagem de capacidade e nunca deve ser devolvido.
        _ = hashlib_capability(secret)
        return payload


def hashlib_capability(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def cell_amount_map(spread: dict) -> dict[str, Decimal]:
    return {row["cd_conta"]: row["amount_brl"] for row in spread["accounts"]}


def build_market():
    mode = os.environ.get("GOV_MARKET_SOURCE", "fixture").strip().lower()
    if mode == "fixture":
        return FixtureMarketData()
    if mode == "snapshot":
        return CvmMarketData(live=False)
    if mode == "live":
        return CvmMarketData(live=True)
    raise RuntimeError(f"GOV_MARKET_SOURCE não suportado: {mode}")
