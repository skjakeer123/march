-- Schema Migration v2: Health Insurance Policy Database
-- This creates the policies_v2 table with JSON-hybrid structure

-- Drop existing v2 tables if they exist
DROP TABLE IF EXISTS policy_chunks_v2;
DROP TABLE IF EXISTS policies_v2;
DROP TABLE IF EXISTS policies_v2_fts;

-- Main policies table
CREATE TABLE policies_v2 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- =============================================
    -- INDEXED COLUMNS (extracted for fast queries)
    -- =============================================

    -- From provider_information
    provider_id TEXT NOT NULL,
    provider_name TEXT NOT NULL,
    claim_settlement_ratio REAL,
    incurred_claim_ratio REAL,
    solvency_ratio REAL,
    network_hospitals_count INTEGER,
    grievance_ratio REAL,

    -- From policy_identification
    policy_id TEXT UNIQUE NOT NULL,
    plan_name TEXT NOT NULL,
    product_uin TEXT NOT NULL,
    policy_category TEXT,
    plan_variant TEXT,
    effective_date DATE,
    version TEXT,

    -- From core_financials
    sum_insured_min INTEGER,
    sum_insured_max INTEGER,
    indicative_premium REAL,
    premium_value REAL,            -- ADDED FIELD for premium amount
    tax_benefit_80d BOOLEAN DEFAULT 1,
    free_look_period_days INTEGER DEFAULT 15,
    grace_period_days INTEGER DEFAULT 30,

    -- From waiting_periods
    initial_waiting_days INTEGER DEFAULT 30,
    ped_waiting_months INTEGER DEFAULT 48,
    specific_ailments_months INTEGER DEFAULT 24,
    maternity_waiting_months INTEGER,

    -- From hospitalization_limits.room_rent
    room_rent_limit_type TEXT,
    room_rent_limit_value REAL,
    room_rent_category TEXT,

    -- From cost_sharing.copay
    copay_applicable BOOLEAN DEFAULT 0,
    copay_base_percentage REAL,

    -- Quick filter flags (derived from coverage_benefits)
    has_maternity_cover BOOLEAN DEFAULT 0,
    has_opd_cover BOOLEAN DEFAULT 0,
    has_restoration_benefit BOOLEAN DEFAULT 0,
    has_no_claim_bonus BOOLEAN DEFAULT 0,
    has_daycare_procedures BOOLEAN DEFAULT 0,
    has_domiciliary BOOLEAN DEFAULT 0,
    has_air_ambulance BOOLEAN DEFAULT 0,
    has_mental_health BOOLEAN DEFAULT 0,

    -- =============================================
    -- JSON COLUMNS (store full nested structures)
    -- =============================================

    provider_information JSON,
    policy_identification JSON,
    eligibility_criteria JSON,
    core_financials JSON,
    hospitalization_limits JSON,
    coverage_benefits JSON,
    no_claim_bonus JSON,
    waiting_periods JSON,
    cost_sharing JSON,
    disease_sublimits JSON,
    exclusions JSON,
    addons_and_riders JSON,
    claim_process JSON,
    portability JSON,
    metadata JSON,

    -- Full document for RAG
    full_policy_json JSON NOT NULL,

    -- Source tracking
    source_file TEXT,

    -- Timestamps
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =============================================
-- INDEXES
-- =============================================

CREATE INDEX idx_v2_provider ON policies_v2(provider_name);
CREATE INDEX idx_v2_provider_id ON policies_v2(provider_id);
CREATE INDEX idx_v2_category ON policies_v2(policy_category);
CREATE INDEX idx_v2_sum_insured ON policies_v2(sum_insured_min, sum_insured_max);
CREATE INDEX idx_v2_csr ON policies_v2(claim_settlement_ratio DESC);
CREATE INDEX idx_v2_hospitals ON policies_v2(network_hospitals_count DESC);
CREATE INDEX idx_v2_premium ON policies_v2(premium_value);
CREATE INDEX idx_v2_uin ON policies_v2(product_uin);
CREATE INDEX idx_v2_maternity ON policies_v2(has_maternity_cover);
CREATE INDEX idx_v2_opd ON policies_v2(has_opd_cover);
CREATE INDEX idx_v2_waiting ON policies_v2(ped_waiting_months, initial_waiting_days);

-- Full-text search on plan names
CREATE VIRTUAL TABLE IF NOT EXISTS policies_v2_fts USING fts5(
    plan_name,
    provider_name,
    policy_category,
    content='policies_v2',
    content_rowid='id'
);

-- Triggers to keep FTS in sync
CREATE TRIGGER policies_v2_ai AFTER INSERT ON policies_v2 BEGIN
    INSERT INTO policies_v2_fts(rowid, plan_name, provider_name, policy_category)
    VALUES (new.id, new.plan_name, new.provider_name, new.policy_category);
END;

CREATE TRIGGER policies_v2_ad AFTER DELETE ON policies_v2 BEGIN
    INSERT INTO policies_v2_fts(policies_v2_fts, rowid, plan_name, provider_name, policy_category)
    VALUES ('delete', old.id, old.plan_name, old.provider_name, old.policy_category);
END;

CREATE TRIGGER policies_v2_au AFTER UPDATE ON policies_v2 BEGIN
    INSERT INTO policies_v2_fts(policies_v2_fts, rowid, plan_name, provider_name, policy_category)
    VALUES ('delete', old.id, old.plan_name, old.provider_name, old.policy_category);
    INSERT INTO policies_v2_fts(rowid, plan_name, provider_name, policy_category)
    VALUES (new.id, new.plan_name, new.provider_name, new.policy_category);
END;

-- Policy chunks table for RAG embeddings
CREATE TABLE policy_chunks_v2 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_id TEXT NOT NULL,
    chunk_id TEXT UNIQUE,
    chunk_text TEXT NOT NULL,
    chunk_type TEXT CHECK(chunk_type IN (
        'coverage', 'exclusion', 'claim_process',
        'definitions', 'waiting_periods', 'sublimits', 'general_terms'
    )),
    embedding BLOB,
    source_document_id TEXT,
    source_page_numbers JSON,
    related_schema_fields JSON,
    word_count INTEGER,
    metadata JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (policy_id) REFERENCES policies_v2(policy_id)
);

CREATE INDEX idx_chunks_v2_policy ON policy_chunks_v2(policy_id);
CREATE INDEX idx_chunks_v2_type ON policy_chunks_v2(chunk_type);

-- View for quick policy summary
CREATE VIEW IF NOT EXISTS policy_summary_v2 AS
SELECT
    policy_id,
    plan_name,
    provider_name,
    policy_category,
    claim_settlement_ratio,
    network_hospitals_count,
    solvency_ratio,
    sum_insured_min,
    sum_insured_max,
    room_rent_limit_type,
    copay_applicable,
    copay_base_percentage,
    has_maternity_cover,
    has_opd_cover,
    has_restoration_benefit,
    initial_waiting_days,
    ped_waiting_months
FROM policies_v2;
