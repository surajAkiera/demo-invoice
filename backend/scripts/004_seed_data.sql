-- ============================================================
-- AARAMA VENTURES - E-INVOICING PLATFORM
-- Schema: 004_seed_data.sql
-- Description: Development seed data for testing
--
-- TENANT A: "Al Falah Trading LLC" (primary test tenant)
-- TENANT B: "Dubai Tech Solutions" (for cross-tenant isolation tests)
-- ============================================================

-- ============================================================
-- TENANTS
-- ============================================================

-- Test Tenant A (primary)
INSERT INTO tenants (id, name, trade_name, trn, email, phone, address_line1, city, emirate, plan, monthly_invoice_limit, is_active, onboarded_at)
VALUES (
    'a1000000-0000-0000-0000-000000000001',
    'Al Falah Trading LLC',
    'Al Falah Trading',
    '100000000000003',  -- Valid TRN (15 digits)
    'admin@alfalah.ae',
    '+971501234567',
    'Office 301, Business Bay Tower',
    'Dubai',
    'Dubai',
    'professional',
    5000,
    true,
    NOW()
);

-- Test Tenant B (for isolation tests)
INSERT INTO tenants (id, name, trade_name, trn, email, phone, address_line1, city, emirate, plan, monthly_invoice_limit, is_active, onboarded_at)
VALUES (
    'b2000000-0000-0000-0000-000000000002',
    'Dubai Tech Solutions FZCO',
    'DTS',
    '200000000000006',
    'admin@dubaitech.ae',
    '+971509876543',
    'Suite 1502, DIFC Gate Village',
    'Dubai',
    'Dubai',
    'enterprise',
    10000,
    true,
    NOW()
);

-- ============================================================
-- USERS
-- ============================================================

-- Tenant A users
INSERT INTO users (id, tenant_id, email, full_name, role) VALUES
    ('u1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000001', 'admin@alfalah.ae', 'Mohammed Al Falah', 'admin'),
    ('u1000000-0000-0000-0000-000000000002', 'a1000000-0000-0000-0000-000000000001', 'fatima@alfalah.ae', 'Fatima Hassan', 'user'),
    ('u1000000-0000-0000-0000-000000000003', 'a1000000-0000-0000-0000-000000000001', 'viewer@alfalah.ae', 'Ahmed Viewer', 'viewer');

-- Tenant B users
INSERT INTO users (id, tenant_id, email, full_name, role) VALUES
    ('u2000000-0000-0000-0000-000000000001', 'b2000000-0000-0000-0000-000000000002', 'admin@dubaitech.ae', 'Sara Al Maktoum', 'admin');

-- ============================================================
-- VENDORS (Tenant A)
-- ============================================================

INSERT INTO vendors (id, tenant_id, name, trade_name, trn, email, contact_person, city, country_code, performance_score) VALUES
    ('v1000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000001', 'Emirates Steel Industries', 'Emirates Steel', '300000000000009', 'invoices@emiratessteel.ae', 'Khalid Ibrahim', 'Abu Dhabi', 'AE', 95.50),
    ('v1000000-0000-0000-0000-000000000002', 'a1000000-0000-0000-0000-000000000001', 'Gulf Packaging Materials', 'Gulf Pack', '400000000000001', 'accounts@gulfpack.ae', 'Layla Mohammed', 'Sharjah', 'AE', 88.00),
    ('v1000000-0000-0000-0000-000000000003', 'a1000000-0000-0000-0000-000000000001', 'Al Jazeera Office Supplies', 'AJ Supplies', '500000000000004', 'billing@ajsupplies.ae', 'Omar Siddiqui', 'Dubai', 'AE', 72.30),
    ('v1000000-0000-0000-0000-000000000004', 'a1000000-0000-0000-0000-000000000001', 'TechnoServe IT Solutions', 'TechnoServe', '600000000000007', 'finance@technoserve.ae', 'Priya Sharma', 'Dubai', 'AE', 91.00),
    ('v1000000-0000-0000-0000-000000000005', 'a1000000-0000-0000-0000-000000000001', 'Ras Al Khaimah Logistics', 'RAK Logistics', '700000000000000', 'ap@raklogistics.ae', 'Youssef Al Nuaimi', 'Ras Al Khaimah', 'AE', 85.75);

-- Tenant B vendor (for isolation tests)
INSERT INTO vendors (id, tenant_id, name, trn, email, city, country_code) VALUES
    ('v2000000-0000-0000-0000-000000000001', 'b2000000-0000-0000-0000-000000000002', 'Tenant B Vendor (SHOULD NOT BE VISIBLE TO A)', '800000000000002', 'secret@tenantb.ae', 'Dubai', 'AE');

-- ============================================================
-- SAMPLE INVOICES (Tenant A)
-- Mix of states to test dashboard and pipeline
-- ============================================================

-- Invoice 1: ACCEPTED (happy path complete)
INSERT INTO invoices (id, tenant_id, vendor_id, invoice_number, invoice_uuid, document_type_code, invoice_date, due_date, currency_code, subtotal, total_vat, total_amount, buyer_name, buyer_trn, state, source_type, processing_started_at, processing_completed_at)
VALUES (
    'i1000000-0000-0000-0000-000000000001',
    'a1000000-0000-0000-0000-000000000001',
    'v1000000-0000-0000-0000-000000000001',
    'INV-2026-0001',
    'f1000000-aaaa-0000-0000-000000000001',
    '380',
    '2026-01-15',
    '2026-02-15',
    'AED',
    50000.00,
    2500.00,
    52500.00,
    'Al Falah Trading LLC',
    '100000000000003',
    'ACCEPTED',
    'api',
    '2026-01-15 10:00:00+04',
    '2026-01-15 10:00:03+04'
);

-- Invoice 2: EXCEPTION (needs agent handling)
INSERT INTO invoices (id, tenant_id, vendor_id, invoice_number, invoice_uuid, document_type_code, invoice_date, currency_code, subtotal, total_vat, total_amount, buyer_name, buyer_trn, state, source_type, processing_started_at)
VALUES (
    'i1000000-0000-0000-0000-000000000002',
    'a1000000-0000-0000-0000-000000000001',
    'v1000000-0000-0000-0000-000000000002',
    'GP-2026-0042',
    'f1000000-aaaa-0000-0000-000000000002',
    '380',
    '2026-01-20',
    'AED',
    12000.00,
    720.00,  -- Wrong: should be 600 at 5%
    12720.00,
    'Al Falah Trading LLC',
    '100000000000003',
    'EXCEPTION',
    'upload',
    '2026-01-20 14:30:00+04'
);

-- Invoice 3: VALIDATING (in progress)
INSERT INTO invoices (id, tenant_id, vendor_id, invoice_number, invoice_uuid, document_type_code, invoice_date, currency_code, subtotal, total_vat, total_amount, state, source_type, ocr_confidence, ocr_processed, processing_started_at)
VALUES (
    'i1000000-0000-0000-0000-000000000003',
    'a1000000-0000-0000-0000-000000000001',
    'v1000000-0000-0000-0000-000000000003',
    'AJ-2026-1001',
    'f1000000-aaaa-0000-0000-000000000003',
    '380',
    '2026-02-01',
    'AED',
    3500.00,
    175.00,
    3675.00,
    'VALIDATING',
    'upload',
    0.892,
    true,
    '2026-02-01 09:15:00+04'
);

-- Invoice 4: READY (awaiting submission)
INSERT INTO invoices (id, tenant_id, vendor_id, invoice_number, invoice_uuid, document_type_code, invoice_date, currency_code, subtotal, total_vat, total_amount, state, source_type)
VALUES (
    'i1000000-0000-0000-0000-000000000004',
    'a1000000-0000-0000-0000-000000000001',
    'v1000000-0000-0000-0000-000000000004',
    'TS-INV-5567',
    'f1000000-aaaa-0000-0000-000000000004',
    '380',
    '2026-02-05',
    'AED',
    85000.00,
    4250.00,
    89250.00,
    'READY',
    'erp_sap'
);

-- Invoice 5: Credit Note - ACCEPTED
INSERT INTO invoices (id, tenant_id, vendor_id, invoice_number, invoice_uuid, document_type_code, invoice_date, currency_code, subtotal, total_vat, total_amount, state, source_type)
VALUES (
    'i1000000-0000-0000-0000-000000000005',
    'a1000000-0000-0000-0000-000000000001',
    'v1000000-0000-0000-0000-000000000001',
    'CN-2026-0001',
    'f1000000-aaaa-0000-0000-000000000005',
    '381',
    '2026-01-25',
    'AED',
    -5000.00,
    -250.00,
    -5250.00,
    'ACCEPTED',
    'api'
);

-- Tenant B invoice (isolation test)
INSERT INTO invoices (id, tenant_id, vendor_id, invoice_number, invoice_uuid, document_type_code, invoice_date, currency_code, subtotal, total_vat, total_amount, state, source_type)
VALUES (
    'i2000000-0000-0000-0000-000000000001',
    'b2000000-0000-0000-0000-000000000002',
    'v2000000-0000-0000-0000-000000000001',
    'SECRET-INV-001',
    'f2000000-aaaa-0000-0000-000000000001',
    '380',
    '2026-02-01',
    'AED',
    999999.00,
    49999.95,
    1049998.95,
    'ACCEPTED',
    'api'
);

-- ============================================================
-- INVOICE LINES (for Invoice 1)
-- ============================================================

INSERT INTO invoice_lines (invoice_id, line_number, description, item_code, quantity, unit_price, line_total, vat_category, vat_rate, vat_amount) VALUES
    ('i1000000-0000-0000-0000-000000000001', 1, 'Steel Rebar 12mm - Grade 60', 'STL-RB-12', 500, 80.00, 40000.00, 'S', 5.00, 2000.00),
    ('i1000000-0000-0000-0000-000000000001', 2, 'Delivery and Handling Charges', 'DLV-001', 1, 10000.00, 10000.00, 'S', 5.00, 500.00);

-- Invoice lines for Invoice 2 (has VAT error)
INSERT INTO invoice_lines (invoice_id, line_number, description, quantity, unit_price, line_total, vat_category, vat_rate, vat_amount) VALUES
    ('i1000000-0000-0000-0000-000000000002', 1, 'Corrugated Boxes - Large', 1000, 8.00, 8000.00, 'S', 5.00, 400.00),
    ('i1000000-0000-0000-0000-000000000002', 2, 'Bubble Wrap Roll 100m', 20, 200.00, 4000.00, 'S', 8.00, 320.00);  -- Wrong rate: 8% instead of 5%

-- ============================================================
-- VALIDATION RESULTS (for Invoice 1 - all pass)
-- ============================================================

INSERT INTO validation_results (invoice_id, rule_id, rule_category, passed, severity) VALUES
    ('i1000000-0000-0000-0000-000000000001', 'FTA-001', 'FTA', true, 'ERROR'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-002', 'FTA', true, 'ERROR'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-003', 'FTA', true, 'ERROR'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-004', 'FTA', true, 'ERROR'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-005', 'FTA', true, 'ERROR'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-006', 'FTA', true, 'ERROR'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-007', 'FTA', true, 'ERROR'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-008', 'FTA', true, 'INFO'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-009', 'FTA', true, 'INFO'),
    ('i1000000-0000-0000-0000-000000000001', 'FTA-010', 'FTA', true, 'ERROR');

-- Validation results for Invoice 2 (FTA-004 fails - wrong VAT rate)
INSERT INTO validation_results (invoice_id, rule_id, rule_category, passed, severity, error_code, error_message, field_path, expected_value, actual_value) VALUES
    ('i1000000-0000-0000-0000-000000000002', 'FTA-001', 'FTA', true, 'ERROR', NULL, NULL, NULL, NULL, NULL),
    ('i1000000-0000-0000-0000-000000000002', 'FTA-004', 'FTA', false, 'ERROR', 'VAT_RATE_INVALID', 'Line 2: VAT rate 8.00% is not a valid UAE rate. Expected 5.00% (standard) or 0.00% (zero-rated/exempt).', 'invoice_lines[1].vat_rate', '5.00', '8.00'),
    ('i1000000-0000-0000-0000-000000000002', 'FTA-006', 'FTA', false, 'ERROR', 'ARITHMETIC_MISMATCH', 'Total VAT does not match sum of line VAT amounts. Expected 600.00, got 720.00.', 'total_vat', '600.00', '720.00');

-- ============================================================
-- EXCEPTIONS (for Invoice 2)
-- ============================================================

INSERT INTO exceptions (id, invoice_id, exception_type, agent_action, resolution_details, agent_attempts, confidence_score, priority, status)
VALUES (
    'e1000000-0000-0000-0000-000000000001',
    'i1000000-0000-0000-0000-000000000002',
    'AMOUNT_MISMATCH',
    'PENDING',
    NULL,
    0,
    NULL,
    'HIGH',
    'OPEN'
);

-- ============================================================
-- ASP SUBMISSIONS (for Invoice 1)
-- ============================================================

INSERT INTO asp_submissions (invoice_id, asp_provider, request_sent_at, response_received_at, asp_reference_id, asp_status, peppol_message_id)
VALUES (
    'i1000000-0000-0000-0000-000000000001',
    'cleartax',
    '2026-01-15 10:00:02+04',
    '2026-01-15 10:00:03+04',
    'CT-REF-2026-00001',
    'ACCEPTED',
    'PEPPOL-MSG-2026-00001'
);

-- ============================================================
-- STATE HISTORY (for Invoice 1 - complete lifecycle)
-- ============================================================

INSERT INTO invoice_state_history (invoice_id, from_state, to_state, trigger, actor_type, created_at) VALUES
    ('i1000000-0000-0000-0000-000000000001', NULL, 'RECEIVED', 'api_submission', 'user', '2026-01-15 10:00:00+04'),
    ('i1000000-0000-0000-0000-000000000001', 'RECEIVED', 'VALIDATING', 'auto_trigger', 'system', '2026-01-15 10:00:00.1+04'),
    ('i1000000-0000-0000-0000-000000000001', 'VALIDATING', 'VALID', 'all_rules_passed', 'system', '2026-01-15 10:00:00.5+04'),
    ('i1000000-0000-0000-0000-000000000001', 'VALID', 'ENRICHING', 'auto_trigger', 'system', '2026-01-15 10:00:00.6+04'),
    ('i1000000-0000-0000-0000-000000000001', 'ENRICHING', 'READY', 'enrichment_complete', 'system', '2026-01-15 10:00:01+04'),
    ('i1000000-0000-0000-0000-000000000001', 'READY', 'SUBMITTING', 'auto_submit', 'system', '2026-01-15 10:00:02+04'),
    ('i1000000-0000-0000-0000-000000000001', 'SUBMITTING', 'SUBMITTED', 'asp_acknowledged', 'system', '2026-01-15 10:00:02.5+04'),
    ('i1000000-0000-0000-0000-000000000001', 'SUBMITTED', 'ACCEPTED', 'asp_confirmed', 'system', '2026-01-15 10:00:03+04');

-- ============================================================
-- AUDIT LOG SAMPLES
-- ============================================================

INSERT INTO audit_log (tenant_id, entity_type, entity_id, action, actor_type, actor_id, actor_label, diff) VALUES
    ('a1000000-0000-0000-0000-000000000001', 'invoice', 'i1000000-0000-0000-0000-000000000001', 'CREATE', 'user', 'u1000000-0000-0000-0000-000000000001', 'admin@alfalah.ae', '{"invoice_number": {"old": null, "new": "INV-2026-0001"}}'),
    ('a1000000-0000-0000-0000-000000000001', 'invoice', 'i1000000-0000-0000-0000-000000000001', 'STATE_CHANGE', 'system', NULL, 'validation_engine', '{"state": {"old": "RECEIVED", "new": "ACCEPTED"}}');
