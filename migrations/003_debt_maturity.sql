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
