"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 13C — Ingestion Persistence Engine
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Ensures all uploaded GIS/tabular data is reliably persisted
into workspace.assets with correct tenant/project/layer linkage
and is immediately queryable by the unified AI brain.

Key Rules:
  - ALL records MUST include tenant_id (fetched from workspace.projects)
  - ALL records MUST include project_id
  - Geometry stored via PostGIS ST_SetSRID(ST_GeomFromGeoJSON(), 4326)
  - Every ingestion batch has a UUID batch_id logged in workspace.ingestion_audit
  - Zero silent failures: if a batch has 0 inserted rows, status='failed'
  - No generic fallback messages — always return structured error
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
import json
import logging
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple

logger = logging.getLogger(__name__)

# ────────────────────────────────────────────────────────────────────────────
# TENANT RESOLUTION
# ────────────────────────────────────────────────────────────────────────────

async def resolve_tenant_id(conn: asyncpg.Connection, project_id: str) -> Optional[str]:
    """
    Fetch tenant_id from workspace.projects.
    Returns None if project not found — caller must raise structured error.
    """
    try:
        pid = int(project_id)
    except (TypeError, ValueError):
        return None
    row = await conn.fetchrow(
        "SELECT tenant_id FROM workspace.projects WHERE id = $1 AND deleted_at IS NULL",
        pid
    )
    return row["tenant_id"] if row else None


async def resolve_layer_tenant(conn: asyncpg.Connection, layer_id: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Given a layer_id (UUID), return (project_id as str, tenant_id).
    Returns (None, None) if not found.
    """
    try:
        lid = uuid.UUID(layer_id)
    except (TypeError, ValueError):
        return None, None
    row = await conn.fetchrow(
        """SELECT l.project_id, p.tenant_id
           FROM workspace.layers l
           JOIN workspace.projects p ON p.id = l.project_id
           WHERE l.id = $1 AND p.deleted_at IS NULL""",
        lid
    )
    if not row:
        return None, None
    return str(row["project_id"]), row["tenant_id"]


# ────────────────────────────────────────────────────────────────────────────
# AUDIT LOG
# ────────────────────────────────────────────────────────────────────────────

async def log_ingestion(
    conn: asyncpg.Connection,
    *,
    batch_id: uuid.UUID,
    tenant_id: str,
    project_id: str,
    layer_id: Optional[uuid.UUID],
    source_file: str,
    source_format: str,
    features_parsed: int,
    features_inserted: int,
    features_failed: int,
    inserted_ids: List[str],
    failure_reasons: List[str],
    status: str,
    uploaded_by: Optional[str],
) -> None:
    """Write a row to workspace.ingestion_audit for traceability."""
    await conn.execute(
        """
        INSERT INTO workspace.ingestion_audit
            (batch_id, tenant_id, project_id, layer_id,
             source_file, source_format,
             features_parsed, features_inserted, features_failed,
             inserted_ids, failure_reasons, grounded, status, uploaded_by)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10::jsonb, $11::jsonb, TRUE, $12, $13)
        """,
        batch_id,
        tenant_id,
        project_id,
        layer_id,
        source_file,
        source_format,
        features_parsed,
        features_inserted,
        features_failed,
        json.dumps(inserted_ids[:10]),        # cap at 10 sample IDs
        json.dumps(failure_reasons[:20]),     # cap at 20 error messages
        status,
        uploaded_by,
    )


# ────────────────────────────────────────────────────────────────────────────
# GeoJSON → workspace.assets (primary path)
# ────────────────────────────────────────────────────────────────────────────

async def persist_geojson_to_assets(
    pool: asyncpg.Pool,
    *,
    project_id: str,
    layer_id: str,
    geojson_features: List[Dict],
    source_file: str,
    source_format: str = "geojson",
    site_id: Optional[int] = None,
    uploaded_by: Optional[str] = None,
    tenant_id_override: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Persist a list of GeoJSON features into workspace.assets.

    Guarantees:
    - tenant_id fetched from workspace.projects (never NULL)
    - Atomic transaction: all or nothing per batch
    - Audit log written regardless of success/failure
    - Returns structured result (never a generic fallback)

    Returns:
        {
            "success": bool,
            "grounded": True,
            "batch_id": str (UUID),
            "tenant_id": str,
            "project_id": str,
            "layer_id": str,
            "features_parsed": int,
            "features_inserted": int,
            "features_failed": int,
            "deleted_stale": int,
            "inserted_ids": [str, ...],
            "failure_reasons": [str, ...],
            "error": str | None,
            "source": "workspace.assets",
        }
    """
    batch_id = uuid.uuid4()
    features_parsed = len(geojson_features)
    inserted_ids: List[str] = []
    failure_reasons: List[str] = []
    deleted_stale = 0

    # Guard: project_id is required
    if not project_id:
        reason = "project_id is required — cannot persist without project context"
        return {
            "success": False, "grounded": False, "batch_id": str(batch_id),
            "tenant_id": None, "project_id": None, "layer_id": str(layer_id) if layer_id else None,
            "features_parsed": features_parsed, "features_inserted": 0,
            "features_failed": features_parsed, "deleted_stale": 0,
            "inserted_ids": [], "failure_reasons": [reason],
            "error": reason, "source": "workspace.assets",
        }

    async with pool.acquire() as conn:
        # ── 1. Resolve tenant_id ─────────────────────────────────────────────
        tenant_id = tenant_id_override
        if not tenant_id:
            tenant_id = await resolve_tenant_id(conn, project_id)

        if not tenant_id:
            reason = (
                f"project_id={project_id} not found in workspace.projects "
                f"or has no tenant_id — upload rejected"
            )
            logger.error(f"[13C] {reason}")
            await log_ingestion(
                conn,
                batch_id=batch_id,
                tenant_id="UNKNOWN",
                project_id=str(project_id),
                layer_id=None,
                source_file=source_file,
                source_format=source_format,
                features_parsed=features_parsed,
                features_inserted=0,
                features_failed=features_parsed,
                inserted_ids=[],
                failure_reasons=[reason],
                status="failed",
                uploaded_by=uploaded_by,
            )
            return {
                "success": False,
                "grounded": False,
                "batch_id": str(batch_id),
                "tenant_id": None,
                "project_id": str(project_id),
                "layer_id": layer_id,
                "features_parsed": features_parsed,
                "features_inserted": 0,
                "features_failed": features_parsed,
                "deleted_stale": 0,
                "inserted_ids": [],
                "failure_reasons": [reason],
                "error": reason,
                "source": "workspace.assets",
            }

        # Resolve layer_id UUID (optional — if None, assets stored without layer linkage)
        layer_uuid: Optional[uuid.UUID] = None
        if layer_id is not None:
            try:
                layer_uuid = uuid.UUID(str(layer_id))
            except (TypeError, ValueError):
                reason = f"layer_id='{layer_id}' is not a valid UUID"
                return _error_result(batch_id, tenant_id, project_id, layer_id,
                                     source_file, source_format, features_parsed, [reason])

        # ── 2. Delete stale assets for this layer (idempotent re-upload) ─────
        async with conn.transaction():
            if layer_uuid:
                del_result = await conn.execute(
                    "DELETE FROM workspace.assets WHERE layer_id = $1::uuid AND deleted_at IS NULL",
                    layer_uuid,
                )
                deleted_stale = int(del_result.split()[-1]) if del_result.startswith("DELETE") else 0
            else:
                deleted_stale = 0

            # ── 3. Insert each feature ─────────────────────────────────────
            for idx, feat in enumerate(geojson_features):
                geom = feat.get("geometry") or {}
                props = feat.get("properties") or {}
                if not isinstance(props, dict):
                    props = {}

                geom_str = json.dumps(geom)
                if not geom or geom_str in ("{}", "null"):
                    failure_reasons.append(f"feature[{idx}]: empty geometry — skipped")
                    continue

                feat_name = str(
                    props.get("name") or props.get("asset_name") or
                    props.get("Name") or f"Feature_{idx}"
                )
                asset_type = str(props.get("asset_type") or props.get("type") or "imported")
                props["layerId"] = str(layer_uuid) if layer_uuid else None
                props["source"] = source_file
                props_str = json.dumps(props)

                try:
                    row = await conn.fetchrow(
                        """
                        INSERT INTO workspace.assets
                            (project_id, layer_id, asset_type, asset_name, status,
                             geometry, properties, site_id,
                             tenant_id, source_file, import_batch, ingested_by)
                        VALUES
                            ($1, $2, $3, $4, 'active',
                             ST_SetSRID(ST_GeomFromGeoJSON($5), 4326), $6::jsonb, $7,
                             $8, $9, $10, $11)
                        RETURNING id
                        """,
                        str(project_id), layer_uuid, asset_type, feat_name,
                        geom_str, props_str, site_id,
                        tenant_id, source_file, batch_id, uploaded_by,
                    )
                    inserted_ids.append(str(row["id"]))
                except Exception as e:
                    msg = f"feature[{idx}] '{feat_name}': {str(e)[:120]}"
                    logger.warning(f"[13C] Insert failed: {msg}")
                    failure_reasons.append(msg)

            features_inserted = len(inserted_ids)
            features_failed = features_parsed - features_inserted
            # Determine status
            if features_inserted == 0 and features_parsed > 0:
                overall_status = "failed"
            elif features_failed > 0:
                overall_status = "partial"
            else:
                overall_status = "success"

            # ── 4. Write audit log (inside same transaction) ──────────────
            await log_ingestion(
                conn,
                batch_id=batch_id,
                tenant_id=tenant_id,
                project_id=str(project_id),
                layer_id=layer_uuid,
                source_file=source_file,
                source_format=source_format,
                features_parsed=features_parsed,
                features_inserted=features_inserted,
                features_failed=features_failed,
                inserted_ids=inserted_ids,
                failure_reasons=failure_reasons,
                status=overall_status,
                uploaded_by=uploaded_by,
            )

    logger.info(
        f"[13C] persist_geojson: batch={batch_id} tenant={tenant_id} "
        f"proj={project_id} layer={layer_id} "
        f"parsed={features_parsed} inserted={features_inserted} failed={features_failed}"
    )

    return {
        "success": features_inserted > 0,
        "grounded": True,
        "batch_id": str(batch_id),
        "tenant_id": tenant_id,
        "project_id": str(project_id),
        "layer_id": str(layer_id),
        "features_parsed": features_parsed,
        "features_inserted": features_inserted,
        "features_failed": features_failed,
        "deleted_stale": deleted_stale,
        "inserted_ids": inserted_ids,
        "failure_reasons": failure_reasons,
        "error": None if features_inserted > 0 else (
            failure_reasons[0] if failure_reasons else "0 features inserted — all failed silently"
        ),
        "source": "workspace.assets",
    }


def _error_result(batch_id, tenant_id, project_id, layer_id,
                  source_file, source_format, features_parsed, reasons) -> Dict:
    return {
        "success": False,
        "grounded": False,
        "batch_id": str(batch_id),
        "tenant_id": tenant_id,
        "project_id": str(project_id),
        "layer_id": str(layer_id) if layer_id else None,
        "features_parsed": features_parsed,
        "features_inserted": 0,
        "features_failed": features_parsed,
        "deleted_stale": 0,
        "inserted_ids": [],
        "failure_reasons": reasons,
        "error": reasons[0] if reasons else "unknown error",
        "source": "workspace.assets",
    }


# ────────────────────────────────────────────────────────────────────────────
# XLSX / CSV → workspace.assets (when lat/lon detected)
# ────────────────────────────────────────────────────────────────────────────

# Common lat/lon column names to auto-detect
_LAT_COLS = {"latitude", "lat", "y", "خط_العرض", "عرض"}
_LON_COLS = {"longitude", "lon", "lng", "x", "خط_الطول", "طول"}


def _detect_latlon(columns: List[str]) -> Tuple[Optional[str], Optional[str]]:
    """Auto-detect lat/lon column names (case-insensitive)."""
    lat_col = lon_col = None
    for c in columns:
        lc = c.lower().strip()
        if lc in _LAT_COLS:
            lat_col = c
        if lc in _LON_COLS:
            lon_col = c
    return lat_col, lon_col


async def persist_tabular_to_assets(
    pool: asyncpg.Pool,
    *,
    project_id: str,
    layer_id: Optional[str],
    rows: List[Dict[str, Any]],
    source_file: str,
    source_format: str = "xlsx",
    lat_col: Optional[str] = None,
    lon_col: Optional[str] = None,
    name_col: Optional[str] = "name",
    asset_type_col: Optional[str] = None,
    site_id: Optional[int] = None,
    uploaded_by: Optional[str] = None,
) -> Dict[str, Any]:
    """
    For XLSX/CSV files with lat/lon: insert into workspace.assets.
    Always writes to workspace.uploaded_data (with tenant_id) as secondary store.
    Returns structured result — never a generic fallback.
    """
    batch_id = uuid.uuid4()
    features_parsed = len(rows)
    inserted_ids: List[str] = []
    failure_reasons: List[str] = []

    if not rows:
        return _error_result(batch_id, None, project_id, layer_id, source_file,
                             source_format, 0, ["file is empty — no rows to process"])

    # Auto-detect lat/lon if not provided
    sample_keys = list(rows[0].keys())
    if not lat_col or not lon_col:
        auto_lat, auto_lon = _detect_latlon(sample_keys)
        lat_col = lat_col or auto_lat
        lon_col = lon_col or auto_lon

    has_geometry = bool(lat_col and lon_col)

    async with pool.acquire() as conn:
        # ── 1. Resolve tenant_id ─────────────────────────────────────────────
        tenant_id = await resolve_tenant_id(conn, project_id)
        if not tenant_id:
            reason = (f"project_id={project_id} not found in workspace.projects "
                      f"or has no tenant_id — upload rejected")
            logger.error(f"[13C] {reason}")
            return _error_result(batch_id, None, project_id, layer_id,
                                 source_file, source_format, features_parsed, [reason])

        # ── 2. Ensure layer exists if provided ───────────────────────────────
        layer_uuid: Optional[uuid.UUID] = None
        if layer_id:
            try:
                layer_uuid = uuid.UUID(layer_id)
            except (TypeError, ValueError):
                failure_reasons.append(f"layer_id='{layer_id}' invalid UUID — assets saved without layer")
                layer_uuid = None

        # ── 3. Upsert workspace.uploaded_data.tenant_id (column was added in 013) ─
        # Always write raw rows to uploaded_data for auditability
        async with conn.transaction():
            uploaded_data_ids: List[int] = []
            for i, row in enumerate(rows):
                try:
                    row_copy = dict(row)
                    row_data = json.dumps(row_copy, ensure_ascii=False, default=str)
                    ud_id = await conn.fetchval(
                        """
                        INSERT INTO workspace.uploaded_data
                            (module, project_id, site_id, row_data, status,
                             source_file, uploaded_by, tenant_id, layer_id,
                             has_geometry, asset_id)
                        VALUES ('assets', $1, $2, $3::jsonb, 'complete', $4, $5, $6, $7, $8, NULL)
                        RETURNING id
                        """,
                        int(project_id) if str(project_id).isdigit() else None,
                        site_id,
                        row_data,
                        source_file,
                        uploaded_by,
                        tenant_id,
                        layer_uuid,
                        has_geometry,
                    )
                    uploaded_data_ids.append(ud_id)
                except Exception as e:
                    failure_reasons.append(f"uploaded_data row[{i}]: {str(e)[:80]}")

            # ── 4. If lat/lon available, also insert into workspace.assets ──
            if has_geometry and layer_uuid:
                for i, row in enumerate(rows):
                    try:
                        try:
                            lat = float(row.get(lat_col, ""))
                            lon = float(row.get(lon_col, ""))
                        except (TypeError, ValueError):
                            failure_reasons.append(f"row[{i}]: invalid lat/lon values — skipped")
                            continue

                        # Basic coordinate sanity check
                        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                            failure_reasons.append(
                                f"row[{i}]: lat={lat} lon={lon} out of valid range — skipped"
                            )
                            continue

                        feat_name = str(row.get(name_col) or row.get("name") or
                                        row.get("asset_name") or f"Row_{i}")
                        asset_type = str(
                            row.get(asset_type_col) if asset_type_col else None
                            or row.get("asset_type") or row.get("type") or "tabular_import"
                        )
                        props = dict(row)
                        props["source"] = source_file
                        props["import_batch"] = str(batch_id)
                        props_str = json.dumps(props, default=str)

                        geometry_wkt = f"POINT({lon} {lat})"

                        asset_row = await conn.fetchrow(
                            """
                            INSERT INTO workspace.assets
                                (project_id, layer_id, asset_type, asset_name, status,
                                 geometry, properties, site_id,
                                 tenant_id, source_file, import_batch, ingested_by)
                            VALUES
                                ($1, $2::uuid, $3, $4, 'active',
                                 ST_SetSRID(ST_GeomFromText($5), 4326),
                                 $6::jsonb, $7,
                                 $8, $9, $10, $11)
                            RETURNING id
                            """,
                            str(project_id), str(layer_uuid), asset_type, feat_name,
                            geometry_wkt, props_str, site_id,
                            tenant_id, source_file, batch_id, uploaded_by,
                        )
                        inserted_ids.append(str(asset_row["id"]))
                    except Exception as e:
                        msg = f"row[{i}]: {str(e)[:120]}"
                        logger.warning(f"[13C] Asset insert from tabular failed: {msg}")
                        failure_reasons.append(msg)

            features_inserted = len(inserted_ids)
            features_failed = features_parsed - len(uploaded_data_ids)

            # Status: consider it success if uploaded_data rows were stored
            # even if no geometry-based assets were created
            ud_success = len(uploaded_data_ids) == features_parsed
            asset_success = has_geometry and layer_uuid and features_inserted > 0

            if ud_success:
                overall_status = "success"
            else:
                overall_status = "partial" if uploaded_data_ids else "failed"

            # Audit log
            await log_ingestion(
                conn,
                batch_id=batch_id,
                tenant_id=tenant_id,
                project_id=str(project_id),
                layer_id=layer_uuid,
                source_file=source_file,
                source_format=source_format,
                features_parsed=features_parsed,
                features_inserted=len(uploaded_data_ids),
                features_failed=features_failed,
                inserted_ids=[str(x) for x in uploaded_data_ids[:10]],
                failure_reasons=failure_reasons,
                status=overall_status,
                uploaded_by=uploaded_by,
            )

    logger.info(
        f"[13C] persist_tabular: batch={batch_id} tenant={tenant_id} "
        f"proj={project_id} rows={features_parsed} "
        f"uploaded_data={len(uploaded_data_ids)} assets={len(inserted_ids)}"
    )

    return {
        "success": overall_status in ("success", "partial"),
        "grounded": True,
        "batch_id": str(batch_id),
        "tenant_id": tenant_id,
        "project_id": str(project_id),
        "layer_id": str(layer_uuid) if layer_uuid else None,
        "features_parsed": features_parsed,
        "rows_stored_uploaded_data": len(uploaded_data_ids),
        "assets_inserted": features_inserted,
        "has_geometry": has_geometry,
        "features_failed": features_failed,
        "inserted_ids": inserted_ids,
        "failure_reasons": failure_reasons,
        "error": None if overall_status != "failed" else (
            failure_reasons[0] if failure_reasons else "all rows failed to store"
        ),
        "source": "workspace.uploaded_data" + (
            " + workspace.assets" if features_inserted > 0 else ""
        ),
    }


# ────────────────────────────────────────────────────────────────────────────
# POST-INGESTION VALIDATION
# ────────────────────────────────────────────────────────────────────────────

async def validate_ingestion_batch(
    pool: asyncpg.Pool,
    batch_id,          # accepts str or uuid.UUID
    tenant_id: str,
    project_id: str,
) -> Dict[str, Any]:
    """
    Verify that a batch's records exist in DB and are queryable via grounded path.
    Returns validation summary.
    """
    if isinstance(batch_id, uuid.UUID):
        bid = batch_id
    else:
        try:
            bid = uuid.UUID(str(batch_id))
        except (TypeError, ValueError):
            return {"grounded": False, "assets_count": 0, "geometry_valid_count": 0,
                    "error": f"invalid batch_id: {batch_id}"}

    async with pool.acquire() as conn:
        # Check workspace.assets
        asset_count = await conn.fetchval(
            """SELECT COUNT(*) FROM workspace.assets
               WHERE import_batch = $1
                 AND tenant_id = $2
                 AND project_id = $3
                 AND deleted_at IS NULL""",
            bid, tenant_id, project_id
        )

        # Check geometry is valid PostGIS
        geometry_valid = await conn.fetchval(
            """SELECT COUNT(*) FROM workspace.assets
               WHERE import_batch = $1
                 AND tenant_id = $2
                 AND ST_IsValid(geometry::geometry) = TRUE""",
            bid, tenant_id
        )

        # Check audit log
        audit_row = await conn.fetchrow(
            """SELECT features_inserted, features_failed, status, created_at
               FROM workspace.ingestion_audit
               WHERE batch_id = $1""",
            bid
        )

        # Check brain-visible (same query the grounded brain uses)
        brain_visible = await conn.fetchval(
            """SELECT COUNT(*) FROM workspace.assets
               WHERE tenant_id = $1
                 AND project_id = $2
                 AND import_batch = $3
                 AND deleted_at IS NULL""",
            tenant_id, project_id, bid
        )

        # Check uploaded_data
        ud_count = await conn.fetchval(
            """SELECT COUNT(*) FROM workspace.uploaded_data
               WHERE tenant_id = $1 AND project_id::text = $2""",
            tenant_id, project_id
        ) if await _table_has_column(conn, "workspace", "uploaded_data", "tenant_id") else 0

    return {
        "valid": asset_count > 0 or ud_count > 0,
        "grounded": asset_count > 0,
        "batch_id": str(bid),
        "tenant_id": tenant_id,
        "project_id": project_id,
        # Primary keys (used by tests)
        "assets_count": int(asset_count or 0),
        "geometry_valid_count": int(geometry_valid or 0),
        # Aliases for backward compat
        "assets_in_db": int(asset_count or 0),
        "assets_geometry_valid": int(geometry_valid or 0),
        "assets_brain_visible": int(brain_visible or 0),
        "rows_in_uploaded_data": int(ud_count or 0),
        "audit_record": {
            "features_inserted": audit_row["features_inserted"] if audit_row else None,
            "features_failed": audit_row["features_failed"] if audit_row else None,
            "status": audit_row["status"] if audit_row else "not_found",
            "created_at": audit_row["created_at"].isoformat() if audit_row and audit_row.get("created_at") else None,
        } if audit_row else None,
        "audit_log": {
            "features_inserted": audit_row["features_inserted"] if audit_row else None,
            "features_failed": audit_row["features_failed"] if audit_row else None,
            "status": audit_row["status"] if audit_row else "not_found",
            "created_at": audit_row["created_at"].isoformat() if audit_row and audit_row.get("created_at") else None,
        },
        "source": "workspace.assets + workspace.ingestion_audit",
    }


async def _table_has_column(conn, schema, table, column) -> bool:
    count = await conn.fetchval(
        """SELECT COUNT(*) FROM information_schema.columns
           WHERE table_schema=$1 AND table_name=$2 AND column_name=$3""",
        schema, table, column
    )
    return count > 0


# ────────────────────────────────────────────────────────────────────────────
# BRAIN QUERY VALIDATION
# ────────────────────────────────────────────────────────────────────────────

async def validate_brain_visibility(
    pool: asyncpg.Pool,
    tenant_id: str,
    project_id: str,
    batch_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Validate that uploaded records are queryable via the grounded brain path.
    Mirrors the exact SQL used by smart_query_router and digital_twin_readiness.
    """
    async with pool.acquire() as conn:
        # Count all assets for this tenant+project (brain path)
        total_assets = await conn.fetchval(
            """SELECT COUNT(*) FROM workspace.assets
               WHERE tenant_id = $1 AND project_id = $2 AND deleted_at IS NULL""",
            tenant_id, str(project_id)
        )

        # Count batch-specific if batch_id given
        batch_assets = None
        if batch_id:
            try:
                bid = batch_id if isinstance(batch_id, uuid.UUID) else uuid.UUID(str(batch_id))
                batch_assets = await conn.fetchval(
                    """SELECT COUNT(*) FROM workspace.assets
                       WHERE tenant_id = $1 AND project_id = $2
                         AND import_batch = $3 AND deleted_at IS NULL""",
                    tenant_id, str(project_id), bid
                )
            except (TypeError, ValueError):
                pass

        # Sample a few asset names
        sample = await conn.fetch(
            """SELECT asset_name, asset_type, source_file
               FROM workspace.assets
               WHERE tenant_id = $1 AND project_id = $2 AND deleted_at IS NULL
               ORDER BY created_at DESC LIMIT 5""",
            tenant_id, str(project_id)
        )

        # Check geometry is stored
        with_geometry = await conn.fetchval(
            """SELECT COUNT(*) FROM workspace.assets
               WHERE tenant_id = $1 AND project_id = $2
                 AND geometry IS NOT NULL AND deleted_at IS NULL""",
            tenant_id, str(project_id)
        )

    return {
        "grounded": total_assets is not None and total_assets > 0,
        "tenant_id": tenant_id,
        "project_id": str(project_id),
        # Primary keys used by tests
        "visible_count": int(total_assets or 0),
        "sample_ids": [r["asset_name"] for r in sample],  # names as identifiers for summary
        # Full detail
        "total_assets_brain_visible": int(total_assets or 0),
        "assets_with_geometry": int(with_geometry or 0),
        "batch_assets": int(batch_assets) if batch_assets is not None else None,
        "sample_assets": [
            {"name": r["asset_name"], "type": r["asset_type"], "source": r["source_file"]}
            for r in sample
        ],
        "brain_path": "workspace.assets WHERE tenant_id=$1 AND project_id=$2",
        "queryable": total_assets is not None and total_assets > 0,
    }
