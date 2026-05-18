# Aarama Demo Deployment — Engineer Instructions

## What This Does

This deployment adds three things to the live Aarama platform:

1. **Demo Login Button** — A green "Explore Live Demo" button on the login page that auto-logs in with pre-seeded demo credentials. No typing email/password. One click → inside the product.

2. **Bulk CSV Fix** — The Bulk CSV Upload page currently shows hardcoded dummy data ("CSV-001, Gulf Corp") because the frontend calls a URL that doesn't exist on the backend. This fix creates the correct endpoint and makes uploaded CSVs actually create invoices in the database.

3. **Demo Data Seed** — Creates a demo account (Gulf Industrial Supplies LLC), 7 real UAE vendor companies, and 10 invoices (6 clean, 3 with deliberate errors, 1 credit note). Runs validation on all invoices so every tab in the app has real data to show.

After deployment, someone can open the login page, tap "Explore Live Demo", and walk through every tab with realistic data — including validation failures, exception handling, vendor listings, audit trail, and compliance status.

---

## Files

```
demo-deploy/
├── README.md           ← You are here
├── login-page.js       ← New login page with demo button
├── bulk.py             ← New backend endpoint for CSV upload
└── seed_demo.py        ← Script to create demo account + data
```

### login-page.js
**Replaces:** `frontend/src/app/login/page.js`

Adds a prominent green "Explore Live Demo" button above the regular login form. When clicked, it auto-submits `demo@aarama.ae` / `demo123` and redirects to the dashboard. If the demo account doesn't exist yet (seed script hasn't run), it shows an error message telling you to run the seed script.

Everything else on the login page (email/password form, SSO button, signup link) remains unchanged.

### bulk.py
**Goes to:** `app/api/bulk.py` (new file)

The frontend's Bulk CSV page calls `POST /api/v1/bulk/upload-csv` but the backend only had `POST /api/v1/invoices/upload/csv` which was stateless (validate-only, no database writes). This new file:

- Creates the endpoint the frontend actually calls (`/bulk/upload-csv`)
- Accepts file upload via FormData (matching what the frontend sends)
- Parses CSV with the existing column alias fuzzy matching
- Creates real invoices in the database (not just validation)
- Returns data in the shape the frontend expects (`total_rows`, `parsed`, `pass_rate`, `parse_errors`, `invoices`)

Also requires a 2-line change to `app/main.py` to register the new router (see step 3 below).

### seed_demo.py
**Run once from server:** `python3 seed_demo.py`

Uses only Python standard library (no pip installs). Calls the API at `localhost:8000`. Does the following in order:

1. Creates a demo tenant + user via `POST /auth/signup` (or logs in if account already exists)
2. Creates 7 vendor records (Emirates Steel, ADNOC, Majid Al Futtaim, Dubai Holding, RAK Ceramics, Sharjah Cement, Emirates Flight Catering)
3. Creates 10 invoices — 6 clean ones that should pass validation, 3 with deliberate errors (bad TRN formats, missing TRN, wrong currency), and 1 credit note (document type 381)
4. Triggers `POST /invoices/{id}/revalidate` on every invoice — this populates the `validation_results` table with per-rule pass/fail data
5. Triggers AI resolution on failing invoices via `POST /ai/resolve` — this populates the `exceptions` table
6. Submits clean invoices via `POST /invoices/{id}/submit` — this triggers UBL XML generation and ASP submission

After running, every tab in the app pulls from real database records:

| Tab | What Shows |
|---|---|
| Dashboard | KPIs computed from 10 invoices, status chart, recent list |
| Invoices | 10 invoices with status badges, click any for detail |
| Invoice Detail | Line items, validation results per rule, state history |
| Exceptions | Failures from invoices 0004, 0005, 0008 with AI resolve button |
| Bulk CSV | Now actually creates invoices when you upload a CSV |
| Reports | Generates PDFs from real invoice data |
| Analytics | Compliance rate, total volume, top vendors from real data |
| Vendors | 7 UAE companies with invoice counts |
| Audit Log | Timestamped entries for every create/validate/submit action |
| Compliance | Readiness checklist + regulatory timeline (static content) |
| Settings | Platform version, feature toggles, health status |

---

## Deployment Steps

### Step 1: Copy login page
```bash
cp login-page.js frontend/src/app/login/page.js
```

### Step 2: Copy bulk upload endpoint
```bash
cp bulk.py app/api/bulk.py
```

### Step 3: Register the bulk router in main.py

Open `app/main.py` and make two additions:

**At the top**, with the other imports (around line 16):
```python
from app.api.bulk import router as bulk_router
```

**With the other `include_router` lines** (around line 161):
```python
app.include_router(bulk_router, prefix=PREFIX)
```

### Step 4: Restart the backend
However the backend is managed — docker restart, systemctl, or kill + re-run.

### Step 5: Rebuild and restart the frontend
```bash
cd frontend
npm run build
npm run start
```
Or however the frontend is deployed (PM2, Docker, etc.).

### Step 6: Run the seed script
```bash
# If running ON the Azure VM (backend is localhost):
python3 seed_demo.py

# If running from a different machine, set the API URL:
API_URL=http://40.81.241.175:8000/api/v1 python3 seed_demo.py

# Or pass as argument:
python3 seed_demo.py http://40.81.241.175:8000/api/v1
```

The script auto-detects: `API_URL` env var → command line argument → localhost fallback.

### Step 7: Verify

Open browser → `http://40.81.241.175:3000/login`

You should see the green "Explore Live Demo" button. Click it. Dashboard should show 10 invoices with KPIs. Click into GIS-2026-0004 (ADNOC) — should show TRN validation failure. Click Exceptions tab — should show the failing rules. Click Vendors — should show 7 companies.

---

## Demo Credentials

```
Email:    demo@aarama.ae
Password: demo123
Company:  Gulf Industrial Supplies LLC
TRN:      100345678901234
```

---

## What to Show in a Demo Walkthrough

**Happy path:** Click GIS-2026-0001 (Emirates Steel, AED 1.35M). Clean invoice, all validation rules pass, state is ACCEPTED or SUBMITTED. Shows the engine works.

**Failure — bad TRN:** Click GIS-2026-0004 (ADNOC). Buyer TRN is 14 digits instead of 15. Validation rules show specific failure with rule ID, field path, expected vs actual values.

**Failure — missing TRN:** Click GIS-2026-0005 (RAK Ceramics). No buyer TRN at all. Different failure pattern.

**Failure — wrong currency + bad TRN:** Click GIS-2026-0008 (National Cement). USD instead of AED, plus a 10-digit TRN. Multiple simultaneous failures.

**Zero-rated export:** Click GIS-2026-0007 (Al Ghurair). VAT category Z, rate 0%. Shows the engine handles all 6 UAE VAT categories correctly.

**Credit note:** Click CN-2026-0001. Document type 381 (credit note) referencing the original Emirates Steel invoice. Shows credit/debit note handling.

**Exceptions tab:** Shows all failures across all invoices in one view with severity badges and an AI resolve button.

**Bulk CSV:** Upload the test CSV file (provided separately) to show parse + validate + create flow.

**Compliance:** Regulatory timeline (July 2026 pilot → Jan 2027 mandatory) and penalty schedule.

---

## Troubleshooting

**seed_demo.py fails with connection error:** The backend isn't reachable. If running on the Azure VM, check `curl http://localhost:8000/api/v1/invoices/engine/info`. If running remotely, use `API_URL=http://40.81.241.175:8000/api/v1 python3 seed_demo.py`.

**Login page doesn't show demo button:** The frontend wasn't rebuilt after copying `login-page.js`. Run `npm run build && npm run start` in the frontend directory.

**Demo button shows "Demo account not set up":** The seed script hasn't been run yet, or it failed. Run `python3 seed_demo.py` and check output for errors.

**Bulk CSV still shows dummy data:** Either `bulk.py` wasn't copied to `app/api/`, or the router wasn't registered in `main.py`, or the backend wasn't restarted. Check all three.

**Invoices page is empty after seed:** The seed script may have failed at the invoice creation step. Check the output. Common cause: database tables don't exist (need to run migrations first).

**CORS errors in browser console:** The Azure VM IP must be in `CORS_ORIGINS` in `app/config.py`. v3.0.0 includes `http://40.81.241.175:3000` and `http://40.81.241.175:8000`. If your IP changed, update accordingly.

**Frontend can't reach backend API:** Check `NEXT_PUBLIC_API_URL` in `frontend/.env.local`. It should point to the backend URL (e.g., `http://40.81.241.175:8000`). Rebuild frontend after changing.
