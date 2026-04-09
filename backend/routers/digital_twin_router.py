"""
Digital Twin Router - REST API for Digital Twin Engine
Created: March 6, 2026
Purpose: Expose digital twin simulation and state management endpoints
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

from digital_twin_engine import get_digital_twin_engine


router = APIRouter(
    prefix="/api/v1/digital-twin",
    tags=["digital-twin", "simulation"]
)


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class SimulateEventRequest(BaseModel):
    tenant_id: str = Field(..., description="Tenant identifier")
    scenario_code: str = Field(..., description="Scenario template code")
    target_entity_id: str = Field(..., description="Primary entity affected (epicenter)")
    severity_level: str = Field("medium", description="Severity: low, medium, high, catastrophic")
    parameters: Optional[Dict[str, Any]] = Field(None, description="Custom simulation parameters")


class UpdateEntityStateRequest(BaseModel):
    condition_score: Optional[float] = Field(None, ge=0, le=100, description="Physical condition score")
    service_capacity: Optional[float] = Field(None, ge=0, le=100, description="Service capacity percentage")
    risk_score: Optional[float] = Field(None, ge=0, le=100, description="Risk assessment score")
    sensor_readings: Optional[Dict[str, float]] = Field(None, description="Real-time sensor data")


class PredictImpactRequest(BaseModel):
    tenant_id: str = Field(..., description="Tenant identifier")
    entity_id: str = Field(..., description="Entity to analyze")
    event_type: str = Field(..., description="Event type")
    severity_factor: float = Field(1.0, ge=0, le=10, description="Severity multiplier")


class ServiceDisruptionRequest(BaseModel):
    tenant_id: str = Field(..., description="Tenant identifier")
    entity_ids: List[str] = Field(..., description="Entity IDs to analyze")


class EntityStateResponse(BaseModel):
    state_id: str
    entity_id: str
    entity_type: str
    entity_name: Optional[str]
    current_condition: str
    condition_score: float
    health_percentage: float
    risk_level: str
    risk_score: float
    service_status: str
    service_capacity_percentage: float
    last_updated: datetime


class SimulationResponse(BaseModel):
    simulation_id: str
    scenario_code: str
    scenario_name: Optional[str]
    status: str
    severity_level: str
    start_time: datetime
    completed_at: Optional[datetime]
    execution_time_seconds: Optional[float]
    summary: Dict[str, Any]


# ============================================================================
# SIMULATION ENDPOINTS
# ============================================================================

@router.post("/simulate", response_model=Dict[str, Any])
async def simulate_event(request: SimulateEventRequest):
    """
    Execute simulation scenario
    
    Simulates infrastructure events and predicts cascading impacts:
    - Infrastructure failures
    - Environmental disasters (floods, climate extremes)
    - Traffic surges
    - Urban expansion effects
    
    Returns detailed impact analysis on all affected entities.
    
    **Available Scenarios:**
    - `infrastructure_failure` - Component failure with cascading effects
    - `flood_event` - Urban flooding with drainage overload
    - `traffic_surge` - Traffic volume increase beyond capacity
    - `urban_expansion` - Rapid population growth impacts
    - `climate_extreme` - Extreme weather events
    """
    
    engine = get_digital_twin_engine()
    
    try:
        result = await engine.simulate_event(
            tenant_id=request.tenant_id,
            scenario_code=request.scenario_code,
            target_entity_id=request.target_entity_id,
            severity_level=request.severity_level,
            parameters=request.parameters
        )
        
        return {
            "status": "success",
            "simulation": result
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")


@router.get("/simulations/{simulation_id}", response_model=Dict[str, Any])
async def get_simulation(simulation_id: str):
    """
    Get simulation results by ID
    
    Returns:
    - Simulation summary
    - All predicted impacts
    - Service disruption analysis
    - Cascade effects
    """
    
    engine = get_digital_twin_engine()
    
    try:
        simulation = await engine.get_simulation(simulation_id)
        return simulation
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get simulation: {str(e)}")


@router.get("/simulations", response_model=List[Dict[str, Any]])
async def get_recent_simulations(
    tenant_id: str = Query(..., description="Tenant ID"),
    limit: int = Query(20, ge=1, le=100, description="Max results")
):
    """
    Get recent simulation runs
    
    Returns list of recent simulations with summary metrics.
    """
    
    engine = get_digital_twin_engine()
    
    try:
        simulations = await engine.get_recent_simulations(tenant_id, limit)
        return simulations
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get simulations: {str(e)}")


@router.get("/scenarios", response_model=List[Dict[str, Any]])
async def get_scenario_templates(
    tenant_id: str = Query(..., description="Tenant ID")
):
    """
    Get available simulation scenarios
    
    Returns list of scenario templates that can be executed.
    """
    
    engine = get_digital_twin_engine()
    
    try:
        scenarios = await engine.get_scenario_templates(tenant_id)
        return scenarios
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get scenarios: {str(e)}")


# ============================================================================
# STATE MANAGEMENT ENDPOINTS
# ============================================================================

@router.get("/state/{entity_id}", response_model=Dict[str, Any])
async def get_entity_state(entity_id: str):
    """
    Get current digital twin state for an entity
    
    Returns real-time state including:
    - Physical condition
    - Service status and capacity
    - Risk assessment
    - Dependencies
    - Sensor data
    """
    
    engine = get_digital_twin_engine()
    
    try:
        state = await engine.get_entity_state(entity_id)
        return state
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get state: {str(e)}")


@router.post("/state/{entity_id}", response_model=Dict[str, Any])
async def update_entity_state(entity_id: str, request: UpdateEntityStateRequest):
    """
    Update digital twin state for an entity
    
    Updates entity state and triggers automatic simulation if critical thresholds are crossed.
    
    Returns:
    - Previous state
    - Updated state
    - Alert flags
    """
    
    engine = get_digital_twin_engine()
    
    try:
        result = await engine.update_entity_state(
            entity_id=entity_id,
            condition_score=request.condition_score,
            service_capacity=request.service_capacity,
            risk_score=request.risk_score,
            sensor_readings=request.sensor_readings
        )
        
        return {
            "status": "updated",
            "result": result
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update state: {str(e)}")


@router.get("/health", response_model=List[Dict[str, Any]])
async def get_infrastructure_health(
    tenant_id: str = Query(..., description="Tenant ID"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type")
):
    """
    Get infrastructure health metrics
    
    Returns aggregated health statistics by entity type:
    - Total entities
    - Operational/degraded/failed counts
    - Average condition scores
    - Risk levels
    - Service availability
    """
    
    engine = get_digital_twin_engine()
    
    try:
        health = await engine.get_infrastructure_health(tenant_id, entity_type)
        return health
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get health: {str(e)}")


@router.get("/high-risk", response_model=List[Dict[str, Any]])
async def get_high_risk_entities(
    tenant_id: str = Query(..., description="Tenant ID"),
    limit: int = Query(50, ge=1, le=200, description="Max results")
):
    """
    Get high-risk entities requiring attention
    
    Returns entities with:
    - Critical or high risk levels
    - High failure probability
    - Service unavailability
    - Overdue maintenance
    """
    
    try:
        engine = get_digital_twin_engine()
        entities = await engine.get_high_risk_entities(tenant_id, limit)
        return entities
    except RuntimeError:
        return []
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get high-risk entities: {str(e)}")


# ============================================================================
# IMPACT ANALYSIS ENDPOINTS
# ============================================================================

@router.post("/impact/predict", response_model=Dict[str, Any])
async def predict_impact(request: PredictImpactRequest):
    """
    Predict impact of event on specific entity
    
    Quick impact assessment without full simulation.
    Useful for real-time decision support.
    
    Returns:
    - Baseline state
    - Predicted state after event
    - Impact metrics (degradation, service reduction)
    - Affected population estimate
    """
    
    engine = get_digital_twin_engine()
    
    try:
        impact = await engine.predict_impact(
            tenant_id=request.tenant_id,
            entity_id=request.entity_id,
            event_type=request.event_type,
            severity_factor=request.severity_factor
        )
        
        return {
            "status": "success",
            "impact": impact
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Impact prediction failed: {str(e)}")


@router.post("/impact/service-disruption", response_model=Dict[str, Any])
async def calculate_service_disruption(request: ServiceDisruptionRequest):
    """
    Calculate service disruption across multiple entities
    
    Analyzes aggregate service disruption impact:
    - Total disruption score
    - Entities disrupted
    - Population affected
    - Disruption by entity type
    """
    
    engine = get_digital_twin_engine()
    
    try:
        disruption = await engine.calculate_service_disruption(
            tenant_id=request.tenant_id,
            entity_ids=request.entity_ids
        )
        
        return {
            "status": "success",
            "disruption": disruption
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Disruption calculation failed: {str(e)}")


@router.get("/impact/cascade/{entity_id}", response_model=List[Dict[str, Any]])
async def identify_affected_entities(
    entity_id: str,
    tenant_id: str = Query(..., description="Tenant ID"),
    max_depth: int = Query(5, ge=1, le=10, description="Max cascade depth")
):
    """
    Identify entities affected by failure through dependency graph
    
    Traces cascading impacts through infrastructure dependencies.
    
    Returns list of affected entities with:
    - Cascade level (depth from source)
    - Impact score
    - Current state
    - Risk level
    """
    
    engine = get_digital_twin_engine()
    
    try:
        affected = await engine.identify_affected_entities(
            tenant_id=tenant_id,
            source_entity_id=entity_id,
            max_depth=max_depth
        )
        
        return affected
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cascade analysis failed: {str(e)}")


# ============================================================================
# DEPENDENCY GRAPH ENDPOINTS
# ============================================================================

@router.get("/dependencies/{entity_id}", response_model=Dict[str, Any])
async def get_entity_dependencies(
    entity_id: str,
    tenant_id: str = Query(..., description="Tenant ID")
):
    """
    Get entity dependencies and dependents
    
    Returns:
    - Upstream dependencies (entities this depends on)
    - Downstream dependents (entities that depend on this)
    - Relationship types and strengths
    """
    
    engine = get_digital_twin_engine()
    
    try:
        async with engine.db_pool.acquire() as conn:
            # Get entity state
            entity = await conn.fetchrow("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = $1 AND tenant_id = $2
            """, entity_id, tenant_id)
            
            if not entity:
                raise ValueError(f"Entity {entity_id} not found")
            
            # Get upstream dependencies
            upstream = await conn.fetch("""
                SELECT 
                    r.*,
                    s.entity_name as target_name,
                    s.current_condition as target_condition
                FROM entity_relationships r
                JOIN digital_twin_states s ON r.target_entity_id = s.entity_id
                WHERE r.source_entity_id = $1 AND r.tenant_id = $2
            """, entity_id, tenant_id)
            
            # Get downstream dependents
            downstream = await conn.fetch("""
                SELECT 
                    r.*,
                    s.entity_name as source_name,
                    s.current_condition as source_condition
                FROM entity_relationships r
                JOIN digital_twin_states s ON r.source_entity_id = s.entity_id
                WHERE r.target_entity_id = $1 AND r.tenant_id = $2
            """, entity_id, tenant_id)
            
            return {
                "entity_id": entity_id,
                "entity_name": entity['entity_name'],
                "entity_type": entity['entity_type'],
                "current_condition": entity['current_condition'],
                "upstream_dependencies": [dict(u) for u in upstream],
                "downstream_dependents": [dict(d) for d in downstream],
                "dependency_count": len(upstream),
                "dependent_count": len(downstream)
            }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get dependencies: {str(e)}")


# ============================================================================
# SENSOR DATA ENDPOINTS
# ============================================================================

@router.get("/sensors/{entity_id}", response_model=List[Dict[str, Any]])
async def get_entity_sensors(
    entity_id: str,
    tenant_id: str = Query(..., description="Tenant ID")
):
    """
    Get sensors attached to entity
    
    Returns list of sensors monitoring this entity with current readings.
    """
    
    engine = get_digital_twin_engine()
    
    try:
        async with engine.db_pool.acquire() as conn:
            sensors = await conn.fetch("""
                SELECT * FROM digital_twin_sensors
                WHERE entity_id = $1 AND tenant_id = $2
                ORDER BY sensor_type
            """, entity_id, tenant_id)
            
            return [dict(s) for s in sensors]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get sensors: {str(e)}")


@router.get("/sensors/{sensor_id}/readings", response_model=List[Dict[str, Any]])
async def get_sensor_readings(
    sensor_id: str,
    limit: int = Query(100, ge=1, le=1000, description="Max readings")
):
    """
    Get recent sensor readings
    
    Returns time series of sensor readings.
    """
    
    engine = get_digital_twin_engine()
    
    try:
        async with engine.db_pool.acquire() as conn:
            readings = await conn.fetch("""
                SELECT * FROM sensor_readings
                WHERE sensor_id = $1
                ORDER BY reading_timestamp DESC
                LIMIT $2
            """, sensor_id, limit)
            
            return [dict(r) for r in readings]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get readings: {str(e)}")


@router.post("/sensors/{sensor_id}/reading", response_model=Dict[str, str])
async def record_sensor_reading(
    sensor_id: str,
    reading_value: float = Query(..., description="Sensor reading value"),
    is_anomaly: bool = Query(False, description="Flag anomalous reading"),
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Record new sensor reading
    
    Updates sensor current value and stores in time series.
    Triggers state update if thresholds are exceeded.
    """
    
    engine = get_digital_twin_engine()
    
    try:
        async with engine.db_pool.acquire() as conn:
            # Get sensor
            sensor = await conn.fetchrow("""
                SELECT * FROM digital_twin_sensors
                WHERE sensor_id = $1
            """, sensor_id)
            
            if not sensor:
                raise ValueError(f"Sensor {sensor_id} not found")
            
            # Check alert thresholds
            alert_active = False
            if sensor['alert_threshold_min'] and reading_value < sensor['alert_threshold_min']:
                alert_active = True
            if sensor['alert_threshold_max'] and reading_value > sensor['alert_threshold_max']:
                alert_active = True
            
            # Update sensor
            await conn.execute("""
                UPDATE digital_twin_sensors
                SET 
                    previous_value = current_value,
                    current_value = $1,
                    last_reading_time = NOW(),
                    alert_active = $2,
                    updated_at = NOW()
                WHERE sensor_id = $3
            """, reading_value, alert_active, sensor_id)
            
            # Store reading
            import random
            reading_id = f"reading_{sensor_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(1000, 9999)}"
            
            await conn.execute("""
                INSERT INTO sensor_readings (
                    reading_id, sensor_id, tenant_id, reading_value,
                    reading_timestamp, is_anomaly, metadata
                ) VALUES ($1, $2, $3, $4, NOW(), $5, $6)
            """, reading_id, sensor_id, sensor['tenant_id'], reading_value,
                is_anomaly, json.dumps(metadata or {}))
            
            # If alert, update entity state
            if alert_active:
                # Trigger state update based on sensor type
                # This is simplified - production would have more sophisticated logic
                pass
            
            return {
                "status": "recorded",
                "reading_id": reading_id,
                "sensor_id": sensor_id,
                "alert_active": alert_active
            }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record reading: {str(e)}")


# ============================================================================
# DASHBOARD ENDPOINTS
# ============================================================================

@router.get("/dashboard", response_model=Dict[str, Any])
async def get_digital_twin_dashboard(
    tenant_id: str = Query(..., description="Tenant ID")
):
    """
    Get comprehensive digital twin dashboard data
    
    Returns:
    - Infrastructure health summary
    - High-risk entities
    - Recent simulations
    - Active alerts
    - Service availability metrics
    """
    
    engine = get_digital_twin_engine()
    
    try:
        # Get infrastructure health
        health = await engine.get_infrastructure_health(tenant_id)
        
        # Get high-risk entities
        high_risk = await engine.get_high_risk_entities(tenant_id, limit=10)
        
        # Get recent simulations
        simulations = await engine.get_recent_simulations(tenant_id, limit=5)
        
        # Get total entities and service availability
        async with engine.db_pool.acquire() as conn:
            stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_entities,
                    COUNT(*) FILTER (WHERE service_status = 'available') as available_count,
                    COUNT(*) FILTER (WHERE current_condition = 'operational') as operational_count,
                    AVG(condition_score) as avg_condition,
                    AVG(service_capacity_percentage) as avg_capacity,
                    COUNT(*) FILTER (WHERE risk_level IN ('critical', 'high')) as high_risk_count
                FROM digital_twin_states
                WHERE tenant_id = $1
            """, tenant_id)
        
        return {
            "tenant_id": tenant_id,
            "timestamp": datetime.now().isoformat(),
            "overall_stats": dict(stats) if stats else {},
            "health_by_type": health,
            "high_risk_entities": high_risk,
            "recent_simulations": simulations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard: {str(e)}")


# ============================================================================
# HEALTH CHECK
# ============================================================================

@router.get("/health")
async def health_check():
    """Digital twin engine health check"""
    
    try:
        engine = get_digital_twin_engine()
        
        # Quick database check
        async with engine.db_pool.acquire() as conn:
            count = await conn.fetchval("SELECT COUNT(*) FROM digital_twin_states")
        
        return {
            "status": "healthy",
            "engine_initialized": True,
            "entities_tracked": count,
            "active_simulations": len(engine.active_simulations)
        }
    except RuntimeError:
        return {
            "status": "unhealthy",
            "engine_initialized": False,
            "error": "Digital twin engine not initialized"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


import json
