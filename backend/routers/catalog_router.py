"""
catalog_router.py
=================
Department Catalog & Tenant Activation Layer — Phase Inst-002

Endpoints:
  GET  /api/v1/catalog/departments?entity_type=municipality_ly
       Returns platform catalog filtered by entity_type with applicability flags.

  POST /api/v1/catalog/tenant/activations/batch
       Batch-activate departments for a tenant.
       entity_type resolved via tenants.registry_entity_id → institution_registry.

  GET  /api/v1/catalog/tenant/{tenant_id}/activated-departments
       Returns activated departments with full catalog metadata + applicability flags.

Auth: STAFF_API_KEY header (X-Staff-API-Key)
"""

import logging
import os
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query, status
from pydantic import BaseModel, Field
from db_pool import get_pool as _get_pool

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/catalog", tags=["Department Catalog"])

_STAFF_KEY = os.getenv("STAFF_API_KEY", "")


# ─── Auth helper ──────────────────────────────────────────────

def _require_staff(x_staff_api_key: Optional[str]):
    if not _STAFF_KEY or x_staff_api_key != _STAFF_KEY:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid staff key")


# ─── Pool helper ──────────────────────────────────────────────

def _pool():
    pool = _get_pool()
    if pool is None:
        raise HTTPException(status_code=503, detail="Database pool not ready")
    return pool


# ═══════════════════════════════════════════════════════════════
# MODELS
# ═══════════════════════════════════════════════════════════════

class DepartmentCatalogEntry(BaseModel):
    catalog_id: int
    department_code: str
    name_ar: str
    name_en: Optional[str]
    category: str
    ui_icon: str
    ui_color: str
    frontend_route: Optional[str]
    description_ar: Optional[str]
    display_order: int
    # Applicability flags — None when no entity_type filter applied
    is_mandatory: Optional[bool]
    is_recommended: Optional[bool]


class BatchActivationRequest(BaseModel):
    tenant_id: UUID
    catalog_codes: List[str] = Field(..., min_items=1, max_items=100)
    activated_by: str = Field(..., min_length=1, max_length=100)
    custom_names_ar: Optional[dict] = Field(
        default=None,
        description="Optional map {department_code: custom_name_ar} to override catalog name",
    )


class BatchActivationResult(BaseModel):
    activated: List[str]
    already_existed: List[str]
    not_found_codes: List[str]
    total_active: int


class ActivatedDepartment(BaseModel):
    activation_id: int
    catalog_id: int
    department_code: str
    name_ar: str
    name_en: Optional[str]
    category: str
    ui_icon: str
    ui_color: str
    frontend_route: Optional[str]
    is_mandatory: Optional[bool]
    status: str
    manager_user_id: Optional[str]
    custom_name_ar: Optional[str]
    activated_by: str
    display_order: int


class ActivatedDepartmentsResponse(BaseModel):
    tenant_id: str
    entity_type: Optional[str]
    registry_entity_id: Optional[str]
    total: int
    departments: List[ActivatedDepartment]


# ═══════════════════════════════════════════════════════════════
# ENDPOINT 1 — GET /departments
# ═══════════════════════════════════════════════════════════════

@router.get(
    "/departments",
    response_model=List[DepartmentCatalogEntry],
    summary="Get department catalog filtered by entity_type",
)
async def get_department_catalog(
    entity_type: Optional[str] = Query(
        default=None,
        description=(
            "Filter by institution entity_type. "
            "E.g.: municipality_ly, ministry, public_company, oil_company, "
            "national_authority, national_agency, governorate, other_gov"
        ),
    ),
    mandatory_only: bool = Query(
        default=False,
        description="When entity_type given: return only mandatory departments",
    ),
    x_staff_api_key: Optional[str] = Header(default=None),
):
    _require_staff(x_staff_api_key)

    pool = _pool()
    async with pool.acquire() as conn:
        if entity_type:
            rows = await conn.fetch(
                """
                SELECT c.catalog_id, c.department_code,
                       c.name_ar, c.name_en, c.category,
                       c.ui_icon, c.ui_color, c.frontend_route,
                       c.description_ar, c.display_order,
                       a.is_mandatory, a.is_recommended
                  FROM platform_department_catalog c
                  JOIN catalog_applicability a
                       ON a.catalog_id = c.catalog_id
                       AND a.entity_type = $1
                 WHERE c.is_active = TRUE
                   AND ($2 = FALSE OR a.is_mandatory = TRUE)
                 ORDER BY a.display_order, c.display_order
                """,
                entity_type, mandatory_only,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT c.catalog_id, c.department_code,
                       c.name_ar, c.name_en, c.category,
                       c.ui_icon, c.ui_color, c.frontend_route,
                       c.description_ar, c.display_order,
                       NULL::boolean AS is_mandatory,
                       NULL::boolean AS is_recommended
                  FROM platform_department_catalog c
                 WHERE c.is_active = TRUE
                 ORDER BY c.display_order, c.department_code
                """
            )

    return [DepartmentCatalogEntry(**dict(r)) for r in rows]


# ═══════════════════════════════════════════════════════════════
# ENDPOINT 2 — POST /tenant/activations/batch
# ═══════════════════════════════════════════════════════════════

@router.post(
    "/tenant/activations/batch",
    response_model=BatchActivationResult,
    status_code=status.HTTP_201_CREATED,
    summary="Batch-activate departments for a tenant",
)
async def batch_activate_departments(
    body: BatchActivationRequest,
    x_staff_api_key: Optional[str] = Header(default=None),
):
    _require_staff(x_staff_api_key)

    pool = _pool()
    async with pool.acquire() as conn:
        # Validate tenant exists
        tenant_row = await conn.fetchrow(
            "SELECT tenant_id FROM tenants WHERE tenant_id=$1",
            str(body.tenant_id),
        )
        if not tenant_row:
            raise HTTPException(status_code=404, detail=f"Tenant {body.tenant_id} not found")

        activated = []
        already_existed = []
        not_found_codes = []

        for code in body.catalog_codes:
            # Resolve catalog_id
            cid = await conn.fetchval(
                "SELECT catalog_id FROM platform_department_catalog WHERE department_code=$1 AND is_active=TRUE",
                code,
            )
            if cid is None:
                not_found_codes.append(code)
                continue

            custom_name = (body.custom_names_ar or {}).get(code)

            # Upsert: existing record is not overwritten (idempotent)
            result = await conn.fetchrow(
                """
                INSERT INTO tenant_department_activations
                    (tenant_id, catalog_id, activated_by, status, custom_name_ar)
                VALUES ($1, $2, $3, 'pending_manager', $4)
                ON CONFLICT (tenant_id, catalog_id) DO NOTHING
                RETURNING activation_id
                """,
                str(body.tenant_id), cid, body.activated_by, custom_name,
            )
            if result:
                activated.append(code)
            else:
                already_existed.append(code)

        total_active = await conn.fetchval(
            "SELECT COUNT(*) FROM tenant_department_activations WHERE tenant_id=$1",
            str(body.tenant_id),
        )

    log.info(
        "batch_activate tenant=%s new=%d existing=%d not_found=%d",
        body.tenant_id, len(activated), len(already_existed), len(not_found_codes),
    )
    return BatchActivationResult(
        activated=activated,
        already_existed=already_existed,
        not_found_codes=not_found_codes,
        total_active=total_active,
    )


# ═══════════════════════════════════════════════════════════════
# ENDPOINT 3 — GET /tenant/{tenant_id}/activated-departments
# ═══════════════════════════════════════════════════════════════

@router.get(
    "/tenant/{tenant_id}/activated-departments",
    response_model=ActivatedDepartmentsResponse,
    summary="Get all activated departments for a tenant (with full metadata)",
)
async def get_tenant_activated_departments(
    tenant_id: UUID,
    status_filter: Optional[str] = Query(
        default=None,
        description="Filter by activation status: pending_manager | active | suspended",
    ),
    x_staff_api_key: Optional[str] = Header(default=None),
):
    _require_staff(x_staff_api_key)

    pool = _pool()
    async with pool.acquire() as conn:
        # Resolve entity_type:
        #   1. via tenants.registry_entity_id → institution_registry.entity_type (preferred)
        #   2. fallback: tenants.organization_type (legacy, may be NULL)
        tenant_meta = await conn.fetchrow(
            """
            SELECT t.tenant_id,
                   t.registry_entity_id,
                   r.entity_type       AS registry_entity_type,
                   t.organization_type AS legacy_org_type
              FROM tenants t
              LEFT JOIN institution_registry r
                   ON r.registry_id = t.registry_entity_id
             WHERE t.tenant_id = $1
            """,
            str(tenant_id),
        )
        if not tenant_meta:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")

        entity_type = (
            tenant_meta["registry_entity_type"]
            or tenant_meta["legacy_org_type"]
        )
        registry_entity_id = (
            str(tenant_meta["registry_entity_id"])
            if tenant_meta["registry_entity_id"]
            else None
        )

        # Build query — LEFT JOIN applicability with resolved entity_type
        if status_filter:
            rows = await conn.fetch(
                """
                SELECT act.activation_id, act.catalog_id,
                       c.department_code, c.name_ar, c.name_en,
                       c.category, c.ui_icon, c.ui_color, c.frontend_route,
                       c.display_order,
                       a.is_mandatory,
                       act.status, act.manager_user_id,
                       act.custom_name_ar, act.activated_by
                  FROM tenant_department_activations act
                  JOIN platform_department_catalog c ON c.catalog_id = act.catalog_id
                  LEFT JOIN catalog_applicability a
                       ON a.catalog_id = c.catalog_id AND a.entity_type = $2
                 WHERE act.tenant_id = $1
                   AND act.status    = $3
                 ORDER BY COALESCE(a.display_order, c.display_order, 99)
                """,
                str(tenant_id), entity_type, status_filter,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT act.activation_id, act.catalog_id,
                       c.department_code, c.name_ar, c.name_en,
                       c.category, c.ui_icon, c.ui_color, c.frontend_route,
                       c.display_order,
                       a.is_mandatory,
                       act.status, act.manager_user_id,
                       act.custom_name_ar, act.activated_by
                  FROM tenant_department_activations act
                  JOIN platform_department_catalog c ON c.catalog_id = act.catalog_id
                  LEFT JOIN catalog_applicability a
                       ON a.catalog_id = c.catalog_id AND a.entity_type = $2
                 WHERE act.tenant_id = $1
                 ORDER BY COALESCE(a.display_order, c.display_order, 99)
                """,
                str(tenant_id), entity_type,
            )

    departments = [ActivatedDepartment(**dict(r)) for r in rows]
    return ActivatedDepartmentsResponse(
        tenant_id=str(tenant_id),
        entity_type=entity_type,
        registry_entity_id=registry_entity_id,
        total=len(departments),
        departments=departments,
    )
