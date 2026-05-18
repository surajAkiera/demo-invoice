-- ============================================================
-- AARAMA VENTURES - E-INVOICING PLATFORM
-- Schema: 001_schema.sql
-- Description: Core tables for multi-tenant e-invoicing system
-- Database: PostgreSQL 16
-- Created: Session 01 - Project Airborne (Landing Gear)
-- ============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- 1. TENANTS
-- Master table for multi-tenant isolation
-- ============================================================
CREATE TABLE tenants (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(255) NOT NULL,
    trade_name      VARCHAR(255),
    trn             VARCHAR(15) NOT NULL UNIQUE,  -- UAE Tax Registration Number
    email           VARCHAR(255) NOT NULL,
    phone           VARCHAR(20),
    address_line1   VARCHAR(500),
    address_line2   VARCHAR(500),
    city            VARCHAR(100),
    emirate         VARCHAR(50),
    country_code    CHAR(2) DEFAULT 'AE',
    postal_code     VARCHAR(20),
    
    -- Configuration (flexible JSONB for tenant-specific settings)
    config          JSONB NOT NULL DEFAULT '{
        "default_vat_rate": 5.0,
        "default_currency": "AED",
        "auto_submit": false,
        "exception_auto_resolve": true,
        "max_agent_retries": 3,
        "notification_email": true,
        "notification_webhook": null,
        "asp_provider": "cleartax",
        "ocr_confidence_threshold": 0.75
    }'::jsonb,
    
    -- Subscription & billing
    plan            VARCHAR(50) NOT NULL DEFAULT 'trial',  -- trial, starter, professional, enterprise
    monthly_invoice_limit INTEGER DEFAULT 100,
    
    -- Status
    is_active       BOOLEAN NOT NULL DEFAULT true,
    onboarded_at    TIMESTAMPTZ,
    
    -- Audit
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 2. USERS
-- Platform users with role-based access per tenant
-- ============================================================
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    
    email           VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    password_hash VARCHAR(64),
    auth0_id        VARCHAR(255) UNIQUE,       -- External auth provider ID
    api_key_hash    VARCHAR(64),               -- SHA-256 of API key for M2M auth
    
    role            VARCHAR(20) NOT NULL DEFAULT 'user' 
                    CHECK (role IN ('super_admin', 'admin', 'user', 'viewer')),
    
    is_active       BOOLEAN NOT NULL DEFAULT true,
    last_login_at   TIMESTAMPTZ,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(tenant_id, email)
);

-- ============================================================
-- 3. VENDORS
-- Supplier/vendor master data per tenant
-- ============================================================
CREATE TABLE vendors (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    
    name            VARCHAR(255) NOT NULL,
    trade_name      VARCHAR(255),
    trn             VARCHAR(15),               -- Vendor's TRN (nullable for non-VAT registered)
    
    -- Contact
    email           VARCHAR(255),
    phone           VARCHAR(20),
    contact_person  VARCHAR(255),
    
    -- Address
    address_line1   VARCHAR(500),
    city            VARCHAR(100),
    country_code    CHAR(2) DEFAULT 'AE',
    
    -- Performance tracking
    performance_score   DECIMAL(5,2) DEFAULT 100.00,  -- 0-100 score
    total_invoices      INTEGER DEFAULT 0,
    total_exceptions    INTEGER DEFAULT 0,
    avg_processing_secs DECIMAL(10,2) DEFAULT 0,
    
    -- Status
    is_active       BOOLEAN NOT NULL DEFAULT true,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(tenant_id, trn)
);

-- ============================================================
-- 4. INVOICES
-- Core invoice records with lifecycle state tracking
-- ============================================================
CREATE TABLE invoices (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    vendor_id       UUID REFERENCES vendors(id) ON DELETE SET NULL,
    
    -- Invoice identification
    invoice_number  VARCHAR(100) NOT NULL,
    invoice_uuid    UUID NOT NULL DEFAULT uuid_generate_v4(),  -- Unique ID for FTA
    
    -- Document type: 380=Invoice, 381=Credit Note, 383=Debit Note
    document_type_code VARCHAR(3) NOT NULL DEFAULT '380'
                    CHECK (document_type_code IN ('380', '381', '383')),
    
    -- Dates
    invoice_date    DATE NOT NULL,
    due_date        DATE,
    tax_point_date  DATE,
    
    -- Amounts (all in invoice currency)
    currency_code   CHAR(3) NOT NULL DEFAULT 'AED',
    subtotal        DECIMAL(15,2) NOT NULL DEFAULT 0,
    total_vat       DECIMAL(15,2) NOT NULL DEFAULT 0,
    total_amount    DECIMAL(15,2) NOT NULL DEFAULT 0,
    
    -- Buyer details (may differ from tenant for intermediary scenarios)
    buyer_name      VARCHAR(255),
    buyer_trn       VARCHAR(15),
    
    -- State machine
    state           VARCHAR(20) NOT NULL DEFAULT 'RECEIVED'
                    CHECK (state IN (
                        'RECEIVED', 'PARSING', 'PARSED', 'VALIDATING',
                        'VALID', 'INVALID', 'EXCEPTION', 'MANUAL_REVIEW',
                        'ENRICHING', 'READY', 'SUBMITTING', 'SUBMITTED',
                        'ACCEPTED', 'REJECTED'
                    )),
    
    -- Source tracking
    source_type     VARCHAR(20) NOT NULL DEFAULT 'api'
                    CHECK (source_type IN ('api', 'sftp', 'email', 'upload', 'erp_sap', 'erp_oracle', 'erp_dynamics', 'erp_legacy')),
    source_file     VARCHAR(500),              -- Original filename if uploaded
    
    -- OCR metadata
    ocr_confidence  DECIMAL(4,3),              -- 0.000 to 1.000
    ocr_processed   BOOLEAN DEFAULT false,
    
    -- Raw and structured data
    raw_data        JSONB,                     -- Original data as received
    ubl_xml         TEXT,                      -- Generated UBL 2.1 XML
    
    -- QR code and crypto
    qr_code_data    TEXT,                      -- TLV-encoded QR data
    crypto_stamp    VARCHAR(64),               -- SHA-256 hash
    
    -- Processing metadata
    processing_started_at TIMESTAMPTZ,
    processing_completed_at TIMESTAMPTZ,
    
    -- Audit
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by      UUID REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================
-- 5. INVOICE_LINES
-- Individual line items on each invoice
-- ============================================================
CREATE TABLE invoice_lines (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    invoice_id      UUID NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    
    line_number     INTEGER NOT NULL,
    
    -- Item details
    description     VARCHAR(1000) NOT NULL,
    item_code       VARCHAR(100),
    unit_code       VARCHAR(10) DEFAULT 'EA',  -- UN/ECE Recommendation 20
    
    -- Amounts
    quantity        DECIMAL(12,4) NOT NULL DEFAULT 1,
    unit_price      DECIMAL(15,4) NOT NULL,
    line_total      DECIMAL(15,2) NOT NULL,    -- quantity * unit_price
    
    -- VAT
    vat_category    VARCHAR(5) NOT NULL DEFAULT 'S'
                    CHECK (vat_category IN ('S', 'Z', 'E', 'O')),  -- Standard, Zero, Exempt, Out-of-scope
    vat_rate        DECIMAL(5,2) NOT NULL DEFAULT 5.00,
    vat_amount      DECIMAL(15,2) NOT NULL DEFAULT 0,
    
    -- Discount
    discount_amount DECIMAL(15,2) DEFAULT 0,
    discount_reason VARCHAR(255),
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(invoice_id, line_number)
);

-- ============================================================
-- 6. VALIDATION_RESULTS
-- Per-rule validation outcomes for each invoice
-- ============================================================
CREATE TABLE validation_results (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    invoice_id      UUID NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    
    -- Rule identification
    rule_id         VARCHAR(20) NOT NULL,      -- e.g., 'FTA-001', 'PEPPOL-003'
    rule_category   VARCHAR(20) NOT NULL
                    CHECK (rule_category IN ('FTA', 'PEPPOL', 'ARITHMETIC', 'BUSINESS', 'CUSTOM')),
    
    -- Result
    passed          BOOLEAN NOT NULL,
    severity        VARCHAR(10) NOT NULL DEFAULT 'ERROR'
                    CHECK (severity IN ('INFO', 'WARNING', 'ERROR', 'CRITICAL')),
    
    -- Error details
    error_code      VARCHAR(50),
    error_message   TEXT,
    field_path      VARCHAR(255),              -- JSON path to the problematic field
    expected_value  TEXT,
    actual_value    TEXT,
    
    -- Metadata
    validated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    engine_version  VARCHAR(20) DEFAULT '1.0.0'
);

-- ============================================================
-- 7. EXCEPTIONS
-- AI agent exception handling records
-- ============================================================
CREATE TABLE exceptions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    invoice_id      UUID NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    
    -- Exception details
    exception_type  VARCHAR(30) NOT NULL
                    CHECK (exception_type IN (
                        'VALIDATION_FAILURE', 'OCR_LOW_CONFIDENCE',
                        'MISSING_DATA', 'AMOUNT_MISMATCH', 'TRN_INVALID',
                        'FRAUD_FLAGGED', 'ASP_REJECTION', 'OTHER'
                    )),
    
    -- Agent handling
    agent_action    VARCHAR(20) NOT NULL DEFAULT 'PENDING'
                    CHECK (agent_action IN (
                        'PENDING', 'AUTO_RESOLVED', 'PARTIALLY_RESOLVED',
                        'ESCALATED', 'MANUAL_RESOLVED', 'REJECTED'
                    )),
    
    resolution_details JSONB,                  -- What the agent did
    agent_attempts  INTEGER DEFAULT 0,
    confidence_score DECIMAL(4,3),             -- Agent's confidence in resolution
    
    -- Human review
    assigned_to     UUID REFERENCES users(id) ON DELETE SET NULL,
    reviewer_notes  TEXT,
    
    -- Vendor communication
    vendor_comms_id UUID,                      -- Link to vendor communication if sent
    
    -- Priority & status
    priority        VARCHAR(10) NOT NULL DEFAULT 'MEDIUM'
                    CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    status          VARCHAR(15) NOT NULL DEFAULT 'OPEN'
                    CHECK (status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')),
    
    -- Timestamps
    opened_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 8. ASP_SUBMISSIONS
-- Records of invoice submissions to Accredited Service Providers
-- ============================================================
CREATE TABLE asp_submissions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    invoice_id      UUID NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    
    -- ASP details
    asp_provider    VARCHAR(30) NOT NULL
                    CHECK (asp_provider IN ('cleartax', 'flick', 'cygnet', 'aarama')),
    
    -- Request
    request_payload JSONB,
    request_sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Response
    response_payload JSONB,
    response_received_at TIMESTAMPTZ,
    
    -- ASP tracking
    asp_reference_id VARCHAR(255),             -- ASP's internal reference
    asp_status      VARCHAR(20) NOT NULL DEFAULT 'PENDING'
                    CHECK (asp_status IN (
                        'PENDING', 'SUBMITTED', 'ACCEPTED', 'REJECTED',
                        'ERROR', 'TIMEOUT', 'CANCELLED'
                    )),
    
    -- Error handling
    error_code      VARCHAR(50),
    error_message   TEXT,
    retry_count     INTEGER DEFAULT 0,
    max_retries     INTEGER DEFAULT 3,
    next_retry_at   TIMESTAMPTZ,
    
    -- Network details
    peppol_message_id VARCHAR(255),
    fta_submission_id VARCHAR(255),
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 9. AUDIT_LOG
-- Immutable audit trail for all entity changes
-- ============================================================
CREATE TABLE audit_log (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    
    -- What changed
    entity_type     VARCHAR(30) NOT NULL,      -- 'invoice', 'vendor', 'exception', etc.
    entity_id       UUID NOT NULL,
    
    -- Action
    action          VARCHAR(20) NOT NULL
                    CHECK (action IN (
                        'CREATE', 'UPDATE', 'DELETE', 'STATE_CHANGE',
                        'VALIDATION', 'AGENT_ACTION', 'SUBMISSION',
                        'LOGIN', 'API_CALL'
                    )),
    
    -- Who
    actor_type      VARCHAR(10) NOT NULL DEFAULT 'user'
                    CHECK (actor_type IN ('user', 'system', 'agent', 'api_key')),
    actor_id        UUID,                      -- User ID or null for system
    actor_label     VARCHAR(255),              -- Human-readable: "john@example.com" or "exception_agent"
    
    -- Change details
    diff            JSONB,                     -- {"field": {"old": "x", "new": "y"}}
    metadata        JSONB,                     -- Additional context
    
    -- IP and request context
    ip_address      INET,
    request_id      UUID,                      -- Correlation ID for request tracing
    
    -- Timestamp (immutable - no updated_at)
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 10. INVOICE_STATE_HISTORY
-- Complete state transition log for every invoice
-- ============================================================
CREATE TABLE invoice_state_history (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    invoice_id      UUID NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    
    from_state      VARCHAR(20),               -- NULL for initial state
    to_state        VARCHAR(20) NOT NULL,
    
    trigger         VARCHAR(50) NOT NULL,      -- What caused the transition
    details         JSONB,                     -- Additional context
    
    actor_type      VARCHAR(10) NOT NULL DEFAULT 'system',
    actor_id        UUID,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- UPDATED_AT TRIGGER FUNCTION
-- Automatically updates updated_at on row modification
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to all tables with updated_at
CREATE TRIGGER update_tenants_updated_at BEFORE UPDATE ON tenants FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_vendors_updated_at BEFORE UPDATE ON vendors FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_invoices_updated_at BEFORE UPDATE ON invoices FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_exceptions_updated_at BEFORE UPDATE ON exceptions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_asp_submissions_updated_at BEFORE UPDATE ON asp_submissions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
