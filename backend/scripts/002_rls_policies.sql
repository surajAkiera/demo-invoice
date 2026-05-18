-- ============================================================
-- AARAMA VENTURES - E-INVOICING PLATFORM
-- Schema: 002_rls_policies.sql
-- Description: Row Level Security for multi-tenant data isolation
-- 
-- HOW IT WORKS:
-- 1. Application sets: SET app.current_tenant = '<tenant_uuid>'
--    at the start of every database session/transaction
-- 2. RLS policies ensure all queries are automatically filtered
--    to the current tenant — even if application code has bugs
-- 3. Super admins bypass RLS via a separate role
-- ============================================================

-- ============================================================
-- ROLES
-- ============================================================

-- Application role (used by FastAPI backend)
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_user') THEN
        CREATE ROLE app_user LOGIN;
    END IF;
END $$;

-- Admin role (bypasses RLS for cross-tenant operations)
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_admin') THEN
        CREATE ROLE app_admin LOGIN;
    END IF;
END $$;

-- ============================================================
-- GRANT PERMISSIONS
-- ============================================================

-- app_user can read/write all tables
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user;

-- app_admin has full access (RLS exempted)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO app_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO app_admin;

-- ============================================================
-- HELPER FUNCTION: Get current tenant from session variable
-- ============================================================
CREATE OR REPLACE FUNCTION current_tenant_id() RETURNS UUID AS $$
BEGIN
    RETURN NULLIF(current_setting('app.current_tenant', true), '')::UUID;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

-- ============================================================
-- ENABLE RLS ON ALL TENANT-SCOPED TABLES
-- ============================================================

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE vendors ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoice_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE validation_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE exceptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE asp_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoice_state_history ENABLE ROW LEVEL SECURITY;

-- Tenants table: only super_admin should query directly
ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;

-- ============================================================
-- RLS POLICIES: DIRECT TENANT_ID TABLES
-- These tables have tenant_id column directly
-- ============================================================

-- USERS
CREATE POLICY users_tenant_isolation ON users
    USING (tenant_id = current_tenant_id());
CREATE POLICY users_tenant_insert ON users
    FOR INSERT WITH CHECK (tenant_id = current_tenant_id());

-- VENDORS
CREATE POLICY vendors_tenant_isolation ON vendors
    USING (tenant_id = current_tenant_id());
CREATE POLICY vendors_tenant_insert ON vendors
    FOR INSERT WITH CHECK (tenant_id = current_tenant_id());

-- INVOICES
CREATE POLICY invoices_tenant_isolation ON invoices
    USING (tenant_id = current_tenant_id());
CREATE POLICY invoices_tenant_insert ON invoices
    FOR INSERT WITH CHECK (tenant_id = current_tenant_id());

-- AUDIT_LOG
CREATE POLICY audit_log_tenant_isolation ON audit_log
    USING (tenant_id = current_tenant_id());
CREATE POLICY audit_log_tenant_insert ON audit_log
    FOR INSERT WITH CHECK (tenant_id = current_tenant_id());

-- TENANTS (users can only see their own tenant)
CREATE POLICY tenants_self_isolation ON tenants
    USING (id = current_tenant_id());

-- ============================================================
-- RLS POLICIES: JOIN-BASED TABLES
-- These tables link to invoices which has tenant_id
-- ============================================================

-- INVOICE_LINES (via invoice join)
CREATE POLICY invoice_lines_tenant_isolation ON invoice_lines
    USING (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));
CREATE POLICY invoice_lines_tenant_insert ON invoice_lines
    FOR INSERT WITH CHECK (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));

-- VALIDATION_RESULTS (via invoice join)
CREATE POLICY validation_results_tenant_isolation ON validation_results
    USING (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));
CREATE POLICY validation_results_tenant_insert ON validation_results
    FOR INSERT WITH CHECK (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));

-- EXCEPTIONS (via invoice join)
CREATE POLICY exceptions_tenant_isolation ON exceptions
    USING (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));
CREATE POLICY exceptions_tenant_insert ON exceptions
    FOR INSERT WITH CHECK (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));

-- ASP_SUBMISSIONS (via invoice join)
CREATE POLICY asp_submissions_tenant_isolation ON asp_submissions
    USING (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));
CREATE POLICY asp_submissions_tenant_insert ON asp_submissions
    FOR INSERT WITH CHECK (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));

-- INVOICE_STATE_HISTORY (via invoice join)
CREATE POLICY invoice_state_history_tenant_isolation ON invoice_state_history
    USING (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));
CREATE POLICY invoice_state_history_tenant_insert ON invoice_state_history
    FOR INSERT WITH CHECK (invoice_id IN (
        SELECT id FROM invoices WHERE tenant_id = current_tenant_id()
    ));

-- ============================================================
-- BYPASS RLS FOR ADMIN ROLE
-- ============================================================
ALTER TABLE tenants FORCE ROW LEVEL SECURITY;
ALTER TABLE users FORCE ROW LEVEL SECURITY;
ALTER TABLE vendors FORCE ROW LEVEL SECURITY;
ALTER TABLE invoices FORCE ROW LEVEL SECURITY;
ALTER TABLE invoice_lines FORCE ROW LEVEL SECURITY;
ALTER TABLE validation_results FORCE ROW LEVEL SECURITY;
ALTER TABLE exceptions FORCE ROW LEVEL SECURITY;
ALTER TABLE asp_submissions FORCE ROW LEVEL SECURITY;
ALTER TABLE audit_log FORCE ROW LEVEL SECURITY;
ALTER TABLE invoice_state_history FORCE ROW LEVEL SECURITY;

-- Admin bypasses all policies
CREATE POLICY admin_bypass_tenants ON tenants TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_users ON users TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_vendors ON vendors TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_invoices ON invoices TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_invoice_lines ON invoice_lines TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_validation_results ON validation_results TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_exceptions ON exceptions TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_asp_submissions ON asp_submissions TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_audit_log ON audit_log TO app_admin USING (true) WITH CHECK (true);
CREATE POLICY admin_bypass_invoice_state_history ON invoice_state_history TO app_admin USING (true) WITH CHECK (true);
