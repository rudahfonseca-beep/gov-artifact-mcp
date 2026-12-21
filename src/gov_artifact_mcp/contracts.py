"""Portas plug-in. Adaptadores: IdP JWT, snapshots CVM/preço/SGS, exportação local de linhagem."""

from __future__ import annotations

from typing import Protocol


class SecretVault(Protocol):
    def get(self, name: str) -> str | None: ...

    def names(self) -> list[str]: ...


class PolicyEngine(Protocol):
    def membership_role(self, principal_id: str, deal_id: str) -> str | None: ...

    def is_compliance(self, principal_id: str) -> bool: ...


class LineageExporter(Protocol):
    def export_cell(self, cell_id: str) -> None: ...


class MarketDataSource(Protocol):
    def load_spread(self, issuer_key: str, consol: str, cnpj: str | None = None) -> dict: ...

    def get_prices(self, ticker: str) -> dict: ...


class PriceSnapshotSource(Protocol):
    def get_prices(self, ticker: str) -> dict: ...


class IndexerSnapshotSource(Protocol):
    def load(self, indexer: str) -> dict: ...
