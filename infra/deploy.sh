#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Aarama production deploy
#
# Usage:
#   ./infra/deploy.sh                   # deploy production (default)
#   ENV=staging ./infra/deploy.sh       # deploy staging
#   VM_HOST=1.2.3.4 ./infra/deploy.sh   # different host
#
# What this does:
#   1. rsync ./aarama-prod (this repo) to the VM
#   2. rsync ./infra/docker-compose.yml + nginx.conf into place on the VM
#   3. on the VM: docker compose build + up -d
#   4. wait for db, run migrations
#   5. health-check /health, /, /demo, /api/v1/invoices/engine/info
#
# Pre-reqs LOCAL:
#   - SSH key authorised for VM_USER on VM_HOST
#   - rsync, ssh, curl
#
# Pre-reqs REMOTE (the VM):
#   - Docker + docker compose plugin installed
#   - The E-invoicing repo cloned at $REMOTE_ROOT/E-invoicing
#   - $REMOTE_ROOT/.env exists (copy from .env.example, fill in secrets)
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

ENV="${ENV:-production}"
VM_HOST="${VM_HOST:-40.81.241.175}"
VM_USER="${VM_USER:-aarama}"
SSH_KEY="${SSH_KEY:-$HOME/.ssh/azure_aarama}"
REMOTE_ROOT="${REMOTE_ROOT:-/home/${VM_USER}}"

# Resolve the directory of this script so relative paths work no matter
# where deploy.sh is invoked from.
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"
FRONTEND_ROOT="$REPO_ROOT/frontend"
BACKEND_ROOT="$REPO_ROOT/backend"

# Colours
G="\033[0;32m"; Y="\033[1;33m"; R="\033[0;31m"; N="\033[0m"
say()  { echo -e "${G}▶${N} $*"; }
warn() { echo -e "${Y}!${N} $*"; }
fail() { echo -e "${R}✗${N} $*" >&2; exit 1; }

# ─── 0. Pre-flight ───────────────────────────────────────────────────────────
[[ -f "$SSH_KEY" ]] || fail "SSH key not found at $SSH_KEY (override with SSH_KEY=...)"
command -v rsync >/dev/null || fail "rsync required"
command -v ssh   >/dev/null || fail "ssh required"
command -v curl  >/dev/null || fail "curl required"

SSH_OPTS=(-i "$SSH_KEY" -o StrictHostKeyChecking=accept-new)

say "Deploying $ENV to $VM_USER@$VM_HOST"
say "  Repo root: $REPO_ROOT"
say "  Remote   : $REMOTE_ROOT"

# ─── 1. Sync code ────────────────────────────────────────────────────────────
say "Syncing aarama-prod/ ..."
rsync -avz --delete \
  --exclude node_modules \
  --exclude .next \
  --exclude .git \
  -e "ssh ${SSH_OPTS[*]}" \
  "$FRONTEND_ROOT/" "$VM_USER@$VM_HOST:$REMOTE_ROOT/aarama-prod/"

say "Syncing backend ..."
rsync -avz --delete \
  --exclude __pycache__ --exclude "*.pyc" --exclude ".git" \
  -e "ssh ${SSH_OPTS[*]}" \
  "$BACKEND_ROOT/" "$VM_USER@$VM_HOST:$REMOTE_ROOT/E-invoicing/"

say "Syncing compose + nginx ..."
rsync -avz \
  -e "ssh ${SSH_OPTS[*]}" \
  "$SCRIPT_DIR/docker-compose.yml" "$VM_USER@$VM_HOST:$REMOTE_ROOT/docker-compose.yml"

ssh "${SSH_OPTS[@]}" "$VM_USER@$VM_HOST" "mkdir -p $REMOTE_ROOT/infra"
rsync -avz \
  -e "ssh ${SSH_OPTS[*]}" \
  "$SCRIPT_DIR/nginx.conf" "$VM_USER@$VM_HOST:$REMOTE_ROOT/infra/nginx.conf"

# ─── 2. Remote build & restart ───────────────────────────────────────────────
say "Building & restarting on the VM ..."
ssh "${SSH_OPTS[@]}" "$VM_USER@$VM_HOST" bash <<REMOTE_EOF
set -euo pipefail
cd $REMOTE_ROOT

# Sanity: required folders/files
[[ -d "E-invoicing"    ]] || { echo "✗ ~/E-invoicing missing — backend sync may have failed"; exit 1; }
[[ -d "aarama-prod"    ]] || { echo "✗ aarama-prod failed to sync"; exit 1; }
[[ -f ".env"           ]] || echo "! No .env file present — using compose defaults (NOT SAFE for production)"

echo "▶ Building images (frontend + api + worker + beat) ..."
docker compose build

echo "▶ docker compose up -d ..."
docker compose up -d

echo "▶ Waiting for db ..."
for i in {1..30}; do
  if docker compose exec -T db pg_isready -U \${POSTGRES_USER:-aarama} -d \${POSTGRES_DB:-aarama_einvoice} > /dev/null 2>&1; then
    echo "  ✓ db ready"
    break
  fi
  sleep 2
done

# Run migrations (alembic). Idempotent.
echo "▶ Running database migrations ..."
docker compose exec -T api alembic upgrade head || echo "  ! migrations had warnings (non-fatal)"

# Seed the demo accounts if not present (idempotent)
echo "▶ Ensuring demo accounts exist ..."
docker compose exec -T api python -c "
import asyncio
from sqlalchemy import text
from app.database import async_session

async def ensure_demo():
    async with async_session() as session:
        r = await session.execute(text(\"SELECT email FROM users WHERE email IN ('demo@aarama.ae','demo2@aarama.ae')\"))
        rows = [row[0] for row in r.all()]
        print(f'  Found existing accounts: {rows}')
        if 'demo2@aarama.ae' in rows:
            print('  ✓ demo2 already seeded'); return
        try:
            from scripts.seed_demo import seed_demo
            await seed_demo(session)
            print('  ✓ demo seeded')
        except Exception as e:
            print(f'  ! could not auto-seed (non-fatal): {e}')

asyncio.run(ensure_demo())
" || echo "  ! seeding step had warnings (non-fatal)"

echo "▶ Stack status:"
docker compose ps
REMOTE_EOF

# ─── 3. Health checks ────────────────────────────────────────────────────────
say "Health-checking http://$VM_HOST ..."
sleep 6

check() {
  local label="$1" url="$2"
  if curl -fsS --max-time 10 -o /dev/null "$url"; then
    echo -e "  $label : ${G}OK${N}"
    return 0
  else
    echo -e "  $label : ${R}FAIL${N}"
    return 1
  fi
}

OK=0
check "/                                 " "http://$VM_HOST/"                                && OK=$((OK+1))
check "/demo                             " "http://$VM_HOST/demo"                            && OK=$((OK+1))
check "/health                           " "http://$VM_HOST/health"                          && OK=$((OK+1))
check "/api/v1/invoices/engine/info      " "http://$VM_HOST/api/v1/invoices/engine/info"     && OK=$((OK+1))

echo ""
if [[ $OK -eq 4 ]]; then
  say "Deploy complete."
  echo "    → Demo:           http://$VM_HOST/demo"
  echo "    → Backend health: http://$VM_HOST/health"
  echo "    → Engine spec:    http://$VM_HOST/api/v1/invoices/engine/info"
  echo "    → API docs:       http://$VM_HOST/docs"
else
  warn "$OK / 4 endpoints OK. Pull logs with:"
  echo "    ssh $VM_USER@$VM_HOST 'cd ~ && docker compose logs --tail=200'"
  exit 1
fi
