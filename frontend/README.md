# Aarama — frontend

The integrated, dual-mode demo + product surface for the Aarama UAE e-invoicing platform.

```
.
├── src/app/         Next.js routes — root redirects to /demo
├── src/demo/        the v4 integrated demo (4,600 lines, single React file)
├── infra/
│   ├── docker-compose.yml   full-stack compose (frontend + backend + db + redis + nginx)
│   ├── nginx.conf           ingress routing
│   ├── deploy.sh            production deploy script for the Azure VM
│   └── .env.example         secrets template
└── Dockerfile       multi-stage build, ~140MB final image
```

The frontend has exactly two routes:

| Route   | What it does |
|---------|-----------------|
| `/`     | Redirects to `/demo` |
| `/demo` | The integrated demo. Login screen → demo mode (static data) or live mode (real backend). |

Everything else — dashboard, invoices, exceptions, audit log, settings — is rendered inside the demo as client-side state. There are no separate Next.js routes for them. This is intentional: the demo IS the product right now.

---

## 1) Run the demo locally (no backend)

This is the simplest mode. The demo runs in pure demo mode with hardcoded data — no backend required.

```bash
cd aarama-prod
npm install
npm run dev
```

Open http://localhost:3000 → redirects to `/demo`.

Sign in with `demo@aarama.ae` / `demo123` (or just click "Explore demo" — no login). All 13 pages render with the static dataset.

---

## 2) Run the full stack locally (frontend + backend + db)

This brings up everything — postgres, redis, FastAPI, Celery worker + beat, the Next.js frontend, and an nginx gateway in front of all of it.

**Pre-reqs:** Docker + the docker compose plugin. The `E-invoicing` repo cloned as a sibling to `aarama-prod`.

```
.
├── E-invoicing/          ← FastAPI backend
└── aarama-prod/          ← this repo
```

From the directory containing both:

```bash
# Set up secrets
cp aarama-prod/infra/.env.example .env
# Edit .env — at minimum set POSTGRES_PASSWORD and JWT_SECRET

# Copy compose + nginx into place
cp aarama-prod/infra/docker-compose.yml .
mkdir -p infra && cp aarama-prod/infra/nginx.conf infra/

# Bring it up
docker compose up -d --build

# Watch logs
docker compose logs -f
```

After 30–60s:

| URL | What |
|-----|------|
| http://localhost/             | Demo (root redirects to `/demo`) |
| http://localhost/demo         | Demo, explicit |
| http://localhost/health       | Backend health (JSON) |
| http://localhost/api/v1/invoices/engine/info | Engine spec (JSON, used by the demo's spec sheet) |
| http://localhost/docs         | FastAPI Swagger |

In the demo's login screen, sign in with `demo@aarama.ae / demo123` to use static data, or use a real account from your DB to hit the live backend.

The demo's "Engine specification" panel (top-right of `/demo` → How It Works) will fetch from the live backend when reachable — you'll see a small accent dot and "Verified against live backend" appear. The status pill at the bottom of that page polls `/health` every 30s.

Tear down: `docker compose down` (add `-v` to wipe the postgres volume).

---

## 3) Deploy to the Azure VM

Pre-reqs:

- SSH key authorised for the VM user (default `aarama` on `40.81.241.175`)
- The `E-invoicing` repo already cloned at `~/E-invoicing` on the VM
- A `~/.env` on the VM with production secrets (copy from `infra/.env.example`)

From the project root containing `aarama-prod`:

```bash
./aarama-prod/infra/deploy.sh
```

What this does:
1. rsyncs `aarama-prod/` to `~/aarama-prod/` on the VM
2. rsyncs `docker-compose.yml` and `nginx.conf` into place
3. builds all images on the VM
4. brings the stack up
5. runs `alembic upgrade head`
6. seeds demo accounts if absent
7. health-checks `/`, `/demo`, `/health`, and `/api/v1/invoices/engine/info`

Override defaults with env vars:
```bash
VM_HOST=1.2.3.4 VM_USER=ubuntu SSH_KEY=~/.ssh/other_key ./aarama-prod/infra/deploy.sh
```

Logs:
```bash
ssh aarama@40.81.241.175 'cd ~ && docker compose logs --tail=200 -f'
```

---

## Build verification

```bash
cd aarama-prod
npm run build
```

Expected output:

```
  ▲ Next.js 14.2.30
  ✓ Compiled successfully
  Route (app)
  ┌ ○ /                 139 B    87.6 kB First Load JS
  └ ○ /demo             1.32 kB  88.8 kB First Load JS
```

If the build fails, the most likely cause is a missing dependency in `package.json` — the demo imports `react`, `recharts`, and `lucide-react`. All three are listed.

---

## Notes

- The demo is a single `.jsx` file (`src/demo/aarama-demo-v4.jsx`) loaded with `next/dynamic` (no SSR). It manages its own theme, state, routing, and i18n internally.
- Demo-only pages (ERP Sync streaming animation, Bulk CSV upload, Compliance milestones, Reports catalog) intentionally stay demo-only — their visual choreography is the demo's signal moment and they have no useful live equivalent yet.
- All network calls in the demo (auth, dashboard, invoices, exceptions, vendors, audit log, engine info, health) go to `${NEXT_PUBLIC_API_BASE_URL}` which defaults to `/api/v1`. The browser hits same-origin via nginx — no CORS configuration needed.
- `next.config.js` sets `output: "standalone"` so the production image is small (~140MB).
