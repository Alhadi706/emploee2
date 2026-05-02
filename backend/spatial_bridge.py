"""
Automated Spatial Bridge
========================
Idempotent SQL installer for ERP->GIS automatic synchronization.
"""

from __future__ import annotations

SPATIAL_BRIDGE_SQL = """
CREATE SCHEMA IF NOT EXISTS gis_core;

CREATE OR REPLACE FUNCTION gis_core.resolve_site_coords(
    p_site_id BIGINT,
    p_project_id BIGINT DEFAULT NULL
)
RETURNS TABLE(latitude DOUBLE PRECISION, longitude DOUBLE PRECISION)
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_site_id IS NOT NULL
       AND EXISTS (
           SELECT 1
           FROM information_schema.tables
           WHERE table_schema = 'workspace' AND table_name = 'project_sites'
       ) THEN
        RETURN QUERY
        SELECT ps.latitude, ps.longitude
        FROM workspace.project_sites ps
        WHERE ps.id = p_site_id
          AND ps.latitude IS NOT NULL
          AND ps.longitude IS NOT NULL
        LIMIT 1;

        IF FOUND THEN
            RETURN;
        END IF;
    END IF;

    IF p_project_id IS NOT NULL
       AND EXISTS (
           SELECT 1
           FROM information_schema.tables
           WHERE table_schema = 'workspace' AND table_name = 'projects'
       ) THEN
        RETURN QUERY
        SELECT p.latitude, p.longitude
        FROM workspace.projects p
        WHERE p.id::text = p_project_id::text
          AND p.latitude IS NOT NULL
          AND p.longitude IS NOT NULL
        LIMIT 1;

        IF FOUND THEN
            RETURN;
        END IF;
    END IF;

    RETURN;
END;
$$;

CREATE OR REPLACE FUNCTION gis_core.apply_point_to_row(
    p_schema TEXT,
    p_table TEXT,
    p_id_col TEXT,
    p_id_value TEXT,
    p_lat DOUBLE PRECISION,
    p_lon DOUBLE PRECISION
)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_lat IS NULL OR p_lon IS NULL THEN
        RETURN;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = p_schema AND table_name = p_table AND column_name = 'latitude'
    ) THEN
        EXECUTE format(
            'UPDATE %I.%I SET latitude = $1 WHERE %I::text = $2',
            p_schema, p_table, p_id_col
        ) USING p_lat, p_id_value;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = p_schema AND table_name = p_table AND column_name = 'longitude'
    ) THEN
        EXECUTE format(
            'UPDATE %I.%I SET longitude = $1 WHERE %I::text = $2',
            p_schema, p_table, p_id_col
        ) USING p_lon, p_id_value;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = p_schema AND table_name = p_table AND column_name = 'lat'
    ) THEN
        EXECUTE format(
            'UPDATE %I.%I SET lat = $1 WHERE %I::text = $2',
            p_schema, p_table, p_id_col
        ) USING p_lat, p_id_value;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = p_schema AND table_name = p_table AND column_name = 'lon'
    ) THEN
        EXECUTE format(
            'UPDATE %I.%I SET lon = $1 WHERE %I::text = $2',
            p_schema, p_table, p_id_col
        ) USING p_lon, p_id_value;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = p_schema AND table_name = p_table AND column_name = 'geom'
    ) THEN
        EXECUTE format(
            'UPDATE %I.%I SET geom = ST_SetSRID(ST_MakePoint($1, $2), 4326) WHERE %I::text = $3',
            p_schema, p_table, p_id_col
        ) USING p_lon, p_lat, p_id_value;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = p_schema AND table_name = p_table AND column_name = 'geometry'
    ) THEN
        EXECUTE format(
            'UPDATE %I.%I SET geometry = ST_SetSRID(ST_MakePoint($1, $2), 4326) WHERE %I::text = $3',
            p_schema, p_table, p_id_col
        ) USING p_lon, p_lat, p_id_value;
    END IF;
END;
$$;

CREATE OR REPLACE FUNCTION gis_core.tg_sync_employee_geom()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_lat DOUBLE PRECISION;
    v_lon DOUBLE PRECISION;
BEGIN
    IF NEW.site_id IS NULL AND NEW.project_id IS NULL THEN
        RETURN NEW;
    END IF;

    SELECT c.latitude, c.longitude
    INTO v_lat, v_lon
    FROM gis_core.resolve_site_coords(NEW.site_id::BIGINT, NEW.project_id::BIGINT) c
    LIMIT 1;

    IF v_lat IS NULL OR v_lon IS NULL THEN
        RETURN NEW;
    END IF;

    PERFORM gis_core.apply_point_to_row('hr_core', 'employees', 'id', NEW.id::text, v_lat, v_lon);
    RETURN NEW;
END;
$$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'hr_core' AND table_name = 'employees'
    ) THEN
        DROP TRIGGER IF EXISTS trg_sync_geom_on_employee ON hr_core.employees;
        CREATE TRIGGER trg_sync_geom_on_employee
        AFTER INSERT OR UPDATE OF site_id, project_id
        ON hr_core.employees
        FOR EACH ROW
        EXECUTE FUNCTION gis_core.tg_sync_employee_geom();
    END IF;
END
$$;

CREATE OR REPLACE FUNCTION gis_core.tg_sync_workspace_project_geom()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_lat DOUBLE PRECISION;
    v_lon DOUBLE PRECISION;
BEGIN
    IF NEW.site_id IS NULL THEN
        RETURN NEW;
    END IF;

    SELECT c.latitude, c.longitude
    INTO v_lat, v_lon
    FROM gis_core.resolve_site_coords(NEW.site_id::BIGINT, NULL) c
    LIMIT 1;

    IF v_lat IS NULL OR v_lon IS NULL THEN
        RETURN NEW;
    END IF;

    PERFORM gis_core.apply_point_to_row('workspace', 'projects', 'id', NEW.id::text, v_lat, v_lon);
    RETURN NEW;
END;
$$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'workspace' AND table_name = 'projects'
    )
    AND EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'workspace' AND table_name = 'projects' AND column_name = 'site_id'
    ) THEN
        DROP TRIGGER IF EXISTS trg_sync_geom_on_workspace_project ON workspace.projects;
        CREATE TRIGGER trg_sync_geom_on_workspace_project
        AFTER INSERT OR UPDATE OF site_id
        ON workspace.projects
        FOR EACH ROW
        EXECUTE FUNCTION gis_core.tg_sync_workspace_project_geom();
    END IF;
END
$$;

CREATE OR REPLACE FUNCTION gis_core.tg_sync_project_hierarchy_geom()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_lat DOUBLE PRECISION;
    v_lon DOUBLE PRECISION;
BEGIN
    IF NEW.site_id IS NULL THEN
        RETURN NEW;
    END IF;

    SELECT c.latitude, c.longitude
    INTO v_lat, v_lon
    FROM gis_core.resolve_site_coords(NEW.site_id::BIGINT, NULL) c
    LIMIT 1;

    IF v_lat IS NULL OR v_lon IS NULL THEN
        RETURN NEW;
    END IF;

    PERFORM gis_core.apply_point_to_row('public', 'project_hierarchy', 'id', NEW.id::text, v_lat, v_lon);
    RETURN NEW;
END;
$$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name = 'project_hierarchy'
    )
    AND EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'project_hierarchy' AND column_name = 'site_id'
    )
    AND EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'project_hierarchy' AND column_name = 'id'
    ) THEN
        DROP TRIGGER IF EXISTS trg_sync_geom_on_project_hierarchy ON public.project_hierarchy;
        CREATE TRIGGER trg_sync_geom_on_project_hierarchy
        AFTER INSERT OR UPDATE OF site_id
        ON public.project_hierarchy
        FOR EACH ROW
        EXECUTE FUNCTION gis_core.tg_sync_project_hierarchy_geom();
    END IF;
END
$$;
"""


def install_spatial_bridge(conn) -> None:
    """Install/refresh Spatial Bridge functions and triggers (idempotent)."""
    with conn.cursor() as cur:
        cur.execute(SPATIAL_BRIDGE_SQL)
    conn.commit()
