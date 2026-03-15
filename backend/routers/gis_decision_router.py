"""
gis_decision_router.py

Phase 8.0: GIS Decision Layer API Router
Geospatial intelligence endpoints returning GeoJSON with analytical attributes

All endpoints return GeoJSON FeatureCollections ready for mapping libraries.
Color coding and styling attributes included for visualization.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any

# Import GIS decision functions
from gis_decision_views import (
    get_asset_map_geojson,
    get_maintenance_heatmap_geojson,
    get_budget_location_distribution_geojson,
    get_project_performance_geojson,
    get_risk_zones_geojson,
    get_location_detail
)

# Import DB and auth utilities
from db import get_pool
from routers.admin_router import get_current_user_from_token

router = APIRouter()


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class AssetMapFilters(BaseModel):
    location_id: Optional[int] = Field(None, description="Filter by location ID")
    asset_type: Optional[str] = Field(None, description="Filter by asset type")
    min_health_score: Optional[int] = Field(None, description="Minimum health score (0-100)")
    max_health_score: Optional[int] = Field(None, description="Maximum health score (0-100)")
    status: Optional[str] = Field(None, description="operational/maintenance/repair_needed")
    risk_level: Optional[str] = Field(None, description="critical/high/medium/low")


class MaintenanceHeatmapFilters(BaseModel):
    location_id: Optional[int] = Field(None, description="Filter by location ID")
    backlog_category: Optional[str] = Field(None, description="critical_overdue/overdue/due_soon")
    priority: Optional[str] = Field(None, description="emergency/urgent/high/normal/low")
    risk_level: Optional[str] = Field(None, description="critical/high/medium/low")
    min_criticality_score: Optional[int] = Field(None, description="Minimum criticality score (0-100)")


class BudgetLocationFilters(BaseModel):
    location_id: Optional[int] = Field(None, description="Filter by location ID")
    budget_year: Optional[int] = Field(None, description="Budget year")
    min_consumption_pct: Optional[float] = Field(None, description="Minimum consumption percentage")


class ProjectPerformanceFilters(BaseModel):
    project_id: Optional[int] = Field(None, description="Filter by project ID")
    project_health: Optional[str] = Field(None, description="critical/warning/healthy/underperforming")


class RiskZoneFilters(BaseModel):
    min_risk_score: Optional[int] = Field(None, description="Minimum risk score (0-100)")


# ============================================================================
# ACCESS CONTROL
# ============================================================================

def require_any_role(user):
    """All authenticated users can access GIS views."""
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


# ============================================================================
# GIS MAP ENDPOINTS (GeoJSON)
# ============================================================================

@router.post("/gis/asset-map")
async def get_asset_map_endpoint(
    filters: AssetMapFilters,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get asset map as GeoJSON FeatureCollection.
    
    Returns assets with:
    - Geographic location (Point geometry)
    - Health score + category
    - Risk level
    - Financial data (acquisition cost, book value, maintenance cost)
    - Maintenance metrics (pending work orders, preventive/corrective counts)
    - Visual styling (marker_color, risk_color, icon)
    
    Usage:
    - Display assets on map colored by health score
    - Filter to show only critical assets
    - Identify maintenance hotspots
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        geojson = await get_asset_map_geojson(pool, filter_dict if filter_dict else None)
        
        return {
            "type": "FeatureCollection",
            "features": geojson.get("features", []),
            "metadata": {
                "feature_count": len(geojson.get("features", [])),
                "data_type": "assets",
                "filters_applied": filter_dict
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate asset map: {str(e)}")


@router.post("/gis/maintenance-heatmap")
async def get_maintenance_heatmap_endpoint(
    filters: MaintenanceHeatmapFilters,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get maintenance work orders as GeoJSON FeatureCollection (heatmap data).
    
    Returns work orders with:
    - Geographic location (from asset location)
    - Priority + work type
    - Criticality score (0-100)
    - Days overdue
    - Risk level
    - Visual styling (marker_color by priority, heat_intensity 0-1)
    
    Usage:
    - Heatmap visualization of maintenance density
    - Identify overdue maintenance hotspots
    - Prioritize crew dispatch by location
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        geojson = await get_maintenance_heatmap_geojson(pool, filter_dict if filter_dict else None)
        
        return {
            "type": "FeatureCollection",
            "features": geojson.get("features", []),
            "metadata": {
                "feature_count": len(geojson.get("features", [])),
                "data_type": "work_orders",
                "filters_applied": filter_dict
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate maintenance heatmap: {str(e)}")


@router.post("/gis/budget-distribution")
async def get_budget_distribution_endpoint(
    filters: BudgetLocationFilters,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get budget geographic distribution as GeoJSON FeatureCollection.
    
    Returns locations with:
    - Geographic area (Point or Polygon geometry)
    - Aggregated budget data (total budget, consumed, available)
    - Average consumption percentage
    - Visual styling (fill_color by spending health, fill_opacity by budget size)
    
    Usage:
    - Choropleth map of budget consumption by location
    - Identify overspending regions
    - Geographic budget allocation analysis
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        geojson = await get_budget_location_distribution_geojson(pool, filter_dict if filter_dict else None)
        
        return {
            "type": "FeatureCollection",
            "features": geojson.get("features", []),
            "metadata": {
                "feature_count": len(geojson.get("features", [])),
                "data_type": "location_budgets",
                "filters_applied": filter_dict
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate budget distribution: {str(e)}")


@router.post("/gis/project-performance")
async def get_project_performance_map_endpoint(
    filters: ProjectPerformanceFilters,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get project performance as GeoJSON FeatureCollection.
    
    Returns projects with:
    - Project location (Point geometry - primary location)
    - Budget metrics (total, consumed, available, consumption %)
    - Time metrics (elapsed %, days remaining)
    - Asset metrics (count, operational, at risk, avg health)
    - Work order metrics (count, completed, overdue, completion rate)
    - Project health status (critical/warning/healthy/underperforming)
    - Visual styling (marker_color by health, marker_size by budget)
    
    Usage:
    - Project status map
    - Identify troubled projects geographically
    - Resource allocation planning
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        geojson = await get_project_performance_geojson(pool, filter_dict if filter_dict else None)
        
        return {
            "type": "FeatureCollection",
            "features": geojson.get("features", []),
            "metadata": {
                "feature_count": len(geojson.get("features", [])),
                "data_type": "projects",
                "filters_applied": filter_dict
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate project performance map: {str(e)}")


@router.post("/gis/risk-zones")
async def get_risk_zones_endpoint(
    filters: RiskZoneFilters,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get risk zones as GeoJSON FeatureCollection.
    
    Returns locations with:
    - Geographic area (Point or Polygon geometry)
    - Risk score (0-100) based on:
      - Critical assets count
      - High-risk assets count
      - Poor health assets count
      - Critical work orders
      - Overdue work orders
      - Average asset health
    - Risk level (critical/high/medium/low)
    - Asset and maintenance metrics
    - Visual styling (fill_color by risk level, fill_opacity by risk score)
    
    Usage:
    - Risk heatmap visualization
    - Identify areas needing immediate attention
    - Strategic planning for maintenance resources
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        geojson = await get_risk_zones_geojson(pool, filter_dict if filter_dict else None)
        
        return {
            "type": "FeatureCollection",
            "features": geojson.get("features", []),
            "metadata": {
                "feature_count": len(geojson.get("features", [])),
                "data_type": "risk_zones",
                "filters_applied": filter_dict
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate risk zones: {str(e)}")


# ============================================================================
# LOCATION DETAIL ENDPOINT
# ============================================================================

@router.get("/gis/location/{location_id}")
async def get_location_detail_endpoint(
    location_id: int,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get comprehensive detail for a specific location.
    
    Returns:
    - Location info (name, type, geometry)
    - All assets at location (with health, maintenance, financial data)
    - All work orders at location (with priority, status, criticality)
    - Budget aggregation for location
    - Risk metrics for location
    
    Usage:
    - Drill-down from map click
    - Location-specific dashboard
    - Detailed site analysis
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        detail = await get_location_detail(pool, location_id)
        
        if not detail:
            raise HTTPException(status_code=404, detail="Location not found")
        
        return detail
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch location detail: {str(e)}")


# ============================================================================
# MAP STYLE LEGEND ENDPOINTS
# ============================================================================

@router.get("/gis/legends/health-score")
async def get_health_score_legend():
    """
    Get legend for health score color coding.
    
    Returns color mappings for visualization libraries.
    """
    return {
        "legend_type": "health_score",
        "ranges": [
            {"min": 80, "max": 100, "color": "#00FF00", "label": "Excellent"},
            {"min": 60, "max": 79, "color": "#90EE90", "label": "Good"},
            {"min": 40, "max": 59, "color": "#FFD700", "label": "Fair"},
            {"min": 20, "max": 39, "color": "#FFA500", "label": "Poor"},
            {"min": 0, "max": 19, "color": "#FF0000", "label": "Critical"}
        ]
    }


@router.get("/gis/legends/risk-level")
async def get_risk_level_legend():
    """
    Get legend for risk level color coding.
    """
    return {
        "legend_type": "risk_level",
        "categories": [
            {"value": "critical", "color": "#FF0000", "label": "Critical Risk"},
            {"value": "high", "color": "#FF6B00", "label": "High Risk"},
            {"value": "medium", "color": "#FFD700", "label": "Medium Risk"},
            {"value": "low", "color": "#90EE90", "label": "Low Risk"}
        ]
    }


@router.get("/gis/legends/priority")
async def get_priority_legend():
    """
    Get legend for work order priority color coding.
    """
    return {
        "legend_type": "priority",
        "categories": [
            {"value": "emergency", "color": "#8B0000", "label": "Emergency"},
            {"value": "urgent", "color": "#FF0000", "label": "Urgent"},
            {"value": "high", "color": "#FFA500", "label": "High"},
            {"value": "normal", "color": "#FFD700", "label": "Normal"},
            {"value": "low", "color": "#90EE90", "label": "Low"}
        ]
    }


@router.get("/gis/legends/spending-health")
async def get_spending_health_legend():
    """
    Get legend for budget spending health color coding.
    """
    return {
        "legend_type": "spending_health",
        "categories": [
            {"value": "overspending", "color": "#FF0000", "label": "Overspending (>20% ahead)"},
            {"value": "warning", "color": "#FFA500", "label": "Warning (>10% ahead)"},
            {"value": "on_track", "color": "#00FF00", "label": "On Track"},
            {"value": "underutilized", "color": "#ADD8E6", "label": "Underutilized (<20% used)"}
        ]
    }


# ============================================================================
# LAYER CONFIGURATION ENDPOINT
# ============================================================================

@router.get("/gis/layers/config")
async def get_gis_layers_config():
    """
    Get GIS layer configuration for frontend map initialization.
    
    Returns layer definitions with:
    - Layer ID
    - Layer name
    - Data source endpoint
    - Default visibility
    - Styling rules
    - Interactive features
    
    Usage:
    - Frontend map initialization
    - Layer control panel configuration
    - Default map state
    """
    return {
        "layers": [
            {
                "id": "asset_map",
                "name": "Assets",
                "type": "point",
                "source": "/gis/asset-map",
                "default_visible": True,
                "styling": {
                    "color_property": "marker_color",
                    "size": 10,
                    "icon_property": "icon"
                },
                "popup_template": {
                    "title": "{asset_name}",
                    "fields": [
                        {"label": "Asset Code", "property": "asset_code"},
                        {"label": "Type", "property": "asset_type"},
                        {"label": "Health Score", "property": "health_score"},
                        {"label": "Status", "property": "status"},
                        {"label": "Pending Work Orders", "property": "pending_work_orders"}
                    ]
                },
                "filters": ["location_id", "asset_type", "min_health_score", "risk_level"]
            },
            {
                "id": "maintenance_heatmap",
                "name": "Maintenance Backlog",
                "type": "heatmap",
                "source": "/gis/maintenance-heatmap",
                "default_visible": False,
                "styling": {
                    "color_property": "marker_color",
                    "intensity_property": "heat_intensity",
                    "radius": 20
                },
                "popup_template": {
                    "title": "{work_order_code}",
                    "fields": [
                        {"label": "Asset", "property": "asset_name"},
                        {"label": "Priority", "property": "priority"},
                        {"label": "Status", "property": "status"},
                        {"label": "Days Overdue", "property": "days_overdue"},
                        {"label": "Criticality Score", "property": "criticality_score"}
                    ]
                },
                "filters": ["location_id", "priority", "backlog_category", "risk_level"]
            },
            {
                "id": "budget_distribution",
                "name": "Budget Distribution",
                "type": "polygon",
                "source": "/gis/budget-distribution",
                "default_visible": False,
                "styling": {
                    "fill_color_property": "fill_color",
                    "fill_opacity_property": "fill_opacity",
                    "stroke_color_property": "stroke_color",
                    "stroke_width": 2
                },
                "popup_template": {
                    "title": "{location_name}",
                    "fields": [
                        {"label": "Budget Count", "property": "budget_count"},
                        {"label": "Total Budget", "property": "total_budget", "format": "currency"},
                        {"label": "Consumed", "property": "total_consumed", "format": "currency"},
                        {"label": "Consumption %", "property": "avg_consumption_pct", "format": "percentage"}
                    ]
                },
                "filters": ["location_id", "budget_year", "min_consumption_pct"]
            },
            {
                "id": "project_performance",
                "name": "Project Performance",
                "type": "point",
                "source": "/gis/project-performance",
                "default_visible": False,
                "styling": {
                    "color_property": "marker_color",
                    "size_property": "marker_size",
                    "icon": "map-pin"
                },
                "popup_template": {
                    "title": "Project {project_id}",
                    "fields": [
                        {"label": "Location", "property": "location_name"},
                        {"label": "Total Budget", "property": "total_budget", "format": "currency"},
                        {"label": "Consumption %", "property": "avg_consumption_pct", "format": "percentage"},
                        {"label": "Asset Count", "property": "asset_count"},
                        {"label": "Work Order Count", "property": "work_order_count"},
                        {"label": "Health", "property": "project_health"}
                    ]
                },
                "filters": ["project_id", "project_health"]
            },
            {
                "id": "risk_zones",
                "name": "Risk Zones",
                "type": "polygon",
                "source": "/gis/risk-zones",
                "default_visible": True,
                "styling": {
                    "fill_color_property": "fill_color",
                    "fill_opacity_property": "fill_opacity",
                    "stroke_color": "#000000",
                    "stroke_width": 2
                },
                "popup_template": {
                    "title": "{location_name}",
                    "fields": [
                        {"label": "Risk Score", "property": "risk_score"},
                        {"label": "Risk Level", "property": "risk_level"},
                        {"label": "Total Assets", "property": "total_assets"},
                        {"label": "Critical Assets", "property": "critical_assets"},
                        {"label": "Critical Work Orders", "property": "critical_work_orders"},
                        {"label": "Overdue Orders", "property": "overdue_orders"}
                    ]
                },
                "filters": ["min_risk_score"]
            }
        ],
        "default_center": [24.7136, 46.6753],  # Riyadh, Saudi Arabia
        "default_zoom": 10,
        "base_map_style": "mapbox://styles/mapbox/streets-v11"
    }


# ============================================================================
# SPATIAL QUERY ENDPOINTS
# ============================================================================

@router.get("/gis/search/nearby-assets")
async def search_nearby_assets_endpoint(
    longitude: float = Query(..., description="Center longitude"),
    latitude: float = Query(..., description="Center latitude"),
    radius_km: float = Query(5.0, description="Search radius in kilometers"),
    user: dict = Depends(get_current_user_from_token)
):
    """
    Find assets within radius of a point.
    
    Note: Requires PostGIS extension and proper spatial indexes.
    This is a placeholder for future spatial query implementation.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    # TODO: Implement spatial query with PostGIS
    raise HTTPException(
        status_code=501,
        detail="Spatial queries require PostGIS extension (Phase 8.1)"
    )


@router.get("/gis/search/assets-in-polygon")
async def search_assets_in_polygon_endpoint(
    polygon_wkt: str = Query(..., description="Polygon in WKT format"),
    user: dict = Depends(get_current_user_from_token)
):
    """
    Find assets within a polygon boundary.
    
    Note: Requires PostGIS extension and proper spatial indexes.
    This is a placeholder for future spatial query implementation.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    # TODO: Implement spatial query with PostGIS
    raise HTTPException(
        status_code=501,
        detail="Spatial queries require PostGIS extension (Phase 8.1)"
    )
