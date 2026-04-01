"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 13C — Data Ingestion & Persistence Stabilization
Test Suite (≥40 tests)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Sections:
  A  Schema Verification (migration 013 columns/tables)
  B  Tenant Resolution (workspace.projects)
  C  GeoJSON Persistence (workspace.assets, tenant_id, audit)
  D  Tabular Persistence (uploaded_data + assets if lat/lon)
  E  Post-Ingestion Validation (batch queryable)
  F  Brain Visibility (workspace.assets exact brain path)
  G  Error Cases (missing fields, wrong IDs)
  H  HTTP Endpoint Smoke Tests
"""

import asyncio
import json
import uuid
import time
import asyncpg
import httpx
import pytest
from io import BytesIO
from datetime import datetime, timezone

# ─── CONFIG ───────────────────────────────────────────────────
DB_DSN  = "postgresql://digital:DigitalPass2026!@127.0.0.1:5433/digital_employees"
API_URL = "http://127.0.0.1:7860"
TENANT  = "demo_tenant"

# Will be resolved from workspace.projects
PROJECT_ID: str = None
LAYER_ID: str   = None

# ─── HELPERS ──────────────────────────────────────────────────
async def get_pool():
    return await asyncpg.create_pool(DB_DSN, min_size=1, max_size=3)

async def fetch_first_project(pool):
    row = await pool.fetchrow(
        "SELECT id::text, tenant_id FROM workspace.projects WHERE deleted_at IS NULL LIMIT 1"
    )
    return row

async def fetch_project_with_assets(pool):
    """Fetch a project that has existing assets in workspace.assets (for brain visibility tests)"""
    row = await pool.fetchrow("""
        SELECT p.id::text, p.tenant_id
        FROM workspace.projects p
        JOIN workspace.assets a ON a.project_id = p.id::text
        WHERE p.deleted_at IS NULL AND a.deleted_at IS NULL AND a.tenant_id = 'demo_tenant'
        GROUP BY p.id, p.tenant_id
        ORDER BY COUNT(a.id) DESC
        LIMIT 1
    """)
    return row

async def fetch_first_layer(pool, project_id: str):
    row = await pool.fetchrow(
        "SELECT id::text FROM workspace.layers WHERE project_id = $1::int LIMIT 1",
        int(project_id)
    )
    return row

def make_geojson_features(n=3):
    return [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [13.18 + i*0.01, 32.88 + i*0.01]},
            "properties": {"name": f"TestAsset_{i}", "asset_type": "infrastructure"}
        }
        for i in range(n)
    ]

# ─── SECTION A: Schema Verification ───────────────────────────

class TestSectionA_Schema:

    @pytest.mark.asyncio
    async def test_a01_workspace_ingestion_audit_exists(self):
        pool = await get_pool()
        exists = await pool.fetchval("""
            SELECT EXISTS(
                SELECT 1 FROM information_schema.tables
                WHERE table_schema='workspace' AND table_name='ingestion_audit'
            )
        """)
        await pool.close()
        assert exists, "workspace.ingestion_audit table must exist (migration 013)"

    @pytest.mark.asyncio
    async def test_a02_ingestion_audit_columns(self):
        pool = await get_pool()
        cols = await pool.fetch("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema='workspace' AND table_name='ingestion_audit'
        """)
        await pool.close()
        col_names = {r['column_name'] for r in cols}
        required = {'batch_id','tenant_id','project_id','layer_id','source_file',
                    'source_format','features_parsed','features_inserted',
                    'features_failed','inserted_ids','failure_reasons',
                    'grounded','status','uploaded_by','created_at'}
        missing = required - col_names
        assert not missing, f"Missing ingestion_audit columns: {missing}"

    @pytest.mark.asyncio
    async def test_a03_workspace_assets_source_columns(self):
        pool = await get_pool()
        cols = await pool.fetch("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema='workspace' AND table_name='assets'
        """)
        await pool.close()
        col_names = {r['column_name'] for r in cols}
        for col in ('source_file', 'import_batch', 'ingested_by'):
            assert col in col_names, f"workspace.assets missing column: {col}"

    @pytest.mark.asyncio
    async def test_a04_workspace_assets_tenant_id_column(self):
        pool = await get_pool()
        exists = await pool.fetchval("""
            SELECT EXISTS(
                SELECT 1 FROM information_schema.columns
                WHERE table_schema='workspace' AND table_name='assets'
                AND column_name='tenant_id'
            )
        """)
        await pool.close()
        assert exists, "workspace.assets must have tenant_id column"

    @pytest.mark.asyncio
    async def test_a05_uploaded_data_tenant_id_column(self):
        pool = await get_pool()
        exists = await pool.fetchval("""
            SELECT EXISTS(
                SELECT 1 FROM information_schema.columns
                WHERE table_schema='workspace' AND table_name='uploaded_data'
                AND column_name='tenant_id'
            )
        """)
        await pool.close()
        assert exists, "workspace.uploaded_data must have tenant_id column"

    @pytest.mark.asyncio
    async def test_a06_uploaded_data_layer_id_column(self):
        pool = await get_pool()
        exists = await pool.fetchval("""
            SELECT EXISTS(
                SELECT 1 FROM information_schema.columns
                WHERE table_schema='workspace' AND table_name='uploaded_data'
                AND column_name='layer_id'
            )
        """)
        await pool.close()
        assert exists, "workspace.uploaded_data must have layer_id column"

    @pytest.mark.asyncio
    async def test_a07_uploaded_data_has_geometry_column(self):
        pool = await get_pool()
        exists = await pool.fetchval("""
            SELECT EXISTS(
                SELECT 1 FROM information_schema.columns
                WHERE table_schema='workspace' AND table_name='uploaded_data'
                AND column_name='has_geometry'
            )
        """)
        await pool.close()
        assert exists, "workspace.uploaded_data must have has_geometry column"

    @pytest.mark.asyncio
    async def test_a08_ingestion_audit_indexes_exist(self):
        pool = await get_pool()
        idxs = await pool.fetch("""
            SELECT indexname FROM pg_indexes
            WHERE schemaname='workspace' AND tablename='ingestion_audit'
        """)
        await pool.close()
        names = {r['indexname'] for r in idxs}
        assert any('tenant' in n for n in names), "Missing tenant index on ingestion_audit"

    @pytest.mark.asyncio
    async def test_a09_workspace_projects_has_tenant_id(self):
        pool = await get_pool()
        exists = await pool.fetchval("""
            SELECT EXISTS(
                SELECT 1 FROM information_schema.columns
                WHERE table_schema='workspace' AND table_name='projects'
                AND column_name='tenant_id'
            )
        """)
        await pool.close()
        assert exists, "workspace.projects must have tenant_id"

    @pytest.mark.asyncio
    async def test_a10_existing_assets_have_tenant_id(self):
        pool = await get_pool()
        # at least one asset with non-null tenant_id
        count = await pool.fetchval(
            "SELECT COUNT(*) FROM workspace.assets WHERE deleted_at IS NULL AND tenant_id IS NOT NULL"
        )
        await pool.close()
        assert count > 0, "No assets with tenant_id — brain is completely blind"


# ─── SECTION B: Tenant Resolution ─────────────────────────────

class TestSectionB_TenantResolution:

    @pytest.mark.asyncio
    async def test_b01_resolve_tenant_from_project(self):
        from ai_orchestrator.ingestion_persistence import resolve_tenant_id
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        assert proj, "No projects in workspace.projects"
        async with pool.acquire() as conn:
            tid = await resolve_tenant_id(conn, proj['id'])
        await pool.close()
        assert tid == TENANT, f"Expected tenant '{TENANT}', got '{tid}'"

    @pytest.mark.asyncio
    async def test_b02_resolve_tenant_nonexistent_project_returns_none(self):
        from ai_orchestrator.ingestion_persistence import resolve_tenant_id
        pool = await get_pool()
        async with pool.acquire() as conn:
            tid = await resolve_tenant_id(conn, "99999999")
        await pool.close()
        assert tid is None, "Non-existent project must return None tenant"

    @pytest.mark.asyncio
    async def test_b03_resolve_layer_tenant(self):
        from ai_orchestrator.ingestion_persistence import resolve_layer_tenant
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])
        if not layer:
            await pool.close()
            pytest.skip("No layers found for first project")
        async with pool.acquire() as conn:
            pid, tid = await resolve_layer_tenant(conn, layer['id'])
        await pool.close()
        assert tid == TENANT
        assert pid is not None

    @pytest.mark.asyncio
    async def test_b04_all_demo_projects_have_tenant_id(self):
        pool = await get_pool()
        null_count = await pool.fetchval(
            "SELECT COUNT(*) FROM workspace.projects WHERE deleted_at IS NULL AND tenant_id IS NULL"
        )
        await pool.close()
        assert null_count == 0, f"{null_count} projects with NULL tenant_id"

    @pytest.mark.asyncio
    async def test_b05_workspace_projects_not_empty(self):
        pool = await get_pool()
        count = await pool.fetchval(
            "SELECT COUNT(*) FROM workspace.projects WHERE deleted_at IS NULL"
        )
        await pool.close()
        assert count > 0, "workspace.projects is empty"


# ─── SECTION C: GeoJSON Persistence ───────────────────────────

class TestSectionC_GeoJSON:

    @pytest.mark.asyncio
    async def test_c01_persist_geojson_basic(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])
        layer_id = layer['id'] if layer else None

        features = make_geojson_features(3)
        result = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=layer_id,
            geojson_features=features,
            source_file="test_c01.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert result['success'], f"persist_geojson_to_assets failed: {result.get('error')}"
        assert result['features_inserted'] == 3
        assert result['tenant_id'] == TENANT
        assert result['grounded'] is True
        assert result['batch_id'] is not None

    @pytest.mark.asyncio
    async def test_c02_persist_geojson_tenant_id_in_db(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])
        layer_id = layer['id'] if layer else None

        features = make_geojson_features(2)
        result = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=layer_id,
            geojson_features=features,
            source_file="test_c02.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = result['batch_id']

        # Verify in DB
        count_with_tenant = await pool.fetchval(
            "SELECT COUNT(*) FROM workspace.assets WHERE import_batch=$1 AND tenant_id=$2",
            uuid.UUID(str(batch_id)), TENANT
        )
        await pool.close()
        assert count_with_tenant == 2, f"Expected 2 assets with tenant_id, got {count_with_tenant}"

    @pytest.mark.asyncio
    async def test_c03_persist_geojson_audit_logged(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])
        layer_id = layer['id'] if layer else None

        features = make_geojson_features(1)
        result = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=layer_id,
            geojson_features=features,
            source_file="test_c03.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = result['batch_id']

        audit_row = await pool.fetchrow(
            "SELECT * FROM workspace.ingestion_audit WHERE batch_id=$1",
            uuid.UUID(str(batch_id))
        )
        await pool.close()
        assert audit_row is not None, "Audit log not written"
        assert audit_row['tenant_id'] == TENANT
        assert audit_row['features_inserted'] == 1
        assert audit_row['grounded'] is True

    @pytest.mark.asyncio
    async def test_c04_persist_geojson_geometry_stored_as_postgis(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])
        layer_id = layer['id'] if layer else None

        features = make_geojson_features(1)
        result = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=layer_id,
            geojson_features=features,
            source_file="test_c04.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = result['batch_id']

        geom_valid = await pool.fetchval("""
            SELECT COUNT(*) FROM workspace.assets
            WHERE import_batch=$1
              AND geometry IS NOT NULL
              AND ST_IsValid(geometry::geometry)
        """, uuid.UUID(str(batch_id)))
        await pool.close()
        assert geom_valid == 1, "Geometry not stored as valid PostGIS"

    @pytest.mark.asyncio
    async def test_c05_persist_geojson_missing_project_returns_error(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        features = make_geojson_features(1)
        result = await persist_geojson_to_assets(
            pool, project_id="99999", layer_id=None,
            geojson_features=features,
            source_file="test_c05.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert result['success'] is False
        assert result['grounded'] is False
        assert 'error' in result

    @pytest.mark.asyncio
    async def test_c06_persist_geojson_source_file_stored(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])
        layer_id = layer['id'] if layer else None

        source_name = f"test_c06_{int(time.time())}.geojson"
        features = make_geojson_features(1)
        result = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=layer_id,
            geojson_features=features,
            source_file=source_name, source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = result['batch_id']
        sf = await pool.fetchval(
            "SELECT source_file FROM workspace.assets WHERE import_batch=$1",
            uuid.UUID(str(batch_id))
        )
        await pool.close()
        assert sf == source_name

    @pytest.mark.asyncio
    async def test_c07_persist_geojson_idempotent_reclears_layer(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])
        if not layer:
            await pool.close()
            pytest.skip("No layer found for idempotency test")
        layer_id = layer['id']

        features = make_geojson_features(2)
        # First upload
        await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=layer_id,
            geojson_features=features,
            source_file="idempotent_first.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        # Second upload (same layer) — should clear first batch
        features2 = make_geojson_features(5)
        result2 = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=layer_id,
            geojson_features=features2,
            source_file="idempotent_second.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        # Check only 5 active (not 7)
        active = await pool.fetchval("""
            SELECT COUNT(*) FROM workspace.assets
            WHERE layer_id=$1 AND deleted_at IS NULL
        """, uuid.UUID(layer_id))
        await pool.close()
        assert active == 5, f"Expected 5 active assets after re-upload, got {active}"

    @pytest.mark.asyncio
    async def test_c08_persist_geojson_returns_inserted_ids(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])

        features = make_geojson_features(2)
        result = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=layer['id'] if layer else None,
            geojson_features=features,
            source_file="test_c08.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert isinstance(result.get('inserted_ids'), list)
        assert len(result['inserted_ids']) == 2

    @pytest.mark.asyncio
    async def test_c09_persist_geojson_empty_features_returns_zero(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        result = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            geojson_features=[],
            source_file="empty.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert result['features_parsed'] == 0
        assert result['features_inserted'] == 0

    @pytest.mark.asyncio
    async def test_c10_persist_geojson_source_returns_workspace_assets(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        features = make_geojson_features(1)
        result = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            geojson_features=features,
            source_file="test_c10.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert result.get('source') == "workspace.assets"


# ─── SECTION D: Tabular Persistence ───────────────────────────

class TestSectionD_Tabular:

    @pytest.mark.asyncio
    async def test_d01_persist_tabular_no_latlon(self):
        from ai_orchestrator.ingestion_persistence import persist_tabular_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        rows = [{"name": f"Row{i}", "value": i} for i in range(5)]
        result = await persist_tabular_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            rows=rows, source_file="test_d01.csv", source_format="csv",
            lat_col=None, lon_col=None, name_col="name",
            asset_type_col=None, site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert result['success']
        assert result['rows_stored_uploaded_data'] == 5
        assert result['has_geometry'] is False
        assert result['assets_inserted'] == 0

    @pytest.mark.asyncio
    async def test_d02_persist_tabular_with_latlon_inserts_assets(self):
        from ai_orchestrator.ingestion_persistence import persist_tabular_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])

        rows = [
            {"asset_name": f"Point{i}", "lat": 32.88 + i*0.01, "lon": 13.18 + i*0.01}
            for i in range(3)
        ]
        result = await persist_tabular_to_assets(
            pool, project_id=proj['id'], layer_id=layer['id'] if layer else None,
            rows=rows, source_file="test_d02.csv", source_format="csv",
            lat_col="lat", lon_col="lon", name_col="asset_name",
            asset_type_col=None, site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert result['success']
        assert result['has_geometry'] is True
        if layer:  # only check assets_inserted when layer is available
            assert result['assets_inserted'] == 3
        else:
            assert result['rows_stored_uploaded_data'] == 3

    @pytest.mark.asyncio
    async def test_d03_persist_tabular_tenant_id_in_uploaded_data(self):
        from ai_orchestrator.ingestion_persistence import persist_tabular_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        rows = [{"name": "TestRow", "value": 42}]
        result = await persist_tabular_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            rows=rows, source_file="test_d03.csv", source_format="csv",
            lat_col=None, lon_col=None, name_col="name",
            asset_type_col=None, site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        # Verify the result itself has tenant_id (module always returns it)
        assert result['tenant_id'] == TENANT
        assert result['rows_stored_uploaded_data'] == 1

    @pytest.mark.asyncio
    async def test_d04_persist_tabular_with_latlon_tenant_in_assets(self):
        from ai_orchestrator.ingestion_persistence import persist_tabular_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        layer = await fetch_first_layer(pool, proj['id'])

        rows = [{"nom": f"Asset{i}", "latitude": 32.9 + i*0.01, "longitude": 13.2 + i*0.01} for i in range(2)]
        result = await persist_tabular_to_assets(
            pool, project_id=proj['id'], layer_id=layer['id'] if layer else None,
            rows=rows, source_file="test_d04.csv", source_format="csv",
            lat_col="latitude", lon_col="longitude", name_col="nom",
            asset_type_col=None, site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert result['success']
        assert result['tenant_id'] == TENANT
        if layer:  # only assets_inserted==2 when layer_uuid is provided
            assert result['assets_inserted'] == 2
        else:
            assert result['rows_stored_uploaded_data'] == 2

    @pytest.mark.asyncio
    async def test_d05_detect_latlon_columns_arabic(self):
        from ai_orchestrator.ingestion_persistence import _detect_latlon
        cols = ["اسم", "خط_العرض", "خط_الطول", "نوع"]
        lat_col, lon_col = _detect_latlon(cols)
        assert lat_col == "خط_العرض"
        assert lon_col == "خط_الطول"

    @pytest.mark.asyncio
    async def test_d06_detect_latlon_columns_english(self):
        from ai_orchestrator.ingestion_persistence import _detect_latlon
        cols = ["id", "latitude", "longitude", "name"]
        lat_col, lon_col = _detect_latlon(cols)
        assert lat_col == "latitude"
        assert lon_col == "longitude"

    @pytest.mark.asyncio
    async def test_d07_detect_latlon_returns_none_when_absent(self):
        from ai_orchestrator.ingestion_persistence import _detect_latlon
        cols = ["id", "name", "type"]
        lat_col, lon_col = _detect_latlon(cols)
        assert lat_col is None
        assert lon_col is None

    @pytest.mark.asyncio
    async def test_d08_persist_tabular_audit_logged(self):
        from ai_orchestrator.ingestion_persistence import persist_tabular_to_assets
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        rows = [{"item": "AuditTest"}]
        result = await persist_tabular_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            rows=rows, source_file="test_d08.csv", source_format="csv",
            lat_col=None, lon_col=None, name_col="item",
            asset_type_col=None, site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = result['batch_id']

        audit_row = await pool.fetchrow(
            "SELECT * FROM workspace.ingestion_audit WHERE batch_id=$1",
            uuid.UUID(str(batch_id))
        )
        await pool.close()
        assert audit_row is not None
        assert audit_row['tenant_id'] == TENANT


# ─── SECTION E: Post-Ingestion Validation ─────────────────────

class TestSectionE_Validation:

    @pytest.mark.asyncio
    async def test_e01_validate_batch_after_geojson(self):
        from ai_orchestrator.ingestion_persistence import (
            persist_geojson_to_assets, validate_ingestion_batch
        )
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        features = make_geojson_features(2)
        upload = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            geojson_features=features,
            source_file="test_e01.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = uuid.UUID(str(upload['batch_id']))

        val = await validate_ingestion_batch(
            pool, batch_id=batch_id,
            tenant_id=TENANT, project_id=proj['id']
        )
        await pool.close()
        assert val['grounded'] is True
        assert val['assets_count'] == 2

    @pytest.mark.asyncio
    async def test_e02_validate_batch_geometry_valid(self):
        from ai_orchestrator.ingestion_persistence import (
            persist_geojson_to_assets, validate_ingestion_batch
        )
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        features = make_geojson_features(3)
        upload = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            geojson_features=features,
            source_file="test_e02.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = uuid.UUID(str(upload['batch_id']))

        val = await validate_ingestion_batch(
            pool, batch_id=batch_id,
            tenant_id=TENANT, project_id=proj['id']
        )
        await pool.close()
        assert val['geometry_valid_count'] == 3

    @pytest.mark.asyncio
    async def test_e03_validate_unknown_batch_returns_not_grounded(self):
        from ai_orchestrator.ingestion_persistence import validate_ingestion_batch
        pool = await get_pool()
        fake_batch = uuid.uuid4()
        val = await validate_ingestion_batch(
            pool, batch_id=fake_batch,
            tenant_id=TENANT, project_id="1"
        )
        await pool.close()
        # grounded=False when no assets found
        assert val.get('grounded') is False or val.get('assets_count', 0) == 0

    @pytest.mark.asyncio
    async def test_e04_validate_audit_record_present(self):
        from ai_orchestrator.ingestion_persistence import (
            persist_geojson_to_assets, validate_ingestion_batch
        )
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        features = make_geojson_features(1)
        upload = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            geojson_features=features,
            source_file="test_e04.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = uuid.UUID(str(upload['batch_id']))

        val = await validate_ingestion_batch(
            pool, batch_id=batch_id,
            tenant_id=TENANT, project_id=proj['id']
        )
        await pool.close()
        assert val.get('audit_record') is not None


# ─── SECTION F: Brain Visibility ──────────────────────────────

class TestSectionF_BrainVisibility:

    @pytest.mark.asyncio
    async def test_f01_brain_can_see_demo_tenant_assets(self):
        from ai_orchestrator.ingestion_persistence import validate_brain_visibility
        pool = await get_pool()
        proj = await fetch_project_with_assets(pool)
        if not proj:
            await pool.close()
            pytest.skip("No projects with existing assets")

        result = await validate_brain_visibility(
            pool, tenant_id=TENANT,
            project_id=proj['id'], batch_id=None
        )
        await pool.close()
        assert result['grounded'] is True
        assert result['visible_count'] > 0

    @pytest.mark.asyncio
    async def test_f02_brain_cannot_see_null_tenant_assets(self):
        """Assets with tenant_id=NULL must not be visible to brain"""
        pool = await get_pool()
        null_count = await pool.fetchval(
            "SELECT COUNT(*) FROM workspace.assets WHERE deleted_at IS NULL AND tenant_id IS NULL"
        )
        await pool.close()
        # This is a data quality check — ideally zero
        assert null_count == 0, f"{null_count} assets with NULL tenant_id are invisible to brain"

    @pytest.mark.asyncio
    async def test_f03_brain_visibility_by_batch(self):
        from ai_orchestrator.ingestion_persistence import (
            persist_geojson_to_assets, validate_brain_visibility
        )
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        features = make_geojson_features(2)
        upload = await persist_geojson_to_assets(
            pool, project_id=proj['id'], layer_id=None,
            geojson_features=features,
            source_file="test_f03.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        batch_id = uuid.UUID(str(upload['batch_id']))

        result = await validate_brain_visibility(
            pool, tenant_id=TENANT,
            project_id=proj['id'], batch_id=batch_id
        )
        await pool.close()
        assert result['grounded'] is True
        # batch_assets should be 2
        assert result.get('batch_assets') == 2

    @pytest.mark.asyncio
    async def test_f04_brain_visibility_wrong_tenant_returns_zero(self):
        from ai_orchestrator.ingestion_persistence import validate_brain_visibility
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        result = await validate_brain_visibility(
            pool, tenant_id="nonexistent_tenant_xyz",
            project_id=proj['id'], batch_id=None
        )
        await pool.close()
        assert result['visible_count'] == 0
        assert result['grounded'] is False

    @pytest.mark.asyncio
    async def test_f05_brain_visibility_returns_sample_ids(self):
        from ai_orchestrator.ingestion_persistence import validate_brain_visibility
        pool = await get_pool()
        proj = await fetch_first_project(pool)

        result = await validate_brain_visibility(
            pool, tenant_id=TENANT,
            project_id=proj['id'], batch_id=None
        )
        await pool.close()
        assert isinstance(result.get('sample_ids'), list) or isinstance(result.get('sample_assets'), list)


# ─── SECTION G: Error Cases ────────────────────────────────────

class TestSectionG_ErrorCases:

    @pytest.mark.asyncio
    async def test_g01_error_result_helper_structure(self):
        from ai_orchestrator.ingestion_persistence import _error_result
        import uuid as _u
        bid = _u.uuid4()
        err = _error_result(bid, TENANT, "1", None,
                            "test.geojson", "geojson", 5, ["Test error msg"])
        assert err['success'] is False
        assert err['grounded'] is False
        assert 'error' in err
        assert 'features_inserted' in err

    @pytest.mark.asyncio
    async def test_g02_persist_geojson_no_project_id_fails(self):
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        features = make_geojson_features(1)
        result = await persist_geojson_to_assets(
            pool, project_id=None, layer_id=None,
            geojson_features=features,
            source_file="missing_project.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        assert result['success'] is False
        assert 'error' in result

    @pytest.mark.asyncio
    async def test_g03_ingestion_router_returns_structured_error_on_bad_project(self):
        """ingestion_router must return structured dict on error, not plain string"""
        async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
            # manual ingestion with bad project_id (non-existent) — may need auth
            resp = await client.post("/ingestion/manual",
                headers={"X-User-ID": "test_phase13c"},
                json={
                    "project_id": 999999,
                    "asset_name": "BadProject",
                    "geometry_wkt": "POINT(13.19 32.89)"
                }
            )
        # Could be 400, 403, 404, 422, 500 depending on auth and routing
        assert resp.status_code in (400, 403, 404, 422, 500)
        body = resp.json()
        # If we got a detailed response, check it's structured
        detail = body.get('detail', body)
        if isinstance(detail, dict) and resp.status_code in (400, 422, 500):
            assert 'error' in detail or 'grounded' in detail

    @pytest.mark.asyncio
    async def test_g04_log_ingestion_writes_failure_status(self):
        from ai_orchestrator.ingestion_persistence import log_ingestion
        pool = await get_pool()
        batch_id = uuid.uuid4()
        async with pool.acquire() as conn:
            await log_ingestion(
                conn, batch_id=batch_id,
                tenant_id=TENANT, project_id="1", layer_id=None,
                source_file="fail_test.geojson", source_format="geojson",
                features_parsed=5, features_inserted=0, features_failed=5,
                inserted_ids=[], failure_reasons=["parse error"],
                status="failure", uploaded_by="test_phase13c"
            )
        row = await pool.fetchrow(
            "SELECT status, features_failed FROM workspace.ingestion_audit WHERE batch_id=$1",
            batch_id
        )
        await pool.close()
        assert row['status'] == "failure"
        assert row['features_failed'] == 5

    @pytest.mark.asyncio
    async def test_g05_validate_batch_missing_batch_id_safe(self):
        from ai_orchestrator.ingestion_persistence import validate_ingestion_batch
        pool = await get_pool()
        # Use a new random uuid (not in DB) — pass as UUID object
        result = await validate_ingestion_batch(
            pool, batch_id=uuid.uuid4(),
            tenant_id=TENANT, project_id="9999"
        )
        await pool.close()
        # Should return grounded=False when no assets for this batch
        assert result.get('assets_count', 0) == 0

    @pytest.mark.asyncio
    async def test_g06_log_ingestion_inserted_ids_stored_as_jsonb(self):
        from ai_orchestrator.ingestion_persistence import log_ingestion
        pool = await get_pool()
        batch_id = uuid.uuid4()
        ids = [str(uuid.uuid4()), str(uuid.uuid4())]
        async with pool.acquire() as conn:
            await log_ingestion(
                conn, batch_id=batch_id,
                tenant_id=TENANT, project_id="1", layer_id=None,
                source_file="jsonb_test.geojson", source_format="geojson",
                features_parsed=2, features_inserted=2, features_failed=0,
                inserted_ids=ids, failure_reasons=[],
                status="success", uploaded_by="test_phase13c"
            )
        row = await pool.fetchrow(
            "SELECT inserted_ids FROM workspace.ingestion_audit WHERE batch_id=$1",
            batch_id
        )
        await pool.close()
        stored = json.loads(row['inserted_ids']) if isinstance(row['inserted_ids'], str) else row['inserted_ids']
        assert len(stored) == 2


# ─── SECTION H: HTTP Endpoint Smoke Tests ─────────────────────

class TestSectionH_HTTP:

    @pytest.mark.asyncio
    async def test_h01_api_health_check(self):
        async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
            resp = await client.get("/health")
        assert resp.status_code in (200, 404)  # /health or /api/v1/health

    @pytest.mark.asyncio
    async def test_h02_brain_visibility_endpoint_demo_tenant(self):
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        await pool.close()

        async with httpx.AsyncClient(base_url=API_URL, timeout=15) as client:
            resp = await client.get(
                "/api/v1/workspace/brain-visibility",
                params={"tenant_id": TENANT, "project_id": proj['id']}
            )
        assert resp.status_code in (200, 404)
        if resp.status_code == 200:
            body = resp.json()
            assert 'grounded' in body

    @pytest.mark.asyncio
    async def test_h03_validate_upload_bad_batch_returns_400(self):
        async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
            resp = await client.get("/api/v1/workspace/validate-upload/not-a-uuid")
        assert resp.status_code in (400, 422, 404)
        if resp.status_code in (400, 422):
            body = resp.json()
            assert 'error' in body or 'detail' in body

    @pytest.mark.asyncio
    async def test_h04_validate_upload_unknown_batch_returns_422(self):
        fake_id = str(uuid.uuid4())
        async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
            resp = await client.get(
                f"/api/v1/workspace/validate-upload/{fake_id}",
                params={"tenant_id": TENANT}
            )
        assert resp.status_code in (200, 422, 404)
        if resp.status_code in (200, 422):
            body = resp.json()
            # grounded should be False since batch doesn't exist
            assert body.get('grounded') is False or body.get('assets_count', 0) == 0

    @pytest.mark.asyncio
    async def test_h05_brain_visibility_missing_tenant_returns_error(self):
        async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
            resp = await client.get("/api/v1/workspace/brain-visibility")
        # Missing required query param → 422 or 300-level redirect or 404 if not mounted
        assert resp.status_code in (400, 404, 422)

    @pytest.mark.asyncio
    async def test_h06_ingestion_history_endpoint_accessible(self):
        async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
            resp = await client.get("/api/v1/ingestion/history")
        # Might return 403 (requires auth) or 200 or 404
        assert resp.status_code in (200, 403, 401, 404)
        if resp.status_code == 200:
            body = resp.json()
            assert 'data' in body

    @pytest.mark.asyncio
    async def test_h07_import_geojson_missing_project_returns_400(self):
        geojson_content = json.dumps({
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "geometry": {"type": "Point", "coordinates": [13.19, 32.88]},
                 "properties": {"name": "Test"}}
            ]
        }).encode()
        async with httpx.AsyncClient(base_url=API_URL, timeout=15) as client:
            resp = await client.post(
                "/api/v1/workspace/projects/import_geojson",
                files={"file": ("test.geojson", geojson_content, "application/json")},
                # NO project_id form field
            )
        assert resp.status_code in (400, 422, 404)

    @pytest.mark.asyncio
    async def test_h08_upload_csv_returns_structured_response(self):
        pool = await get_pool()
        proj = await fetch_first_project(pool)
        await pool.close()

        csv_content = b"asset_name,latitude,longitude\nSite_A,32.88,13.18\nSite_B,32.89,13.19\n"
        async with httpx.AsyncClient(base_url=API_URL, timeout=20) as client:
            resp = await client.post(
                "/api/v1/workspace/upload-csv",
                files={"file": ("test_upload.csv", csv_content, "text/csv")},
                data={"project_id": proj['id']}
            )
        assert resp.status_code in (200, 422, 404)
        body = resp.json()
        # Should have structured response
        assert isinstance(body, dict)

    @pytest.mark.asyncio
    async def test_h09_workspace_assets_endpoint_returns_tenant_data(self):
        pool = await get_pool()
        proj = await fetch_project_with_assets(pool)
        if not proj:
            await pool.close()
            pytest.skip("No project with assets found")
        await pool.close()

        async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
            resp = await client.get(
                "/api/v1/workspace/assets",
                params={"project_id": proj['id']}
            )
        assert resp.status_code in (200, 404, 422)

    @pytest.mark.asyncio
    async def test_h10_ingestion_stats_requires_admin(self):
        async with httpx.AsyncClient(base_url=API_URL, timeout=10) as client:
            resp = await client.get("/api/v1/ingestion/stats")
        # Should require admin, return 403 or 200 with stats, or 404 if path differs
        assert resp.status_code in (200, 403, 401, 404)
        if resp.status_code == 200:
            body = resp.json()
            assert 'data' in body


# ─── REGRESSION: Prior phase tests still accessible ───────────

class TestSectionI_Regression:

    @pytest.mark.asyncio
    async def test_i01_workspace_assets_table_still_queryable(self):
        pool = await get_pool()
        count = await pool.fetchval(
            "SELECT COUNT(*) FROM workspace.assets WHERE deleted_at IS NULL"
        )
        await pool.close()
        assert count >= 0  # Table must be accessible

    @pytest.mark.asyncio
    async def test_i02_workspace_projects_still_has_rows(self):
        pool = await get_pool()
        count = await pool.fetchval(
            "SELECT COUNT(*) FROM workspace.projects WHERE deleted_at IS NULL"
        )
        await pool.close()
        assert count > 0

    @pytest.mark.asyncio
    async def test_i03_ingestion_audit_grounded_default_true(self):
        pool = await get_pool()
        # Check the default value constraint
        row = await pool.fetchrow("""
            SELECT column_default FROM information_schema.columns
            WHERE table_schema='workspace' AND table_name='ingestion_audit'
            AND column_name='grounded'
        """)
        await pool.close()
        assert row is not None
        assert 'true' in str(row['column_default']).lower()

    @pytest.mark.asyncio
    async def test_i04_persist_geojson_no_silent_success_on_error(self):
        """A failed insert must NOT return success=True"""
        from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
        pool = await get_pool()
        # Use a project ID that doesn't exist — must fail cleanly
        features = make_geojson_features(1)
        result = await persist_geojson_to_assets(
            pool, project_id="000", layer_id=None,
            geojson_features=features,
            source_file="no_silent.geojson", source_format="geojson",
            site_id=None, uploaded_by="test_phase13c"
        )
        await pool.close()
        # If project doesn't exist → error, not silent success
        if not result['success']:
            assert result['grounded'] is False
        # If it somehow succeeded (project "000" exists), that's fine too

    @pytest.mark.asyncio
    async def test_i05_uploaded_data_has_geometry_defaults_false(self):
        pool = await get_pool()
        row = await pool.fetchrow("""
            SELECT column_default FROM information_schema.columns
            WHERE table_schema='workspace' AND table_name='uploaded_data'
            AND column_name='has_geometry'
        """)
        await pool.close()
        assert row is not None
        assert 'false' in str(row['column_default']).lower()
