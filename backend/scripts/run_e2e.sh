#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════
# Aarama E-Invoicing — E2E Test Runner
# Spins up Docker test stack, runs tests, tears down.
#
# Usage:
#   ./scripts/run_e2e.sh            # full run
#   ./scripts/run_e2e.sh --suite ocr  # single suite
#   ./scripts/run_e2e.sh --keep     # don't tear down after
# ═══════════════════════════════════════════════════════════
set -euo pipefail

COMPOSE="docker compose -f docker-compose.yml -f docker-compose.test.yml"
KEEP=false
EXTRA_ARGS=()

for arg in "$@"; do
  if [[ "$arg" == "--keep" ]]; then
    KEEP=true
  else
    EXTRA_ARGS+=("$arg")
  fi
done

echo "╔══════════════════════════════════════════════════════════╗"
echo "║   Aarama E2E — Docker Integration Test Runner            ║"
echo "╚══════════════════════════════════════════════════════════╝"

# 1. Build & start
echo ""
echo "▶ Starting test stack..."
$COMPOSE up -d --build --wait 2>&1 | tail -5

# 2. Run tests
echo ""
echo "▶ Running E2E tests..."
python3 tests/test_e2e_harness.py "${EXTRA_ARGS[@]}" --base-url http://localhost:8001
EXIT_CODE=$?

# 3. Collect logs on failure
if [[ $EXIT_CODE -ne 0 ]]; then
  echo ""
  echo "▶ Collecting API logs..."
  $COMPOSE logs api --tail=50
fi

# 4. Tear down (unless --keep)
if [[ "$KEEP" == false ]]; then
  echo ""
  echo "▶ Tearing down test stack..."
  $COMPOSE down -v --remove-orphans 2>&1 | tail -3
else
  echo ""
  echo "ℹ  Stack left running (--keep). Tear down with:"
  echo "   $COMPOSE down -v"
fi

exit $EXIT_CODE
