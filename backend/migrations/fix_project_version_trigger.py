"""
Migration: Fix project_versions trigger to use ON CONFLICT DO NOTHING.

The increment_project_version trigger fires on UPDATE to unified_projects
whenever project_status, linked_assets, linked_workflows, or linked_risk changes.
It inserts (project_id, OLD.version, ...) into project_versions.

If that (project_id, version_number) already exists, a duplicate-key error is
raised. This migration replaces the trigger function with one that uses
ON CONFLICT DO NOTHING so idempotent soft-deletes never fail.

Run once:
    python3 migrations/fix_project_version_trigger.py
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
CREATE OR REPLACE FUNCTION increment_project_version()
RETURNS TRIGGER AS $$
BEGIN
    IF (OLD.project_status != NEW.project_status OR
        OLD.linked_assets::text != NEW.linked_assets::text OR
        OLD.linked_workflows::text != NEW.linked_workflows::text OR
        OLD.linked_risk::text != NEW.linked_risk::text) THEN

        NEW.version = OLD.version + 1;

        -- Archive old version; skip silently if already archived
        INSERT INTO project_versions (
            project_id,
            version_number,
            version_snapshot,
            change_summary,
            change_type,
            created_by
        ) VALUES (
            OLD.project_id,
            OLD.version,
            row_to_json(OLD)::JSONB,
            'Auto-archived on update',
            'updated',
            NEW.updated_by
        )
        ON CONFLICT DO NOTHING;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
"""


def main():
    conn = psycopg2.connect(**DB_PARAMS)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute(SQL)
    print("✅ increment_project_version trigger function updated with ON CONFLICT DO NOTHING")
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
