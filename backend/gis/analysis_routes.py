"""
gis.analysis_routes — Phase S0 placeholder
===========================================
Spatial analysis operations. Not yet implemented.
Referenced in router_loader.py as "GIS Analysis Routes".
"""

from fastapi import APIRouter

router = APIRouter(
    prefix="/api/v1/gis/analysis",
    tags=["GIS Analysis (placeholder)"],
)


@router.get("/status")
async def analysis_status():
    return {"status": "placeholder", "note": "GIS analysis routes — Phase S1"}
