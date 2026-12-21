-- ledger gov-artifact-mcp (schema v5)
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS principals (
    principal_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('human', 'service')),
    display_name TEXT NOT NULL,
    is_compliance INTEGER NOT NULL DEFAULT 0 CHECK (is_compliance IN (0, 1)),
    disabled_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS deals (
    deal_id TEXT PRIMARY KEY,
    codename TEXT NOT NULL,
    issuer_key TEXT NOT NULL,
    issuer_cnpj TEXT NOT NULL,
    deal_type TEXT NOT NULL,
    status TEXT NOT NULL,
    classification TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS deal_memberships (
    membership_id INTEGER PRIMARY KEY AUTOINCREMENT,
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    principal_id TEXT NOT NULL REFERENCES principals (principal_id),
    role TEXT NOT NULL CHECK (role IN ('md_owner', 'vp_reviewer', 'analyst_editor', 'viewer')),
    granted_by TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    revoked_by TEXT,
    reason TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_membership_active
    ON deal_memberships (deal_id, principal_id)
    WHERE valid_to IS NULL;

CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id TEXT PRIMARY KEY,
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    artifact_type TEXT NOT NULL CHECK (artifact_type IN ('financial_spread', 'trading_comps', 'debt_maturity')),
    title TEXT NOT NULL,
    created_by TEXT NOT NULL REFERENCES principals (principal_id),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS artifact_versions (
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

CREATE TABLE IF NOT EXISTS artifact_cells (
    cell_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL REFERENCES artifact_versions (version_id),
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    row_key TEXT NOT NULL,
    col_key TEXT NOT NULL,
    amount_text TEXT,
    presence TEXT NOT NULL CHECK (presence IN ('VALUE', 'ZERO', 'NULL', 'NOT_APPLICABLE', 'MISSING_ACCOUNT')),
    unit TEXT NOT NULL,
    scale_pow10 INTEGER NOT NULL,
    currency TEXT NOT NULL,
    value_type TEXT NOT NULL CHECK (value_type IN ('money', 'ratio', 'text', 'shares')),
    account_code TEXT,
    account_label TEXT,
    is_stale INTEGER NOT NULL DEFAULT 0 CHECK (is_stale IN (0, 1)),
    depends_on TEXT,
    formula_expr TEXT,
    UNIQUE (version_id, row_key, col_key)
);

CREATE TABLE IF NOT EXISTS lineage_edges (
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

CREATE TABLE IF NOT EXISTS filing_pins (
    pin_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL REFERENCES artifact_versions (version_id),
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    cnpj TEXT NOT NULL,
    doc_family TEXT NOT NULL,
    doc_type TEXT NOT NULL,
    consol TEXT NOT NULL CHECK (consol IN ('CON', 'IND')),
    dt_refer TEXT NOT NULL,
    versao INTEGER NOT NULL,
    ordem_exerc TEXT NOT NULL,
    period_kind TEXT NOT NULL,
    escala_moeda TEXT NOT NULL,
    moeda TEXT NOT NULL,
    source_sha256 TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS price_pins (
    pin_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL REFERENCES artifact_versions (version_id),
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    ticker TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    source_sha256 TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS debt_instruments (
    instrument_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL REFERENCES artifact_versions (version_id),
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    name TEXT NOT NULL,
    indexer TEXT NOT NULL CHECK (indexer IN ('CDI', 'IPCA', 'SELIC', 'TR', 'PRE')),
    principal_text TEXT NOT NULL,
    maturity_date TEXT NOT NULL,
    spread_text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS indexer_pins (
    pin_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL REFERENCES artifact_versions (version_id),
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    indexer TEXT NOT NULL,
    series_code TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    value_text TEXT NOT NULL,
    source_sha256 TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS review_tickets (
    ticket_id TEXT PRIMARY KEY,
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    version_id TEXT NOT NULL REFERENCES artifact_versions (version_id),
    maker_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('open', 'approved', 'rejected', 'expired')),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    decided_by TEXT,
    decided_at TEXT
);

CREATE TABLE IF NOT EXISTS wall_cross_tickets (
    ticket_id TEXT PRIMARY KEY,
    deal_id TEXT NOT NULL REFERENCES deals (deal_id),
    requester_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('viewer', 'analyst_editor')),
    reason TEXT,
    status TEXT NOT NULL CHECK (status IN ('open', 'approved', 'rejected', 'expired')),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    decided_by TEXT,
    decided_at TEXT
);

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

CREATE TABLE IF NOT EXISTS audit_events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    ts TEXT NOT NULL,
    principal_id TEXT,
    deal_id TEXT,
    tool_name TEXT NOT NULL,
    action TEXT NOT NULL,
    decision TEXT NOT NULL,
    reason_code TEXT,
    ids_hmac TEXT,
    prev_hash TEXT NOT NULL,
    event_hash TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS audit_events_no_update
BEFORE UPDATE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit_events is append-only');
END;

CREATE TRIGGER IF NOT EXISTS audit_events_no_delete
BEFORE DELETE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit_events is append-only');
END;

CREATE TRIGGER IF NOT EXISTS published_version_immutable
BEFORE UPDATE ON artifact_versions
WHEN OLD.status = 'published'
BEGIN
    SELECT RAISE(ABORT, 'published version is immutable');
END;

CREATE TRIGGER IF NOT EXISTS published_cells_no_update
BEFORE UPDATE ON artifact_cells
WHEN (SELECT status FROM artifact_versions WHERE version_id = OLD.version_id) = 'published'
BEGIN
    SELECT RAISE(ABORT, 'published cells are immutable');
END;

CREATE TRIGGER IF NOT EXISTS published_cells_no_delete
BEFORE DELETE ON artifact_cells
WHEN (SELECT status FROM artifact_versions WHERE version_id = OLD.version_id) = 'published'
BEGIN
    SELECT RAISE(ABORT, 'published cells are immutable');
END;

CREATE TRIGGER IF NOT EXISTS lineage_same_deal
BEFORE INSERT ON lineage_edges
WHEN NEW.deal_id != (SELECT deal_id FROM artifact_cells WHERE cell_id = NEW.cell_id)
BEGIN
    SELECT RAISE(ABORT, 'lineage deal_id mismatch');
END;

CREATE TRIGGER IF NOT EXISTS cell_same_deal
BEFORE INSERT ON artifact_cells
WHEN NEW.deal_id != (SELECT deal_id FROM artifact_versions WHERE version_id = NEW.version_id)
BEGIN
    SELECT RAISE(ABORT, 'cell deal_id mismatch');
END;
