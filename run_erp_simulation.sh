#!/bin/bash
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ERP SIMULATION RUNNER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║  ERP SIMULATION - PRE-FLIGHT CHECKS                           ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Check if migration has been run
echo "→ Checking if ERP schema exists..."
SCHEMA_EXISTS=$(psql -U digital -d digital_employees -tAc \
    "SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='core_erp'")

if [ "$SCHEMA_EXISTS" -eq "0" ]; then
    echo ""
    echo "❌ ERROR: ERP schema not found!"
    echo ""
    echo "You must run the migration first:"
    echo "  psql -U digital -d digital_employees -f migrations/001_erp_core_foundation.sql"
    echo ""
    exit 1
fi

echo "✅ ERP schema found"

# Check if Python dependencies are installed
echo "→ Checking Python dependencies..."
if ! python3 -c "import asyncpg" 2>/dev/null; then
    echo ""
    echo "⚠️  asyncpg not installed. Installing..."
    pip3 install asyncpg
fi

echo "✅ Dependencies OK"

# Offer to clean previous simulation data
echo ""
echo "→ Checking for previous simulation data..."
SIM_PROJECTS=$(psql -U digital -d digital_employees -tAc \
    "SELECT COUNT(*) FROM core_erp.projects WHERE created_by='simulation'")

if [ "$SIM_PROJECTS" -gt "0" ]; then
    echo ""
    echo "⚠️  Found $SIM_PROJECTS simulation projects from previous run"
    echo ""
    read -p "Clean previous simulation data? (y/N): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ""
        echo "🧹 Cleaning previous simulation data..."
        psql -U digital -d digital_employees -f migrations/003_cleanup_simulation.sql
        echo "✅ Cleanup complete"
    fi
fi

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║  STARTING SIMULATION                                          ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Run simulation
python3 test_erp_simulation.py

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║  SIMULATION COMPLETE                                          ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo "To clean simulation data:"
echo "  psql -U digital -d digital_employees -f migrations/003_cleanup_simulation.sql"
echo ""
echo "To re-run simulation:"
echo "  ./run_erp_simulation.sh"
echo ""
