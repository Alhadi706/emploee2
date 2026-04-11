"""
smart_area_api.py — Phase S12
==============================
CRUD for SmartAreas: saved drawn polygons/bboxes that users can name,
store, reopen, compare, and run simulations against.

Storage: JSON file (simple, no migration needed, schema-free).

Endpoints:
  POST   /api/v1/satellite/smart-areas          → create / upsert
  GET    /api/v1/satellite/smart-areas          → list all for tenant
  GET    /api/v1/satellite/smart-areas/{area_id} → single area
  DELETE /api/v1/satellite/smart-areas/{area_id} → delete
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

# ─── Storage ──────────────────────────────────────────────────────────────────

STORAGE_DIR = Path(os.getenv("SMART_AREA_DIR", "/tmp/smart_areas"))
STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def _tenant_file(tenant: str) -> Path:
    safe = "".join(c for c in tenant if c.isalnum() or c in "_-")
    return STORAGE_DIR / f"{safe}.json"


def _load(tenant: str) -> Dict[str, Any]:
    p = _tenant_file(tenant)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(tenant: str, data: Dict[str, Any]) -> None:
    p = _tenant_file(tenant)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _get_tenant(request: Request) -> str:
    return (
        request.headers.get("X-Tenant-Code")
        or request.headers.get("X-Tenant-ID")
        or "default"
    )


# ─── Schemas ──────────────────────────────────────────────────────────────────

class SmartAreaCreateRequest(BaseModel):
    name:               Optional[str]   = None
    bbox:               Optional[List[float]] = None   # [min_lon, min_lat, max_lon, max_lat]
    polygon:            Optional[List[List[float]]] = None
    linked_project_id:  Optional[str]   = None
    notes:              Optional[str]   = None


# ─── Router ───────────────────────────────────────────────────────────────────

smart_area_router = APIRouter(tags=["Smart Areas S12"])


@smart_area_router.post("/api/v1/satellite/smart-areas")
async def create_smart_area(req: SmartAreaCreateRequest, request: Request):
    if not req.bbox and not req.polygon:
        raise HTTPException(status_code=422, detail="bbox أو polygon مطلوب")

    tenant = _get_tenant(request)
    data   = _load(tenant)

    area_id = str(uuid.uuid4())
    area = {
        "id":               area_id,
        "name":             req.name or f"منطقة {len(data) + 1}",
        "bbox":             req.bbox,
        "polygon":          req.polygon,
        "linked_project_id": req.linked_project_id,
        "notes":            req.notes,
        "created_at":       datetime.now(timezone.utc).isoformat(),
        "simulations":      [],
    }
    data[area_id] = area
    _save(tenant, data)

    return {"area": area, "message": "تم حفظ المنطقة بنجاح"}


@smart_area_router.get("/api/v1/satellite/smart-areas")
async def list_smart_areas(request: Request):
    tenant = _get_tenant(request)
    data   = _load(tenant)
    areas  = sorted(data.values(), key=lambda a: a["created_at"], reverse=True)
    return {"areas": areas, "count": len(areas)}


@smart_area_router.get("/api/v1/satellite/smart-areas/{area_id}")
async def get_smart_area(area_id: str, request: Request):
    tenant = _get_tenant(request)
    data   = _load(tenant)
    area   = data.get(area_id)
    if not area:
        raise HTTPException(status_code=404, detail="المنطقة غير موجودة")
    return {"area": area}


@smart_area_router.delete("/api/v1/satellite/smart-areas/{area_id}")
async def delete_smart_area(area_id: str, request: Request):
    tenant = _get_tenant(request)
    data   = _load(tenant)
    if area_id not in data:
        raise HTTPException(status_code=404, detail="المنطقة غير موجودة")
    del data[area_id]
    _save(tenant, data)
    return {"message": "تم حذف المنطقة"}
