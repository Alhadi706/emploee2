"""
gis.decision_routes — Phase S0 placeholder
===========================================
GIS decision engine routes. Not yet implemented.
Referenced in router_loader.py as "GIS Decision Routes".
"""

from fastapi import APIRouter

router = APIRouter(
    prefix="/api/v1/gis/decision",
    tags=["GIS Decision (placeholder)"],
)


@router.get("/status")
async def decision_status():
    return {"status": "placeholder", "note": "GIS decision routes — Phase S1"}
