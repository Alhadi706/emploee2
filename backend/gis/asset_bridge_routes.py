"""
gis.asset_bridge_routes — Phase S0 placeholder
===============================================
Spatial-Financial integration bridge. Not yet implemented.
Referenced in router_loader.py as "GIS Asset Bridge".
"""

from fastapi import APIRouter

router = APIRouter(
    prefix="/api/v1/gis/asset-bridge",
    tags=["GIS Asset Bridge (placeholder)"],
)


@router.get("/status")
async def bridge_status():
    return {"status": "placeholder", "note": "GIS asset bridge routes — Phase S1"}
