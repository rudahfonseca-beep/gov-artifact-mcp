CREATE TABLE IF NOT EXISTS snapshot_objects (
    sha256 TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    relpath TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lineage_exports (
    export_id TEXT PRIMARY KEY,
    cell_id TEXT NOT NULL,
    deal_id TEXT NOT NULL,
    pack_sha256 TEXT NOT NULL,
    relpath TEXT NOT NULL,
    created_at TEXT NOT NULL
);
