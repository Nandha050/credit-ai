-- ============================================================
-- Credit AI Platform — PostgreSQL Schema
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- -----------------------------------------------------------
-- 1. Companies
-- -----------------------------------------------------------
CREATE TABLE companies (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(255) NOT NULL,
    cin             VARCHAR(50) UNIQUE,           -- Corporate Identity Number
    pan             VARCHAR(20),
    industry        VARCHAR(100),
    sector          VARCHAR(100),
    incorporation_date DATE,
    registered_address TEXT,
    website         VARCHAR(255),
    promoter_names  TEXT[],                        -- array of promoter names
    loan_amount_requested NUMERIC(18,2),            -- requested loan amount
    loan_purpose    VARCHAR(100),                   -- working_capital, term_loan, capex, etc.
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- -----------------------------------------------------------
-- 2. Documents
-- -----------------------------------------------------------
CREATE TYPE document_type AS ENUM (
    'balance_sheet',
    'profit_loss',
    'cash_flow',
    'gst_return',
    'gstr_2a',
    'gstr_3b',
    'gstr_1',
    'bank_statement',
    'bank_passbook',
    'itr',
    'audit_report',
    'credit_rating',
    'sanction_letter',
    'cma_data',
    'shareholding_pattern',
    'board_resolution',
    'annual_report',
    'mca_filing',
    'valuation_report',
    'cibil_report',
    'project_report',
    'other'
);

CREATE TYPE processing_status AS ENUM (
    'uploaded',
    'processing',
    'parsed',
    'failed'
);

CREATE TABLE documents (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    file_name       VARCHAR(255) NOT NULL,
    file_path       TEXT NOT NULL,
    file_size       BIGINT,
    mime_type       VARCHAR(100),
    doc_type        document_type DEFAULT 'other',
    status          processing_status DEFAULT 'uploaded',
    extracted_text  TEXT,
    parsed_data     JSONB DEFAULT '{}',
    error_message   TEXT,
    uploaded_at     TIMESTAMPTZ DEFAULT NOW(),
    processed_at    TIMESTAMPTZ
);

CREATE INDEX idx_documents_company ON documents(company_id);

-- -----------------------------------------------------------
-- 3. Financial Records
-- -----------------------------------------------------------
CREATE TABLE financial_records (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    fiscal_year     VARCHAR(10) NOT NULL,          -- e.g. '2024-25'
    document_id     UUID REFERENCES documents(id),

    -- Income Statement
    revenue         NUMERIC(18,2),
    cost_of_goods   NUMERIC(18,2),
    gross_profit    NUMERIC(18,2),
    operating_expenses NUMERIC(18,2),
    ebitda          NUMERIC(18,2),
    depreciation    NUMERIC(18,2),
    ebit            NUMERIC(18,2),
    interest_expense NUMERIC(18,2),
    net_profit      NUMERIC(18,2),

    -- Balance Sheet
    total_assets    NUMERIC(18,2),
    current_assets  NUMERIC(18,2),
    fixed_assets    NUMERIC(18,2),
    total_liabilities NUMERIC(18,2),
    current_liabilities NUMERIC(18,2),
    long_term_debt  NUMERIC(18,2),
    equity          NUMERIC(18,2),

    -- Cash Flow
    operating_cash_flow NUMERIC(18,2),
    investing_cash_flow NUMERIC(18,2),
    financing_cash_flow NUMERIC(18,2),

    -- Ratios (computed)
    current_ratio       NUMERIC(8,4),
    debt_equity_ratio   NUMERIC(8,4),
    interest_coverage   NUMERIC(8,4),
    net_profit_margin   NUMERIC(8,4),
    return_on_equity    NUMERIC(8,4),
    return_on_assets    NUMERIC(8,4),

    -- Anomaly flags
    anomaly_flags   JSONB DEFAULT '[]',

    raw_data        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_financials_company ON financial_records(company_id);
CREATE INDEX idx_financials_year ON financial_records(fiscal_year);

-- -----------------------------------------------------------
-- 4. Litigation Cases
-- -----------------------------------------------------------
CREATE TYPE litigation_status AS ENUM ('active', 'resolved', 'dismissed', 'unknown');

CREATE TABLE litigation_cases (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    case_number     VARCHAR(100),
    court           VARCHAR(255),
    case_type       VARCHAR(100),
    status          litigation_status DEFAULT 'unknown',
    filing_date     DATE,
    parties         TEXT,
    summary         TEXT,
    risk_impact     VARCHAR(20) DEFAULT 'medium',  -- low / medium / high / critical
    source_url      TEXT,
    discovered_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_litigation_company ON litigation_cases(company_id);

-- -----------------------------------------------------------
-- 5. News Articles
-- -----------------------------------------------------------
CREATE TYPE sentiment AS ENUM ('positive', 'negative', 'neutral');

CREATE TABLE news_articles (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    title           TEXT NOT NULL,
    source          VARCHAR(255),
    url             TEXT,
    published_at    TIMESTAMPTZ,
    snippet         TEXT,
    full_text       TEXT,
    sentiment       sentiment DEFAULT 'neutral',
    sentiment_score NUMERIC(5,4),
    relevance_score NUMERIC(5,4),
    topics          TEXT[],
    discovered_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_news_company ON news_articles(company_id);
CREATE INDEX idx_news_sentiment ON news_articles(sentiment);

-- -----------------------------------------------------------
-- 6. Risk Scores
-- -----------------------------------------------------------
CREATE TABLE risk_scores (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,

    -- Overall
    overall_score   NUMERIC(5,2) NOT NULL,         -- 0-100
    risk_grade      VARCHAR(5),                    -- AAA, AA, A, BBB, BB, B, C, D

    -- Five Cs breakdown
    character_score NUMERIC(5,2),
    capacity_score  NUMERIC(5,2),
    capital_score   NUMERIC(5,2),
    collateral_score NUMERIC(5,2),
    conditions_score NUMERIC(5,2),

    -- Recommendations
    recommended_amount  NUMERIC(18,2),
    recommended_rate    NUMERIC(5,2),
    recommended_tenure  INTEGER,                   -- months
    decision            VARCHAR(20) DEFAULT 'under_review', -- approve / reject / refer

    -- Explainability
    shap_values     JSONB DEFAULT '{}',
    feature_importance JSONB DEFAULT '[]',
    explanation     TEXT,
    decision_explanation TEXT,                      -- transparent: "Rejected due to X despite Y"
    loan_limit_methodology TEXT,                    -- DSCR-based / revenue-based / equity-based
    risk_reasons    JSONB DEFAULT '[]',             -- list of reason strings

    -- Due-diligence integration
    gst_risk_flag   BOOLEAN DEFAULT FALSE,
    banking_health_score NUMERIC(5,2),
    dd_sentiment_score   NUMERIC(5,2),
    mca_flag_count  INTEGER DEFAULT 0,

    model_version   VARCHAR(50),
    scored_at       TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_risk_company ON risk_scores(company_id);

-- -----------------------------------------------------------
-- 7. CAM Reports
-- -----------------------------------------------------------
CREATE TYPE report_status AS ENUM ('generating', 'ready', 'failed');

CREATE TABLE cam_reports (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    risk_score_id   UUID REFERENCES risk_scores(id),

    title           VARCHAR(255),
    status          report_status DEFAULT 'generating',

    executive_summary TEXT,
    company_profile   JSONB DEFAULT '{}',
    financial_analysis JSONB DEFAULT '{}',
    industry_analysis  JSONB DEFAULT '{}',
    risk_analysis      JSONB DEFAULT '{}',
    recommendation     JSONB DEFAULT '{}',

    word_file_path  TEXT,
    pdf_file_path   TEXT,

    generated_at    TIMESTAMPTZ DEFAULT NOW(),
    approved_by     VARCHAR(255),
    approved_at     TIMESTAMPTZ
);

CREATE INDEX idx_cam_company ON cam_reports(company_id);

-- -----------------------------------------------------------
-- 8. GST Analysis Results
-- -----------------------------------------------------------
CREATE TABLE gst_analysis (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    gstin           VARCHAR(20),
    itc_claimed     NUMERIC(18,2),
    itc_available   NUMERIC(18,2),
    itc_mismatch_pct NUMERIC(5,2),
    revenue_per_gstr1 NUMERIC(18,2),
    revenue_per_gstr3b NUMERIC(18,2),
    revenue_per_books NUMERIC(18,2),
    revenue_consistent BOOLEAN DEFAULT TRUE,
    circular_trading_risk BOOLEAN DEFAULT FALSE,
    risk_flags      JSONB DEFAULT '[]',
    raw_data        JSONB DEFAULT '{}',
    analyzed_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_gst_company ON gst_analysis(company_id);

-- -----------------------------------------------------------
-- 9. Banking Analysis Results
-- -----------------------------------------------------------
CREATE TABLE banking_analysis (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    average_bank_balance NUMERIC(18,2),
    cheque_return_ratio  NUMERIC(5,2),
    emi_obligations      NUMERIC(18,2),
    large_cash_deposits  INTEGER DEFAULT 0,
    monthly_inflow_consistency NUMERIC(5,2),
    circular_transactions_detected BOOLEAN DEFAULT FALSE,
    banking_health_score NUMERIC(5,2),
    risk_flags      JSONB DEFAULT '[]',
    raw_data        JSONB DEFAULT '{}',
    analyzed_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_banking_company ON banking_analysis(company_id);

-- -----------------------------------------------------------
-- 10. MCA / eCourts / Regulatory Findings
-- -----------------------------------------------------------
CREATE TABLE regulatory_findings (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    source          VARCHAR(50) NOT NULL,          -- mca, ecourts, rbi, cibil
    finding_type    VARCHAR(100),                  -- charge, disqualification, nclt_case, etc.
    description     TEXT,
    severity        VARCHAR(20) DEFAULT 'medium',  -- low / medium / high / critical
    raw_data        JSONB DEFAULT '{}',
    discovered_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_regulatory_company ON regulatory_findings(company_id);
CREATE INDEX idx_regulatory_source ON regulatory_findings(source);

-- -----------------------------------------------------------
-- 11. Due Diligence Notes
-- -----------------------------------------------------------
CREATE TABLE due_diligence_notes (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    cam_report_id   UUID REFERENCES cam_reports(id),
    author          VARCHAR(255),
    category        VARCHAR(100),                  -- management, market, financial, legal, other
    content         TEXT NOT NULL,
    attachments     JSONB DEFAULT '[]',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_notes_company ON due_diligence_notes(company_id);

-- -----------------------------------------------------------
-- Trigger: auto-update updated_at
-- -----------------------------------------------------------
CREATE OR REPLACE FUNCTION update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_companies_updated
    BEFORE UPDATE ON companies
    FOR EACH ROW EXECUTE FUNCTION update_modified_column();

CREATE TRIGGER trg_notes_updated
    BEFORE UPDATE ON due_diligence_notes
    FOR EACH ROW EXECUTE FUNCTION update_modified_column();
