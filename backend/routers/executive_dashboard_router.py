"""
============================================================================
EXECUTIVE COMMAND DASHBOARD - Phase II/III
============================================================================
Description: Executive-level aggregation and insights from Asset Intelligence
             - System overview with risk metrics
             - Top risk assets identification
             - Risk distribution analytics
             - Geographic risk summary
             - PHASE III: Multi-authority support
Date: March 3, 2026
Phase: II (Executive Dashboard Activation) + III (Multi-Authority Mode)
============================================================================
"""

from fastapi import APIRouter, HTTPException, Query, Header
from fastapi.responses import JSONResponse
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import os
import asyncpg
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [executive_dashboard] - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Router configuration
router = APIRouter(
    prefix="/executive",
    tags=["Executive Dashboard"]
)

# Database configurations
# Main DB (erp_core) - port 5432
MAIN_DB_CONFIG = {
    'host': os.getenv('DATABASE_HOST', 'localhost'),
    'database': 'digital_employees',
    'user': os.getenv('DATABASE_USER', 'admin'),
    'password': os.getenv('DATABASE_PASSWORD', 'secure_password'),
    'port': int(os.getenv('DATABASE_PORT', 5432))
}

# Asset Intelligence DB - port 5433
ASSET_DB_CONFIG = {
    'host': os.getenv('ASSET_DB_HOST', '127.0.0.1'),
    'database': 'digital_employees',
    'user': os.getenv('ASSET_DB_USER', 'asset_service'),
    'password': os.getenv('ASSET_DB_PASS', 'AssetIntel2026!SecurePass#AI'),
    'port': int(os.getenv('ASSET_DB_PORT', 5433))
}

# Connection pools
_main_pool: Optional[asyncpg.Pool] = None
_asset_pool: Optional[asyncpg.Pool] = None


async def get_main_db_pool() -> asyncpg.Pool:
    """Get or create main database connection pool (erp_core tables)"""
    global _main_pool
    
    if _main_pool is None:
        try:
            _main_pool = await asyncpg.create_pool(
                host=MAIN_DB_CONFIG['host'],
                database=MAIN_DB_CONFIG['database'],
                user=MAIN_DB_CONFIG['user'],
                password=MAIN_DB_CONFIG['password'],
                port=MAIN_DB_CONFIG['port'],
                min_size=1,
                max_size=5,
                command_timeout=30
            )
            logger.info("✅ Main database connection pool created")
        except Exception as e:
            logger.error(f"Failed to create main database pool: {e}")
            raise HTTPException(
                status_code=503,
                detail="Main database unavailable"
            )
    
    return _main_pool


async def get_asset_db_pool() -> asyncpg.Pool:
    """Get or create asset intelligence database connection pool"""
    global _asset_pool
    
    if _asset_pool is None:
        try:
            _asset_pool = await asyncpg.create_pool(
                host=ASSET_DB_CONFIG['host'],
                database=ASSET_DB_CONFIG['database'],
                user=ASSET_DB_CONFIG['user'],
                password=ASSET_DB_CONFIG['password'],
                port=ASSET_DB_CONFIG['port'],
                min_size=1,
                max_size=5,
                command_timeout=30
            )
            logger.info("✅ Asset Intelligence connection pool created")
        except Exception as e:
            logger.error(f"Failed to create asset intelligence pool: {e}")
            raise HTTPException(
                status_code=503,
                detail="Asset Intelligence database unavailable"
            )
    
    return _asset_pool


async def get_authority_info(authority_id: str) -> Optional[Dict]:
    """Get authority information from main database"""
    try:
        pool = await get_main_db_pool()
        async with pool.acquire() as conn:
            authority = await conn.fetchrow("""
                SELECT authority_id, name, type, status, jurisdiction_area
                FROM erp_core.authority
                WHERE authority_id = $1::UUID
            """, authority_id)
            
            if authority:
                return dict(authority)
            return None
    except Exception as e:
        logger.warning(f"Could not fetch authority info: {e}")
        return None


async def get_default_authority() -> str:
    """Get default authority ID (Municipality Demo)"""
    return '11111111-aaaa-bbbb-cccc-000000000001'


# ============================================================================
# RESPONSE MODELS - Phase III: Multi-Authority Support
# ============================================================================

class AuthorityInfo(BaseModel):
    """Authority metadata"""
    authority_id: str = Field(..., description="Authority UUID")
    name: str = Field(..., description="Authority name")
    type: str = Field(..., description="Authority type (municipality/river_authority/land_registry)")
    status: str = Field(default="active", description="Authority status")


class SystemOverview(BaseModel):
    """Executive system overview with key metrics"""
    system_status: str = Field(..., description="Overall system status")
    total_assets: int = Field(..., description="Total number of assets")
    high_risk_assets: int = Field(..., description="Assets classified as HIGH risk")
    moderate_risk_assets: int = Field(..., description="Assets classified as MODERATE risk")
    low_risk_assets: int = Field(..., description="Assets classified as LOW risk")
    average_risk_score: float = Field(..., description="Average risk score across all assets")
    active_alerts: int = Field(..., description="Number of active alerts/notifications")
    last_updated: str = Field(..., description="Timestamp of last data update")
    # Phase III additions
    authority: Optional[AuthorityInfo] = Field(None, description="Authority context")
    authority_specific: Optional[Dict] = Field(None, description="Authority-specific metrics")


class TopRiskAsset(BaseModel):
    """Individual high-risk asset details"""
    asset_id: str = Field(..., description="Unique asset identifier")
    risk_score: float = Field(..., description="Current risk score")
    classification: str = Field(..., description="Risk classification (HIGH/EXTREME)")
    probability_of_failure: float = Field(..., description="Probability of failure")
    rle_years: float = Field(..., description="Remaining life expectancy in years")


class RiskDistribution(BaseModel):
    """Risk classification distribution"""
    HIGH: int = Field(default=0, description="Number of HIGH risk assets")
    MODERATE: int = Field(default=0, description="Number of MODERATE risk assets")
    LOW: int = Field(default=0, description="Number of LOW risk assets")
    EXTREME: int = Field(default=0, description="Number of EXTREME risk assets")


class GeoRiskSummary(BaseModel):
    """Geographic risk aggregation"""
    region: str = Field(..., description="Geographic region identifier")
    asset_count: int = Field(..., description="Number of assets in region")
    average_risk_score: float = Field(..., description="Average risk score for region")
    high_risk_count: int = Field(..., description="Number of high-risk assets in region")


# ============================================================================
# ENDPOINT 1: SYSTEM OVERVIEW
# ============================================================================

@router.get("/overview", response_model=SystemOverview, summary="Executive System Overview (Multi-Authority)")
async def get_executive_overview(
    authority_id: Optional[str] = Header(None, alias="X-Authority-ID"),
    authority_type: Optional[str] = Query(None, description="Override authority type for demo")
):
    """
    Get executive-level system overview with key risk metrics.
    
    Phase III: Multi-authority support - detects authority context and provides
    authority-specific metrics based on authority type.
    
    Headers:
        X-Authority-ID: Authority UUID (optional, defaults to Municipality Demo)
    
    Query Parameters:
        authority_type: Override authority type for demo/testing
    
    Returns:
        SystemOverview: Aggregated metrics including total assets, risk distribution,
                        average risk score, active alerts, and authority-specific data.
    
    Performance: <150ms (indexed queries)
    """
    # Determine authority context
    if not authority_id:
        authority_id = await get_default_authority()
    
    authority_info_dict = await get_authority_info(authority_id)
    
    if not authority_info_dict and not authority_type:
        # Fallback to default
        authority_id = await get_default_authority()
        authority_info_dict = await get_authority_info(authority_id)
    
    # Determine authority type
    if authority_type:
        detected_type = authority_type  # Allow override for demo
    elif authority_info_dict:
        detected_type = authority_info_dict['type']
    else:
        detected_type = 'municipality'  # Default
    
    pool = await get_asset_db_pool()
    
    try:
        async with pool.acquire() as conn:
            # Query 1: Total assets and risk distribution (single query for efficiency)
            risk_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(DISTINCT asset_id) as total_assets,
                    COUNT(DISTINCT CASE WHEN risk_classification = 'HIGH' THEN asset_id END) as high_risk,
                    COUNT(DISTINCT CASE WHEN risk_classification = 'MODERATE' THEN asset_id END) as moderate_risk,
                    COUNT(DISTINCT CASE WHEN risk_classification = 'LOW' THEN asset_id END) as low_risk,
                    COALESCE(AVG(risk_score), 0.0) as avg_risk_score,
                    MAX(calculated_at) as last_updated
                FROM asset_intelligence.asset_risk_assessment
                WHERE is_current = TRUE
                  AND time_horizon_years = 1
            """)
            
            # Query 2: Active alerts count
            active_alerts = await conn.fetchval("""
                SELECT COUNT(*) 
                FROM asset_intelligence.risk_notification_log
                WHERE acknowledged_at IS NULL
                  AND created_at > NOW() - INTERVAL '7 days'
            """)
            
            # Determine system status based on risk levels
            high_risk_count = risk_stats['high_risk'] or 0
            total_count = risk_stats['total_assets'] or 1  # Avoid division by zero
            
            if high_risk_count / total_count > 0.5:
                system_status = "critical"
            elif high_risk_count / total_count > 0.2:
                system_status = "warning"
            else:
                system_status = "stable"
            
            # Build authority-specific metrics based on type
            authority_specific_metrics = {}
            
            if detected_type == 'river_authority':
                authority_specific_metrics = {
                    "pipeline_risk_summary": {
                        "total_pipelines": risk_stats['total_assets'] or 0,
                        "high_risk_pipelines": high_risk_count,
                        "watershed_coverage": "500km"
                    }
                }
            elif detected_type == 'municipality':
                authority_specific_metrics = {
                    "building_risk_summary": {
                        "total_buildings": risk_stats['total_assets'] or 0,
                        "high_risk_buildings": high_risk_count,
                        "district": "Central District"
                    }
                }
            elif detected_type == 'land_registry':
                authority_specific_metrics = {
                    "property_link_summary": {
                        "registered_properties": risk_stats['total_assets'] or 0,
                        "properties_with_risk_data": high_risk_count,
                        "registration_zone": "Zone A"
                    }
                }
            
            # Build authority info
            authority_info_obj = None
            if authority_info_dict:
                authority_info_obj = AuthorityInfo(
                    authority_id=str(authority_info_dict['authority_id']),
                    name=authority_info_dict['name'],
                    type=authority_info_dict['type'],
                    status=authority_info_dict['status']
                )
            
            return SystemOverview(
                system_status=system_status,
                total_assets=risk_stats['total_assets'] or 0,
                high_risk_assets=high_risk_count,
                moderate_risk_assets=risk_stats['moderate_risk'] or 0,
                low_risk_assets=risk_stats['low_risk'] or 0,
                average_risk_score=round(float(risk_stats['avg_risk_score'] or 0), 2),
                active_alerts=active_alerts or 0,
                last_updated=risk_stats['last_updated'].isoformat() if risk_stats['last_updated'] else datetime.utcnow().isoformat(),
                authority=authority_info_obj,
                authority_specific=authority_specific_metrics
            )
            
    except Exception as e:
        logger.error(f"Error fetching executive overview: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch executive overview: {str(e)}"
        )


# ============================================================================
# ENDPOINT 2: TOP RISK ASSETS
# ============================================================================

@router.get("/top-risk", response_model=List[TopRiskAsset], summary="Top 10 Highest Risk Assets")
async def get_top_risk_assets(
    limit: int = Query(10, ge=1, le=50, description="Number of top risk assets to return")
):
    """
    Get the top highest risk assets with detailed risk metrics.
    
    Args:
        limit: Number of assets to return (default: 10, max: 50)
    
    Returns:
        List[TopRiskAsset]: Ordered list of highest risk assets
    
    Performance: <150ms (indexed on risk_score, is_current)
    """
    pool = await get_asset_db_pool()
    
    try:
        async with pool.acquire() as conn:
            # Get top risk assets with degradation analysis for RLE
            top_risks = await conn.fetch("""
                SELECT 
                    r.asset_id,
                    r.risk_score,
                    r.risk_classification as classification,
                    r.probability_of_failure,
                    COALESCE(d.rle_min_years, 0.0) as rle_years
                FROM asset_intelligence.asset_risk_assessment r
                LEFT JOIN asset_intelligence.asset_degradation_analysis_results d 
                    ON r.asset_id = d.asset_id AND d.is_current = TRUE
                WHERE r.is_current = TRUE
                  AND r.time_horizon_years = 1
                  AND r.risk_classification IN ('HIGH', 'EXTREME')
                ORDER BY r.risk_score DESC, r.probability_of_failure DESC
                LIMIT $1
            """, limit)
            
            return [
                TopRiskAsset(
                    asset_id=str(row['asset_id']),
                    risk_score=round(float(row['risk_score']), 2),
                    classification=row['classification'],
                    probability_of_failure=round(float(row['probability_of_failure']), 3),
                    rle_years=round(float(row['rle_years']), 2)
                )
                for row in top_risks
            ]
            
    except Exception as e:
        logger.error(f"Error fetching top risk assets: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch top risk assets: {str(e)}"
        )


# ============================================================================
# ENDPOINT 3: RISK DISTRIBUTION
# ============================================================================

@router.get("/risk-distribution", response_model=RiskDistribution, summary="Risk Classification Distribution")
async def get_risk_distribution():
    """
    Get distribution of assets across risk classifications.
    
    Returns:
        RiskDistribution: Count of assets by risk classification (HIGH, MODERATE, LOW, EXTREME)
    
    Performance: <150ms (indexed on risk_classification, is_current)
    """
    pool = await get_asset_db_pool()
    
    try:
        async with pool.acquire() as conn:
            # Get distribution counts
            distribution = await conn.fetch("""
                SELECT 
                    risk_classification,
                    COUNT(DISTINCT asset_id) as count
                FROM asset_intelligence.asset_risk_assessment
                WHERE is_current = TRUE
                  AND time_horizon_years = 1
                GROUP BY risk_classification
            """)
            
            # Build distribution dict
            dist_dict = {row['risk_classification']: row['count'] for row in distribution}
            
            return RiskDistribution(
                HIGH=dist_dict.get('HIGH', 0),
                MODERATE=dist_dict.get('MODERATE', 0),
                LOW=dist_dict.get('LOW', 0),
                EXTREME=dist_dict.get('EXTREME', 0)
            )
            
    except Exception as e:
        logger.error(f"Error fetching risk distribution: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch risk distribution: {str(e)}"
        )


# ============================================================================
# ENDPOINT 4: GEOGRAPHIC RISK SUMMARY
# ============================================================================

@router.get("/geo-risk-summary", response_model=List[GeoRiskSummary], summary="Geographic Risk Summary")
async def get_geo_risk_summary():
    """
    Get risk aggregation by geographic region (requires GIS linkage).
    
    Returns:
        List[GeoRiskSummary]: Risk metrics aggregated by region
    
    Note: Currently returns placeholder response. Full implementation requires
          GIS layer linkage to be established between asset_intelligence and
          spatial_engine schemas.
    
    TODO: Implement cross-schema join when GIS linkage is available:
          - asset_intelligence.asset_risk_assessment.asset_id
          - spatial_engine.assets.id (or equivalent spatial table)
          - Group by geographic region/district
    
    Performance Target: <150ms
    """
    pool = await get_asset_db_pool()
    
    try:
        async with pool.acquire() as conn:
            # Check if GIS linkage exists
            # For now, return basic placeholder indicating feature availability
            
            # TODO: Replace with actual query when GIS linkage available:
            # """
            # SELECT 
            #     g.region_name as region,
            #     COUNT(DISTINCT r.asset_id) as asset_count,
            #     AVG(r.risk_score) as avg_risk_score,
            #     COUNT(DISTINCT CASE WHEN r.risk_classification IN ('HIGH', 'EXTREME') 
            #                   THEN r.asset_id END) as high_risk_count
            # FROM asset_intelligence.asset_risk_assessment r
            # JOIN spatial_engine.assets g ON r.asset_id = g.id
            # WHERE r.is_current = TRUE AND r.time_horizon_years = 1
            # GROUP BY g.region_name
            # ORDER BY avg_risk_score DESC
            # """
            
            # Return placeholder response
            return [
                GeoRiskSummary(
                    region="GIS_LINKAGE_PENDING",
                    asset_count=0,
                    average_risk_score=0.0,
                    high_risk_count=0
                )
            ]
            
    except Exception as e:
        logger.error(f"Error fetching geo risk summary: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch geographic risk summary: {str(e)}"
        )


# ============================================================================
# HEALTH CHECK FOR EXECUTIVE DASHBOARD
# ============================================================================

@router.get("/health", summary="Executive Dashboard Health Check")
async def executive_health_check():
    """
    Check health of executive dashboard and asset intelligence connection.
    
    Returns:
        Dict: Health status including database connectivity
    """
    try:
        pool = await get_asset_db_pool()
        
        async with pool.acquire() as conn:
            # Simple query to test connectivity
            result = await conn.fetchval("SELECT COUNT(*) FROM asset_intelligence.asset_risk_assessment WHERE is_current = TRUE")
            
            return {
                "status": "healthy",
                "component": "executive_dashboard",
                "database": "connected",
                "current_assets": result or 0,
                "timestamp": datetime.utcnow().isoformat()
            }
    except Exception as e:
        logger.error(f"Executive dashboard health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "component": "executive_dashboard",
                "database": "disconnected",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


# ============================================================================
# CLEANUP ON SHUTDOWN
# ============================================================================

async def cleanup_asset_pool():
    """Cleanup asset intelligence connection pool on shutdown"""
    global _asset_pool
    if _asset_pool:
        await _asset_pool.close()
        logger.info("Asset Intelligence connection pool closed")
