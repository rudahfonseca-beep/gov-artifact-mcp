-- Amplia tipos de artefato, consol NA e tipos de origem de linhagem.
PRAGMA foreign_keys = OFF;

CREATE TABLE artifacts_v2 (
    artifact_id TEXT PRIMARY KEY,
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    artifact_type TEXT NOT NULL CHECK (artifact_type IN ('financial_spread', 'trading_comps', 'debt_maturity')),
    title TEXT NOT NULL,
    created_by TEXT NOT NULL REFERENCES principals (principal_id),
    created_at TEXT NOT NULL
);
INSERT INTO artifacts_v2 SELECT * FROM artifacts;
DROP TABLE artifacts;
ALTER TABLE artifacts_v2 RENAME TO artifacts;

CREATE TABLE artifact_versions_v2 (
    version_id TEXT PRIMARY KEY,
    artifact_id TEXT NOT NULL REFERENCES artifacts (artifact_id),
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    version_num INTEGER NOT NULL,
    parent_version_id TEXT REFERENCES artifact_versions (version_id),
    status TEXT NOT NULL CHECK (status IN ('draft', 'pending_review', 'published', 'archived')),
    schema_version TEXT NOT NULL,
    content_hash TEXT,
    created_by TEXT NOT NULL,
    submitted_by TEXT,
    approved_by TEXT,
    agent_model_id TEXT,
    as_of_date TEXT NOT NULL,
    currency TEXT NOT NULL,
    scale_pow10 INTEGER NOT NULL,
    consol TEXT NOT NULL CHECK (consol IN ('CON', 'IND', 'NA')),
    created_at TEXT NOT NULL,
    UNIQUE (artifact_id, version_num)
);
INSERT INTO artifact_versions_v2 SELECT * FROM artifact_versions;
DROP TABLE artifact_versions;
ALTER TABLE artifact_versions_v2 RENAME TO artifact_versions;

CREATE TABLE lineage_edges_v2 (
    edge_id TEXT PRIMARY KEY,
    cell_id TEXT NOT NULL REFERENCES artifact_cells (cell_id),
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    source_kind TEXT NOT NULL CHECK (source_kind IN (
        'cvm_filing', 'dataroom_doc', 'manual_override', 'formula', 'upstream_cell',
        'price_snapshot', 'indexer_series', 'spread_cell'
    )),
    source_ref TEXT NOT NULL,
    source_cell_id TEXT REFERENCES artifact_cells (cell_id),
    tool_call_id TEXT,
    formula_expr TEXT,
    excerpt_hash TEXT,
    retrieved_at TEXT NOT NULL,
    note TEXT
);
INSERT INTO lineage_edges_v2 SELECT * FROM lineage_edges;
DROP TABLE lineage_edges;
ALTER TABLE lineage_edges_v2 RENAME TO lineage_edges;

CREATE TABLE IF NOT EXISTS price_pins (
    pin_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL REFERENCES artifact_versions (version_id),
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    ticker TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    source_sha256 TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS published_version_immutable
BEFORE UPDATE ON artifact_versions
WHEN OLD.status = 'published'
BEGIN
    SELECT RAISE(ABORT, 'published version is immutable');
END;

CREATE TRIGGER IF NOT EXISTS lineage_same_deal
BEFORE INSERT ON lineage_edges
WHEN NEW.deal_id != (SELECT deal_id FROM artifact_cells WHERE cell_id = NEW.cell_id)
BEGIN
    SELECT RAISE(ABORT, 'lineage deal_id mismatch');
END;

PRAGMA foreign_keys = ON;
