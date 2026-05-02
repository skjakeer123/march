-- ============================================
-- POLICY Q&A DATABASE SCHEMA
-- ============================================
-- This schema stores predefined Q&A pairs for each policy
-- Enables instant answers without calling Gemini API

-- Table: policy_qa
-- Stores all predefined question-answer pairs for policies
CREATE TABLE IF NOT EXISTS policy_qa (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_id TEXT NOT NULL,

    -- Question details
    question_number INTEGER NOT NULL,
    question TEXT NOT NULL,
    question_category TEXT NOT NULL,

    -- Answer details
    answer TEXT NOT NULL,
    answer_source TEXT DEFAULT 'gemini',  -- 'gemini', 'structured_data', 'manual'

    -- Metadata
    confidence_score REAL DEFAULT 1.0,  -- Quality/confidence of the answer
    verified BOOLEAN DEFAULT 0,  -- Manually verified answers
    verified_by TEXT,
    verified_date TIMESTAMP,

    -- Search optimization
    question_normalized TEXT NOT NULL,  -- Lowercase, no punctuation for fuzzy matching
    keywords TEXT,  -- JSON array of keywords extracted from question

    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (policy_id) REFERENCES policies(id),
    UNIQUE(policy_id, question_number)
);

-- Indexes for fast search
CREATE INDEX IF NOT EXISTS idx_qa_policy_id ON policy_qa(policy_id);
CREATE INDEX IF NOT EXISTS idx_qa_category ON policy_qa(question_category);
CREATE INDEX IF NOT EXISTS idx_qa_normalized ON policy_qa(question_normalized);
CREATE INDEX IF NOT EXISTS idx_qa_verified ON policy_qa(verified);

-- Table: qa_question_variants
-- Store alternative phrasings of the same question for better matching
CREATE TABLE IF NOT EXISTS qa_question_variants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    qa_id INTEGER NOT NULL,
    variant_question TEXT NOT NULL,
    variant_normalized TEXT NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (qa_id) REFERENCES policy_qa(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_variants_qa_id ON qa_question_variants(qa_id);
CREATE INDEX IF NOT EXISTS idx_variants_normalized ON qa_question_variants(variant_normalized);

-- Table: qa_feedback
-- Track user feedback on Q&A quality
CREATE TABLE IF NOT EXISTS qa_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    qa_id INTEGER NOT NULL,
    user_id TEXT,  -- If available

    feedback_type TEXT NOT NULL,  -- 'helpful', 'not_helpful', 'incorrect', 'incomplete'
    feedback_text TEXT,
    rating INTEGER,  -- 1-5 stars

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (qa_id) REFERENCES policy_qa(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_feedback_qa_id ON qa_feedback(qa_id);
CREATE INDEX IF NOT EXISTS idx_feedback_type ON qa_feedback(feedback_type);

-- Table: qa_generation_log
-- Track Q&A generation runs
CREATE TABLE IF NOT EXISTS qa_generation_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL,
    policy_id TEXT NOT NULL,

    total_questions INTEGER NOT NULL,
    successful_generations INTEGER NOT NULL,
    failed_generations INTEGER NOT NULL,

    generation_started_at TIMESTAMP NOT NULL,
    generation_completed_at TIMESTAMP,
    duration_seconds INTEGER,

    gemini_api_calls INTEGER DEFAULT 0,
    gemini_tokens_used INTEGER DEFAULT 0,

    status TEXT NOT NULL,  -- 'running', 'completed', 'failed'
    error_message TEXT,

    FOREIGN KEY (policy_id) REFERENCES policies(id)
);

CREATE INDEX IF NOT EXISTS idx_gen_log_batch ON qa_generation_log(batch_id);
CREATE INDEX IF NOT EXISTS idx_gen_log_policy ON qa_generation_log(policy_id);
CREATE INDEX IF NOT EXISTS idx_gen_log_status ON qa_generation_log(status);

-- View: qa_statistics
-- Quick statistics on Q&A coverage per policy
CREATE VIEW IF NOT EXISTS qa_statistics AS
SELECT
    p.id AS policy_id,
    p.plan_name,
    p.provider_name,
    COUNT(qa.id) AS total_qa_pairs,
    COUNT(CASE WHEN qa.verified = 1 THEN 1 END) AS verified_qa_pairs,
    AVG(qa.confidence_score) AS avg_confidence,
    COUNT(DISTINCT qa.question_category) AS categories_covered,
    MAX(qa.created_at) AS last_updated
FROM policies p
LEFT JOIN policy_qa qa ON p.id = qa.policy_id
GROUP BY p.id, p.plan_name, p.provider_name;

-- View: popular_questions
-- Most frequently asked question patterns
CREATE VIEW IF NOT EXISTS popular_questions AS
SELECT
    question,
    question_category,
    COUNT(*) AS frequency,
    COUNT(DISTINCT policy_id) AS policies_covered
FROM policy_qa
GROUP BY question, question_category
ORDER BY frequency DESC;
