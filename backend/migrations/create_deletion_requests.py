"""
Migration: Create project_deletion_requests table.

Run once:
    python3 migrations/create_deletion_requests.py
"""
import os
import psycopg2

DB_PARAMS = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", 5433)),
    "user": os.environ.get("DB_USER", "digital"),
    "password": os.environ.get("DB_PASSWORD", "DigitalPass2026!"),
    "dbname": os.environ.get("DB_NAME", "digital_employees"),
}

SQL = """
-- Sovereign project deletion request lifecycle
CREATE TABLE IF NOT EXISTS project_deletion_requests (
    request_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL,
    requested_by        UUID NOT NULL,
    manager_approved_by UUID,
    status              VARCHAR(30) NOT NULL DEFAULT 'pending_approval'
                            CHECK (status IN (
                                'pending_approval',
                                'approved',
                                'executing',
                                'deleted',
                                'restored',
                                'rejected'
                            )),
    reason              TEXT NOT NULL,
    snapshot_path       TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    approved_at         TIMESTAMPTZ,
    executed_at         TIMESTAMPTZ,
    restored_at         TIMESTAMPTZ,
    metadata            JSONB NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_deletion_requests_project
    ON project_deletion_requests (project_id);

CREATE INDEX IF NOT EXISTS idx_deletion_requests_status
    ON project_deletion_requests (status);
"""


def run() -> None:
    print("[Migration] Connecting…")
    conn = psycopg2.connect(**DB_PARAMS)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute(SQL)
    cur.close()
    conn.close()
    print("[Migration] ✅ project_deletion_requests table ready")


if __name__ == "__main__":
    run()
