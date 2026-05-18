# Aarama E-Invoicing Platform — Engineer Handoff

## Quick Start

```bash
# 1. Clone and enter
tar xzf aarama-einvoice-complete.tar.gz
cd aarama-einvoice

# 2. Environment
cp .env.example .env
# Edit .env with your DATABASE_URL, JWT_SECRET, STRIPE_KEY, etc.

# 3. Backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# 4. Frontend
cd frontend && npm install && npm run dev

# 5. Docker (full stack)
docker-compose up --build
```

## Architecture

```
aarama-einvoice/
├── app/                          # FastAPI backend
│   ├── api/                      # Route handlers (7 routers, 54 endpoints)
│   │   ├── invoices.py           # Invoice CRUD + sandbox validation
│   │   ├── endpoints.py          # Dashboard, vendors, exceptions, analytics, audit
│   │   ├── auth_routes.py        # Login, signup, refresh, billing
│   │   ├── ai_resolver.py        # AI exception resolution
│   │   ├── platform.py           # OCR, status, ERP connectors
│   │   ├── reports.py            # PDF/CSV report generation
│   │   └── webhooks_inbound.py   # ASP, Stripe, ERP webhooks
│   ├── services/                 # Business logic (22 modules)
│   │   ├── validation_engine_v2.py  # 120+ PINT-AE rules (THE core IP)
│   │   ├── ai_exception_resolver.py # LLM-powered fix suggestions
│   │   ├── billing.py            # Stripe integration, 4 plans, metering
│   │   ├── storage.py            # S3/GCS/local object storage
│   │   ├── observability.py      # Prometheus, JSON logging, Sentry
│   │   ├── ubl_generator.py      # UBL 2.1 XML generation
│   │   ├── asp_submission.py     # ASP provider abstraction
│   │   └── ...                   # OCR, PDF, email, QR, webhooks
│   ├── models/models.py          # 12 SQLAlchemy models
│   ├── schemas/schemas.py        # Pydantic request/response schemas
│   ├── auth.py                   # JWT + API key authentication
│   ├── config.py                 # Settings (env-based)
│   └── main.py                   # App factory, middleware, router mount
├── frontend/                     # Next.js 14 dashboard
│   └── src/
│       ├── app/                  # 17 pages (invoices, dashboard, vendors, etc.)
│       ├── components/           # Shell, navigation, auth gating
│       └── lib/                  # API client (auth.js, api.js)
├── alembic/versions/             # 3 migrations (001→003)
├── tests/                        # 19 test files, 45+ tests passing
│   ├── load/locustfile.py        # Locust load tests (4 user profiles)
│   └── test_e2e_pipeline.py      # Full lifecycle E2E tests
├── infra/terraform/main.tf       # Azure UAE North (AKS, PG, Redis, Blob, KV)
├── k8s/aarama.yaml               # Kubernetes deployment manifests
├── .github/workflows/ci.yml      # CI/CD: lint→test→build→deploy
├── docker-compose.yml            # Local dev (PG, Redis, API, Frontend)
├── Dockerfile                    # Multi-stage production build
└── scripts/
    ├── export_openapi.py         # Static OpenAPI spec export
    ├── 001-004_*.sql             # Schema, RLS, indexes, seed data
    └── demo_pipeline.py          # Demo runner
```

## Key Numbers

| Metric | Value |
|---|---|
| Python (backend + tests) | 31,472 lines across 81 files |
| JavaScript (frontend) | 2,810 lines across 26 files |
| API endpoints | 54 |
| Dashboard pages | 17 |
| Database models | 12 tables |
| Validation rules | 120+ PINT-AE rules |
| AI resolver rules | 39 auto-fix patterns |
| Service modules | 22 |
| Alembic migrations | 3 (001→003) |
| Test files | 19 |

## Auth

All protected endpoints require `Authorization: Bearer <jwt>` or `X-API-Key: aar_...`.

- JWT issued by `POST /api/v1/auth/login` or `POST /api/v1/auth/signup`
- API keys generated during tenant provisioning
- Public endpoints: `/health`, `/metrics`, sandbox validation, engine info

## Environment Variables (critical)

```
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/aarama
REDIS_URL=redis://host:6379/0
JWT_SECRET=<random 64 char string>
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
SENTRY_DSN=https://...@sentry.io/...
GROQ_API_KEY=gsk_...           # Primary LLM
ANTHROPIC_API_KEY=sk-ant-...   # Fallback LLM
AUTH0_DOMAIN=aarama.auth0.com  # Optional SSO
```

## Deploy to Production

```bash
# 1. Provision Azure infra
cd infra/terraform
cp prod.tfvars.example prod.tfvars
# Set pg_admin_password
terraform init && terraform apply -var-file=prod.tfvars

# 2. Push to GitHub — CI/CD handles the rest
git remote add origin <your-repo>
git push -u origin main
# GitHub Actions: lint → test → build Docker → deploy to AKS
```

## What's Blocked on External Parties

1. **Real ASP integration** — waiting on ASP providers (ClearTax, Flick, Basware) to publish production APIs
2. **FTA sandbox** — waiting on UAE Federal Tax Authority test environment
3. **ASP accreditation** — regulatory process, not code

## Running Tests

```bash
# Unit + integration (no DB required)
python -m pytest tests/test_session21.py tests/test_e2e_pipeline.py --noconftest -v

# Full suite (needs PostgreSQL + Redis)
python -m pytest tests/ -v

# Load tests
pip install locust
locust -f tests/load/locustfile.py --host http://localhost:8000
```
