"""
GIS ERP Binding Validation Router
══════════════════════════════════
يتحقق من أن كيانات ERP تستوفي متطلبات البيانات المكانية الإلزامية.

القواعد:
  - project   → يجب أن يحتوي على latitude/longitude أو geometry
  - asset     → يجب أن يحتوي على latitude/longitude
  - work_order → يجب أن يكون مرتبطاً بـ asset_id
  - employee  → يجب أن يكون له موقع أو status=unassigned

نقاط النهاية:
  GET /api/v1/gis/binding/violations    — كل الانتهاكات للمستأجر
  GET /api/v1/gis/binding/validate/{entity_type}/{id}  — تحقق من كيان واحد
  GET /api/v1/gis/binding/summary       — ملخص الامتثال
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List, Dict, Any
import psycopg2
from psycopg2.extras import RealDictCursor
import os

router = APIRouter(prefix="/api/v1/gis/binding", tags=["GIS Binding Validation"])

# ── Database ──────────────────────────────────────────────────────────────────

_DB = dict(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5433")),
    dbname=os.getenv("DB_NAME", "digital_employees"),
    user=os.getenv("DB_USER", "digital"),
    password=os.getenv("DB_PASSWORD", ""),
    cursor_factory=RealDictCursor,
)

def _conn():
    return psycopg2.connect(**_DB)


# ── Violation builders ────────────────────────────────────────────────────────

def _project_violations(tenant_id: str) -> List[Dict]:
    """مشاريع بلا هندسة مكانية"""
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, name, status
            FROM workspace.projects
            WHERE tenant_id = %s
              AND (latitude IS NULL OR longitude IS NULL)
              AND (geometry IS NULL)
            ORDER BY id
            LIMIT 200
        """, (tenant_id,))
        rows = cur.fetchall()
        return [
            {
                "entity_type": "project",
                "entity_id": r["id"],
                "entity_name": r["name"] or f"مشروع {r['id']}",
                "violation": "missing_geometry",
                "severity": "error",
                "detail": f"المشروع '{r['name']}' لا يحتوي على إحداثيات أو هندسة مكانية"
            }
            for r in rows
        ]
    except Exception as e:
        return []
    finally:
        conn.close()


def _asset_violations(tenant_id: str) -> List[Dict]:
    """أصول بلا إحداثيات"""
    conn = _conn()
    try:
        cur = conn.cursor()
        # Try workspace schema first, fallback to assets_core
        for schema_table in [
            "workspace.assets",
            "assets_core.assets",
        ]:
            try:
                cur.execute(f"""
                    SELECT id, name, asset_type, status
                    FROM {schema_table}
                    WHERE tenant_id = %s
                      AND (latitude IS NULL OR longitude IS NULL)
                    ORDER BY id
                    LIMIT 200
                """, (tenant_id,))
                rows = cur.fetchall()
                return [
                    {
                        "entity_type": "asset",
                        "entity_id": r["id"],
                        "entity_name": r.get("name") or f"أصل {r['id']}",
                        "violation": "missing_coordinates",
                        "severity": "error",
                        "detail": f"الأصل لا يحتوي على إحداثيات جغرافية"
                    }
                    for r in rows
                ]
            except Exception:
                continue
        return []
    except Exception:
        return []
    finally:
        conn.close()


def _work_order_violations(tenant_id: str) -> List[Dict]:
    """أوامر عمل غير مرتبطة بأصل"""
    conn = _conn()
    try:
        cur = conn.cursor()
        for schema_table in [
            "workspace.work_orders",
            "assets_core.work_orders",
        ]:
            try:
                cur.execute(f"""
                    SELECT id, title, status, priority
                    FROM {schema_table}
                    WHERE tenant_id = %s
                      AND (asset_id IS NULL)
                      AND status NOT IN ('cancelled', 'closed')
                    ORDER BY id
                    LIMIT 200
                """, (tenant_id,))
                rows = cur.fetchall()
                return [
                    {
                        "entity_type": "work_order",
                        "entity_id": r["id"],
                        "entity_name": r.get("title") or f"أمر عمل {r['id']}",
                        "violation": "missing_asset_link",
                        "severity": "warning",
                        "detail": "أمر العمل غير مرتبط بأصل — لا يمكن عرضه على الخريطة"
                    }
                    for r in rows
                ]
            except Exception:
                continue
        return []
    except Exception:
        return []
    finally:
        conn.close()


def _employee_violations(tenant_id: str) -> List[Dict]:
    """موظفون بلا موقع وغير مُعيَّنين صراحةً"""
    conn = _conn()
    try:
        cur = conn.cursor()
        for schema_table in [
            "hr_core.employees",
            "workspace.employees",
        ]:
            try:
                cur.execute(f"""
                    SELECT id,
                           COALESCE(full_name, name, first_name || ' ' || last_name, 'موظف ' || id::text) AS name
                    FROM {schema_table}
                    WHERE tenant_id = %s
                      AND (latitude IS NULL OR longitude IS NULL)
                      AND (explicitly_unassigned IS NULL OR explicitly_unassigned = FALSE)
                      AND is_active = TRUE
                    ORDER BY id
                    LIMIT 200
                """, (tenant_id,))
                rows = cur.fetchall()
                return [
                    {
                        "entity_type": "employee",
                        "entity_id": r["id"],
                        "entity_name": r["name"],
                        "violation": "missing_location",
                        "severity": "warning",
                        "detail": "الموظف لا يملك موقعاً جغرافياً ولم يُعيَّن صراحةً كـ 'غير منتشر'"
                    }
                    for r in rows
                ]
            except Exception:
                continue
        return []
    except Exception:
        return []
    finally:
        conn.close()


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/violations")
def get_violations(
    tenant_id: str = Query(..., description="معرّف المستأجر"),
    entity_types: Optional[str] = Query(None, description="أنواع الكيانات: project,asset,work_order,employee"),
):
    """
    جلب كل انتهاكات ربط ERP-GIS للمستأجر.
    يُرجع قائمة من الكيانات التي تفتقر لبيانات مكانية كافية.
    """
    types = set((entity_types or "project,asset,work_order,employee").split(","))
    violations: List[Dict] = []

    if "project" in types:
        violations.extend(_project_violations(tenant_id))
    if "asset" in types:
        violations.extend(_asset_violations(tenant_id))
    if "work_order" in types:
        violations.extend(_work_order_violations(tenant_id))
    if "employee" in types:
        violations.extend(_employee_violations(tenant_id))

    errors   = sum(1 for v in violations if v["severity"] == "error")
    warnings = sum(1 for v in violations if v["severity"] == "warning")

    return {
        "tenant_id": tenant_id,
        "total_violations": len(violations),
        "errors": errors,
        "warnings": warnings,
        "violations": violations,
    }


@router.get("/summary")
def get_binding_summary(
    tenant_id: str = Query(..., description="معرّف المستأجر"),
):
    """
    ملخص مستوى الامتثال المكاني للمستأجر.
    """
    conn = _conn()
    try:
        cur = conn.cursor()

        # Count projects
        project_total = 0
        project_ok = 0
        try:
            cur.execute("SELECT COUNT(*) AS n FROM workspace.projects WHERE tenant_id = %s", (tenant_id,))
            project_total = cur.fetchone()["n"]
            cur.execute("""
                SELECT COUNT(*) AS n FROM workspace.projects
                WHERE tenant_id = %s AND (latitude IS NOT NULL OR geometry IS NOT NULL)
            """, (tenant_id,))
            project_ok = cur.fetchone()["n"]
        except Exception:
            pass

        # Count assets
        asset_total = 0
        asset_ok = 0
        for tbl in ["workspace.assets", "assets_core.assets"]:
            try:
                cur.execute(f"SELECT COUNT(*) AS n FROM {tbl} WHERE tenant_id = %s", (tenant_id,))
                asset_total = cur.fetchone()["n"]
                cur.execute(f"SELECT COUNT(*) AS n FROM {tbl} WHERE tenant_id = %s AND latitude IS NOT NULL", (tenant_id,))
                asset_ok = cur.fetchone()["n"]
                break
            except Exception:
                continue

        total  = project_total + asset_total
        ok     = project_ok + asset_ok
        pct    = round((ok / total) * 100, 1) if total > 0 else 100.0

        return {
            "tenant_id": tenant_id,
            "compliance_pct": pct,
            "projects": {"total": project_total, "with_geometry": project_ok},
            "assets":   {"total": asset_total,   "with_coordinates": asset_ok},
        }
    finally:
        conn.close()


@router.get("/validate/{entity_type}/{entity_id}")
def validate_entity(
    entity_type: str,
    entity_id: str,
    tenant_id: str = Query(..., description="معرّف المستأجر"),
):
    """
    تحقق من كيان واحد: هل يستوفي متطلبات البيانات المكانية؟
    entity_type: project | asset | work_order | employee
    """
    if entity_type not in ("project", "asset", "work_order", "employee"):
        raise HTTPException(status_code=400, detail="entity_type غير مدعوم")

    conn = _conn()
    try:
        cur = conn.cursor()

        if entity_type == "project":
            cur.execute("""
                SELECT id, name, latitude, longitude,
                       (geometry IS NOT NULL) AS has_geom
                FROM workspace.projects
                WHERE id = %s AND tenant_id = %s
            """, (entity_id, tenant_id))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="المشروع غير موجود")
            valid = (row["latitude"] is not None and row["longitude"] is not None) or row["has_geom"]
            return {
                "entity_type": "project",
                "entity_id": entity_id,
                "name": row["name"],
                "valid": valid,
                "has_coordinates": row["latitude"] is not None,
                "has_geometry": row["has_geom"],
                "violation": None if valid else "missing_geometry",
            }

        elif entity_type == "asset":
            result = None
            for tbl in ["workspace.assets", "assets_core.assets"]:
                try:
                    cur.execute(f"""
                        SELECT id, name, latitude, longitude, asset_type
                        FROM {tbl}
                        WHERE id = %s AND tenant_id = %s
                    """, (entity_id, tenant_id))
                    result = cur.fetchone()
                    if result:
                        break
                except Exception:
                    continue

            if not result:
                raise HTTPException(status_code=404, detail="الأصل غير موجود")
            valid = result["latitude"] is not None and result["longitude"] is not None
            return {
                "entity_type": "asset",
                "entity_id": entity_id,
                "name": result.get("name"),
                "valid": valid,
                "has_coordinates": valid,
                "violation": None if valid else "missing_coordinates",
            }

        elif entity_type == "work_order":
            result = None
            for tbl in ["workspace.work_orders", "assets_core.work_orders"]:
                try:
                    cur.execute(f"""
                        SELECT id, title, asset_id, status
                        FROM {tbl}
                        WHERE id = %s AND tenant_id = %s
                    """, (entity_id, tenant_id))
                    result = cur.fetchone()
                    if result:
                        break
                except Exception:
                    continue
            if not result:
                raise HTTPException(status_code=404, detail="أمر العمل غير موجود")
            valid = result["asset_id"] is not None
            return {
                "entity_type": "work_order",
                "entity_id": entity_id,
                "name": result.get("title"),
                "valid": valid,
                "has_asset_link": valid,
                "violation": None if valid else "missing_asset_link",
            }

        elif entity_type == "employee":
            result = None
            for tbl in ["hr_core.employees", "workspace.employees"]:
                try:
                    cur.execute(f"""
                        SELECT id,
                               COALESCE(full_name, name, 'موظف ' || id::text) AS name,
                               latitude, longitude, explicitly_unassigned
                        FROM {tbl}
                        WHERE id = %s AND tenant_id = %s
                    """, (entity_id, tenant_id))
                    result = cur.fetchone()
                    if result:
                        break
                except Exception:
                    continue
            if not result:
                raise HTTPException(status_code=404, detail="الموظف غير موجود")
            has_loc = result["latitude"] is not None
            is_unassigned = result.get("explicitly_unassigned") is True
            valid = has_loc or is_unassigned
            return {
                "entity_type": "employee",
                "entity_id": entity_id,
                "name": result["name"],
                "valid": valid,
                "has_location": has_loc,
                "explicitly_unassigned": is_unassigned,
                "violation": None if valid else "missing_location",
            }

    finally:
        conn.close()
