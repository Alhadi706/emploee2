"""PHASE WORKFLOW-APPROVAL-01 — Create workflow_core schema"""
import asyncio
import asyncpg

DB_DSN = "postgresql://digital:DigitalPass2026!@localhost:5433/digital_employees"

SQL = """
CREATE SCHEMA IF NOT EXISTS workflow_core;

CREATE TABLE IF NOT EXISTS workflow_core.workflow_templates (
    id            SERIAL PRIMARY KEY,
    tenant_id     TEXT NOT NULL,
    entity_type   TEXT NOT NULL CHECK (entity_type IN (
                      'purchase_request','purchase_order',
                      'journal_entry','stock_issue','contract')),
    step_order    SMALLINT NOT NULL,
    step_name     TEXT NOT NULL,
    role_required TEXT NOT NULL CHECK (role_required IN (
                      'supervisor','finance_controller','management','director')),
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (tenant_id, entity_type, step_order)
);

CREATE TABLE IF NOT EXISTS workflow_core.approval_requests (
    id             SERIAL PRIMARY KEY,
    tenant_id      TEXT NOT NULL,
    request_number TEXT NOT NULL,
    entity_type    TEXT NOT NULL,
    entity_id      INTEGER NOT NULL,
    title          TEXT NOT NULL,
    current_step   SMALLINT NOT NULL DEFAULT 1,
    total_steps    SMALLINT NOT NULL DEFAULT 1,
    status         TEXT NOT NULL DEFAULT 'pending'
                       CHECK (status IN ('pending','approved','rejected','returned','cancelled')),
    submitted_by   TEXT NOT NULL,
    notes          TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (tenant_id, request_number)
);

CREATE TABLE IF NOT EXISTS workflow_core.approval_steps (
    id                  SERIAL PRIMARY KEY,
    approval_request_id INTEGER NOT NULL
                            REFERENCES workflow_core.approval_requests(id) ON DELETE CASCADE,
    step_order          SMALLINT NOT NULL,
    step_name           TEXT NOT NULL,
    role_required       TEXT NOT NULL,
    assigned_user_id    TEXT,
    status              TEXT NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending','approved','rejected','returned')),
    action_date         TIMESTAMPTZ,
    comments            TEXT,
    acted_by            TEXT
);

CREATE TABLE IF NOT EXISTS workflow_core.approval_history (
    id                  SERIAL PRIMARY KEY,
    approval_request_id INTEGER NOT NULL
                            REFERENCES workflow_core.approval_requests(id) ON DELETE CASCADE,
    step_id             INTEGER REFERENCES workflow_core.approval_steps(id),
    action              TEXT NOT NULL
                            CHECK (action IN ('submitted','approved','rejected','returned','cancelled')),
    performed_by        TEXT NOT NULL,
    performed_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    notes               TEXT
);

CREATE INDEX IF NOT EXISTS idx_wf_tmpl_tenant  ON workflow_core.workflow_templates(tenant_id, entity_type);
CREATE INDEX IF NOT EXISTS idx_wf_req_tenant   ON workflow_core.approval_requests(tenant_id, status);
CREATE INDEX IF NOT EXISTS idx_wf_req_entity   ON workflow_core.approval_requests(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_wf_steps_req    ON workflow_core.approval_steps(approval_request_id);
CREATE INDEX IF NOT EXISTS idx_wf_hist_req     ON workflow_core.approval_history(approval_request_id);
"""

async def main():
    conn = await asyncpg.connect(DB_DSN)
    try:
        await conn.execute(SQL)
        tables = await conn.fetch(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='workflow_core' ORDER BY table_name"
        )
        print(f"✅ workflow_core schema ready. Tables: {[r['table_name'] for r in tables]}")
    finally:
        await conn.close()

asyncio.run(main())
