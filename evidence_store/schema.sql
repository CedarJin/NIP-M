-- NIP-M evidence store schema (PostgreSQL 15 compatible)

CREATE TABLE IF NOT EXISTS expert_reviews (
    review_id TEXT PRIMARY KEY,
    trace_id TEXT NOT NULL,
    evidence_scope TEXT NOT NULL,
    decision TEXT NOT NULL,
    rationale TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    adjudication_status TEXT NOT NULL DEFAULT 'pending',
    reviewed_object JSONB NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key TEXT NOT NULL UNIQUE,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS review_promotions (
    promotion_id TEXT PRIMARY KEY,
    review_id TEXT NOT NULL REFERENCES expert_reviews(review_id),
    target_asset TEXT NOT NULL,
    promotion_status TEXT NOT NULL DEFAULT 'queued',
    promoted_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    approved_by TEXT,
    promoted_at TIMESTAMPTZ,
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_expert_reviews_trace_id ON expert_reviews(trace_id);
CREATE INDEX IF NOT EXISTS idx_expert_reviews_scope ON expert_reviews(evidence_scope);
