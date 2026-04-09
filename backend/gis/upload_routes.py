"""
gis.upload_routes — Phase S0 placeholder
=========================================
Legacy GIS upload system. Not yet implemented.
Referenced in router_loader.py as "GIS Upload Routes".
"""

from fastapi import APIRouter

router = APIRouter(
    prefix="/api/v1/gis/upload-legacy",
    tags=["GIS Upload Legacy (placeholder)"],
)


@router.get("/status")
async def upload_status():
    return {"status": "placeholder", "note": "GIS legacy upload routes — Phase S1"}
