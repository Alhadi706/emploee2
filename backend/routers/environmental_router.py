import os
"""
Environmental Context API Router
Phase 14 - NASA Environmental Data Integration

Provides endpoints for accessing environmental intelligence around projects:
- Environmental context from NASA datasets
- NDVI vegetation health
- Soil moisture levels
- Rainfall data
- Environmental risk assessment

Author: Digital Employees System
Date: March 4, 2026
"""

from fastapi import APIRouter, Depends, HTTPException, Header, Query, Path
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
import asyncio

# Import NASA ingestion module
try:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    from nasa_ingestion import (
        get_project_environmental_context,
        ingest_all_nasa_data,
        NASA_DATASETS,
        RISK_THRESHOLDS
    )
    from temporal_anomaly_engine import detect_environmental_anomalies
    print("✅ NASA Ingestion module loaded (Phase 14 - Environmental Data)")
    print("✅ Temporal Anomaly Engine loaded (Phase 15 - Anomaly Detection)")
except Exception as e:
    print(f"⚠️ NASA Ingestion module not available: {e}")
    get_project_environmental_context = None
    ingest_all_nasa_data = None
    NASA_DATASETS = {}
    RISK_THRESHOLDS = {}

# Import causal engine (Phase 16)
try:
    from causal_engine import generate_project_causal_chain, fetch_latest_causal_analysis
    CAUSAL_ENGINE_AVAILABLE = True
    print("✅ Causal Engine loaded (Phase 16 - Environmental Causal Intelligence)")
except Exception as e:
    print(f"⚠️ Causal Engine not available: {e}")
    generate_project_causal_chain = None
    fetch_latest_causal_analysis = None
    CAUSAL_ENGINE_AVAILABLE = False

# Router setup
router = APIRouter(
    prefix="/api/v1/environmental",
    tags=["Environmental Intelligence"],
    responses={404: {"description": "Not found"}}
)

# Database configuration
DB_CONFIG = {
    'host': 'localhost',  # Changed from 'postgres' for local testing
    'database': 'digital_employees',
    'user': 'digital',
    "password": os.getenv("DB_PASSWORD", ""),
    'port': 5432
}

# ============================================================================
# Pydantic Models
# ============================================================================

class AnalysisPeriod(BaseModel):
    """Time period for analysis"""
    start: str = Field(..., description="ISO format start date")
    end: str = Field(..., description="ISO format end date")
    days: int = Field(..., description="Number of analysis days")


class EnvironmentalMetrics(BaseModel):
    """Environmental metrics for a project"""
    project_id: str = Field(..., description="Project UUID")
    authority_id: Optional[str] = Field(None, description="Authority UUID")
    analysis_period: AnalysisPeriod = Field(..., description="Analysis time window")
    
    # Vegetation metrics
    vegetation_index: Optional[float] = Field(None, description="Average NDVI value (-1 to 1)", ge=-1, le=1)
    vegetation_status: Optional[str] = Field(None, description="Vegetation health status")
    vegetation_trend: Optional[str] = Field(None, description="NDVI trend (improving/stable/declining)")
    
    # Soil moisture metrics
    soil_moisture: Optional[float] = Field(None, description="Average soil moisture (0 to 1)", ge=0, le=1)
    soil_saturation_days: Optional[int] = Field(None, description="Number of days with saturated soil")
    soil_moisture_trend: Optional[str] = Field(None, description="Soil moisture trend")
    
    # Rainfall metrics
    rainfall_last_30_days: float = Field(..., description="Total rainfall in mm", ge=0)
    heavy_rainfall_events: int = Field(..., description="Count of heavy rainfall events", ge=0)
    
    # Risk assessment
    environmental_risk: str = Field(..., description="Overall risk level")
    risk_score: float = Field(..., description="Computed risk score (0-1)", ge=0, le=1)
    risk_factors: List[str] = Field(default_factory=list, description="Identified risk factors")
    active_alerts: List[Dict[str, Any]] = Field(default_factory=list, description="Active environmental alerts")
    
    # Recommendations
    recommendations: str = Field(..., description="Actionable recommendations")
    notes: str = Field(..., description="Contextual notes about environmental conditions")
    
    # Metadata
    buffer_distance_meters: int = Field(..., description="Analysis buffer distance in meters")
    data_quality: float = Field(..., description="Overall data quality score (0-1)", ge=0, le=1)


class EnvironmentalAlert(BaseModel):
    """Environmental alert"""
    type: str = Field(..., description="Alert type")
    severity: str = Field(..., description="Alert severity")
    message: str = Field(..., description="Alert message")


class NASADatasetInfo(BaseModel):
    """NASA dataset information"""
    dataset_id: str = Field(..., description="Dataset identifier")
    source: str = Field(..., description="Data source")
    description: str = Field(..., description="Dataset description")
    spatial_resolution: int = Field(..., description="Spatial resolution in meters")
    temporal_resolution: str = Field(..., description="Temporal resolution")


class IngestionResult(BaseModel):
    """Result of data ingestion"""
    success: bool = Field(..., description="Ingestion success status")
    records_ingested: Dict[str, int] = Field(..., description="Count per dataset")
    bbox: List[float] = Field(..., description="Bounding box processed")
    time_range_days: int = Field(..., description="Time range ingested")
    message: str = Field(..., description="Result message")


# ============================================================================
# Helper Functions
# ============================================================================

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(**DB_CONFIG)


async def run_in_thread(func, *args, **kwargs):
    """Run blocking function in thread pool"""
    return await asyncio.to_thread(func, *args, **kwargs)


def get_project_geometry(project_id: str, authority_id: str) -> Optional[str]:
    """Fetch project geometry from database"""
    conn = get_db_connection()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Try to get from projects table
        cur.execute("""
            SELECT ST_AsText(geometry) as geom_wkt
            FROM projects
            WHERE id = %s::uuid AND authority_id = %s::uuid
        """, (project_id, authority_id))
        
        result = cur.fetchone()
        cur.close()
        
        if result:
            return result['geom_wkt']
        
        return None
    except Exception as e:
        print(f"Error fetching project geometry: {e}")
        return None
    finally:
        conn.close()


# ============================================================================
# API Endpoints
# ============================================================================

@router.get(
    "/projects/{project_id}/environmental-context",
    response_model=EnvironmentalMetrics,
    summary="Get Environmental Context for Project",
    description="""
    Retrieve comprehensive environmental context for a project using NASA satellite data.
    
    Analyzes:
    - NDVI vegetation health (MODIS)
    - Soil moisture levels (SMAP)
    - Rainfall accumulation (GPM)
    - Environmental risk indicators
    
    Returns aggregated metrics within a buffer zone around the project.
    """
)
async def get_environmental_context(
    project_id: str = Path(..., description="Project UUID"),
    authority_id: str = Header(..., alias="X-Authority-ID", description="Authority UUID"),
    buffer_meters: int = Query(1000, ge=100, le=10000, description="Buffer distance in meters"),
    days_back: int = Query(30, ge=7, le=90, description="Days back to analyze")
):
    """
    Get environmental context for a project
    
    **Process:**
    1. Fetch project geometry
    2. Query NASA environmental data within buffer
    3. Compute vegetation, soil, rainfall metrics
    4. Assess environmental risk
    5. Generate recommendations
    
    **Example Response:**
    ```json
    {
      "project_id": "123e4567-e89b-12d3-a456-426614174000",
      "vegetation_index": 0.43,
      "soil_moisture": 0.62,
      "rainfall_last_30_days": 84,
      "environmental_risk": "moderate",
      "notes": "Elevated soil moisture detected. Ground stability monitoring recommended."
    }
    ```
    """
    if not get_project_environmental_context:
        raise HTTPException(
            status_code=503,
            detail="Environmental data service not available"
        )
    
    # Get project geometry
    project_geometry = await run_in_thread(get_project_geometry, project_id, authority_id)
    
    if not project_geometry:
        raise HTTPException(
            status_code=404,
            detail=f"Project not found or access denied (project_id: {project_id})"
        )
    
    try:
        # Compute environmental context
        context = await run_in_thread(
            get_project_environmental_context,
            project_id,
            authority_id,
            project_geometry,
            buffer_meters,
            days_back
        )
        
        # Convert to response model
        response = EnvironmentalMetrics(
            project_id=context['project_id'],
            authority_id=context['authority_id'],
            analysis_period=AnalysisPeriod(**context['analysis_period']),
            vegetation_index=context['vegetation_index'],
            vegetation_status=context['vegetation_status'],
            vegetation_trend=context['vegetation_trend'],
            soil_moisture=context['soil_moisture'],
            soil_saturation_days=context['soil_saturation_days'],
            soil_moisture_trend=context['soil_moisture_trend'],
            rainfall_last_30_days=context['rainfall_last_30_days'],
            heavy_rainfall_events=context['heavy_rainfall_events'],
            environmental_risk=context['environmental_risk'],
            risk_score=context['risk_score'],
            risk_factors=context['risk_factors'],
            active_alerts=context['active_alerts'],
            recommendations=context['recommendations'],
            notes=context['notes'],
            buffer_distance_meters=context['buffer_distance_meters'],
            data_quality=context['data_quality']
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error computing environmental context: {str(e)}"
        )


@router.get(
    "/projects/{project_id}/environmental-history",
    summary="Get Environmental History",
    description="Get historical environmental context records for a project"
)
async def get_environmental_history(
    project_id: str = Path(..., description="Project UUID"),
    authority_id: str = Header(..., alias="X-Authority-ID"),
    limit: int = Query(10, ge=1, le=100, description="Maximum records to return")
):
    """Get environmental analysis history for a project"""
    
    conn = await run_in_thread(get_db_connection)
    
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("""
            SELECT 
                id,
                project_id,
                analysis_start_date,
                analysis_end_date,
                avg_ndvi as vegetation_index,
                vegetation_status,
                ndvi_trend as vegetation_trend,
                avg_soil_moisture as soil_moisture,
                soil_saturation_days,
                total_rainfall_mm as total_rainfall,
                heavy_rainfall_events,
                environmental_risk_level,
                risk_score,
                risk_factors,
                active_alerts,
                notes,
                computed_at
            FROM project_environmental_context
            WHERE project_id = %s::uuid AND authority_id = %s::uuid
            ORDER BY computed_at DESC
            LIMIT %s
        """, (project_id, authority_id, limit))
        
        records = cur.fetchall()
        cur.close()
        conn.close()
        
        if not records:
            return {
                "project_id": project_id,
                "count": 0,
                "history": []
            }
        
        return {
            "project_id": project_id,
            "count": len(records),
            "history": [dict(r) for r in records]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving environmental history: {str(e)}"
        )


@router.get(
    "/datasets",
    response_model=List[NASADatasetInfo],
    summary="List Available NASA Datasets",
    description="Get information about available NASA environmental datasets"
)
async def list_nasa_datasets():
    """
    List all available NASA datasets that can be ingested
    
    Returns dataset configuration including:
    - Data source identifiers
    - Spatial and temporal resolution
    - Description and use cases
    """
    datasets = []
    
    for dataset_id, config in NASA_DATASETS.items():
        datasets.append(NASADatasetInfo(
            dataset_id=dataset_id,
            source=config['source'],
            description=config['description'],
            spatial_resolution=config['spatial_resolution'],
            temporal_resolution=config['temporal_resolution']
        ))
    
    return datasets


@router.post(
    "/ingest",
    response_model=IngestionResult,
    summary="Ingest NASA Data for Region",
    description="Trigger ingestion of NASA environmental data for a specified region (admin only)"
)
async def ingest_data_for_region(
    min_lon: float = Query(..., ge=-180, le=180, description="Minimum longitude"),
    min_lat: float = Query(..., ge=-90, le=90, description="Minimum latitude"),
    max_lon: float = Query(..., ge=-180, le=180, description="Maximum longitude"),
    max_lat: float = Query(..., ge=-90, le=90, description="Maximum latitude"),
    days_back: int = Query(30, ge=1, le=90, description="Days back to ingest"),
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    Ingest NASA environmental data for a geographic region
    
    **Note:** This is a simulated ingestion. For production:
    - Implement NASA Earthdata authentication
    - Download actual satellite data
    - Process HDF/NetCDF files
    - Cache tiles locally
    
    **Workflow:**
    1. Define bounding box
    2. Download NDVI, soil moisture, rainfall data
    3. Process and store in database
    4. Make available for project analysis
    """
    if not ingest_all_nasa_data:
        raise HTTPException(
            status_code=503,
            detail="Data ingestion service not available"
        )
    
    # Validate bounding box
    if min_lon >= max_lon or min_lat >= max_lat:
        raise HTTPException(
            status_code=400,
            detail="Invalid bounding box: min values must be less than max values"
        )
    
    bbox = (min_lon, min_lat, max_lon, max_lat)
    
    try:
        # Run ingestion in background thread
        results = await run_in_thread(ingest_all_nasa_data, bbox, days_back)
        
        total_records = sum(results.values())
        
        return IngestionResult(
            success=True,
            records_ingested=results,
            bbox=list(bbox),
            time_range_days=days_back,
            message=f"Successfully ingested {total_records} environmental data records"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error during data ingestion: {str(e)}"
        )


@router.get(
    "/thresholds",
    summary="Get Environmental Risk Thresholds",
    description="Get configured risk thresholds for environmental indicators"
)
async def get_risk_thresholds():
    """
    Get environmental risk thresholds
    
    Returns threshold values used for:
    - NDVI vegetation health classification
    - Soil moisture risk levels
    - Heavy rainfall event detection
    """
    return {
        "ndvi": RISK_THRESHOLDS['NDVI'],
        "soil_moisture": RISK_THRESHOLDS['SOIL_MOISTURE'],
        "rainfall": RISK_THRESHOLDS['RAINFALL'],
        "note": "Thresholds are used to classify environmental conditions and assess risk"
    }


@router.get(
    "/health",
    summary="Service Health Check",
    description="Check if environmental data service is operational"
)
async def health_check():
    """Check service health"""
    
    # Check NASA module availability
    nasa_available = get_project_environmental_context is not None
    
    # Check database connectivity
    db_available = False
    try:
        conn = await run_in_thread(get_db_connection)
        conn.close()
        db_available = True
    except:
        pass
    
    # Check if environmental tables exist
    tables_ok = False
    if db_available:
        try:
            conn = await run_in_thread(get_db_connection)
            cur = conn.cursor()
            cur.execute("""
                SELECT COUNT(*) FROM information_schema.tables 
                WHERE table_name IN ('nasa_ndvi', 'nasa_soil_moisture', 'nasa_rainfall', 'project_environmental_context')
            """)
            count = cur.fetchone()[0]
            tables_ok = (count == 4)
            cur.close()
            conn.close()
        except:
            pass
    
    status = "healthy" if (nasa_available and db_available and tables_ok) else "degraded"
    
    return {
        "status": status,
        "nasa_module_available": nasa_available,
        "database_available": db_available,
        "environmental_tables_ok": tables_ok,
        "timestamp": datetime.now().isoformat()
    }


@router.get(
    "/projects/{project_id}/environmental-anomalies",
    summary="Get Environmental Anomalies",
    description="Detect environmental anomalies by comparing recent (30 days) vs historical (3 years) NASA data"
)
async def get_project_environmental_anomalies(
    project_id: str = Path(..., description="Project UUID")
):
    """
    Detect environmental anomalies for a project using temporal analysis.
    
    Compares recent observations (last 30 days) against historical baseline (3 years)
    to identify statistically significant anomalies in:
    - NDVI (vegetation health)
    - Soil moisture
    - Rainfall
    
    Returns detected anomalies with severity, confidence, and recommendations.
    """
    
    try:
        # Run async anomaly detection
        anomalies = await detect_environmental_anomalies(project_id, buffer_meters=5000)
        
        # Format response
        results = []
        for anomaly in anomalies:
            results.append({
                "anomaly_type": anomaly['anomaly_type'],
                "anomaly_category": anomaly['anomaly_category'],
                "severity": anomaly['severity'],
                "confidence": round(anomaly['confidence'], 3),
                "detected_value": round(anomaly['detected_value'], 3),
                "baseline_value": round(anomaly['baseline_value'], 3),
                "deviation_percentage": round(anomaly['deviation_percentage'], 1),
                "z_score": round(anomaly['z_score'], 2),
                "description": anomaly['description'],
                "impact_assessment": anomaly['impact_assessment'],
                "recommended_actions": anomaly['recommended_actions'],
                "data_source": anomaly['data_source'],
                "detection_period": {
                    "start": anomaly['detection_period_start'].isoformat(),
                    "end": anomaly['detection_period_end'].isoformat()
                },
                "baseline_period": {
                    "start": anomaly['baseline_period_start'].isoformat(),
                    "end": anomaly['baseline_period_end'].isoformat()
                }
            })
        
        return {
            "project_id": project_id,
            "total_anomalies": len(results),
            "detection_timestamp": datetime.now().isoformat(),
            "anomalies": results
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Anomaly detection failed: {str(e)}"
        )


@router.get(
    "/projects/{project_id}/anomalies",
    summary="Get Stored Anomalies",
    description="Retrieve previously detected anomalies from database"
)
async def get_stored_anomalies(
    project_id: str = Path(..., description="Project UUID"),
    status: Optional[str] = Query(None, description="Filter by status: active, acknowledged, resolved, false_positive"),
    severity: Optional[str] = Query(None, description="Filter by severity: LOW, MODERATE, HIGH, CRITICAL")
):
    """
    Retrieve stored environmental anomalies for a project from the database.
    
    Filters can be applied by status and severity.
    """
    
    def fetch_anomalies():
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        query = """
            SELECT 
                anomaly_id,
                anomaly_type,
                anomaly_category,
                severity,
                confidence,
                detected_value,
                baseline_value,
                deviation_percentage,
                z_score,
                description,
                impact_assessment,
                recommended_actions,
                data_source,
                status,
                detected_at,
                last_updated
            FROM spatial_anomalies
            WHERE project_id = %s
        """
        
        params = [project_id]
        
        if status:
            query += " AND status = %s"
            params.append(status)
        
        if severity:
            query += " AND severity = %s"
            params.append(severity)
        
        query += " ORDER BY detected_at DESC"
        
        cur.execute(query, params)
        results = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return results
    
    try:
        anomalies = await run_in_thread(fetch_anomalies)
        
        formatted_results = []
        for anomaly in anomalies:
            formatted_results.append({
                "anomaly_id": str(anomaly['anomaly_id']),
                "anomaly_type": anomaly['anomaly_type'],
                "anomaly_category": anomaly['anomaly_category'],
                "severity": anomaly['severity'],
                "confidence": float(anomaly['confidence']),
                "detected_value": float(anomaly['detected_value']) if anomaly['detected_value'] else None,
                "baseline_value": float(anomaly['baseline_value']) if anomaly['baseline_value'] else None,
                "deviation_percentage": float(anomaly['deviation_percentage']) if anomaly['deviation_percentage'] else None,
                "z_score": float(anomaly['z_score']) if anomaly['z_score'] else None,
                "description": anomaly['description'],
                "impact_assessment": anomaly['impact_assessment'],
                "recommended_actions": anomaly['recommended_actions'],
                "data_source": anomaly['data_source'],
                "status": anomaly['status'],
                "detected_at": anomaly['detected_at'].isoformat() if anomaly['detected_at'] else None,
                "last_updated": anomaly['last_updated'].isoformat() if anomaly['last_updated'] else None
            })
        
        return {
            "project_id": project_id,
            "total_anomalies": len(formatted_results),
            "filters": {
                "status": status,
                "severity": severity
            },
            "anomalies": formatted_results
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve anomalies: {str(e)}"
        )

# ============================================================================
# PHASE 16: ENVIRONMENTAL CAUSAL ANALYSIS
# ============================================================================

@router.get(
    "/projects/{project_id}/environmental-causal-analysis",
    summary="🧠 Phase 16 - Environmental Causal Analysis",
    description="""
    Generate environmental causal intelligence for a project by integrating
    environmental anomaly signals into the causal reasoning engine.
    
    This endpoint:
    1. Fetches environmental anomalies from Phase 15
    2. Maps anomalies to infrastructure risk implications
    3. Combines with asset-based causal reasoning
    4. Returns combined causal chain with environmental triggers
    
    Example environmental causal chains:
    - soil_moisture_spike → ground_instability → pipeline_settlement_risk
    - rainfall_excess → flood_pressure → drainage_overload
    - ndvi_drop → erosion_risk → slope_instability
    
    Confidence calculation: 0.6 * asset_confidence + 0.4 * environmental_confidence
    """,
    tags=["Phase 16 - Environmental Causal Intelligence"]
)
async def get_environmental_causal_analysis(
    project_id: str = Path(..., description="UUID of the project"),
    regenerate: bool = Query(False, description="Force regeneration of causal analysis")
):
    """
    Get or generate environmental causal analysis for a project (Phase 16).
    
    Returns a combined causal intelligence report that integrates:
    - Asset degradation signals
    - Environmental anomaly signals
    - Combined confidence scoring
    - Infrastructure risk mapping
    """
    try:
        # Check if causal engine is available
        if not CAUSAL_ENGINE_AVAILABLE:
            raise HTTPException(
                status_code=503,
                detail="Causal engine not available"
            )
        
        # Check if we should regenerate
        if not regenerate:
            # Try to fetch existing analysis
            existing_analysis = await fetch_latest_causal_analysis(project_id)
            if existing_analysis:
                # Check if analysis includes environmental signals (Phase 16)
                has_env_signals = 'environmental_signals' in existing_analysis
                
                return {
                    "status": "retrieved",
                    "cached": True,
                    "has_environmental_signals": has_env_signals,
                    "analyzed_at": existing_analysis.get('analyzed_at'),
                    "analysis": existing_analysis
                }
        
        # Generate new analysis with environmental integration
        analysis = await generate_project_causal_chain(
            project_id=project_id,
            trigger_source='environmental_api'
        )
        
        # Extract key environmental insights
        env_signals = analysis.get('environmental_signals', [])
        env_confidence = analysis.get('environmental_confidence')
        combined_confidence = analysis.get('combined_causal_confidence')
        env_summary = analysis.get('environmental_summary', {})
        
        # Build response
        response = {
            "status": "generated",
            "cached": False,
            "project_id": project_id,
            "analysis_id": analysis.get('analysis_id'),
            "analyzed_at": analysis.get('analyzed_at'),
            
            # Asset-based causal chain
            "asset_causal_chain": {
                "chain_steps": analysis.get('chain_steps', []),
                "root_cause": analysis.get('root_cause'),
                "final_effect": analysis.get('final_effect'),
                "chain_depth": analysis.get('chain_depth'),
                "overall_confidence": analysis.get('overall_confidence')
            },
            
            # Environmental signals (Phase 16)
            "environmental_signals": {
                "has_signals": len(env_signals) > 0,
                "anomaly_count": len(env_signals),
                "signals": env_signals,
                "environmental_confidence": env_confidence,
                "summary": env_summary.get('summary') if env_summary else None,
                "severity_distribution": env_summary.get('severity_distribution', {}) if env_summary else {},
                "primary_risks": env_summary.get('primary_risks', []) if env_summary else []
            },
            
            # Combined intelligence
            "combined_intelligence": {
                "combined_confidence": combined_confidence,
                "confidence_formula": "0.6 * asset_confidence + 0.4 * environmental_confidence",
                "asset_weight": 0.6,
                "environmental_weight": 0.4,
                "interpretation": (
                    f"Combined causal confidence of {combined_confidence:.1%} indicates "
                    f"{'high' if combined_confidence > 0.8 else 'moderate' if combined_confidence > 0.6 else 'low'} "
                    "certainty in the causal risk assessment."
                )
            },
            
            # Metadata
            "time_lags": analysis.get('time_lags', []),
            "confidence_propagation": analysis.get('confidence_propagation', []),
            "trigger_source": analysis.get('trigger_source')
        }
        
        return response
        
    except ValueError as ve:
        raise HTTPException(
            status_code=404,
            detail=f"Project not found or no risk summary available: {str(ve)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Environmental causal analysis failed: {str(e)}"
        )