"""
============================================================================
Minimal API Endpoints (Read-Only Access)
============================================================================
Description: FastAPI endpoints for querying risk, degradation, and criticality
Date: March 3, 2026
Phase: I1 (Implementation & System Wiring)
============================================================================
"""

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from collections import defaultdict
import os
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
import logging
import signal
import sys
import time
import atexit
import subprocess

# Configure logging with production format
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [risk_api] - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Database configuration from environment variables
db_config = {
    'host': os.getenv('ASSET_DB_HOST', '127.0.0.1'),
    'database': 'digital_employees',
    'user': os.getenv('ASSET_DB_USER'),
    'password': os.getenv('ASSET_DB_PASS'),
    'port': int(os.getenv('ASSET_DB_PORT', 5433))
}

# Initialize connection pool
connection_pool = None

def init_connection_pool():
    """Initialize database connection pool"""
    global connection_pool
    try:
        connection_pool = pool.SimpleConnectionPool(
            1,  # minconn
            10,  # maxconn
            **db_config
        )
        logger.info("Database connection pool initialized (min=1, max=10)")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize connection pool: {e}", exc_info=True)
        return False

# Rate limiting (in-memory, per-IP)
rate_limit_store = defaultdict(list)
RATE_LIMIT_REQUESTS = 60
RATE_LIMIT_WINDOW = 60  # seconds

def check_rate_limit(ip: str) -> bool:
    """Check if IP has exceeded rate limit"""
    now = time.time()
    # Clean old requests
    rate_limit_store[ip] = [t for t in rate_limit_store[ip] if now - t < RATE_LIMIT_WINDOW]
    
    if len(rate_limit_store[ip]) >= RATE_LIMIT_REQUESTS:
        return False
    
    rate_limit_store[ip].append(now)
    return True

# Cleanup function
def cleanup():
    """Cleanup resources on shutdown"""
    global connection_pool
    if connection_pool:
        logger.info("Closing connection pool...")
        connection_pool.closeall()
        logger.info("Connection pool closed")

# Register cleanup
atexit.register(cleanup)

# Signal handlers for graceful shutdown
def signal_handler(sig, frame):
    logger.info(f"Received signal {sig}, shutting down gracefully...")
    cleanup()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# Initialize FastAPI
app = FastAPI(
    title="Asset Risk Management API",
    description="Read-only API for asset risk, degradation, and criticality data",
    version="1.0.0"
)

# Rate limiting middleware
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Apply rate limiting to all requests"""
    client_ip = request.client.host
    
    if not check_rate_limit(client_ip):
        logger.warning(f"Rate limit exceeded for IP: {client_ip}")
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded. Maximum 60 requests per minute."}
        )
    
    response = await call_next(request)
    return response


# ============================================================================
# Response Models
# ============================================================================

class RiskAssessment(BaseModel):
    assessment_id: str
    asset_id: str
    time_horizon_years: int
    risk_score: float = Field(..., ge=0, le=100)
    risk_classification: str
    criticality_score: float = Field(..., ge=0, le=100)
    criticality_classification: str
    probability_of_failure: float = Field(..., ge=0, le=1)
    pof_min: Optional[float]
    pof_max: Optional[float]
    risk_score_min: Optional[float]
    risk_score_max: Optional[float]
    degradation_type_code: Optional[str]
    rle_min_years: Optional[float]
    rle_max_years: Optional[float]
    rle_status: Optional[str]
    calculated_at: datetime
    calculation_notes: Optional[str]


class DegradationAnalysis(BaseModel):
    analysis_id: str
    asset_id: str
    degradation_type_code: str
    degradation_rate: Optional[float]
    rate_unit: Optional[str]
    r_squared: Optional[float]
    is_accelerating: bool
    acceleration_magnitude: Optional[float]
    current_value: Optional[float]
    failure_threshold: Optional[float]
    rle_min_years: Optional[float]
    rle_max_years: Optional[float]
    rle_status: str
    data_completeness_score: Optional[float]
    confidence_level: Optional[str]
    analysis_timestamp: datetime


class CriticalityProfile(BaseModel):
    profile_id: str
    asset_id: str
    operational_importance: int = Field(..., ge=1, le=5)
    service_population_impact: int = Field(..., ge=1, le=5)
    financial_impact_level: int = Field(..., ge=1, le=5)
    redundancy_level: int = Field(..., ge=1, le=5)
    safety_environmental_risk: int = Field(..., ge=1, le=5)
    strategic_importance: int = Field(..., ge=1, le=5)
    criticality_score: float = Field(..., ge=0, le=100)
    criticality_classification: str
    weighting_profile_name: Optional[str]
    assessed_at: datetime
    confidence_level: Optional[str]


class HighRiskAssetSummary(BaseModel):
    asset_id: str
    risk_classification: str
    risk_score: float
    criticality_score: float
    probability_of_failure: float
    rle_min_years: Optional[float]
    rle_status: Optional[str]
    calculated_at: datetime


# ============================================================================
# Database Helpers
# ============================================================================

def get_db_connection():
    """Get database connection from pool"""
    global connection_pool
    try:
        if connection_pool is None:
            logger.error("Connection pool not initialized")
            raise HTTPException(status_code=503, detail="Database service unavailable")
        
        conn = connection_pool.getconn()
        if conn is None:
            logger.error("Failed to get connection from pool")
            raise HTTPException(status_code=503, detail="Database connection unavailable")
        
        # Set RealDictCursor as default
        conn.cursor_factory = RealDictCursor
        return conn
    except pool.PoolError as e:
        logger.error(f"Connection pool error: {e}", exc_info=True)
        raise HTTPException(status_code=503, detail="Database connection pool exhausted")
    except Exception as e:
        logger.error(f"Database connection failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Database connection failed")

def return_db_connection(conn):
    """Return connection to pool"""
    global connection_pool
    if connection_pool and conn:
        try:
            connection_pool.putconn(conn)
        except Exception as e:
            logger.error(f"Failed to return connection to pool: {e}", exc_info=True)


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "service": "Asset Risk Management API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "risk": "/asset/{asset_id}/risk",
            "degradation": "/asset/{asset_id}/degradation",
            "criticality": "/asset/{asset_id}/criticality",
            "high_risk": "/assets/high-risk"
        }
    }


@app.get("/asset/{asset_id}/risk", response_model=List[RiskAssessment])
async def get_asset_risk(
    asset_id: str,
    horizon: Optional[int] = Query(None, description="Time horizon (1, 3, or 5 years)")
):
    """
    Get current risk assessment for an asset.
    Returns all time horizons by default, or specific horizon if provided.
    """
    conn = get_db_connection()
    
    try:
        with conn.cursor() as cur:
            if horizon:
                if horizon not in [1, 3, 5]:
                    raise HTTPException(status_code=400, detail="Horizon must be 1, 3, or 5 years")
                
                cur.execute("""
                    SELECT *
                    FROM asset_intelligence.asset_risk_assessment
                    WHERE asset_id = %s 
                      AND time_horizon_years = %s
                      AND is_current = TRUE
                    ORDER BY calculated_at DESC
                """, (asset_id, horizon))
            else:
                cur.execute("""
                    SELECT *
                    FROM asset_intelligence.asset_risk_assessment
                    WHERE asset_id = %s 
                      AND is_current = TRUE
                    ORDER BY time_horizon_years ASC
                """, (asset_id,))
            
            rows = cur.fetchall()
            
            if not rows:
                raise HTTPException(status_code=404, detail="No risk assessment found for this asset")
            
            return [dict(row) for row in rows]
    
    finally:
        return_db_connection(conn)


@app.get("/asset/{asset_id}/degradation", response_model=List[DegradationAnalysis])
async def get_asset_degradation(
    asset_id: str,
    degradation_type: Optional[str] = Query(None, description="Filter by degradation type code")
):
    """
    Get current degradation analysis for an asset.
    Returns all degradation types if no filter provided.
    """
    conn = get_db_connection()
    
    try:
        with conn.cursor() as cur:
            if degradation_type:
                cur.execute("""
                    SELECT *
                    FROM asset_intelligence.asset_degradation_analysis_results
                    WHERE asset_id = %s 
                      AND degradation_type_code = %s
                      AND is_current = TRUE
                    ORDER BY analysis_timestamp DESC
                """, (asset_id, degradation_type))
            else:
                cur.execute("""
                    SELECT *
                    FROM asset_intelligence.asset_degradation_analysis_results
                    WHERE asset_id = %s 
                      AND is_current = TRUE
                    ORDER BY degradation_type_code ASC
                """, (asset_id,))
            
            rows = cur.fetchall()
            
            if not rows:
                raise HTTPException(status_code=404, detail="No degradation analysis found for this asset")
            
            return [dict(row) for row in rows]
    
    finally:
        return_db_connection(conn)


@app.get("/asset/{asset_id}/criticality", response_model=CriticalityProfile)
async def get_asset_criticality(asset_id: str):
    """
    Get current criticality profile for an asset.
    """
    conn = get_db_connection()
    
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 
                    cp.profile_id,
                    cp.asset_id,
                    cp.operational_importance,
                    cp.service_population_impact,
                    cp.financial_impact_level,
                    cp.redundancy_level,
                    cp.safety_environmental_risk,
                    cp.strategic_importance,
                    cp.criticality_score,
                    cp.criticality_classification,
                    cp.confidence_level,
                    cp.reviewed_at as assessed_at,
                    wp.profile_name as weighting_profile_name
                FROM asset_intelligence.asset_criticality_profiles cp
                LEFT JOIN asset_intelligence.criticality_weighting_profiles wp 
                    ON cp.weighting_profile_id = wp.profile_id
                WHERE cp.asset_id = %s 
                  AND cp.is_current = TRUE
                LIMIT 1
            """, (asset_id,))
            
            row = cur.fetchone()
            
            if not row:
                raise HTTPException(status_code=404, detail="No criticality profile found for this asset")
            
            return dict(row)
    
    finally:
        return_db_connection(conn)


@app.get("/assets/high-risk", response_model=List[HighRiskAssetSummary])
async def get_high_risk_assets(
    horizon: int = Query(1, description="Time horizon (1, 3, or 5 years)"),
    min_classification: str = Query("HIGH", description="Minimum risk classification (HIGH or EXTREME)")
):
    """
    Get all HIGH or EXTREME risk assets.
    Default: 1-year horizon, HIGH and above.
    """
    if horizon not in [1, 3, 5]:
        raise HTTPException(status_code=400, detail="Horizon must be 1, 3, or 5 years")
    
    if min_classification not in ["HIGH", "EXTREME"]:
        raise HTTPException(status_code=400, detail="min_classification must be HIGH or EXTREME")
    
    conn = get_db_connection()
    
    try:
        with conn.cursor() as cur:
            if min_classification == "EXTREME":
                classifications = ['EXTREME']
            else:
                classifications = ['HIGH', 'EXTREME']
            
            cur.execute("""
                SELECT 
                    asset_id,
                    risk_classification,
                    risk_score,
                    criticality_score,
                    probability_of_failure,
                    rle_min_years,
                    rle_status,
                    calculated_at
                FROM asset_intelligence.asset_risk_assessment
                WHERE is_current = TRUE
                  AND time_horizon_years = %s
                  AND risk_classification = ANY(%s)
                ORDER BY 
                    CASE risk_classification
                        WHEN 'EXTREME' THEN 1
                        WHEN 'HIGH' THEN 2
                    END,
                    risk_score DESC
            """, (horizon, classifications))
            
            rows = cur.fetchall()
            
            return [dict(row) for row in rows]
    
    finally:
        return_db_connection(conn)


@app.get("/assets/statistics")
async def get_risk_statistics(
    horizon: int = Query(1, description="Time horizon (1, 3, or 5 years)")
):
    """
    Get risk statistics across all assets.
    """
    if horizon not in [1, 3, 5]:
        raise HTTPException(status_code=400, detail="Horizon must be 1, 3, or 5 years")
    
    conn = get_db_connection()
    
    try:
        with conn.cursor() as cur:
            # Count by classification
            cur.execute("""
                SELECT 
                    risk_classification,
                    COUNT(*) as count,
                    ROUND(AVG(risk_score)::numeric, 1) as avg_score,
                    ROUND(MIN(risk_score)::numeric, 1) as min_score,
                    ROUND(MAX(risk_score)::numeric, 1) as max_score
                FROM asset_intelligence.asset_risk_assessment
                WHERE is_current = TRUE
                  AND time_horizon_years = %s
                GROUP BY risk_classification
                ORDER BY 
                    CASE risk_classification
                        WHEN 'EXTREME' THEN 1
                        WHEN 'HIGH' THEN 2
                        WHEN 'MODERATE' THEN 3
                        WHEN 'LOW' THEN 4
                    END
            """, (horizon,))
            
            classification_stats = [dict(row) for row in cur.fetchall()]
            
            # Overall statistics
            cur.execute("""
                SELECT 
                    COUNT(*) as total_assets,
                    ROUND(AVG(risk_score)::numeric, 1) as avg_risk_score,
                    ROUND(AVG(criticality_score)::numeric, 1) as avg_criticality_score,
                    ROUND(AVG(probability_of_failure)::numeric, 3) as avg_pof
                FROM asset_intelligence.asset_risk_assessment
                WHERE is_current = TRUE
                  AND time_horizon_years = %s
            """, (horizon,))
            
            overall_stats = dict(cur.fetchone())
            
            return {
                "time_horizon_years": horizon,
                "classification_breakdown": classification_stats,
                "overall": overall_stats
            }
    
    finally:
        return_db_connection(conn)


@app.get("/health")
async def health_check():
    """
    Comprehensive health check endpoint with service status
    """
    health_status = {
        "status": "healthy",
        "database": "disconnected",
        "connection_pool": "uninitialized",
        "degradation_listener": "unknown",
        "risk_listener": "unknown",
        "risk_scheduler": "unknown",
        "timestamp": datetime.utcnow().isoformat()
    }
    
    status_code = 200
    
    # Check database
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.execute("SELECT COUNT(*) as count FROM asset_intelligence.asset_risk_assessment WHERE is_current = TRUE")
            result = cur.fetchone()
            asset_count = result['count'] if result else 0
        return_db_connection(conn)
        health_status["database"] = "connected"
        health_status["current_assets"] = asset_count
    except Exception as e:
        logger.error(f"Health check database error: {e}")
        health_status["database"] = "disconnected"
        health_status["database_error"] = str(e)
        status_code = 503
        health_status["status"] = "unhealthy"
    
    # Check connection pool
    global connection_pool
    if connection_pool:
        health_status["connection_pool"] = "initialized"
    else:
        health_status["connection_pool"] = "uninitialized"
        status_code = 503
        health_status["status"] = "degraded"
    
    # Check running services (basic check via subprocess)
    import subprocess
    try:
        result = subprocess.run(['pgrep', '-f', 'degradation_listener.py'], capture_output=True, text=True, timeout=2)
        health_status["degradation_listener"] = "running" if result.returncode == 0 else "stopped"
    except Exception:
        health_status["degradation_listener"] = "unknown"
    
    try:
        result = subprocess.run(['pgrep', '-f', 'risk_listener.py'], capture_output=True, text=True, timeout=2)
        health_status["risk_listener"] = "running" if result.returncode == 0 else "stopped"
    except Exception:
        health_status["risk_listener"] = "unknown"
    
    try:
        result = subprocess.run(['pgrep', '-f', 'risk_scheduler.py'], capture_output=True, text=True, timeout=2)
        health_status["risk_scheduler"] = "running" if result.returncode == 0 else "stopped"
    except Exception:
        health_status["risk_scheduler"] = "unknown"
    
    return JSONResponse(status_code=status_code, content=health_status)


if __name__ == "__main__":
    import uvicorn
    import sys

    # Initialize connection pool before starting server
    logger.info("Initializing API service...")
    if not init_connection_pool():
        logger.error("Failed to initialize connection pool. Exiting.")
        sys.exit(1)

    port = 8001
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])

    logger.info(f"Starting API server on port {port}...")
    try:
        uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
        cleanup()
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        cleanup()
        sys.exit(1)
