#!/bin/bash
# ============================================================
# Aarama E-Invoicing Platform — Test Runner
# Project Airborne Session 04
# ============================================================
# Usage:
#   ./run_tests.sh          — Run all tests
#   ./run_tests.sh smoke    — Run smoke tests only
#   ./run_tests.sh unit     — Run unit tests only
#   ./run_tests.sh integ    — Run integration tests only
#   ./run_tests.sh edge     — Run edge case tests only
#   ./run_tests.sh cov      — Run all with coverage report
# ============================================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${YELLOW}  Aarama E-Invoicing Platform — Test Suite${NC}"
echo -e "${YELLOW}  Project Airborne Session 04${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

cd "$(dirname "$0")"

MODE=${1:-all}

case $MODE in
    smoke)
        echo -e "🔥 Running smoke tests..."
        pytest tests/test_api.py::TestHealth -v
        ;;
    unit)
        echo -e "🧪 Running unit tests..."
        pytest tests/test_unit_business_logic.py -v
        ;;
    integ)
        echo -e "🔗 Running integration tests..."
        pytest tests/test_integration.py -v
        ;;
    edge)
        echo -e "⚡ Running edge case tests..."
        pytest tests/test_edge_cases.py -v
        ;;
    cov)
        echo -e "📊 Running all tests with coverage..."
        pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html:htmlcov
        echo ""
        echo -e "${GREEN}Coverage report: htmlcov/index.html${NC}"
        ;;
    all)
        echo -e "🚀 Running full test suite..."
        echo ""
        echo -e "${YELLOW}[1/4] Unit Tests — Business Logic${NC}"
        pytest tests/test_unit_business_logic.py -v
        echo ""
        echo -e "${YELLOW}[2/4] API Tests — Endpoint CRUD${NC}"
        pytest tests/test_api.py -v
        echo ""
        echo -e "${YELLOW}[3/4] Integration Tests — Cross-endpoint Flows${NC}"
        pytest tests/test_integration.py -v
        echo ""
        echo -e "${YELLOW}[4/4] Edge Case Tests — Boundaries & Errors${NC}"
        pytest tests/test_edge_cases.py -v
        ;;
    *)
        echo "Usage: ./run_tests.sh [smoke|unit|integ|edge|cov|all]"
        exit 1
        ;;
esac

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  ✓ Test run complete${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
