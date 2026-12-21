from __future__ import annotations

import os
from pathlib import Path

PKG = Path(__file__).resolve().parent
REPO = PKG.parents[1]


def schema_path() -> Path:
    packaged = PKG / "schema.sql"
    if packaged.exists():
        return packaged
    return REPO / "schema.sql"


def fixture_dir() -> Path:
    packaged = PKG / "fixtures"
    if packaged.is_dir():
        return packaged
    return REPO / "fixtures"


def migrations_dir() -> Path:
    packaged = PKG / "migrations"
    if packaged.is_dir():
        return packaged
    return REPO / "migrations"


def data_dir() -> Path:
    override = os.environ.get("GOV_DATA_DIR")
    if override:
        return Path(override)
    return REPO / "data"
