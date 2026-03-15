"""
Advanced Digital Twin Simulation Engine - REST API Router
Phase 35: Enterprise Platform - Digital Employees System

RESTful API endpoints for high-fidelity infrastructure simulation,
real-time monitoring, and predictive analytics.

Created: March 7, 2026
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum
import logging

from advanced_digital_twin_engine import (
    AdvancedDigitalTwinEngine,
    get_advanced_digital_twin_engine,
    SimulationType,
    SimulationStatus,
    EntityType,
    InfrastructureCondition
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/twin", tags=["Advanced Digital Twin"])


# ============================================================================
# PYDANTIC MODELS - REQUEST
# ============================================================================

class SimulationTypeEnum(str, Enum):
    """Simulation types"""
    INFRASTRUCTURE_FAILURE = "infrastructure_failure"
    TRAFFIC_FLOW = "traffic_flow"
    WATER_NETWORK = "water_network"
    POWER_GRID = "power_grid"
    URBAN_GROWTH = "urban_growth"
    EMERGENCY_RESPONSE = "emergency_response"


class SimulationStatusEnum(str, Enum):
    """Simulation status"""
    QUEUED = "queued"
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EntityTypeEnum(str, Enum):
    """Entity types"""
    ROAD = "road"
    BRIDGE = "bridge"
    BUILDING = "building"
    WATER_PIPE = "water_pipe"
    POWER_LINE = "power_line"
    SEWER = "sewer"
    TRAFFIC_LIGHT = "traffic_light"
    PUMP_STATION = "pump_station"
    SUBSTATION = "substation"


class SimulationRequest(BaseModel):
    """Request to run a simulation"""
    simulation_type: SimulationTypeEnum
    name: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    parameters: Dict[str, Any]
    environmental_model_id: Optional[int] = None
    
    class Config:
        schema_extra = {
            "example": {
                "simulation_type": "infrastructure_failure",
                "name": "Bridge Failure Scenario",
                "description": "Simulate failure of main downtown bridge",
                "parameters": {
                    "entity_id": 123,
                    "failure_mode": "complete_failure",
                    "environmental_conditions": {
                        "weather": "heavy_rain",
                        "time_of_day": "evening"
                    }
                }
            }
        }


class TrafficSimulationRequest(BaseModel):
    """Traffic flow simulation request"""
    name: str
    duration_hours: float = Field(default=4.0, ge=0.5, le=24.0)
    time_of_day: str = "afternoon"
    weather: Optional[str] = "clear"
    incident_locations: Optional[List[int]] = None


class WaterNetworkRequest(BaseModel):
    """Water network simulation request"""
    name: str
    time_of_day: str = "morning"
    demand_multiplier: float = Field(default=1.0, ge=0.1, le=3.0)
    pipe_failure_id: Optional[int] = None


class PowerGridRequest(BaseModel):
    """Power grid simulation request"""
    name: str
    time_of_day: str = "evening"
    load_multiplier: float = Field(default=1.0, ge=0.1, le=2.0)
    outage_location_id: Optional[int] = None


class UrbanGrowthRequest(BaseModel):
    """Urban growth simulation request"""
    name: str
    years_ahead: int = Field(default=10, ge=1, le=50)
    growth_scenario: str = "moderate"  # conservative, moderate, aggressive


class EntityStateUpdate(BaseModel):
    """Update entity state"""
    condition: Optional[str] = None
    operational_status: Optional[str] = None
    state_variables: Optional[Dict[str, Any]] = None
    load_factor: Optional[float] = Field(None, ge=0.0, le=1.0)


class PredictionRequest(BaseModel):
    """Request infrastructure predictions"""
    entity_ids: List[int]
    prediction_horizon_hours: int = Field(default=720, ge=1, le=8760)  # Default 30 days
    include_cascade_analysis: bool = False


# ============================================================================
# PYDANTIC MODELS - RESPONSE
# ============================================================================

class EntityResponse(BaseModel):
    """Entity information"""
    entity_id: int
    entity_type: str
    name: str
    condition: str
    operational_status: str
    criticality: str
    service_population: Optional[int]
    age_years: Optional[int]
    last_maintenance_date: Optional[datetime]
    connected_entities: List[int]


class SimulationResponse(BaseModel):
    """Simulation run information"""
    run_id: int
    tenant_id: int
    simulation_type: str
    name: str
    description: Optional[str]
    status: str
    progress_percent: Optional[float]
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    duration_seconds: Optional[float]
    parameters: Dict[str, Any]
    entities_simulated: Optional[int]
    states_recorded: Optional[int]
    key_findings: Optional[List[Dict[str, Any]]]


class SimulationResultResponse(BaseModel):
    """Simulation result details"""
    result_id: int
    run_id: int
    entity_id: Optional[int]
    entity_type: Optional[str]
    metric_name: str
    metric_value: Optional[float]
    result_type: str
    category: str
    severity: str
    details: Dict[str, Any]
    population_affected: Optional[int]
    economic_impact_usd: Optional[float]
    confidence_score: Optional[float]


class FailurePredictionResponse(BaseModel):
    """Infrastructure failure prediction"""
    entity_id: int
    entity_name: str
    entity_type: str
    failure_probability: float
    estimated_days_to_failure: int
    failure_mode: str
    impact_severity: str
    affected_entities: List[int]
    recommended_actions: List[str]
    confidence: float


class MaintenanceRecommendationResponse(BaseModel):
    """Maintenance recommendation"""
    entity_id: int
    priority: str
    recommended_timeframe: str
    failure_probability: float
    current_condition: str
    days_since_maintenance: int
    recommended_actions: List[str]
    estimated_cost_usd: int


class SystemWeaknessResponse(BaseModel):
    """System weakness information"""
    weakness_id: str
    category: str
    description: str
    affected_entities: List[int]
    risk_score: float
    potential_impact: str
    likelihood: str
    mitigation_recommendations: List[str]


class DashboardResponse(BaseModel):
    """Dashboard summary"""
    total_entities: int
    degraded_entities: int
    critical_entities: int
    total_simulations: int
    active_simulations: int
    simulations_last_week: int
    active_prediction_models: int
    avg_model_accuracy: Optional[float]
    avg_infrastructure_age: Optional[float]
    aging_assets: int
    high_risk_entities: List[EntityResponse]
    recent_predictions: List[FailurePredictionResponse]


class HealthResponse(BaseModel):
    """Engine health check"""
    status: str
    engine_available: bool
    database_connected: bool
    total_entities: int
    active_simulations: int
    prediction_models: int


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

def get_engine() -> AdvancedDigitalTwinEngine:
    """Get the advanced digital twin engine instance"""
    engine = get_advanced_digital_twin_engine()
    if not engine:
        raise HTTPException(status_code=503, detail="Advanced Digital Twin Engine not initialized")
    return engine


# ============================================================================
# SIMULATION ENDPOINTS
# ============================================================================

@router.post("/simulations", response_model=SimulationResponse, status_code=201)
async def run_simulation(
    request: SimulationRequest,
    background_tasks: BackgroundTasks,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Run a digital twin simulation
    
    - **simulation_type**: Type of simulation to run
    - **name**: Descriptive name for this simulation run
    - **parameters**: Simulation-specific parameters
    
    Returns simulation run information. Actual execution happens in background.
    """
    try:
        # Convert enum to SimulationType
        sim_type = SimulationType[request.simulation_type.upper()]
        
        # Default tenant_id (would come from JWT in production)
        tenant_id = 1
        
        # Run simulation
        simulation_run = await engine.run_simulation(
            tenant_id=tenant_id,
            simulation_type=sim_type,
            parameters=request.parameters,
            name=request.name
        )
        
        return SimulationResponse(
            run_id=simulation_run.run_id,
            tenant_id=simulation_run.tenant_id,
            simulation_type=simulation_run.simulation_type.value,
            name=simulation_run.name,
            description=simulation_run.description,
            status=simulation_run.status.value,
            progress_percent=None,
            start_time=simulation_run.start_time,
            end_time=simulation_run.end_time,
            duration_seconds=simulation_run.duration_seconds,
            parameters=simulation_run.parameters,
            entities_simulated=None,
            states_recorded=None,
            key_findings=None
        )
        
    except Exception as e:
        logger.error(f"Failed to run simulation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")


@router.post("/simulations/traffic", response_model=SimulationResponse, status_code=201)
async def run_traffic_simulation(
    request: TrafficSimulationRequest,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Run a traffic flow simulation
    
    Simulates traffic patterns, congestion, and flow dynamics across the road network.
    """
    try:
        tenant_id = 1
        
        parameters = {
            "duration_hours": request.duration_hours,
            "conditions": {
                "time_of_day": request.time_of_day,
                "weather": request.weather,
                "incident_nearby": request.incident_locations is not None
            }
        }
        
        simulation_run = await engine.run_simulation(
            tenant_id=tenant_id,
            simulation_type=SimulationType.TRAFFIC_FLOW,
            parameters=parameters,
            name=request.name
        )
        
        return SimulationResponse(
            run_id=simulation_run.run_id,
            tenant_id=simulation_run.tenant_id,
            simulation_type=simulation_run.simulation_type.value,
            name=simulation_run.name,
            description=f"Traffic simulation for {request.duration_hours} hours",
            status=simulation_run.status.value,
            progress_percent=None,
            start_time=simulation_run.start_time,
            end_time=simulation_run.end_time,
            duration_seconds=simulation_run.duration_seconds,
            parameters=simulation_run.parameters,
            entities_simulated=None,
            states_recorded=None,
            key_findings=None
        )
        
    except Exception as e:
        logger.error(f"Traffic simulation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/simulations/water", response_model=SimulationResponse, status_code=201)
async def run_water_network_simulation(
    request: WaterNetworkRequest,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Run a water network simulation
    
    Simulates water distribution, pressure, flow rates, and system adequacy.
    """
    try:
        tenant_id = 1
        
        parameters = {
            "demand_profile": {
                "time_of_day": request.time_of_day,
                "demand_multiplier": request.demand_multiplier
            },
            "failure_scenario": {
                "pipe_id": request.pipe_failure_id
            } if request.pipe_failure_id else None
        }
        
        simulation_run = await engine.run_simulation(
            tenant_id=tenant_id,
            simulation_type=SimulationType.WATER_NETWORK,
            parameters=parameters,
            name=request.name
        )
        
        return SimulationResponse(
            run_id=simulation_run.run_id,
            tenant_id=simulation_run.tenant_id,
            simulation_type=simulation_run.simulation_type.value,
            name=simulation_run.name,
            description="Water network hydraulic simulation",
            status=simulation_run.status.value,
            progress_percent=None,
            start_time=simulation_run.start_time,
            end_time=simulation_run.end_time,
            duration_seconds=simulation_run.duration_seconds,
            parameters=simulation_run.parameters,
            entities_simulated=None,
            states_recorded=None,
            key_findings=None
        )
        
    except Exception as e:
        logger.error(f"Water network simulation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/simulations/power", response_model=SimulationResponse, status_code=201)
async def run_power_grid_simulation(
    request: PowerGridRequest,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Run a power grid simulation
    
    Simulates electrical load flow, grid stability, and outage scenarios.
    """
    try:
        tenant_id = 1
        
        parameters = {
            "load_profile": {
                "time_of_day": request.time_of_day,
                "load_multiplier": request.load_multiplier
            },
            "outage_scenario": {
                "location_id": request.outage_location_id
            } if request.outage_location_id else None
        }
        
        simulation_run = await engine.run_simulation(
            tenant_id=tenant_id,
            simulation_type=SimulationType.POWER_GRID,
            parameters=parameters,
            name=request.name
        )
        
        return SimulationResponse(
            run_id=simulation_run.run_id,
            tenant_id=simulation_run.tenant_id,
            simulation_type=simulation_run.simulation_type.value,
            name=simulation_run.name,
            description="Power grid load flow simulation",
            status=simulation_run.status.value,
            progress_percent=None,
            start_time=simulation_run.start_time,
            end_time=simulation_run.end_time,
            duration_seconds=simulation_run.duration_seconds,
            parameters=simulation_run.parameters,
            entities_simulated=None,
            states_recorded=None,
            key_findings=None
        )
        
    except Exception as e:
        logger.error(f"Power grid simulation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/simulations/urban-growth", response_model=SimulationResponse, status_code=201)
async def run_urban_growth_simulation(
    request: UrbanGrowthRequest,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Run an urban growth simulation
    
    Projects city expansion, population growth, and infrastructure demands.
    """
    try:
        tenant_id = 1
        
        parameters = {
            "years_ahead": request.years_ahead,
            "growth_scenarios": {
                "scenario_type": request.growth_scenario,
                "aggressive_investment": request.growth_scenario == "aggressive",
                "conservative": request.growth_scenario == "conservative"
            }
        }
        
        simulation_run = await engine.run_simulation(
            tenant_id=tenant_id,
            simulation_type=SimulationType.URBAN_GROWTH,
            parameters=parameters,
            name=request.name
        )
        
        return SimulationResponse(
            run_id=simulation_run.run_id,
            tenant_id=simulation_run.tenant_id,
            simulation_type=simulation_run.simulation_type.value,
            name=simulation_run.name,
            description=f"Urban growth projection for {request.years_ahead} years",
            status=simulation_run.status.value,
            progress_percent=None,
            start_time=simulation_run.start_time,
            end_time=simulation_run.end_time,
            duration_seconds=simulation_run.duration_seconds,
            parameters=simulation_run.parameters,
            entities_simulated=None,
            states_recorded=None,
            key_findings=None
        )
        
    except Exception as e:
        logger.error(f"Urban growth simulation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/simulations", response_model=List[SimulationResponse])
async def list_simulations(
    status: Optional[SimulationStatusEnum] = None,
    simulation_type: Optional[SimulationTypeEnum] = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    List simulation runs
    
    - **status**: Filter by simulation status
    - **simulation_type**: Filter by simulation type
    - **limit**: Maximum number of results
    - **offset**: Results offset for pagination
    """
    try:
        tenant_id = 1
        
        # Build query
        query = "SELECT * FROM twin_simulation_runs WHERE tenant_id = $1"
        params = [tenant_id]
        param_count = 1
        
        if status:
            param_count += 1
            query += f" AND status = ${param_count}"
            params.append(status.value)
        
        if simulation_type:
            param_count += 1
            query += f" AND simulation_type = ${param_count}"
            params.append(simulation_type.value)
        
        query += f" ORDER BY start_time DESC LIMIT ${param_count + 1} OFFSET ${param_count + 2}"
        params.extend([limit, offset])
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            SimulationResponse(
                run_id=row['run_id'],
                tenant_id=row['tenant_id'],
                simulation_type=row['simulation_type'],
                name=row['name'],
                description=row['description'],
                status=row['status'],
                progress_percent=row['progress_percent'],
                start_time=row['start_time'],
                end_time=row['end_time'],
                duration_seconds=row['duration_seconds'],
                parameters=row['parameters'],
                entities_simulated=row['entities_simulated'],
                states_recorded=row['states_recorded'],
                key_findings=row['key_findings']
            )
            for row in rows
        ]
        
    except Exception as e:
        logger.error(f"Failed to list simulations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/simulations/{run_id}", response_model=SimulationResponse)
async def get_simulation(
    run_id: int,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Get simulation run details
    """
    try:
        row = await engine.db_pool.fetchrow("""
            SELECT * FROM twin_simulation_runs WHERE run_id = $1
        """, run_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="Simulation not found")
        
        return SimulationResponse(
            run_id=row['run_id'],
            tenant_id=row['tenant_id'],
            simulation_type=row['simulation_type'],
            name=row['name'],
            description=row['description'],
            status=row['status'],
            progress_percent=row['progress_percent'],
            start_time=row['start_time'],
            end_time=row['end_time'],
            duration_seconds=row['duration_seconds'],
            parameters=row['parameters'],
            entities_simulated=row['entities_simulated'],
            states_recorded=row['states_recorded'],
            key_findings=row['key_findings']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get simulation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/simulations/{run_id}", status_code=204)
async def cancel_simulation(
    run_id: int,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Cancel a running simulation
    """
    try:
        await engine.db_pool.execute("""
            UPDATE twin_simulation_runs
            SET status = 'cancelled', updated_at = NOW()
            WHERE run_id = $1 AND status IN ('queued', 'running')
        """, run_id)
        
        return None
        
    except Exception as e:
        logger.error(f"Failed to cancel simulation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# RESULTS ENDPOINTS
# ============================================================================

@router.get("/simulations/{run_id}/results", response_model=List[SimulationResultResponse])
async def get_simulation_results(
    run_id: int,
    severity: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = Query(default=100, le=500),
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Get simulation results
    
    - **severity**: Filter by severity (info, low, medium, high, critical)
    - **category**: Filter by result category
    - **limit**: Maximum number of results
    """
    try:
        query = "SELECT * FROM twin_simulation_results WHERE run_id = $1"
        params = [run_id]
        param_count = 1
        
        if severity:
            param_count += 1
            query += f" AND severity = ${param_count}"
            params.append(severity)
        
        if category:
            param_count += 1
            query += f" AND category = ${param_count}"
            params.append(category)
        
        query += f" ORDER BY severity DESC, metric_value DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            SimulationResultResponse(
                result_id=row['result_id'],
                run_id=row['run_id'],
                entity_id=row['entity_id'],
                entity_type=row['entity_type'],
                metric_name=row['metric_name'],
                metric_value=row['metric_value'],
                result_type=row['result_type'],
                category=row['category'],
                severity=row['severity'],
                details=row['details'],
                population_affected=row['population_affected'],
                economic_impact_usd=row['economic_impact_usd'],
                confidence_score=row['confidence_score']
            )
            for row in rows
        ]
        
    except Exception as e:
        logger.error(f"Failed to get simulation results: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/simulations/{run_id}/summary")
async def get_simulation_summary(
    run_id: int,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Get simulation summary statistics
    """
    try:
        result = await engine.db_pool.fetchval("""
            SELECT get_simulation_statistics($1)
        """, run_id)
        
        return result or {}
        
    except Exception as e:
        logger.error(f"Failed to get simulation summary: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ENTITIES ENDPOINTS
# ============================================================================

@router.get("/entities", response_model=List[EntityResponse])
async def list_entities(
    entity_type: Optional[EntityTypeEnum] = None,
    condition: Optional[str] = None,
    criticality: Optional[str] = None,
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    List digital twin entities
    
    - **entity_type**: Filter by entity type
    - **condition**: Filter by condition (excellent, good, fair, poor, critical, failed)
    - **criticality**: Filter by criticality (low, medium, high, critical)
    """
    try:
        tenant_id = 1
        
        query = "SELECT * FROM twin_entities WHERE tenant_id = $1"
        params = [tenant_id]
        param_count = 1
        
        if entity_type:
            param_count += 1
            query += f" AND entity_type = ${param_count}"
            params.append(entity_type.value)
        
        if condition:
            param_count += 1
            query += f" AND condition = ${param_count}"
            params.append(condition)
        
        if criticality:
            param_count += 1
            query += f" AND criticality = ${param_count}"
            params.append(criticality)
        
        query += f" ORDER BY criticality DESC, condition LIMIT ${param_count + 1} OFFSET ${param_count + 2}"
        params.extend([limit, offset])
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            EntityResponse(
                entity_id=row['entity_id'],
                entity_type=row['entity_type'],
                name=row['name'],
                condition=row['condition'],
                operational_status=row['operational_status'],
                criticality=row['criticality'],
                service_population=row['service_population'],
                age_years=row['age_years'],
                last_maintenance_date=row['last_maintenance_date'],
                connected_entities=row['connected_entities'] or []
            )
            for row in rows
        ]
        
    except Exception as e:
        logger.error(f"Failed to list entities: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/entities/{entity_id}", response_model=EntityResponse)
async def get_entity(
    entity_id: int,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Get entity details
    """
    try:
        row = await engine.db_pool.fetchrow("""
            SELECT * FROM twin_entities WHERE entity_id = $1
        """, entity_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="Entity not found")
        
        return EntityResponse(
            entity_id=row['entity_id'],
            entity_type=row['entity_type'],
            name=row['name'],
            condition=row['condition'],
            operational_status=row['operational_status'],
            criticality=row['criticality'],
            service_population=row['service_population'],
            age_years=row['age_years'],
            last_maintenance_date=row['last_maintenance_date'],
            connected_entities=row['connected_entities'] or []
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get entity: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/entities/{entity_id}/state", response_model=EntityResponse)
async def update_entity_state(
    entity_id: int,
    update: EntityStateUpdate,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Update entity operational state
    
    Typically called by IoT sensors or monitoring systems.
    """
    try:
        # Build update query
        updates = []
        params = []
        param_count = 0
        
        if update.condition:
            param_count += 1
            updates.append(f"condition = ${param_count}")
            params.append(update.condition)
        
        if update.operational_status:
            param_count += 1
            updates.append(f"operational_status = ${param_count}")
            params.append(update.operational_status)
        
        if update.state_variables:
            param_count += 1
            updates.append(f"current_state = current_state || ${param_count}::jsonb")
            params.append(update.state_variables)
        
        if update.load_factor is not None:
            param_count += 1
            updates.append(f"current_state = jsonb_set(current_state, '{{load_factor}}', ${param_count}::text::jsonb)")
            params.append(str(update.load_factor))
        
        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        params.append(entity_id)
        query = f"""
            UPDATE twin_entities
            SET {', '.join(updates)}, updated_at = NOW()
            WHERE entity_id = ${param_count + 1}
            RETURNING *
        """
        
        row = await engine.db_pool.fetchrow(query, *params)
        
        if not row:
            raise HTTPException(status_code=404, detail="Entity not found")
        
        return EntityResponse(
            entity_id=row['entity_id'],
            entity_type=row['entity_type'],
            name=row['name'],
            condition=row['condition'],
            operational_status=row['operational_status'],
            criticality=row['criticality'],
            service_population=row['service_population'],
            age_years=row['age_years'],
            last_maintenance_date=row['last_maintenance_date'],
            connected_entities=row['connected_entities'] or []
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update entity state: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# PREDICTIONS ENDPOINTS
# ============================================================================

@router.post("/predictions/failure", response_model=List[FailurePredictionResponse])
async def predict_infrastructure_failures(
    request: PredictionRequest,
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Predict infrastructure failures
    
    Uses ML models and simulation data to predict which infrastructure
    elements are at risk of failure.
    """
    try:
        tenant_id = 1
        predictions = []
        
        for entity_id in request.entity_ids:
            # Fetch entity
            entity = await engine._fetch_entity(entity_id)
            
            # Fetch historical data (simplified)
            historical_data = []
            
            # Generate prediction
            prediction = await engine.predictor.predict_infrastructure_stress(
                entity, historical_data
            )
            
            predictions.append(FailurePredictionResponse(
                entity_id=prediction.entity_id,
                entity_name=prediction.entity_name,
                entity_type=prediction.entity_type.value,
                failure_probability=prediction.failure_probability,
                estimated_days_to_failure=prediction.estimated_time_to_failure.days,
                failure_mode=prediction.failure_mode,
                impact_severity=prediction.impact_severity,
                affected_entities=prediction.affected_entities,
                recommended_actions=prediction.recommended_actions,
                confidence=prediction.confidence
            ))
        
        return predictions
        
    except Exception as e:
        logger.error(f"Failed to predict failures: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/predictions/maintenance", response_model=List[MaintenanceRecommendationResponse])
async def get_maintenance_priorities(
    limit: int = Query(default=20, le=100),
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Get prioritized maintenance recommendations
    
    Returns infrastructure elements that require maintenance, ranked by urgency.
    """
    try:
        rows = await engine.db_pool.fetch("""
            SELECT * FROM v_maintenance_priorities
            LIMIT $1
        """, limit)
        
        recommendations = []
        
        for row in rows:
            # Get detailed recommendation
            rec_json = await engine.db_pool.fetchval("""
                SELECT generate_maintenance_recommendation($1)
            """, row['entity_id'])
            
            recommendations.append(MaintenanceRecommendationResponse(
                entity_id=rec_json['entity_id'],
                priority=rec_json['priority'],
                recommended_timeframe=rec_json['recommended_timeframe'],
                failure_probability=float(rec_json['failure_probability']),
                current_condition=rec_json['current_condition'],
                days_since_maintenance=rec_json['days_since_maintenance'],
                recommended_actions=rec_json['recommended_actions'],
                estimated_cost_usd=rec_json['estimated_cost_usd']
            ))
        
        return recommendations
        
    except Exception as e:
        logger.error(f"Failed to get maintenance priorities: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/predictions/weaknesses", response_model=List[SystemWeaknessResponse])
async def detect_system_weaknesses(
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Detect systemic weaknesses in infrastructure
    
    Analyzes the entire infrastructure network to identify vulnerabilities.
    """
    try:
        tenant_id = 1
        
        # Fetch all entities
        rows = await engine.db_pool.fetch("""
            SELECT * FROM twin_entities WHERE tenant_id = $1
        """, tenant_id)
        
        entities = [engine._row_to_entity(row) for row in rows]
        
        # Fetch recent simulation results (placeholder)
        simulation_results = []
        
        # Detect weaknesses
        weaknesses = await engine.predictor.detect_system_weaknesses(
            entities, simulation_results
        )
        
        return [
            SystemWeaknessResponse(
                weakness_id=w.weakness_id,
                category=w.category,
                description=w.description,
                affected_entities=w.affected_entities,
                risk_score=w.risk_score,
                potential_impact=w.potential_impact,
                likelihood=w.likelihood,
                mitigation_recommendations=w.mitigation_recommendations
            )
            for w in weaknesses
        ]
        
    except Exception as e:
        logger.error(f"Failed to detect weaknesses: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# DASHBOARD ENDPOINTS
# ============================================================================

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    engine: AdvancedDigitalTwinEngine = Depends(get_engine)
):
    """
    Get comprehensive digital twin dashboard
    
    Returns overview of infrastructure health, simulations, and predictions.
    """
    try:
        tenant_id = 1
        
        # Get dashboard data
        dashboard_row = await engine.db_pool.fetchrow("""
            SELECT * FROM v_digital_twin_dashboard WHERE tenant_id = $1
        """, tenant_id)
        
        # Get high-risk entities
        high_risk_rows = await engine.db_pool.fetch("""
            SELECT * FROM v_high_risk_entities LIMIT 10
        """)
        
        high_risk_entities = [
            EntityResponse(
                entity_id=row['entity_id'],
                entity_type=row['entity_type'],
                name=row['name'],
                condition=row['condition'],
                operational_status=row['operational_status'],
                criticality=row['criticality'],
                service_population=row['service_population'],
                age_years=row['age_years'],
                last_maintenance_date=row['last_maintenance_date'],
                connected_entities=[]
            )
            for row in high_risk_rows
        ]
        
        return DashboardResponse(
            total_entities=dashboard_row['total_entities'],
            degraded_entities=dashboard_row['degraded_entities'],
            critical_entities=dashboard_row['critical_entities'],
            total_simulations=dashboard_row['total_simulations'],
            active_simulations=dashboard_row['active_simulations'],
            simulations_last_week=dashboard_row['simulations_last_week'],
            active_prediction_models=dashboard_row['active_models'],
            avg_model_accuracy=dashboard_row['avg_model_accuracy'],
            avg_infrastructure_age=dashboard_row['avg_infrastructure_age'],
            aging_assets=dashboard_row['aging_assets'],
            high_risk_entities=high_risk_entities,
            recent_predictions=[]  # Would populate with recent predictions
        )
        
    except Exception as e:
        logger.error(f"Failed to get dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health", response_model=HealthResponse)
async def health_check(engine: AdvancedDigitalTwinEngine = Depends(get_engine)):
    """
    Health check endpoint
    
    Returns engine status and basic statistics.
    """
    try:
        tenant_id = 1
        
        # Check database connection
        db_connected = True
        try:
            await engine.db_pool.fetchval("SELECT 1")
        except:
            db_connected = False
        
        # Get statistics
        total_entities = await engine.db_pool.fetchval("""
            SELECT COUNT(*) FROM twin_entities WHERE tenant_id = $1
        """, tenant_id)
        
        active_simulations = await engine.db_pool.fetchval("""
            SELECT COUNT(*) FROM twin_simulation_runs
            WHERE tenant_id = $1 AND status IN ('running', 'queued')
        """, tenant_id)
        
        prediction_models = await engine.db_pool.fetchval("""
            SELECT COUNT(*) FROM twin_prediction_models
            WHERE tenant_id = $1 AND is_active = TRUE
        """, tenant_id)
        
        return HealthResponse(
            status="healthy" if db_connected else "degraded",
            engine_available=True,
            database_connected=db_connected,
            total_entities=total_entities or 0,
            active_simulations=active_simulations or 0,
            prediction_models=prediction_models or 0
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return HealthResponse(
            status="unhealthy",
            engine_available=False,
            database_connected=False,
            total_entities=0,
            active_simulations=0,
            prediction_models=0
        )


# ============================================================================
# ROUTER METADATA
# ============================================================================

# Export router for registration
__all__ = ['router']
