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
