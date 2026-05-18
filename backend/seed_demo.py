"""#!/usr/bin/env python3

Aarama Full Demo Seed
Run on server: python3 seed_demo.py
Or with custom URL: API_URL=http://40.81.241.175:8000/api/v1 python3 seed_demo.py
Creates: demo account, 7 vendors, 10 invoices, triggers validation + AI resolution + submission.
Login: demo@aarama.ae / demo123 (or click Explore Live Demo butto
import json, urllib.request, os, sys

# Auto-detect: env var > command line arg > localhost fallback
API = os.environ.get("API_URL") or (sys.argv[1] if len(sys.argv) > 1 else None) or "http://localhost:8000/api/v1"
print(f"  Using API: {API}")
print(f"  (Override with: API_URL=http://your-host:8000/api/v1 python3 seed_demo.py)")

def post(path, data, token=None):
    body = json.dumps(data).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token: headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{API}{path}", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as resp: return json.loads(resp.read()), resp.status
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read()), e.code
        except: return {"error": str(e)}, e.code

def get(path, token=None):
    headers = {}
    if token: headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{API}{path}", headers=headers)
    try:
        with urllib.request.urlopen(req) as resp: return json.loads(resp.read()), resp.status
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read()), e.code
        except: return {"error": str(e)}, e.code

print("=" * 60)
print("  Aarama Demo Seed")
print("=" * 60)

# ─── ACCOUNT SETUP ────────────────────────────────────────────────────────────
# Three demo accounts, three different experiences:
#   demo@aarama.ae   → offline demo mode (static data, no backend needed)
#   demo2@aarama.ae  → live backend, same Gulf Industrial Supplies tenant, rich data
#   demo3@aarama.ae  → live backend, fresh empty tenant (onboarding flow)
# ──────────────────────────────────────────────────────────────────────────────

print("\n1. ACCOUNTS")

# ── demo@aarama.ae — primary Gulf Industrial Supplies account ──────────────
r, s = post("/auth/signup", {"name": "Gulf Industrial Supplies LLC", "email": "demo@aarama.ae", "password": "demo123", "trn": "100345678901234"})
if s == 201:
    token = r["access_token"]; print(f"   + Created: demo@aarama.ae ({r['user']['tenant_name']})")
elif s == 409:
    r, s = post("/auth/login", {"email": "demo@aarama.ae", "password": "demo123"})
    if s == 200: token = r["access_token"]; print("   + Already exists: demo@aarama.ae")
    else: print(f"   x Login failed: {r}"); exit(1)
else: print(f"   x Signup failed: {s} {r}"); exit(1)

# ── demo2@aarama.ae — second user in same Gulf Industrial Supplies tenant ──
# This account hits the real backend and shows the same seeded data as demo1
# but driven by live API calls instead of static JS data.
r2, s2 = post("/auth/signup", {"name": "Gulf Industrial Supplies LLC", "email": "demo2@aarama.ae", "password": "demo123", "trn": "100345678901235"})
if s2 == 201:
    print(f"   + Created: demo2@aarama.ae (same tenant — backend-driven demo)")
elif s2 == 409:
    print("   + Already exists: demo2@aarama.ae")
else:
    # If signup returns error about duplicate TRN, try adding as user to existing tenant
    # (Some backends require inviting users; fall back to a different TRN)
    r2, s2 = post("/auth/signup", {"name": "Gulf Industrial Supplies LLC", "email": "demo2@aarama.ae", "password": "demo123", "trn": "100345678901236"})
    if s2 == 201: print(f"   + Created: demo2@aarama.ae")
    elif s2 == 409: print("   + Already exists: demo2@aarama.ae")
    else: print(f"   ~ demo2 signup issue: {s2} {r2} — continuing")

# ── demo3@aarama.ae — fresh empty tenant for new-customer onboarding demo ──
r3, s3 = post("/auth/signup", {"name": "Acme Trading LLC", "email": "demo3@aarama.ae", "password": "demo123", "trn": "100999888777666"})
if s3 == 201:
    print(f"   + Created: demo3@aarama.ae (Acme Trading LLC — empty new-customer account)")
elif s3 == 409:
    print("   + Already exists: demo3@aarama.ae")
else:
    print(f"   ~ demo3 signup issue: {s3} {r3} — continuing")

# 2. VENDORS
print("\n2. VENDORS")
for v in [
    {"name": "Emirates Steel Arkan", "trn": "100234567890003", "email": "accounts@emiratessteel.ae", "city": "Abu Dhabi", "contact_person": "Mohammed Al Hashimi"},
    {"name": "ADNOC Distribution", "trn": "100876543210099", "email": "procurement@adnoc.ae", "city": "Abu Dhabi", "contact_person": "Fatima Al Mansoori"},
    {"name": "Majid Al Futtaim Holding", "trn": "100456789012345", "email": "finance@maf.ae", "city": "Dubai", "contact_person": "Sarah Khan"},
    {"name": "Dubai Holding Commercial", "trn": "100987654321007", "email": "ap@dubaiholding.ae", "city": "Dubai", "contact_person": "Ahmad Rashid"},
    {"name": "RAK Ceramics PJSC", "trn": "100678901234567", "email": "purchase@rakceramics.ae", "city": "Ras Al Khaimah", "contact_person": "Vikram Patel"},
    {"name": "Sharjah Cement & Industrial Dev", "trn": "100789012345678", "email": "finance@shcement.ae", "city": "Sharjah", "contact_person": "Hassan Al Shamsi"},
    {"name": "Emirates Flight Catering", "trn": "100321654987000", "email": "procurement@ekfc.ae", "city": "Dubai", "contact_person": "James D'Souza"},
]:
    r, s = post("/vendors", v, token)
    if s in (200, 201):
        print(f"   + {v['name']} ({v['city']})")
    else:
        # 409 = duplicate check, 500 = IntegrityError from UniqueConstraint on (tenant_id, trn)
        print(f"   ~ {v['name']} ({v['city']}) — already exists")

# 3. INVOICES — check existing first to avoid duplicates on re-run
print("\n3. INVOICES")

# Check what invoices already exist
existing_r, existing_s = get("/invoices?page=1&page_size=100", token)
existing_nums = set()
if existing_s == 200:
    items = existing_r.get("items", existing_r.get("invoices", []))
    if isinstance(items, list):
        existing_nums = {inv.get("invoice_number") for inv in items}
if existing_nums:
    print(f"   (found {len(existing_nums)} existing invoices — will skip duplicates)")

INVOICES = [
    ("Emirates Steel — CLEAN, AED 1.35M", "PASS", {"invoice_number":"GIS-2026-0001","document_type_code":"380","invoice_date":"2026-03-15","due_date":"2026-04-14","currency_code":"AED","buyer_name":"Emirates Steel Arkan","buyer_trn":"100234567890003","lines":[{"description":"Structural Steel Beams Grade S355 — 450 Tonnes","item_code":"STL-S355","unit_code":"TNE","quantity":450,"unit_price":2850.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Majid Al Futtaim — CLEAN, 2 lines", "PASS", {"invoice_number":"GIS-2026-0002","document_type_code":"380","invoice_date":"2026-03-15","due_date":"2026-04-14","currency_code":"AED","buyer_name":"Majid Al Futtaim Holding","buyer_trn":"100456789012345","lines":[{"description":"Industrial Cleaning Chemicals 200KG","item_code":"CHM-ALK","unit_code":"KGM","quantity":200,"unit_price":85.00,"vat_category":"S","vat_rate":5.00},{"description":"Protective Gloves Nitrile 50 Boxes","item_code":"PPE-GLV","unit_code":"EA","quantity":50,"unit_price":45.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Dubai Holding — CLEAN, PPE order", "PASS", {"invoice_number":"GIS-2026-0003","document_type_code":"380","invoice_date":"2026-03-16","due_date":"2026-04-15","currency_code":"AED","buyer_name":"Dubai Holding Commercial","buyer_trn":"100987654321007","lines":[{"description":"Safety Equipment PPE Kit (Helmet+Vest+Boots)","item_code":"PPE-KIT","unit_code":"EA","quantity":500,"unit_price":245.00,"vat_category":"S","vat_rate":5.00}]}),
    ("ADNOC — BAD: 14-digit TRN", "FAIL", {"invoice_number":"GIS-2026-0004","document_type_code":"380","invoice_date":"2026-03-17","due_date":"2026-04-16","currency_code":"AED","buyer_name":"ADNOC Distribution","buyer_trn":"10087654321009","lines":[{"description":"Industrial Polyethylene Pellets HDPE 100T","item_code":"PET-HDPE","unit_code":"TNE","quantity":100,"unit_price":4200.00,"vat_category":"S","vat_rate":5.00}]}),
    ("RAK Ceramics — BAD: no TRN", "FAIL", {"invoice_number":"GIS-2026-0005","document_type_code":"380","invoice_date":"2026-03-18","due_date":"2026-04-17","currency_code":"AED","buyer_name":"RAK Ceramics PJSC","lines":[{"description":"Ceramic Tile Adhesive Industrial 800 Bags","item_code":"CRM-ADH","unit_code":"BG","quantity":800,"unit_price":42.50,"vat_category":"S","vat_rate":5.00}]}),
    ("Sharjah Cement — CLEAN, AED 409K", "PASS", {"invoice_number":"GIS-2026-0006","document_type_code":"380","invoice_date":"2026-03-19","due_date":"2026-04-18","currency_code":"AED","buyer_name":"Sharjah Cement & Industrial Dev","buyer_trn":"100789012345678","lines":[{"description":"Portland Cement OPC 53 Grade Bulk 2000T","item_code":"CEM-OPC53","unit_code":"TNE","quantity":2000,"unit_price":195.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Al Ghurair — CLEAN, zero-rated", "PASS", {"invoice_number":"GIS-2026-0007","document_type_code":"380","invoice_date":"2026-03-20","currency_code":"AED","buyer_name":"Al Ghurair Resources LLC","buyer_trn":"100567890123456","lines":[{"description":"Polypropylene Resin H350 Export 300T","item_code":"PPR-H350","unit_code":"TNE","quantity":300,"unit_price":3800.00,"vat_category":"Z","vat_rate":0.00}]}),
    ("National Cement — BAD: 10-digit TRN+USD", "FAIL", {"invoice_number":"GIS-2026-0008","document_type_code":"380","invoice_date":"2026-03-21","due_date":"2026-04-20","currency_code":"USD","buyer_name":"National Cement Company","buyer_trn":"1008901234","lines":[{"description":"Silica Sand Fine Grade 100mesh 500T","item_code":"SND-SIL","unit_code":"TNE","quantity":500,"unit_price":120.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Emirates Steel — Credit Note 381", "CN", {"invoice_number":"CN-2026-0001","document_type_code":"381","invoice_date":"2026-03-22","currency_code":"AED","buyer_name":"Emirates Steel Arkan","buyer_trn":"100234567890003","lines":[{"description":"Credit for damaged Steel Beams Ref GIS-2026-0001","item_code":"STL-S355","unit_code":"TNE","quantity":50,"unit_price":2850.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Emirates Flight Catering — CLEAN, AED 449K", "PASS", {"invoice_number":"GIS-2026-0009","document_type_code":"380","invoice_date":"2026-03-23","due_date":"2026-04-22","currency_code":"AED","buyer_name":"Emirates Flight Catering","buyer_trn":"100321654987000","lines":[{"description":"SS Kitchen Equipment Commercial 15 units","item_code":"EQP-SS","unit_code":"EA","quantity":15,"unit_price":28500.00,"vat_category":"S","vat_rate":5.00}]}),
]

inv_ids = {}
for i, (label, expect, data) in enumerate(INVOICES, 1):
    if data["invoice_number"] in existing_nums:
        # Already exists — find its ID from the existing list
        for inv in items:
            if inv.get("invoice_number") == data["invoice_number"]:
                inv_ids[data["invoice_number"]] = inv["id"]
                break
        print(f"   {i:2d}. {label} → already exists, skipping")
        continue
    r, s = post("/invoices", data, token)
    if s == 201:
        inv_ids[data["invoice_number"]] = r["id"]
        print(f"   {i:2d}. {label} → AED {float(r.get('total_amount',0)):,.0f}")
    else:
        print(f"   {i:2d}. {label} → {s}: {str(r.get('detail',''))[:80]}")

# 4. VALIDATE
print("\n4. VALIDATE ALL")
for num, iid in inv_ids.items():
    r, s = post(f"/invoices/{iid}/revalidate", {}, token)
    if s in (200, 201):
        state = r.get("state", "?")
        fails = sum(1 for v in r.get("validation_results", []) if not v.get("passed", True))
        print(f"   {'x' if fails else '+'} {num} → {state} ({fails} failures)" if fails else f"   + {num} → {state}")
    else:
        print(f"   ? {num} → {s}")

# 5. AI RESOLVE on failures
print("\n5. AI RESOLVE (failing invoices)")
for num, iid in inv_ids.items():
    r, s = get(f"/invoices/{iid}", token)
    if s == 200:
        fails = [v for v in r.get("validation_results", []) if not v.get("passed", True)]
        if fails:
            # The /ai/resolve endpoint is stateless — needs full invoice data, not just an ID
            resolve_data = {
                "invoice_number": r.get("invoice_number", num),
                "document_type_code": r.get("document_type_code", "380"),
                "invoice_date": r.get("invoice_date", "2026-03-15"),
                "currency_code": r.get("currency_code", "AED"),
                "seller_trn": "100345678901234",
                "buyer_trn": r.get("buyer_trn", ""),
                "seller_name": "Gulf Industrial Supplies LLC",
                "buyer_name": r.get("buyer_name", ""),
                "subtotal": str(r.get("subtotal", "0")),
                "total_vat": str(r.get("total_vat", "0")),
                "total_amount": str(r.get("total_amount", "0")),
                "failed_rules": [
                    {"rule_id": f["rule_id"], "rule_name": f.get("rule_id",""), "category": f.get("rule_category","PINT"), "severity": f.get("severity","ERROR"), "error_message": f.get("error_message","Validation failed")}
                    for f in fails[:5]
                ],
            }
            ar, az = post("/ai/resolve", resolve_data, token)
            if az in (200, 201) and isinstance(ar, dict):
                resolutions = ar.get("resolutions", [])
                auto = sum(1 for rx in resolutions if rx.get("action") == "AUTO_FIX")
                print(f"   * {num} — {len(fails)} failures → {len(resolutions)} resolved ({auto} auto-fixed)")
            else:
                print(f"   * {num} — {len(fails)} failures → resolve returned {az} (AI service may not be connected)")

# 6. SUBMIT clean ones
print("\n6. SUBMIT (clean invoices)")
for num, iid in inv_ids.items():
    r, s = get(f"/invoices/{iid}", token)
    if s == 200 and r.get("state") in ("READY", "ACCEPTED"):
        sr, ss = post(f"/invoices/{iid}/submit", {}, token)
        state = sr.get("state", "?") if isinstance(sr, dict) and ss in (200, 201) else f"({ss})"
        print(f"   + {num} → {state}")

print("\n" + "=" * 60)
print("  DONE — Demo ready")
print("=" * 60)
print(f"\n  Login:    demo@aarama.ae / demo123")
print(f"  Or:       Click 'Explore Live Demo' on login page\n")
print("  TAB WALKTHROUGH:")
print("  Dashboard      → KPIs, chart, recent invoices")
print("  Invoices       → 10 invoices, click any for detail + validation rules")
print("  Invoice 0004   → ADNOC TRN failure (14 digits)")
print("  Invoice 0005   → RAK missing TRN")
print("  Invoice 0008   → National Cement bad TRN + USD")
print("  Invoice 0007   → Al Ghurair zero-rated export")
print("  CN-0001        → Credit note type 381")
print("  Exceptions     → All failures with AI resolve button")
print("  Bulk CSV       → Upload test CSV for validation")
print("  Reports        → Invoice Register / VAT Return / Scorecard PDFs")
print("  Analytics      → Compliance rate, volume, top vendors")
print("  Vendors        → 7 UAE companies with invoice counts")
print("  Audit Log      → All actions timestamped")
print("  Compliance     → Readiness checklist + penalty schedule")
print("  Settings       → Platform version, features, health")
print("=" * 60)
"""




#!/usr/bin/env python3
"""
Aarama Full Demo Seed
Run on server: python3 seed_demo.py
Or with custom URL: API_URL=http://40.81.241.175:8000/api/v1 python3 seed_demo.py
Creates: demo account, 7 vendors, 10 invoices, triggers validation + AI resolution + submission.
Login: demo2@aarama.ae / demo123 (or click Explore Live Demo button)
"""
import json, urllib.request, os, sys

# Auto-detect: env var > command line arg > localhost fallback
API = os.environ.get("API_URL") or (sys.argv[1] if len(sys.argv) > 1 else None) or "http://localhost:8000/api/v1"
print(f"  Using API: {API}")
print(f"  (Override with: API_URL=http://your-host:8000/api/v1 python3 seed_demo.py)")

def post(path, data, token=None):
    body = json.dumps(data).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token: headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{API}{path}", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as resp: return json.loads(resp.read()), resp.status
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read()), e.code
        except: return {"error": str(e)}, e.code

def get(path, token=None):
    headers = {}
    if token: headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{API}{path}", headers=headers)
    try:
        with urllib.request.urlopen(req) as resp: return json.loads(resp.read()), resp.status
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read()), e.code
        except: return {"error": str(e)}, e.code

print("=" * 60)
print("  Aarama Demo Seed")
print("=" * 60)

# 1. ACCOUNT
print("\n1. ACCOUNT")
r, s = post("/auth/signup", {"name": "Gulf Industrial Supplies LLC", "email": "demo2@aarama.ae", "password": "demo123", "trn": "100345678902345"})
if s == 201:
    token = r["access_token"]; print(f"   + Created: {r['user']['tenant_name']}")
elif s == 409:
    r, s = post("/auth/login", {"email": "demo2@aarama.ae", "password": "demo123"})
    if s == 200: token = r["access_token"]; print("   + Logged into existing account")
    else: print(f"   x Login failed: {r}"); exit(1)
else: print(f"   x Signup failed: {s} {r}"); exit(1)

# 2. VENDORS
print("\n2. VENDORS")
for v in [
    {"name": "Emirates Steel Arkan", "trn": "100234567890003", "email": "accounts@emiratessteel.ae", "city": "Abu Dhabi", "contact_person": "Mohammed Al Hashimi"},
    {"name": "ADNOC Distribution", "trn": "100876543210099", "email": "procurement@adnoc.ae", "city": "Abu Dhabi", "contact_person": "Fatima Al Mansoori"},
    {"name": "Majid Al Futtaim Holding", "trn": "100456789012345", "email": "finance@maf.ae", "city": "Dubai", "contact_person": "Sarah Khan"},
    {"name": "Dubai Holding Commercial", "trn": "100987654321007", "email": "ap@dubaiholding.ae", "city": "Dubai", "contact_person": "Ahmad Rashid"},
    {"name": "RAK Ceramics PJSC", "trn": "100678901234567", "email": "purchase@rakceramics.ae", "city": "Ras Al Khaimah", "contact_person": "Vikram Patel"},
    {"name": "Sharjah Cement & Industrial Dev", "trn": "100789012345678", "email": "finance@shcement.ae", "city": "Sharjah", "contact_person": "Hassan Al Shamsi"},
    {"name": "Emirates Flight Catering", "trn": "100321654987000", "email": "procurement@ekfc.ae", "city": "Dubai", "contact_person": "James D'Souza"},
]:
    r, s = post("/vendors", v, token)
    if s in (200, 201):
        print(f"   + {v['name']} ({v['city']})")
    else:
        # 409 = duplicate check, 500 = IntegrityError from UniqueConstraint on (tenant_id, trn)
        print(f"   ~ {v['name']} ({v['city']}) — already exists")

# 3. INVOICES — check existing first to avoid duplicates on re-run
print("\n3. INVOICES")

# Check what invoices already exist
existing_r, existing_s = get("/invoices?page=1&page_size=100", token)
existing_nums = set()
if existing_s == 200:
    items = existing_r.get("items", existing_r.get("invoices", []))
    if isinstance(items, list):
        existing_nums = {inv.get("invoice_number") for inv in items}
if existing_nums:
    print(f"   (found {len(existing_nums)} existing invoices — will skip duplicates)")

INVOICES = [
    ("Emirates Steel — CLEAN, AED 1.35M", "PASS", {"invoice_number":"GIS-2026-0001","document_type_code":"380","invoice_date":"2026-03-15","due_date":"2026-04-14","currency_code":"AED","buyer_name":"Emirates Steel Arkan","buyer_trn":"100234567890003","lines":[{"description":"Structural Steel Beams Grade S355 — 450 Tonnes","item_code":"STL-S355","unit_code":"TNE","quantity":450,"unit_price":2850.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Majid Al Futtaim — CLEAN, 2 lines", "PASS", {"invoice_number":"GIS-2026-0002","document_type_code":"380","invoice_date":"2026-03-15","due_date":"2026-04-14","currency_code":"AED","buyer_name":"Majid Al Futtaim Holding","buyer_trn":"100456789012345","lines":[{"description":"Industrial Cleaning Chemicals 200KG","item_code":"CHM-ALK","unit_code":"KGM","quantity":200,"unit_price":85.00,"vat_category":"S","vat_rate":5.00},{"description":"Protective Gloves Nitrile 50 Boxes","item_code":"PPE-GLV","unit_code":"EA","quantity":50,"unit_price":45.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Dubai Holding — CLEAN, PPE order", "PASS", {"invoice_number":"GIS-2026-0003","document_type_code":"380","invoice_date":"2026-03-16","due_date":"2026-04-15","currency_code":"AED","buyer_name":"Dubai Holding Commercial","buyer_trn":"100987654321007","lines":[{"description":"Safety Equipment PPE Kit (Helmet+Vest+Boots)","item_code":"PPE-KIT","unit_code":"EA","quantity":500,"unit_price":245.00,"vat_category":"S","vat_rate":5.00}]}),
    ("ADNOC — BAD: 14-digit TRN", "FAIL", {"invoice_number":"GIS-2026-0004","document_type_code":"380","invoice_date":"2026-03-17","due_date":"2026-04-16","currency_code":"AED","buyer_name":"ADNOC Distribution","buyer_trn":"10087654321009","lines":[{"description":"Industrial Polyethylene Pellets HDPE 100T","item_code":"PET-HDPE","unit_code":"TNE","quantity":100,"unit_price":4200.00,"vat_category":"S","vat_rate":5.00}]}),
    ("RAK Ceramics — BAD: no TRN", "FAIL", {"invoice_number":"GIS-2026-0005","document_type_code":"380","invoice_date":"2026-03-18","due_date":"2026-04-17","currency_code":"AED","buyer_name":"RAK Ceramics PJSC","lines":[{"description":"Ceramic Tile Adhesive Industrial 800 Bags","item_code":"CRM-ADH","unit_code":"BG","quantity":800,"unit_price":42.50,"vat_category":"S","vat_rate":5.00}]}),
    ("Sharjah Cement — CLEAN, AED 409K", "PASS", {"invoice_number":"GIS-2026-0006","document_type_code":"380","invoice_date":"2026-03-19","due_date":"2026-04-18","currency_code":"AED","buyer_name":"Sharjah Cement & Industrial Dev","buyer_trn":"100789012345678","lines":[{"description":"Portland Cement OPC 53 Grade Bulk 2000T","item_code":"CEM-OPC53","unit_code":"TNE","quantity":2000,"unit_price":195.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Al Ghurair — CLEAN, zero-rated", "PASS", {"invoice_number":"GIS-2026-0007","document_type_code":"380","invoice_date":"2026-03-20","currency_code":"AED","buyer_name":"Al Ghurair Resources LLC","buyer_trn":"100567890123456","lines":[{"description":"Polypropylene Resin H350 Export 300T","item_code":"PPR-H350","unit_code":"TNE","quantity":300,"unit_price":3800.00,"vat_category":"Z","vat_rate":0.00}]}),
    ("National Cement — BAD: 10-digit TRN+USD", "FAIL", {"invoice_number":"GIS-2026-0008","document_type_code":"380","invoice_date":"2026-03-21","due_date":"2026-04-20","currency_code":"USD","buyer_name":"National Cement Company","buyer_trn":"1008901234","lines":[{"description":"Silica Sand Fine Grade 100mesh 500T","item_code":"SND-SIL","unit_code":"TNE","quantity":500,"unit_price":120.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Emirates Steel — Credit Note 381", "CN", {"invoice_number":"CN-2026-0001","document_type_code":"381","invoice_date":"2026-03-22","currency_code":"AED","buyer_name":"Emirates Steel Arkan","buyer_trn":"100234567890003","lines":[{"description":"Credit for damaged Steel Beams Ref GIS-2026-0001","item_code":"STL-S355","unit_code":"TNE","quantity":50,"unit_price":2850.00,"vat_category":"S","vat_rate":5.00}]}),
    ("Emirates Flight Catering — CLEAN, AED 449K", "PASS", {"invoice_number":"GIS-2026-0009","document_type_code":"380","invoice_date":"2026-03-23","due_date":"2026-04-22","currency_code":"AED","buyer_name":"Emirates Flight Catering","buyer_trn":"100321654987000","lines":[{"description":"SS Kitchen Equipment Commercial 15 units","item_code":"EQP-SS","unit_code":"EA","quantity":15,"unit_price":28500.00,"vat_category":"S","vat_rate":5.00}]}),
]

inv_ids = {}
for i, (label, expect, data) in enumerate(INVOICES, 1):
    if data["invoice_number"] in existing_nums:
        # Already exists — find its ID from the existing list
        for inv in items:
            if inv.get("invoice_number") == data["invoice_number"]:
                inv_ids[data["invoice_number"]] = inv["id"]
                break
        print(f"   {i:2d}. {label} → already exists, skipping")
        continue
    r, s = post("/invoices", data, token)
    if s == 201:
        inv_ids[data["invoice_number"]] = r["id"]
        print(f"   {i:2d}. {label} → AED {float(r.get('total_amount',0)):,.0f}")
    else:
        print(f"   {i:2d}. {label} → {s}: {str(r.get('detail',''))[:80]}")

# 4. VALIDATE
print("\n4. VALIDATE ALL")
for num, iid in inv_ids.items():
    r, s = post(f"/invoices/{iid}/revalidate", {}, token)
    if s in (200, 201):
        state = r.get("state", "?")
        fails = sum(1 for v in r.get("validation_results", []) if not v.get("passed", True))
        print(f"   {'x' if fails else '+'} {num} → {state} ({fails} failures)" if fails else f"   + {num} → {state}")
    else:
        print(f"   ? {num} → {s}")

# 5. AI RESOLVE on failures
print("\n5. AI RESOLVE (failing invoices)")
for num, iid in inv_ids.items():
    r, s = get(f"/invoices/{iid}", token)
    if s == 200:
        fails = [v for v in r.get("validation_results", []) if not v.get("passed", True)]
        if fails:
            # The /ai/resolve endpoint is stateless — needs full invoice data, not just an ID
            resolve_data = {
                "invoice_number": r.get("invoice_number", num),
                "document_type_code": r.get("document_type_code", "380"),
                "invoice_date": r.get("invoice_date", "2026-03-15"),
                "currency_code": r.get("currency_code", "AED"),
                "seller_trn": "100345678902345",
                "buyer_trn": r.get("buyer_trn", ""),
                "seller_name": "Gulf Industrial Supplies LLC",
                "buyer_name": r.get("buyer_name", ""),
                "subtotal": str(r.get("subtotal", "0")),
                "total_vat": str(r.get("total_vat", "0")),
                "total_amount": str(r.get("total_amount", "0")),
                "failed_rules": [
                    {"rule_id": f["rule_id"], "rule_name": f.get("rule_id",""), "category": f.get("rule_category","PINT"), "severity": f.get("severity","ERROR"), "error_message": f.get("error_message","Validation failed")}
                    for f in fails[:5]
                ],
            }
            ar, az = post("/ai/resolve", resolve_data, token)
            if az in (200, 201) and isinstance(ar, dict):
                resolutions = ar.get("resolutions", [])
                auto = sum(1 for rx in resolutions if rx.get("action") == "AUTO_FIX")
                print(f"   * {num} — {len(fails)} failures → {len(resolutions)} resolved ({auto} auto-fixed)")
            else:
                print(f"   * {num} — {len(fails)} failures → resolve returned {az} (AI service may not be connected)")

# 6. SUBMIT clean ones
print("\n6. SUBMIT (clean invoices)")
for num, iid in inv_ids.items():
    r, s = get(f"/invoices/{iid}", token)
    if s == 200 and r.get("state") in ("READY", "ACCEPTED"):
        sr, ss = post(f"/invoices/{iid}/submit", {}, token)
        state = sr.get("state", "?") if isinstance(sr, dict) and ss in (200, 201) else f"({ss})"
        print(f"   + {num} → {state}")

print("\n" + "=" * 60)
print("  DONE — Demo ready")
print("=" * 60)
print(f"\n  Login:    demo2@aarama.ae / demo123")
print(f"  Or:       Click 'Explore Live Demo' on login page\n")
print("  TAB WALKTHROUGH:")
print("  Dashboard      → KPIs, chart, recent invoices")
print("  Invoices       → 10 invoices, click any for detail + validation rules")
print("  Invoice 0004   → ADNOC TRN failure (14 digits)")
print("  Invoice 0005   → RAK missing TRN")
print("  Invoice 0008   → National Cement bad TRN + USD")
print("  Invoice 0007   → Al Ghurair zero-rated export")
print("  CN-0001        → Credit note type 381")
print("  Exceptions     → All failures with AI resolve button")
print("  Bulk CSV       → Upload test CSV for validation")
print("  Reports        → Invoice Register / VAT Return / Scorecard PDFs")
print("  Analytics      → Compliance rate, volume, top vendors")
print("  Vendors        → 7 UAE companies with invoice counts")
print("  Audit Log      → All actions timestamped")
print("  Compliance     → Readiness checklist + penalty schedule")
print("  Settings       → Platform version, features, health")
print("=" * 60)
