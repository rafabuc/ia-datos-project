-- SQLite Schema for VISA Dispute Warehouse Database
-- Version: 1.0.0
-- Date: 2026-02-24

-- Disputes table: Stores historical dispute case data
CREATE TABLE IF NOT EXISTS disputes (
    -- Identifiers
    case_id TEXT PRIMARY KEY,           -- Unique case identifier (e.g., "CASE-2024-001234")
    merchant_id TEXT NOT NULL,          -- Merchant/acquirer ID (e.g., "MERCH-12345")

    -- PII Fields (should be masked before returning)
    cardholder_id TEXT,                 -- Masked cardholder ID (e.g., "CH-****5678")
    card_number TEXT,                   -- Masked card number (e.g., "****1234")
    cardholder_name TEXT,               -- Masked name (e.g., "John D****")

    -- Transaction Details
    transaction_amount REAL NOT NULL,   -- Dispute amount in USD
    transaction_date TEXT NOT NULL,     -- ISO 8601 date (e.g., "2024-01-15")
    dispute_date TEXT NOT NULL,         -- ISO 8601 date (e.g., "2024-02-01")

    -- Dispute Classification
    reason_code TEXT NOT NULL,          -- VISA reason code (e.g., "10.4", "13.1")
    status TEXT NOT NULL,               -- Current status: open, resolved, appealed
    verdict TEXT,                       -- Resolution verdict: issuer, acquirer, split, pending

    -- Resolution Details
    applied_rules TEXT,                 -- JSON array of rule codes (e.g., '["10.4", "13.1"]')
    resolution_date TEXT,               -- ISO 8601 date when resolved
    resolver_identity TEXT,             -- Who resolved it: analyst ID or "SYSTEM"

    -- Evidence
    evidence_provided TEXT,             -- JSON array of evidence types (e.g., '["tracking", "signature"]')

    -- Internal Notes (NOT returned to MCP tools - may contain PII)
    notes TEXT,                         -- Free-text internal notes

    -- Timestamps
    created_at TEXT NOT NULL,           -- ISO 8601 timestamp when record created
    updated_at TEXT NOT NULL,           -- ISO 8601 timestamp when last updated

    -- Constraints
    CHECK (status IN ('open', 'resolved', 'appealed')),
    CHECK (verdict IS NULL OR verdict IN ('issuer', 'acquirer', 'split', 'pending')),
    CHECK (transaction_amount > 0),
    CHECK (transaction_date <= dispute_date)
);

-- Indexes for fast queries
CREATE INDEX IF NOT EXISTS idx_merchant_id ON disputes(merchant_id);
CREATE INDEX IF NOT EXISTS idx_reason_code ON disputes(reason_code);
CREATE INDEX IF NOT EXISTS idx_verdict ON disputes(verdict);
CREATE INDEX IF NOT EXISTS idx_resolution_date ON disputes(resolution_date);
CREATE INDEX IF NOT EXISTS idx_status ON disputes(status);
CREATE INDEX IF NOT EXISTS idx_transaction_date ON disputes(transaction_date);
CREATE INDEX IF NOT EXISTS idx_dispute_date ON disputes(dispute_date);

-- Statistics View: Pre-computed aggregates for reporting
CREATE VIEW IF NOT EXISTS merchant_statistics AS
SELECT
    merchant_id,
    COUNT(*) as total_disputes,
    COUNT(CASE WHEN verdict = 'issuer' THEN 1 END) as issuer_wins,
    COUNT(CASE WHEN verdict = 'acquirer' THEN 1 END) as acquirer_wins,
    COUNT(CASE WHEN verdict = 'split' THEN 1 END) as split_verdicts,
    ROUND(AVG(transaction_amount), 2) as avg_amount,
    MIN(transaction_date) as first_dispute_date,
    MAX(transaction_date) as last_dispute_date
FROM disputes
WHERE status = 'resolved'
GROUP BY merchant_id;

-- Reason Code Distribution View
CREATE VIEW IF NOT EXISTS reason_code_distribution AS
SELECT
    merchant_id,
    reason_code,
    COUNT(*) as count
FROM disputes
GROUP BY merchant_id, reason_code
ORDER BY merchant_id, count DESC;
