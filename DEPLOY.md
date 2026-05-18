# Aarama v3.1.0 — Engineer Deployment Guide

**Target:** `e-invoice.aarama.in`
**Stack:** Next.js 14 + FastAPI + PostgreSQL + Celery + Redis
**Azure region:** UAE North (AKS)
**Demo URL:** `https://e-invoice.aarama.in/demo`

---

## Quick sanity check (run this first, takes 2 seconds)

```bash
cd backend
python smoke_test.py
# Must print: RESULT: 17/17 passed
```

If it fails, fix locally before touching the VM.

---

## First-time deploy

### 1. Copy files to VM

```bash
scp -r e-invoicing-v5/ aarama@<vm-ip>:~/aarama/
```

### 2. Set environment variables

```bash
cd ~/aarama
cp infra/.env.example .env
nano .env
```

Required values:

```env
DATABASE_URL=postgresql+asyncpg://aarama:STRONG_PASSWORD@db:5432/aarama_db

# Generate with: openssl rand -hex 32
JWT_SECRET=<64-char random hex>
INTERNAL_API_KEY=<64-char random hex>

DOCS_ENABLED=false
SANDBOX_EXPOSE_RULE_IDS=false
AARAMA_ENV=production

# Optional — AI resolver works without these, LLM fallback disabled
GROQ_API_KEY=<groq key>
ANTHROPIC_API_KEY=<anthropic key>
```

### 3. Build and start

```bash
cd ~/aarama
docker compose -f infra/docker-compose.yml up -d --build
```

Wait ~2 minutes, then verify all 5 services are Up:

```bash
docker compose -f infra/docker-compose.yml ps
```

### 4. Apply schema

```bash
docker compose -f infra/docker-compose.yml exec api alembic upgrade head
```

### 5. Seed demo accounts

```bash
docker compose -f infra/docker-compose.yml exec api python seed_demo.py
```

Expected:
```
1. ACCOUNTS
   + Created: demo@aarama.ae (Gulf Industrial Supplies LLC)
   + Created: demo2@aarama.ae (same tenant — backend-driven demo)
   + Created: demo3@aarama.ae (Acme Trading LLC — empty new-customer account)
2. VENDORS
   + Emirates Steel Arkan (Abu Dhabi)
   ... (7 vendors total)
3. INVOICES
   ... (10 invoices seeded)
```

### 6. Verification checklist

```bash
BASE=https://e-invoice.aarama.in

# Health
curl -s $BASE/health | python3 -m json.tool
# Must show: "status":"healthy","version":"3.1.0","database":true

# Docs locked (must return 404)
curl -o /dev/null -w "%{http_code}" $BASE/docs
curl -o /dev/null -w "%{http_code}" $BASE/openapi.json

# Engine info protected (must return 403)
curl -o /dev/null -w "%{http_code}" $BASE/api/v1/invoices/engine/info

# Demo login (must return access_token)
curl -s -X POST $BASE/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@aarama.ae","password":"demo123"}' | python3 -c \
  "import sys,json; d=json.load(sys.stdin); print('OK' if 'access_token' in d else 'FAIL:', d.get('detail',''))"

# Full smoke test (must print RESULT: 17/17 passed)
python backend/smoke_test.py
```

---

## Re-deploy (updates only)

```bash
cd ~/aarama && git pull
docker compose -f infra/docker-compose.yml up -d --build api worker frontend
# If schema changed:
docker compose -f infra/docker-compose.yml exec api alembic upgrade head
```

---

## Demo accounts

| Email | Password | Mode | Use for |
|-------|----------|------|---------|
| `demo@aarama.ae` | `demo123` | DEMO (blue) | Jaskiran demo — static data, offline-capable, never fails |
| `demo2@aarama.ae` | `demo123` | LIVE (green) | Proving backend is live — same story, real API |
| `demo3@aarama.ae` | `demo123` | NEW (orange) | Showing onboarding — empty new customer |

---

## Demo walkthrough (Monday — Jaskiran)

**Login:** `demo@aarama.ae / demo123` → Explore demo (or Sign in)

**Order — 12 minutes:**

1. **Dashboard** — Input VAT at Risk AED 47.2K is the opening number. Hero metric.
2. **Exceptions** — Click AI diagnosis on GIS-2026-0004. Show the SAP B1 fix instruction. Message: we identify the exact field, you fix it in your ERP.
3. **Master Data** — Pre-flight banner: 4 vendors causing 100% rejection. Depth competitors don't have.
4. **CFO Intelligence** — VAT at risk table, counterparty readiness, audit score.
5. **VAT Reconciliation** — Q1 gap flagged. CFO's monthly close view.
6. **System Status** — Incident log with FTA notification timestamps. AED 1,000/day penalty.
7. **How it works** — Deterministic-first architecture for Jaskiran specifically.
8. **ERP sync** — SAP B1 live stream.

**White-label demo:** theme switcher bottom-right. Show Theme B (Navy · banking) as the Precise/ENBD branded version. Show Theme E (Dark · finance OS) for premium positioning.

---

## Troubleshooting

**Login 401 after seeding:**
Re-run `docker compose exec api python seed_demo.py` — it's idempotent.

**Dashboard 500:**
Check `docker compose logs api | grep ERROR | tail -10` — usually missing env var.

**Frontend blank:**
`docker compose up -d --build frontend` — usually failed npm build or missing API URL.

**Rule IDs still visible:**
`docker compose up -d --force-recreate api` — config cached at startup.

**Celery not processing:**
Check `REDIS_URL` in `.env`. `docker compose logs worker | tail -20`.

---

## Security flags (must be set in production)

| Flag | Production value | What it does |
|------|-----------------|--------------|
| `DOCS_ENABLED` | `false` | Hides `/docs`, `/redoc`, `/openapi.json` |
| `SANDBOX_EXPOSE_RULE_IDS` | `false` | Strips rule IDs (IBR-CO-15 etc.) from sandbox responses |
| `INTERNAL_API_KEY` | 64-char random hex | Gates `/engine/info` endpoint |
| `JWT_SECRET` | 64-char random hex | Signs all auth tokens |

---

## Architecture

```
Internet → nginx → Next.js (:3000)   [/demo, /]
                → FastAPI (:8000)    [/api/v1/*]
                      ↓
              PostgreSQL (:5432)
              Redis + Celery (background jobs)
              Groq API (AI resolver — optional)
              ASP: SunTec Xelerate / Flick Network
```

---

*Contact AG before making any changes to production.*
