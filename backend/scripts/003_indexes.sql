-- ============================================================
-- AARAMA VENTURES - E-INVOICING PLATFORM
-- Schema: 003_indexes.sql
-- Description: Performance indexes for all query patterns
--
-- INDEX NAMING CONVENTION: idx_{table}_{columns}
-- ============================================================

-- ============================================================
-- TENANTS
-- ============================================================
CREATE INDEX idx_tenants_trn ON tenants(trn);
CREATE INDEX idx_tenants_is_active ON tenants(is_active) WHERE is_active = true;

-- ============================================================
-- USERS
-- ============================================================
CREATE INDEX idx_users_tenant_id ON users(tenant_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_auth0_id ON users(auth0_id) WHERE auth0_id IS NOT NULL;
CREATE INDEX idx_users_api_key_hash ON users(api_key_hash) WHERE api_key_hash IS NOT NULL;
CREATE INDEX idx_users_tenant_role ON users(tenant_id, role);

-- ============================================================
-- VENDORS
-- ============================================================
CREATE INDEX idx_vendors_tenant_id ON vendors(tenant_id);
CREATE INDEX idx_vendors_trn ON vendors(trn) WHERE trn IS NOT NULL;
CREATE INDEX idx_vendors_tenant_name ON vendors(tenant_id, name);
CREATE INDEX idx_vendors_tenant_active ON vendors(tenant_id, is_active) WHERE is_active = true;
CREATE INDEX idx_vendors_performance ON vendors(tenant_id, performance_score DESC);

-- ============================================================
-- INVOICES (most heavily queried table)
-- ============================================================
-- Primary query patterns: filter by tenant+state, date ranges, vendor, search
CREATE INDEX idx_invoices_tenant_id ON invoices(tenant_id);
CREATE INDEX idx_invoices_tenant_state ON invoices(tenant_id, state);
CREATE INDEX idx_invoices_tenant_date ON invoices(tenant_id, invoice_date DESC);
CREATE INDEX idx_invoices_tenant_created ON invoices(tenant_id, created_at DESC);
CREATE INDEX idx_invoices_vendor_id ON invoices(vendor_id) WHERE vendor_id IS NOT NULL;
CREATE INDEX idx_invoices_state ON invoices(state);
CREATE INDEX idx_invoices_invoice_number ON invoices(tenant_id, invoice_number);
CREATE INDEX idx_invoices_source_type ON invoices(tenant_id, source_type);

-- Partial indexes for active processing states
CREATE INDEX idx_invoices_processing ON invoices(state, processing_started_at)
    WHERE state IN ('RECEIVED', 'PARSING', 'VALIDATING', 'ENRICHING', 'SUBMITTING');
CREATE INDEX idx_invoices_exceptions ON invoices(tenant_id, state)
    WHERE state IN ('EXCEPTION', 'MANUAL_REVIEW');

-- JSONB index for raw_data search
CREATE INDEX idx_invoices_raw_data ON invoices USING GIN(raw_data jsonb_path_ops);

-- ============================================================
-- INVOICE_LINES
-- ============================================================
CREATE INDEX idx_invoice_lines_invoice_id ON invoice_lines(invoice_id);
CREATE INDEX idx_invoice_lines_item_code ON invoice_lines(item_code) WHERE item_code IS NOT NULL;

-- ============================================================
-- VALIDATION_RESULTS
-- ============================================================
CREATE INDEX idx_validation_results_invoice_id ON validation_results(invoice_id);
CREATE INDEX idx_validation_results_rule ON validation_results(rule_id, passed);
CREATE INDEX idx_validation_results_invoice_failed ON validation_results(invoice_id)
    WHERE passed = false;
CREATE INDEX idx_validation_results_category ON validation_results(rule_category, passed);

-- ============================================================
-- EXCEPTIONS
-- ============================================================
CREATE INDEX idx_exceptions_invoice_id ON exceptions(invoice_id);
CREATE INDEX idx_exceptions_status ON exceptions(status) WHERE status IN ('OPEN', 'IN_PROGRESS');
CREATE INDEX idx_exceptions_priority ON exceptions(priority, status);
CREATE INDEX idx_exceptions_assigned ON exceptions(assigned_to) WHERE assigned_to IS NOT NULL;
CREATE INDEX idx_exceptions_type ON exceptions(exception_type, status);

-- ============================================================
-- ASP_SUBMISSIONS
-- ============================================================
CREATE INDEX idx_asp_submissions_invoice_id ON asp_submissions(invoice_id);
CREATE INDEX idx_asp_submissions_status ON asp_submissions(asp_status);
CREATE INDEX idx_asp_submissions_provider ON asp_submissions(asp_provider, asp_status);
CREATE INDEX idx_asp_submissions_retry ON asp_submissions(next_retry_at)
    WHERE asp_status IN ('ERROR', 'TIMEOUT') AND retry_count < max_retries;
CREATE INDEX idx_asp_submissions_peppol ON asp_submissions(peppol_message_id)
    WHERE peppol_message_id IS NOT NULL;
CREATE INDEX idx_asp_submissions_fta ON asp_submissions(fta_submission_id)
    WHERE fta_submission_id IS NOT NULL;

-- ============================================================
-- AUDIT_LOG (append-only, query-heavy)
-- ============================================================
CREATE INDEX idx_audit_log_tenant_id ON audit_log(tenant_id);
CREATE INDEX idx_audit_log_entity ON audit_log(tenant_id, entity_type, entity_id);
CREATE INDEX idx_audit_log_created ON audit_log(tenant_id, created_at DESC);
CREATE INDEX idx_audit_log_actor ON audit_log(actor_type, actor_id);
CREATE INDEX idx_audit_log_action ON audit_log(tenant_id, action);
CREATE INDEX idx_audit_log_request ON audit_log(request_id) WHERE request_id IS NOT NULL;

-- JSONB index for diff search
CREATE INDEX idx_audit_log_diff ON audit_log USING GIN(diff jsonb_path_ops);

-- ============================================================
-- INVOICE_STATE_HISTORY
-- ============================================================
CREATE INDEX idx_state_history_invoice_id ON invoice_state_history(invoice_id);
CREATE INDEX idx_state_history_created ON invoice_state_history(invoice_id, created_at DESC);
CREATE INDEX idx_state_history_to_state ON invoice_state_history(to_state);
