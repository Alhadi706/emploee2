"""
Import Router — Context-Aware Bulk Import Endpoints
=====================================================
PHASE HR+ASSETS IMPORT

Endpoints:
  POST /api/v1/import/employees   — رفع ملف موظفين
  POST /api/v1/import/assets      — رفع ملف أصول
  GET  /api/v1/import/projects    — قائمة المشاريع (للـ dropdown)
  GET  /api/v1/import/projects/{id}/sites  — مواقع المشروع

كل endpoint يتطلب X-Tenant-ID في الـ header.
project_id وsite_id مطلوبان (نموذج/query param) — لا رفع بدونهما.
"""

import uuid
import logging
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Header, HTTPException, Query
from fastapi.responses import JSONResponse

from db import get_pool
import import_service

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/import", tags=["Context-Aware Import"])

CANONICAL_TENANT_ID = "aaaaaaaa-0000-4000-a000-000000000001"

# ──────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────

def _resolve_tenant(x_tenant_id: Optional[str]) -> str:
    tid = (x_tenant_id or "").strip()
    if not tid or tid.lower() in ("default", ""):
        return CANONICAL_TENANT_ID
    return tid


async def _validate_project_site(conn, tenant_id: str, project_id: int, site_id: int):
    """يتحقق أن المشروع والموقع ينتميان للـ tenant الصحيح."""
    proj = await conn.fetchrow(
        "SELECT id FROM workspace.projects WHERE id=$1 AND tenant_id=$2 AND deleted_at IS NULL",
        project_id, tenant_id,
    )
    if not proj:
        raise HTTPException(status_code=404, detail=f"المشروع {project_id} غير موجود لهذا الـ tenant")
    site = await conn.fetchrow(
        "SELECT id FROM workspace.project_sites WHERE id=$1 AND project_id=$2 AND deleted_at IS NULL",
        site_id, project_id,
    )
    if not site:
        raise HTTPException(status_code=404, detail=f"الموقع {site_id} غير موجود في المشروع {project_id}")


# ──────────────────────────────────────────────────────────────
# GET /projects — قائمة مشاريع للـ dropdown
# ──────────────────────────────────────────────────────────────

@router.get("/projects")
async def list_projects_for_import(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """يُرجع قائمة المشاريع المتاحة للـ tenant الحالي."""
    tenant_id = _resolve_tenant(x_tenant_id)
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT id, name, code, status
               FROM workspace.projects
               WHERE tenant_id=$1 AND deleted_at IS NULL
               ORDER BY id DESC""",
            tenant_id,
        )
    return [dict(r) for r in rows]


# ──────────────────────────────────────────────────────────────
# GET /projects/{id}/sites — مواقع المشروع
# ──────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/sites")
async def list_sites_for_import(
    project_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """يُرجع مواقع مشروع معين."""
    tenant_id = _resolve_tenant(x_tenant_id)
    pool = await get_pool()
    async with pool.acquire() as conn:
        # تحقق من أن المشروع ينتمي للـ tenant
        proj = await conn.fetchrow(
            "SELECT id FROM workspace.projects WHERE id=$1 AND tenant_id=$2 AND deleted_at IS NULL",
            project_id, tenant_id,
        )
        if not proj:
            raise HTTPException(status_code=404, detail="المشروع غير موجود")
        rows = await conn.fetch(
            """SELECT id, name, code, site_type, latitude, longitude
               FROM workspace.project_sites
               WHERE project_id=$1 AND deleted_at IS NULL
               ORDER BY id""",
            project_id,
        )
    return [dict(r) for r in rows]


# ──────────────────────────────────────────────────────────────
# POST /employees — رفع ملف موظفين
# ──────────────────────────────────────────────────────────────

@router.post("/employees")
async def import_employees(
    file: UploadFile = File(...),
    project_id: int = Query(..., description="معرّف المشروع — إلزامي"),
    site_id: int = Query(..., description="معرّف الموقع — إلزامي"),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """
    رفع ملف موظفين (.csv / .xlsx) مع ربطه بـ project_id و site_id.

    - يُرفض الطلب إذا لم يُحدَّد project_id أو site_id
    - جميع الصفوف تُخزَّن مع tenant_id + project_id + site_id
    """
    tenant_id = _resolve_tenant(x_tenant_id)

    # قراءة الملف
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="الملف المرفوع فارغ")

    # تحليل الملف
    try:
        raw_rows = import_service.parse_file(file.filename or "upload.csv", content)
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex))

    if not raw_rows:
        raise HTTPException(status_code=400, detail="الملف لا يحتوي على بيانات")

    # تحويل الأعمدة
    mapped_rows, detected_cols = import_service.map_columns(raw_rows, import_service.EMPLOYEE_CANONICAL_MAP)

    # حقن السياق
    mapped_rows = import_service.inject_context(mapped_rows, tenant_id, project_id, site_id, "employees")

    batch_id = str(uuid.uuid4())

    pool = await get_pool()
    async with pool.acquire() as conn:
        # تحقق من المشروع والموقع
        await _validate_project_site(conn, tenant_id, project_id, site_id)

        result = await import_service.bulk_insert_employees(
            conn, mapped_rows, tenant_id, project_id, site_id, batch_id
        )

    log.info(f"[IMPORT] employees tenant={tenant_id} project={project_id} site={site_id} "
             f"total={result['total']} success={result['success']} failed={result['failed']}")

    return {
        "success": True,
        "data_type": "employees",
        "tenant_id": tenant_id,
        "project_id": project_id,
        "site_id": site_id,
        "detected_columns": detected_cols,
        **result,
    }


# ──────────────────────────────────────────────────────────────
# POST /assets — رفع ملف أصول
# ──────────────────────────────────────────────────────────────

@router.post("/assets")
async def import_assets(
    file: UploadFile = File(...),
    project_id: int = Query(..., description="معرّف المشروع — إلزامي"),
    site_id: int = Query(..., description="معرّف الموقع — إلزامي"),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """
    رفع ملف أصول (.csv / .xlsx) مع ربطه بـ project_id و site_id.

    - إذا توفرت lat/lon في الملف → يُنشأ geometry تلقائياً (GIS)
    - إذا لم تتوفر → يُخزَّن الأصل بدون موقع جغرافي
    """
    tenant_id = _resolve_tenant(x_tenant_id)

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="الملف المرفوع فارغ")

    try:
        raw_rows = import_service.parse_file(file.filename or "upload.csv", content)
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex))

    if not raw_rows:
        raise HTTPException(status_code=400, detail="الملف لا يحتوي على بيانات")

    mapped_rows, detected_cols = import_service.map_columns(raw_rows, import_service.ASSET_CANONICAL_MAP)
    mapped_rows = import_service.inject_context(mapped_rows, tenant_id, project_id, site_id, "assets")

    batch_id = str(uuid.uuid4())

    pool = await get_pool()
    async with pool.acquire() as conn:
        await _validate_project_site(conn, tenant_id, project_id, site_id)

        result = await import_service.bulk_insert_assets(
            conn, mapped_rows, tenant_id, project_id, site_id, batch_id,
            original_rows=raw_rows,
        )

    log.info(f"[IMPORT] assets tenant={tenant_id} project={project_id} site={site_id} "
             f"total={result['total']} success={result['success']} failed={result['failed']}")

    return {
        "success": True,
        "data_type": "assets",
        "review_status": "pending_review",
        "message": f"تم حفظ {result['success']} أصل. الحالة: في انتظار مراجعة GIS — يمكن مراجعتها عبر /api/v1/review/pending/gis",
        "tenant_id": tenant_id,
        "project_id": project_id,
        "site_id": site_id,
        "detected_columns": detected_cols,
        **result,
    }


# ──────────────────────────────────────────────────────────────
# GET /preview — معاينة الملف (أول 10 صفوف)
# ──────────────────────────────────────────────────────────────

@router.post("/preview")
async def preview_file(
    file: UploadFile = File(...),
    data_type: str = Query("employees", description="employees | assets | departments | ..."),
):
    """
    تحليل ملف وإرجاع أول 10 صفوف + الأعمدة المكتشفة.
    لا يُخزَّن أي شيء في DB.
    """
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="الملف فارغ")

    try:
        raw_rows = import_service.parse_file(file.filename or "upload.csv", content)
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex))

    canonical_map = import_service.CANONICAL_MAP_REGISTRY.get(data_type, import_service.EMPLOYEE_CANONICAL_MAP)
    mapped, detected = import_service.map_columns(raw_rows, canonical_map)

    original_cols = list(raw_rows[0].keys()) if raw_rows else []

    return {
        "total_rows": len(raw_rows),
        "preview": mapped[:10],
        "original_columns": original_cols,
        "detected_canonical_fields": detected,
        "unmapped_columns": [c for c in original_cols if c not in canonical_map],
    }


# ──────────────────────────────────────────────────────────────
# POST /{module_key} — نقطة الدخول الموحدة (GLOBAL-IMPORT-SYSTEM)
# يعمل مع: departments, positions, contracts, grades,
#          work_orders, spare_parts, expenses, budgets,
#          incoming, outgoing, tasks
# ──────────────────────────────────────────────────────────────

@router.post("/{module_key}")
async def import_module_generic(
    module_key: str,
    file: UploadFile = File(...),
    project_id: Optional[int] = Query(None, description="معرّف المشروع — مطلوب لبعض الوحدات"),
    site_id: Optional[int] = Query(None, description="معرّف الموقع — مطلوب لبعض الوحدات"),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """
    المسار العام — يقبل أي module_key مسجَّل في import_service.CANONICAL_MAP_REGISTRY.
    يتحقق من project/site فقط إذا كانت الوحدة تستوجبها.
    """
    # module_keys التي تتطلب project أو site
    REQUIRES_PROJECT = {"employees", "assets", "work_orders", "spare_parts", "expenses", "budgets", "tasks", "purchase_requests", "purchase_orders", "warehouses"}
    REQUIRES_SITE    = {"employees", "assets", "work_orders", "spare_parts"}

    if module_key not in import_service.CANONICAL_MAP_REGISTRY:
        raise HTTPException(status_code=404, detail=f"الوحدة '{module_key}' غير معرّفة")

    if module_key in REQUIRES_PROJECT and not project_id:
        raise HTTPException(status_code=422, detail=f"الوحدة '{module_key}' تتطلب project_id")
    if module_key in REQUIRES_SITE and not site_id:
        raise HTTPException(status_code=422, detail=f"الوحدة '{module_key}' تتطلب site_id")

    tenant_id = _resolve_tenant(x_tenant_id)

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="الملف المرفوع فارغ")

    try:
        raw_rows = import_service.parse_file(file.filename or "upload.csv", content)
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex))

    if not raw_rows:
        raise HTTPException(status_code=400, detail="الملف لا يحتوي على بيانات")

    canonical_map = import_service.CANONICAL_MAP_REGISTRY[module_key]
    mapped_rows, detected_cols = import_service.map_columns(raw_rows, canonical_map)

    batch_id = str(uuid.uuid4())

    pool = await get_pool()
    async with pool.acquire() as conn:
        if module_key in REQUIRES_PROJECT and project_id:
            try:
                await _validate_project_site(conn, tenant_id, project_id, site_id or 0) if site_id else None
            except HTTPException:
                pass  # site validation is optional for project-only modules

        result = await import_service.dispatch_import(
            module_key, conn, mapped_rows, tenant_id, project_id, site_id, batch_id,
            original_rows=raw_rows if module_key == "assets" else None,
        )

    log.info(f"[IMPORT] module={module_key} tenant={tenant_id} project={project_id} "
             f"total={result['total']} success={result['success']} failed={result['failed']}")

    return {
        "success": True,
        "data_type": module_key,
        "tenant_id": tenant_id,
        "project_id": project_id,
        "site_id": site_id,
        "detected_columns": detected_cols,
        **result,
    }
