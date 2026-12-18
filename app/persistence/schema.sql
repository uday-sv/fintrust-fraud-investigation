PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS cases (
    case_id TEXT PRIMARY KEY CHECK (case_id GLOB 'BFS-FRD-[0-9][0-9][0-9][0-9]'),
    customer_id TEXT NOT NULL CHECK (customer_id GLOB 'CUST-[0-9][0-9][0-9][0-9]'),
    transaction_id TEXT NOT NULL CHECK (transaction_id GLOB 'TXN-[0-9][0-9][0-9][0-9][0-9]'),
    allegation_type TEXT NOT NULL CHECK (allegation_type IN ('unauthorized', 'duplicate', 'suspicious')),
    complaint_text TEXT NOT NULL CHECK (length(complaint_text) <= 4000),
    amount TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (currency GLOB '[A-Z][A-Z][A-Z]'),
    channel TEXT NOT NULL,
    merchant_or_beneficiary TEXT NOT NULL,
    transaction_timestamp TEXT NOT NULL,
    transaction_status TEXT NOT NULL,
    customer_reported_location TEXT NOT NULL,
    transaction_associated_location TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN (
            'CASE_CREATED',
            'INVESTIGATING',
            'PENDING_ANALYST_REVIEW',
            'INVESTIGATION_FAILED',
            'ANALYST_APPROVED',
            'ANALYST_REJECTED'
        )
    ),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS decisions (
    case_id TEXT PRIMARY KEY REFERENCES cases(case_id),
    analyst_identity TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('APPROVE', 'REJECT')),
    rationale TEXT NOT NULL CHECK (length(rationale) >= 20),
    final_route TEXT NOT NULL CHECK (
        final_route IN (
            'ESCALATE_TO_FRAUD_INVESTIGATION',
            'REQUEST_CUSTOMER_VERIFICATION',
            'STANDARD_DISPUTE_REVIEW',
            'INSUFFICIENT_EVIDENCE_HOLD'
        )
    ),
    created_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS decisions_block_update
BEFORE UPDATE ON decisions
BEGIN
    SELECT RAISE(ABORT, 'decisions are immutable');
END;

CREATE TRIGGER IF NOT EXISTS decisions_block_delete
BEFORE DELETE ON decisions
BEGIN
    SELECT RAISE(ABORT, 'decisions are immutable');
END;

CREATE TABLE IF NOT EXISTS investigation_results (
    case_id TEXT NOT NULL REFERENCES cases(case_id),
    runtime TEXT NOT NULL CHECK (runtime IN ('langgraph', 'adk')),
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (case_id, runtime)
);

CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    case_id TEXT NOT NULL,
    sequence INTEGER NOT NULL UNIQUE,
    timestamp TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    event_hash TEXT NOT NULL UNIQUE
);

CREATE TRIGGER IF NOT EXISTS audit_events_block_update
BEFORE UPDATE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit_events is append-only');
END;

CREATE TRIGGER IF NOT EXISTS audit_events_block_delete
BEFORE DELETE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit_events is append-only');
END;

CREATE TABLE IF NOT EXISTS llm_daily_usage (
    call_date TEXT PRIMARY KEY,
    calls INTEGER NOT NULL CHECK (calls >= 0)
);

CREATE INDEX IF NOT EXISTS idx_cases_customer_status ON cases(customer_id, status);
CREATE INDEX IF NOT EXISTS idx_audit_events_case ON audit_events(case_id, sequence);
