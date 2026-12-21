from __future__ import annotations

import csv
import io
import os
import zipfile
from pathlib import Path
from urllib.request import urlopen

from gov_artifact_mcp.money import parse_amount, scale_factor
from gov_artifact_mcp.paths import fixture_dir
from gov_artifact_mcp.snapshots import assert_allowed_url, store_bytes

ISSUER_CNPJ = {
    "atlas": "11222333000181",
    "boreal": "44555666000181",
}


def _cnpj_digits(value: str) -> str:
    return "".join(ch for ch in value if ch.isdigit())


def _decode(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def _read_csv(raw: bytes) -> list[dict[str, str]]:
    text = _decode(raw)
    reader = csv.DictReader(io.StringIO(text), delimiter=";")
    return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in reader]


def _member(zf: zipfile.ZipFile, *needles: str) -> str:
    names = zf.namelist()
    for name in names:
        upper = name.upper()
        if all(needle.upper() in upper for needle in needles):
            return name
    raise FileNotFoundError(" ".join(needles))


class CvmMarketData:
    def __init__(self, live: bool = False, zip_path: Path | None = None):
        self.live = live
        self.zip_path = zip_path

    def load_spread(self, issuer_key: str, consol: str, cnpj: str | None = None) -> dict:
        raw = self._zip_bytes()
        digest, _stored = store_bytes("cvm", raw, ".zip")
        target = _cnpj_digits(cnpj or ISSUER_CNPJ.get(issuer_key, issuer_key))
        suffix = "con" if consol == "CON" else "ind"
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            header_rows = _read_csv(zf.read(_member(zf, "dfp_cia_aberta_", ".csv")))
            # Prefere o arquivo de cabeçalho do documento, não os membros BPA/BPP/DRE.
            header_name = None
            for name in zf.namelist():
                base = Path(name).name.lower()
                if base.startswith("dfp_cia_aberta_") and base.count("_") == 3:
                    header_name = name
                    break
            if header_name:
                header_rows = _read_csv(zf.read(header_name))
            accounts: list[dict] = []
            meta = None
            for stmt in ("bpa", "bpp", "dre"):
                member = _member(zf, f"_{stmt}_{suffix}_")
                for row in _read_csv(zf.read(member)):
                    if _cnpj_digits(row.get("CNPJ_CIA", "")) != target:
                        continue
                    ordem = (row.get("ORDEM_EXERC") or "ULTIMO").upper().replace("Ú", "U")
                    if ordem not in {"ULTIMO", ""}:
                        continue
                    if meta is None:
                        meta = row
                    filed = parse_amount(row["VL_CONTA"].replace(",", "."))
                    accounts.append(
                        {
                            "cd_conta": row["CD_CONTA"],
                            "ds_conta": row["DS_CONTA"],
                            "vl_conta": filed,
                            "amount_brl": filed * scale_factor(row.get("ESCALA_MOEDA") or "UNIDADE"),
                        }
                    )
        if meta is None or not accounts:
            raise KeyError(issuer_key)
        header = next(
            (row for row in header_rows if _cnpj_digits(row.get("CNPJ_CIA", "")) == target),
            meta,
        )
        year = (header.get("DT_REFER") or meta.get("DT_REFER") or "2024-12-31")[:4]
        return {
            "issuer_key": issuer_key,
            "cnpj": target,
            "denom_cia": header.get("DENOM_CIA") or meta.get("DENOM_CIA") or issuer_key,
            "doc_family": "DFP",
            "doc_type": "DFP",
            "dt_refer": header.get("DT_REFER") or meta.get("DT_REFER"),
            "ordem_exerc": meta.get("ORDEM_EXERC") or "ÚLTIMO",
            "period_kind": "annual",
            "escala_moeda": meta.get("ESCALA_MOEDA") or "UNIDADE",
            "moeda": meta.get("MOEDA") or "REAL",
            "versao": int(header.get("VERSAO") or meta.get("VERSAO") or "1"),
            "consol": consol,
            "source_sha256": digest,
            "accounts": accounts,
            "col_key": f"FY{year}",
        }

    def get_prices(self, ticker: str) -> dict:
        raise NotImplementedError("CVM adapter does not serve prices")

    def _zip_bytes(self) -> bytes:
        if self.zip_path is not None:
            return Path(self.zip_path).read_bytes()
        env_path = os.environ.get("GOV_CVM_SNAPSHOT")
        if env_path:
            return Path(env_path).read_bytes()
        bundled = fixture_dir() / "cvm_dfp_mini.zip"
        if not self.live and bundled.is_file():
            return bundled.read_bytes()
        if not self.live:
            raise FileNotFoundError("snapshot CVM ausente; defina GOV_CVM_SNAPSHOT ou GOV_MARKET_SOURCE=fixture")
        year = os.environ.get("GOV_CVM_YEAR", "2024")
        url = f"https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_{year}.zip"
        assert_allowed_url(url)
        with urlopen(url, timeout=60) as response:  # noqa: S310 - host na allowlist
            payload = response.read()
        store_bytes("cvm", payload, ".zip")
        return payload
