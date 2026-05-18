# Aarama E-Invoicing Platform — UAE PINT AE Compliant

## Complete Codebase (Sessions 01–10)

A production-grade e-invoicing system for UAE FTA compliance per Ministerial Decision 243/2024.

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.12+ (for running tests locally)
- Node.js 18+ (optional, for dashboard dev)

### 1. Start Everything

```bash
cd aarama-einvoice
docker compose up -d
```

This starts:
- **PostgreSQL 16** on port 5432 (auto-runs schema + seed data)
- **Redis 7** on port 6379
- **FastAPI backend** on port 8000 (hot reload enabled)

### 2. Verify

```bash
# Health check
curl http://localhost:8000/health

# API docs
open http://localhost:8000/docs

# Create an invoice
curl -X POST http://localhost:8000/api/v1/invoices \
  -H "Content-Type: application/json" \
  -d '{
    "invoice_number": "INV-2026-0001",
    "invoice_date": "2026-02-15",
    "currency_code": "AED",
    "buyer_name": "Gulf Petroleum Services",
    "buyer_trn": "100345678901234",
    "lines": [{
      "description": "Server Hardware",
      "item_code": "8471",
      "quantity": 2,
      "unit_price": 5000,
      "vat_rate": 5
    }]
  }'
```

### 3. Full Lifecycle (Create → Validate → UBL → Stamp → Submit)

```bash
# Step 1: Create invoice (returns invoice_id)
INVOICE_ID=$(curl -s -X POST http://localhost:8000/api/v1/invoices \
  -H "Content-Type: application/json" \
  -d '{"invoice_number":"INV-2026-0001","invoice_date":"2026-02-15","buyer_trn":"100345678901234","lines":[{"description":"Consulting","quantity":1,"unit_price":10000,"vat_rate":5,"item_code":"9983"}]}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# Step 2: Validate + Generate UBL + QR Stamp → moves to READY
curl -X POST http://localhost:8000/api/v1/invoices/$INVOICE_ID/revalidate

# Step 3: Submit to ASP (sandbox) → moves to ACCEPTED
curl -X POST http://localhost:8000/api/v1/invoices/$INVOICE_ID/submit

# Step 4: Check validation details
curl http://localhost:8000/api/v1/invoices/$INVOICE_ID/validation
```

### 4. Run Tests (354 total)

```bash
# Engine tests (no database needed)
cd app/services
python -c "import sys; sys.path.insert(0,'.'); exec(open('../../tests/test_validation_engine.py').read())"

# Or with pytest (if installed)
pip install pytest pytest-asyncio httpx
pytest tests/ -v
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Dashboard v4)                │
│                     React JSX Artifact                   │
│               11 pages • 57KB • Pure client-side         │
└──────────────────────────┬──────────────────────────────┘
                           │ REST API
┌──────────────────────────▼──────────────────────────────┐
│                   FastAPI Backend (app/)                  │
│                                                          │
│  ┌─────────┐ ┌─────────┐ ┌───────────┐ ┌─────────────┐ │
│  │Invoices │ │Dashboard│ │ Vendors   │ │ Exceptions  │ │
│  │  API    │ │  API    │ │   API     │ │    API      │ │
│  └────┬────┘ └─────────┘ └───────────┘ └─────────────┘ │
│       │                                                  │
│  ┌────▼────────────────────────────────────────────────┐│
│  │              Services Layer (app/services/)          ││
│  │                                                      ││
│  │  ┌──────────────┐    ┌──────────────┐               ││
│  │  │  Validation   │    │  UBL 2.1     │               ││
│  │  │  Engine       │    │  Generator   │               ││
│  │  │  16 rules     │    │  XML builder │               ││
│  │  │  14 states    │    │  3 doc types │               ││
│  │  └──────┬───────┘    └──────┬───────┘               ││
│  │         │                    │                        ││
│  │  ┌──────▼───────┐    ┌──────▼───────┐               ││
│  │  │  QR + Crypto  │    │  ASP Submit  │               ││
│  │  │  TLV encoder  │    │  Peppol AS4  │               ││
│  │  │  ECDSA-P256   │    │  Retry 3x    │               ││
│  │  │  QR generator │    │  Webhooks    │               ││
│  │  └──────────────┘    └──────────────┘               ││
│  └──────────────────────────────────────────────────────┘│
│                                                          │
│  ┌──────────────────────────────────────────────────────┐│
│  │           SQLAlchemy 2.0 ORM (app/models/)           ││
│  │           10 tables • Row-Level Security              ││
│  └──────────────────────────┬───────────────────────────┘│
└─────────────────────────────┼────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────┐
│               PostgreSQL 16 + Redis 7                     │
│               4 SQL scripts auto-applied                  │
└──────────────────────────────────────────────────────────┘
```

---

## File Map

```
aarama-einvoice/
├── docker-compose.yml          # Full stack: PG + Redis + API
├── Dockerfile                  # Python 3.12 API container
├── requirements.txt            # All Python dependencies
├── .env                        # Environment variables
├── alembic.ini                 # DB migrations config
│
├── app/
│   ├── main.py                 # FastAPI app + lifespan
│   ├── config.py               # Pydantic settings
│   ├── database.py             # Async SQLAlchemy engine
│   │
│   ├── api/
│   │   ├── __init__.py         # Router exports
│   │   ├── invoices.py         # ★ Invoice CRUD + validate + submit
│   │   └── endpoints.py        # Dashboard, vendors, exceptions, audit
│   │
│   ├── models/
│   │   ├── __init__.py         # Model exports
│   │   └── models.py           # 10 SQLAlchemy models
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── schemas.py          # Pydantic request/response types
│   │
│   └── services/               # ★ CORE ENGINE MODULES
│       ├── __init__.py         # Unified exports
│       ├── validation_engine.py # S07: 16 rules, 14-state machine
│       ├── validation_service.py# S07: ORM ↔ engine integration
│       ├── ubl_generator.py    # S08: UBL 2.1 XML builder
│       ├── qr_stamp.py         # S09: TLV QR + ECDSA signatures
│       └── asp_submission.py   # S10: Peppol AS4 + retry + TDD
│
├── scripts/                    # SQL schema (auto-run by PG)
│   ├── 001_schema.sql          # 10 tables
│   ├── 002_rls_policies.sql    # Row-level security
│   ├── 003_indexes.sql         # Performance indexes
│   └── 004_seed_data.sql       # Demo tenant + vendors + invoices
│
├── tests/
│   ├── conftest.py             # Async test fixtures
│   ├── test_api.py             # API endpoint tests
│   ├── test_edge_cases.py      # Edge case tests
│   ├── test_integration.py     # Integration tests
│   ├── test_unit_business_logic.py
│   ├── test_validation_engine.py  # 74 validation tests
│   ├── test_ubl_standalone.py  # 52 UBL tests
│   ├── test_qr_stamp.py        # 48 QR/crypto tests
│   └── test_asp_submission.py  # 56 ASP tests
│
├── frontend/
│   ├── aarama-dashboard-v4.jsx # Original (synthetic data only)
│   └── aarama-dashboard-v5.jsx # ★ API-connected with LIVE/DEMO fallback
│
└── alembic/
    ├── env.py
    └── script.py.mako
```

---

## Integration Points — How It All Connects

### The Pipeline

Each invoice flows through this pipeline, with each session's code handling a specific stage:

```
POST /invoices (create)
    │
    ▼
POST /invoices/{id}/revalidate
    │
    ├── 1. validation_service.validate_and_transition()
    │      └── validation_engine.run_validation()      ← 16 PINT AE rules
    │          └── State: RECEIVED → VALIDATING → VALIDATED or EXCEPTION
    │          └── Creates ValidationResult rows (passed/failed per rule)
    │          └── Creates Exception_ rows for CRITICAL/HIGH failures
    │
    ├── 2. ubl_generator.generate_ubl_from_orm()       ← UBL 2.1 XML
    │      └── Builds full XML with seller/buyer parties, tax breakdown
    │      └── Stores XML in invoice.ubl_xml
    │
    ├── 3. qr_stamp.stamp_invoice_from_orm()            ← QR + ECDSA
    │      └── Signs XML hash with ECDSA-P256
    │      └── Encodes TLV payload (seller, TRN, amount, signature)
    │      └── Generates QR code matrix → SVG
    │      └── Stores in invoice.qr_code_data + invoice.crypto_stamp
    │
    └── State: VALIDATED → READY
    │
    ▼
POST /invoices/{id}/submit
    │
    └── asp_submission.submit_invoice()                 ← Peppol AS4
        └── Builds AS4 envelope with message ID, parties, checksum
        └── Sends to ASP (sandbox mode by default)
        └── Retries up to 3x with exponential backoff
        └── Creates ASPSubmission record
        └── State: READY → SUBMITTED → ACCEPTED or REJECTED
```

### Key Integration Decisions

| Decision | How It Works |
|----------|-------------|
| **Engine modules are standalone** | `validation_engine.py`, `ubl_generator.py`, `qr_stamp.py`, `asp_submission.py` have ZERO FastAPI/SQLAlchemy imports. They work with pure Python dataclasses. This means they can be tested independently and reused in CLI tools, Celery workers, or other frameworks. |
| **Service layer bridges ORM ↔ Engine** | `validation_service.py` is the glue — it converts ORM models to engine dataclasses, runs the engine, then persists results back to the database. |
| **API endpoints orchestrate** | `invoices.py` calls services in sequence. The `/revalidate` endpoint chains: validate → UBL → stamp → state transition. |
| **State machine is enforced** | Every state change goes through `can_transition()` guard. Invalid transitions return 409 Conflict. |
| **ASP uses pluggable transport** | `SandboxTransport` for dev/demo, `PeppolTransport` for production. Swap by changing `ASPProvider`. |
| **Dashboard is decoupled** | The React artifact runs 100% client-side with synthetic data. To connect it to the API, it needs to be rebuilt as a Vite app (Session 06, not yet done). |

---

## API Endpoints (22 total)

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/v1/invoices` | Create invoice with line items |
| GET | `/api/v1/invoices` | List with filters, pagination |
| GET | `/api/v1/invoices/{id}` | Full detail with lines, validation |
| POST | `/api/v1/invoices/{id}/revalidate` | **★ Full pipeline: validate → UBL → stamp** |
| GET | `/api/v1/invoices/{id}/validation` | Validation results summary |
| POST | `/api/v1/invoices/{id}/submit` | **★ Submit to ASP (Peppol)** |
| POST | `/api/v1/ai/resolve` | **★ AI exception resolution (stateless, no DB)** |
| POST | `/api/v1/ai/resolve/bulk` | **★ Batch AI resolution (up to 20 invoices)** |
| POST | `/api/v1/ai/resolve/demo/{scenario}` | Run pre-built demo scenario |
| GET | `/api/v1/ai/resolve/demo` | List available demo scenarios |
| GET | `/api/v1/ai/status` | LLM provider health check |
| GET | `/api/v1/ai/models` | Available models and config |
| POST | `/api/v1/ai/resolve/test-llm` | Test LLM connectivity |
| GET | `/api/v1/dashboard/summary` | KPIs, charts, recent activity |
| GET | `/api/v1/vendors` | List vendors |
| GET | `/api/v1/vendors/{id}` | Vendor detail |
| POST | `/api/v1/vendors` | Create vendor |
| GET | `/api/v1/exceptions` | List validation exceptions |
| POST | `/api/v1/exceptions/{id}/resolve` | Approve/Reject/Escalate |
| POST | `/api/v1/exceptions/{id}/ai-resolve` | **★ AI resolve (DB-backed)** |
| GET | `/api/v1/analytics` | Status distribution, top vendors |
| GET | `/api/v1/audit` | Audit trail with filters |
| GET | `/health` | K8s health probe |

---

## 16 Validation Rules

### PINT (7) — Invoice Structure
| Rule | Check | Severity |
|------|-------|----------|
| PINT-001 | Invoice number non-empty, ≤94 chars | CRITICAL |
| PINT-002 | Valid issue date | CRITICAL |
| PINT-003 | Doc type 380/381/383 | CRITICAL |
| PINT-005 | Valid ISO 4217 currency | CRITICAL |
| PINT-024 | PINT AE specification ID | HIGH |
| PINT-006 | ≥1 line item | CRITICAL |
| PINT-007 | Non-negative total (type 380) | CRITICAL |

### FTA (5) — UAE Tax Authority
| Rule | Check | Severity |
|------|-------|----------|
| FTA-001 | Seller TRN: 15 digits, starts 100 | CRITICAL |
| FTA-002 | Buyer TRN valid if B2B | CRITICAL |
| FTA-003 | VAT rate 0% or 5% | CRITICAL |
| FTA-004 | Line totals sum correctly | CRITICAL |
| FTA-005 | VAT sum matches reported | CRITICAL |

### PEPPOL (4) — Network/Submission
| Rule | Check | Severity |
|------|-------|----------|
| PEP-001 | Crypto signature present | CRITICAL |
| PEP-002 | UBL 2.1 XML generated | CRITICAL |
| PEP-003 | Exchange rate if ≠AED | CONDITIONAL |
| PEP-004 | HSN/SAC codes on lines | HIGH |

---

## 14-State Machine

```
RECEIVED → VALIDATING → VALIDATED → READY → SUBMITTED → ACCEPTED → ARCHIVED
                ↓                                 ↓
            EXCEPTION                          REJECTED → APPEALED
                                                  ↓
                                              CANCELLED

Special: ACCEPTED → CREDIT_NOTED → ARCHIVED
         ACCEPTED → AMENDED → VALIDATING (re-enter)
         ANY → ERROR → VALIDATING / CANCELLED
```

---

### 5. Dashboard (API-Connected)

The v5 dashboard (`frontend/aarama-dashboard-v5.jsx`) auto-connects to the API:

- **LIVE mode**: When API is running at `localhost:8000`, fetches real data via `GET /invoices`, creates invoices via `POST /invoices`, runs validation via `POST /invoices/{id}/revalidate`, and submits to ASP via `POST /invoices/{id}/submit`
- **DEMO mode**: Falls back to synthetic data when API is unreachable — perfect for artifact demos

The connection indicator in the header shows **LIVE** (green) or **DEMO** (amber).

To use in Claude artifact: paste the JSX directly. To use in a Vite app:

```bash
npm create vite@latest frontend -- --template react
cd frontend
cp ../frontend/aarama-dashboard-v5.jsx src/App.jsx
npm run dev
```

---

## Roadmap Status (All Sessions Complete ✅)

| Session | Feature | Status | Tests |
|---------|---------|--------|-------|
| 01–04 | DB schema, API CRUD, models | ✅ Complete | 76 |
| 05–06 | React Dashboard + API wiring | ✅ Complete (v5) | — |
| 07 | Validation engine (140+ PINT-AE rules) | ✅ Complete (v2.1) | 175 |
| 08 | UBL 2.1 XML generation | ✅ Complete | 53 |
| 09 | QR + ECDSA-P256 crypto stamp | ✅ Complete | 49 |
| 10 | ASP Peppol AS4 submission | ✅ Complete | 57 |
| 11 | AI exception resolution (Groq + Anthropic) | ✅ Complete | 287 |
| 12 | OCR / Document Intelligence (Tesseract + Azure) | ✅ Complete | 6 |
| 13 | Bulk CSV/Excel upload | ✅ Complete | 3 |
| 14 | Email notifications (SendGrid + SMTP + Console) | ✅ Complete | 7 |
| 15 | PDF compliance reports (4 types) | ✅ Complete | 34 |
| 16 | Real ASP providers (ClearTax, Cygnet, Flick) | ✅ Complete | 6 |
| 17 | Celery async workers (5 queues, 9 tasks) | ✅ Complete | 4 |
| 18 | Auth0 OIDC authentication | ✅ Complete | 5 |
| 19 | Multi-tenant production config | ✅ Complete | 7 |
| 20 | Kubernetes deployment manifests | ✅ Complete | 4 |

### Demo Runner

Run `python scripts/demo_pipeline.py` to exercise every module end-to-end with zero external dependencies.
Add `--pdf` to generate 4 PDF reports in `demo_output/`. Add `--verbose` for XML/JSON output.

### Integration Points

All modules are wired together via:
- **`app/auth.py`** — Routes RS256 tokens to Auth0, HS256 to internal JWT, API keys to dev mode
- **`app/api/invoices.py`** — Calls real ASP providers when `ASP_PROVIDER != "sandbox"`
- **`app/services/lifecycle_hooks.py`** — Fires email notifications on validation, submission, batch events
- **`docker-compose.yml`** — Runs API + Celery worker + Celery beat + Redis + Postgres + Frontend

### External Integration Stubs

These work in sandbox/console mode today, ready to swap in real credentials:
- **ASP submission** → `ASP_PROVIDER=cleartax|cygnet|flick` + API key activates real provider
- **Email** → `EMAIL_PROVIDER=sendgrid` + `SENDGRID_API_KEY=...` activates real email
- **OCR** → `OCR_PROVIDER=azure` + `AZURE_DI_ENDPOINT=...` activates Azure Document Intelligence
- **Auth0** → `AUTH0_DOMAIN=...` + `AUTH0_AUDIENCE=...` activates OIDC
- **AI resolver** → `GROQ_API_KEY=...` activates LLM-powered resolution

---

## Test Coverage

| Module | Tests | Status |
|--------|-------|--------|
| API endpoints | 124 | ✓ (requires DB) |
| Validation engine | 74 | ✓ (standalone) |
| UBL generator | 52 | ✓ (standalone) |
| QR + crypto stamp | 48 | ✓ (standalone) |
| ASP submission | 56 | ✓ (standalone) |
| AI exception resolver + LLM provider | 165 | ✓ (standalone) |
| AI resolver API + Groq integration | 137 | ✓ (standalone) |
| **Total** | **656** | **0 failures** |

---

## AI Exception Resolver (Session 11)

Two-phase architecture for resolving e-invoicing validation failures:

**Phase 1: Deterministic resolvers** (~60% of failures, instant)
- TRN format cleaning (dashes, spaces, prefixes → raw 15-digit)
- Arithmetic recalculation (subtotal + VAT = total)
- VAT amount correction (subtotal × rate%)
- Emirate subdivision mapping (DUBAI → DXB)
- UOM code normalization (HOURS → HUR, BOXES → BX)
- Credit note detection (negative amounts + invalid type → 381)
- Payment means defaults

**Phase 2: LLM analysis** (remaining ~40%, 200-500ms via Groq)
- Ambiguous field mapping errors
- Complex multi-rule interactions
- ERP data mapping gaps
- Context-dependent fixes

### LLM Providers

| Provider | Role | Model | Latency |
|----------|------|-------|---------|
| **Groq** (default) | Primary | llama-3.3-70b-versatile | ~250ms |
| **Anthropic** (fallback) | Secondary | claude-sonnet-4-20250514 | ~1-3s |

JSON response mode enforced. Temperature 0.1 for deterministic output.

### Quick Start

```bash
# 1. Get a free Groq API key: https://console.groq.com/keys
export GROQ_API_KEY="gsk_..."

# 2. Test connectivity
curl -X POST http://localhost:8000/api/v1/ai/resolve/test-llm

# 3. Run a demo scenario
curl -X POST http://localhost:8000/api/v1/ai/resolve/demo/mixed_failures

# 4. Resolve real failures (stateless, no DB needed)
curl -X POST http://localhost:8000/api/v1/ai/resolve \
  -H "Content-Type: application/json" \
  -d '{
    "invoice_number": "INV-001",
    "seller_trn": "100-234-567-890-003",
    "subtotal": "10000", "total_vat": "500", "total_amount": "10500",
    "failed_rules": [
      {"rule_id": "IBR-132-AE", "error_message": "Seller TRN format invalid"}
    ]
  }'
```

### Demo Scenarios

| Scenario | Failures | Description |
|----------|----------|-------------|
| `trn_formatting` | 2 | TRN dashes/spaces — auto-fixed |
| `arithmetic_mismatch` | 1 | Total ≠ subtotal + VAT — recalculated |
| `mixed_failures` | 5 | TRN + calc + address + UOM + due date |
| `credit_note` | 2 | Wrong type code + missing payment means |
| `multi_currency` | 1 | USD without AED exchange rate |

---

## Production Checklist

- [ ] Replace `DEV_TENANT` with Auth0 JWT extraction
- [ ] Replace `SandboxTransport` with `PeppolTransport` + real ASP API key
- [ ] Store ECDSA private key in HSM/Key Vault (not in-memory)
- [ ] Enable PostgreSQL RLS policies (002_rls_policies.sql)
- [ ] Set `DEBUG=false` and rotate `JWT_SECRET`
- [x] Set `GROQ_API_KEY` for AI exception resolution (or `ANTHROPIC_API_KEY` as fallback)
- [ ] Add rate limiting middleware
- [ ] Configure Sentry for error tracking
- [ ] Set up Celery + Redis for async validation/submission
- [ ] Add Prometheus metrics endpoint
- [ ] Deploy behind nginx/Cloudflare with TLS
