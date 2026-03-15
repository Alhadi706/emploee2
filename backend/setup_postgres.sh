#!/bin/bash
# Setup PostgreSQL for Phase 25

echo "🔧 Setting up PostgreSQL database for Phase 25..."

# Use sudo -u postgres to run commands as postgres user
sudo -u postgres psql <<'EOF'
-- Drop existing
DROP DATABASE IF EXISTS digital_employees;
DROP USER IF EXISTS digital;

-- Create user
CREATE USER digital WITH PASSWORD 'DigitalPass2026!';

-- Create database
CREATE DATABASE digital_employees OWNER digital;

-- Grant permissions
\c digital_employees
CREATE EXTENSION IF NOT EXISTS postgis;
GRANT ALL ON SCHEMA public TO digital;
GRANT ALL ON ALL TABLES IN SCHEMA public TO digital;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO digital;

-- Verify
\du digital
\l digital_employees
SELECT PostGIS_version();

EOF

echo ""
echo "✅ Database setup complete"
echo "Now testing connection..."

# Test connection
PGPASSWORD='DigitalPass2026!' psql -h localhost -U digital -d digital_employees -c "SELECT current_database(), current_user;"

if [ $? -eq 0 ]; then
    echo "✅ Connection test successful"
else
    echo "❌ Connection test failed"
    exit 1
fi
