# Changelog

## v3.0.0 — Demo-Ready, Azure-Deployed, Bug-Free (April 2026)

Major release. The platform is demo-ready with one-click login, pre-seeded UAE data, and every tab populated from real API calls. All deployment is Azure-aligned. Six bugs found and fixed through systematic code review.

### New Features

**Demo Login** — Login page has a green "Explore Live Demo" button. One tap auto-authenticates as Gulf Industrial Supplies LLC with 10 pre-loaded invoices, 7 vendors, validation results, exceptions, and audit trail. No credentials to type.

**Bulk CSV Persistence** — New `POST /api/v1/bulk/upload-csv` endpoint. Previously the frontend hit a URL that didn't exist and silently showed hardcoded dummy data. Now accepts file uploads, parses CSV with 40+ column alias fuzzy matching, creates real invoices in the database, and returns results to the frontend.

**Demo Seed Script** — `seed_demo.py` creates a complete demo environment: tenant, user, 7 UAE vendors, 10 invoices (6 clean, 3 with errors, 1 credit note). Runs validation on all, triggers AI resolution on failures, submits clean invoices. Idempotent — safe to run multiple times. Accepts `API_URL` env var for Azure deployment.

**Test CSV** — `test-bulk-upload.csv` with 5 invoices for demoing bulk upload during walkthroughs.

### Bug Fixes

**Critical — Bulk CSV line items read wrong fields.** `parse_csv` returns nested PINT-AE structure (`ln["price"]["net_price"]`, `ln["item"]["name"]`, `ln["quantity_uom"]`, `ln["vat_info"]`). The endpoint read flat keys that returned None. All CSV uploads produced AED 0.00 invoices with blank descriptions. Fixed with correct nested path reading and fallbacks.

**Critical — AI resolver payload format.** `POST /ai/resolve` is stateless and expects full invoice data. Seed script sent `{"invoice_id": id}` which 422'd. Fixed by fetching invoice data first and constructing the correct request.

**Medium — Vendor duplicate crashes on re-run.** `UniqueConstraint(tenant_id, trn)` in model but no duplicate handling in API. IntegrityError (500) on second seed run. Fixed: seed script handles any non-201 as "already exists."

**Medium — Invoice duplicates on re-run.** No unique constraint on `invoice_number`. Second seed run doubled all invoices. Fixed: seed script checks existing invoices first, skips duplicates, preserves IDs for validation step.

**Medium — CORS missing Azure IP.** Frontend on `40.81.241.175:3000` couldn't reach backend. Added to `CORS_ORIGINS`.

**Low — Frontend API URL hardcoded to localhost.** `frontend/.env.local` pointed to `localhost:8000`. Fixed to point to Azure VM IP.

### Azure Alignment

CORS origins include Azure VM IP (`40.81.241.175`), production domains (`app.aarama.ae`, `staging.aarama.ae`), and localhost for development. Frontend `.env.local` points to Azure backend. Seed script accepts `API_URL` environment variable. Terraform targets Azure UAE North. K8s manifests configured for AKS deployment.

### Files Changed

```
app/config.py                           — v3.0.0, CORS + Azure IP
app/main.py                             — v3.0.0, bulk_router registered
app/api/bulk.py                         — NEW: CSV upload with correct field mapping
frontend/package.json                   — v3.0.0
frontend/.env.local                     — Azure backend URL
frontend/src/app/login/page.js          — Demo login button
seed_demo.py                            — NEW: Idempotent demo seed
test-bulk-upload.csv                    — NEW: Test CSV for demos
DEMO_SETUP.md                          — Azure deployment instructions
CHANGELOG.md                           — This file
```

### Demo Credentials

```
Email:    demo@aarama.ae
Password: demo123
Company:  Gulf Industrial Supplies LLC
TRN:      100345678901234
```

---

## v2.1.4 — Platform Complete (March 2026)

Sessions 1-20 done. Dashboard v6 (13 pages), OCR regex hardening, AI resolver (39 deterministic rules), Alembic migration 003, E2E test harness (10 suites), BRD docx.

## v2.1.3 — CFO Intelligence Layer

VAT position analysis, data quality flags, FTA regulatory gap checker, assessment report PDF, period-over-period trends.

## v2.0.0 — Validation Engine v2

1,525-line PINT-AE validation engine. 112 unique rule IDs across IBR, ALIGNED, CL, and SB categories. Full credit/debit note support, all 6 UAE VAT categories.

## v1.0.0 — Initial Platform

Core invoice CRUD, auth pipeline, multi-tenant, Docker/Kubernetes, Celery workers.
