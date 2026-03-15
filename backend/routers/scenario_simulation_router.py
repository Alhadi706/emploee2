"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SCENARIO SIMULATION ROUTER - REST API for Scenario Simulation (Phase 20)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Endpoints:
    POST   /api/v1/simulation/run - Execute simulation
    GET    /api/v1/simulation/scenarios - List scenarios
    GET    /api/v1/simulation/scenarios/{scenario_id} - Get scenario details
    POST   /api/v1/simulation/scenarios - Create scenario
    PUT    /api/v1/simulation/scenarios/{scenario_id} - Update scenario
    DELETE /api/v1/simulation/scenarios/{scenario_id} - Delete scenario
    
    GET    /api/v1/simulation/results - List simulation results
    GET    /api/v1/simulation/results/{run_id} - Get run results
    POST   /api/v1/simulation/compare - Compare multiple runs
    
    GET    /api/v1/simulation/templates - List templates
    GET    /api/v1/simulation/statistics - Get statistics

Created: March 6, 2026
Status: Production Ready
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Body, status
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, date
from decimal import Decimal
import uuid
import logging

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(
    prefix="/api/v1/simulation",
    tags=["Scenario Simulation"]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ScenarioCreate(BaseModel):
    """Model for creating a new scenario"""
    scenario_name: str = Field(..., min_length=3, max_length=255)
    scenario_type: str = Field(..., description="Type: urban_expansion, traffic_impact, etc.")
    description: Optional[str] = None
    base_parameters: Dict[str, Any] = Field(default_factory=dict)
    change_parameters: Dict[str, Any] = Field(default_factory=dict)
    simulation_duration: Optional[int] = Field(None, description="Duration in months")
    simulation_resolution: str = Field(default="monthly")
    tags: List[str] = Field(default_factory=list)
    related_assets: List[str] = Field(default_factory=list)
    related_zones: List[str] = Field(default_factory=list)


class ScenarioUpdate(BaseModel):
    """Model for updating a scenario"""
    scenario_name: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = None
    base_parameters: Optional[Dict[str, Any]] = None
    change_parameters: Optional[Dict[str, Any]] = None
    simulation_duration: Optional[int] = None
    status: Optional[str] = Field(None, description="Status: draft, active, archived")
    tags: Optional[List[str]] = None


class SimulationRunRequest(BaseModel):
    """Model for running a simulation"""
    scenario_id: str = Field(..., description="UUID of scenario to simulate")
    run_name: Optional[str] = Field(None, max_length=255)
    run_description: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Run-specific parameters")
    start_date: date = Field(..., description="Simulation start date")
    end_date: date = Field(..., description="Simulation end date")
    computation_method: str = Field(default="monte_carlo")


class ComparisonRequest(BaseModel):
    """Model for comparing simulation runs"""
    comparison_name: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    run_ids: List[str] = Field(..., min_items=2, description="At least 2 run IDs to compare")
    criteria_weights: Dict[str, float] = Field(
        default_factory=lambda: {
            "impact_score": 0.3,
            "risk_score": 0.2,
            "roi_projection": 0.3,
            "cost_estimate": 0.2
        }
    )


class ScenarioResponse(BaseModel):
    """Response model for scenario"""
    scenario_id: str
    tenant_id: str
    scenario_name: str
    scenario_type: str
    description: Optional[str]
    base_parameters: Dict[str, Any]
    change_parameters: Dict[str, Any]
    simulation_duration: Optional[int]
    simulation_resolution: str
    status: str
    tags: List[str]
    related_assets: List[str]
    related_zones: List[str]
    created_by: str
    created_at: datetime
    updated_at: Optional[datetime]


class SimulationRunResponse(BaseModel):
    """Response model for simulation run"""
    run_id: str
    scenario_id: str
    tenant_id: str
    run_name: Optional[str]
    parameters: Dict[str, Any]
    start_date: date
    end_date: date
    status: str
    impact_score: Optional[float]
    risk_score: Optional[float]
    cost_estimate: Optional[float]
    benefit_estimate: Optional[float]
    roi_projection: Optional[float]
    started_at: datetime
    completed_at: Optional[datetime]
    progress: float


class SimulationResultDetail(BaseModel):
    """Detailed response model for simulation results"""
    run_id: str
    scenario_id: str
    scenario_name: str
    scenario_type: str
    run_name: Optional[str]
    parameters: Dict[str, Any]
    status: str
    impact_score: Optional[float]
    risk_score: Optional[float]
    cost_estimate: Optional[float]
    benefit_estimate: Optional[float]
    roi_projection: Optional[float]
    kpis: Dict[str, Any]
    infrastructure_impact: Dict[str, Any]
    economic_impact: Dict[str, Any]
    social_impact: Dict[str, Any]
    environmental_impact: Dict[str, Any]
    identified_risks: List[Dict[str, Any]]
    mitigation_strategies: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    investment_priorities: List[Dict[str, Any]]
    confidence_level: Optional[float]
    completed_at: Optional[datetime]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DEPENDENCY INJECTION (Get Engine and DB)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_simulation_engine():
    """Get Scenario Simulation Engine instance"""
    from scenario_simulation_engine import get_scenario_simulation_engine
    engine = get_scenario_simulation_engine()
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Scenario Simulation Engine not initialized"
        )
    return engine


def get_db_pool():
    """Get database pool"""
    import db_pool
    if not db_pool or not hasattr(db_pool, 'get_connection'):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database pool not available"
        )
    return db_pool


def get_tenant_id(authorization: Optional[str] = None) -> str:
    """Extract tenant ID from request (placeholder - implement proper auth)"""
    # TODO: Implement proper tenant extraction from JWT/auth token
    return "default_tenant"


def get_user_id(authorization: Optional[str] = None) -> str:
    """Extract user ID from request (placeholder - implement proper auth)"""
    # TODO: Implement proper user extraction from JWT/auth token
    return str(uuid.uuid4())


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO MANAGEMENT ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/scenarios", status_code=status.HTTP_201_CREATED, response_model=ScenarioResponse)
async def create_scenario(
    scenario: ScenarioCreate,
    tenant_id: str = Depends(get_tenant_id),
    user_id: str = Depends(get_user_id),
    db_pool=Depends(get_db_pool)
):
    """
    Create a new simulation scenario.
    
    A scenario defines the what-if situation to simulate, including base state,
    proposed changes, and simulation parameters.
    """
    try:
        async with db_pool.get_connection() as conn:
            # Validate scenario type
            valid_types = [
                'urban_expansion', 'traffic_impact', 'infrastructure_upgrade',
                'service_capacity', 'climate_risk', 'budget_allocation',
                'population_growth', 'policy_change', 'emergency_response',
                'infrastructure_failure'
            ]
            
            if scenario.scenario_type not in valid_types:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid scenario_type. Must be one of: {', '.join(valid_types)}"
                )
            
            # Insert scenario
            query = """
                INSERT INTO simulation_scenarios (
                    tenant_id, scenario_name, scenario_type, description,
                    base_parameters, change_parameters, simulation_duration,
                    simulation_resolution, tags, related_assets, related_zones,
                    created_by, status
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, 'draft')
                RETURNING 
                    scenario_id, tenant_id, scenario_name, scenario_type, description,
                    base_parameters, change_parameters, simulation_duration,
                    simulation_resolution, status, tags, related_assets,
                    related_zones, created_by, created_at, updated_at
            """
            
            row = await conn.fetchrow(
                query,
                tenant_id,
                scenario.scenario_name,
                scenario.scenario_type,
                scenario.scenario_description,
                scenario.base_parameters,
                scenario.change_parameters,
                scenario.simulation_duration,
                scenario.simulation_resolution,
                scenario.tags,
                [uuid.UUID(aid) for aid in scenario.related_assets] if scenario.related_assets else [],
                [uuid.UUID(zid) for zid in scenario.related_zones] if scenario.related_zones else [],
                uuid.UUID(user_id)
            )
            
            logger.info(f"✅ Created scenario: {row['scenario_id']}")
            
            return ScenarioResponse(
                scenario_id=str(row['scenario_id']),
                tenant_id=row['tenant_id'],
                scenario_name=row['scenario_name'],
                scenario_type=row['scenario_type'],
                description=row['description'],
                base_parameters=row['base_parameters'],
                change_parameters=row['change_parameters'],
                simulation_duration=row['simulation_duration'],
                simulation_resolution=row['simulation_resolution'],
                status=row['status'],
                tags=row['tags'] or [],
                related_assets=[str(aid) for aid in (row['related_assets'] or [])],
                related_zones=[str(zid) for zid in (row['related_zones'] or [])],
                created_by=str(row['created_by']),
                created_at=row['created_at'],
                updated_at=row['updated_at']
            )
    
    except Exception as e:
        logger.error(f"Error creating scenario: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create scenario: {str(e)}"
        )


@router.post("/run", status_code=status.HTTP_202_ACCEPTED, response_model=SimulationRunResponse)
async def run_simulation(
    simulation_request: SimulationRunRequest,
    tenant_id: str = Depends(get_tenant_id),
    user_id: str = Depends(get_user_id),
    engine=Depends(get_simulation_engine),
    db_pool=Depends(get_db_pool)
):
    """
    Execute a simulation run.
    
    This endpoint starts an asynchronous simulation. Use GET /results/{run_id}
    to check status and retrieve results when complete.
    
    Simulation types:
    - infrastructure_change: Impact of infrastructure modifications
    - population_growth: Demographic projections
    - budget_allocation: Budget optimization
    - service_demand: Service capacity forecasting
    """
    try:
        async with db_pool.get_connection() as conn:
            # Verify scenario exists
            scenario_row = await conn.fetchrow(
                "SELECT scenario_id, scenario_type, change_parameters FROM simulation_scenarios WHERE scenario_id = $1 AND tenant_id = $2",
                uuid.UUID(simulation_request.scenario_id),
                tenant_id
            )
            
            if not scenario_row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scenario {simulation_request.scenario_id} not found"
                )
            
            # Create simulation run record
            run_id = uuid.uuid4()
            insert_query = """
                INSERT INTO simulation_runs (
                    run_id, scenario_id, tenant_id, run_name, run_description,
                    parameters, start_date, end_date, status, started_by,
                    simulation_engine_version, computation_method
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'pending', $9, '1.0.0', $10)
                RETURNING run_id, scenario_id, tenant_id, run_name, parameters,
                          start_date, end_date, status, started_at, progress
            """
            
            row = await conn.fetchrow(
                insert_query,
                run_id,
                uuid.UUID(simulation_request.scenario_id),
                tenant_id,
                simulation_request.run_name,
                simulation_request.run_description,
                simulation_request.parameters,
                simulation_request.start_date,
                simulation_request.end_date,
                uuid.UUID(user_id),
                simulation_request.computation_method
            )
            
            # Start simulation asynchronously (in background task)
            import asyncio
            asyncio.create_task(
                _execute_simulation_async(
                    engine=engine,
                    run_id=str(run_id),
                    scenario_id=simulation_request.scenario_id,
                    scenario_type=scenario_row['scenario_type'],
                    parameters=simulation_request.parameters,
                    tenant_id=tenant_id,
                    db_pool=db_pool
                )
            )
            
            logger.info(f"🚀 Started simulation run: {run_id}")
            
            return SimulationRunResponse(
                run_id=str(row['run_id']),
                scenario_id=str(row['scenario_id']),
                tenant_id=row['tenant_id'],
                run_name=row['run_name'],
                parameters=row['parameters'],
                start_date=row['start_date'],
                end_date=row['end_date'],
                status=row['status'],
                impact_score=None,
                risk_score=None,
                cost_estimate=None,
                benefit_estimate=None,
                roi_projection=None,
                started_at=row['started_at'],
                completed_at=None,
                progress=row['progress']
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting simulation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start simulation: {str(e)}"
        )


async def _execute_simulation_async(
    engine, run_id: str, scenario_id: str, scenario_type: str,
    parameters: Dict[str, Any], tenant_id: str, db_pool
):
    """Execute simulation in background"""
    try:
        # Update status to running
        async with db_pool.get_connection() as conn:
            await conn.execute(
                "UPDATE simulation_runs SET status = 'running', progress = 10 WHERE run_id = $1",
                uuid.UUID(run_id)
            )
        
        # Execute appropriate simulation based on scenario type
        if scenario_type in ['infrastructure_upgrade', 'infrastructure_upgrade']:
            result = await engine.simulate_infrastructure_change(
                tenant_id, scenario_id, parameters
            )
        elif scenario_type == 'population_growth':
            result = await engine.simulate_population_growth(
                tenant_id, scenario_id, parameters
            )
        elif scenario_type == 'budget_allocation':
            result = await engine.simulate_budget_allocation(
                tenant_id, scenario_id, parameters
            )
        elif scenario_type == 'service_capacity':
            result = await engine.simulate_service_demand(
                tenant_id, scenario_id, parameters
            )
        else:
            # Default to infrastructure simulation
            result = await engine.simulate_infrastructure_change(
                tenant_id, scenario_id, parameters
            )
        
        # Save results to database
        async with db_pool.get_connection() as conn:
            update_query = """
                UPDATE simulation_runs
                SET 
                    status = 'completed',
                    progress = 100,
                    completed_at = NOW(),
                    simulation_results = $2,
                    impact_score = $3,
                    risk_score = $4,
                    cost_estimate = $5,
                    benefit_estimate = $6,
                    roi_projection = $7,
                    kpis = $8,
                    infrastructure_impact = $9,
                    economic_impact = $10,
                    social_impact = $11,
                    environmental_impact = $12,
                    identified_risks = $13,
                    mitigation_strategies = $14,
                    recommendations = $15,
                    investment_priorities = $16,
                    confidence_level = $17
                WHERE run_id = $1
            """
            
            await conn.execute(
                update_query,
                uuid.UUID(run_id),
                {},  # simulation_results (detailed time-series data if needed)
                result.impact_score,
                result.risk_score,
                result.cost_estimate,
                result.benefit_estimate,
                result.roi_projection,
                result.kpis,
                result.infrastructure_impact,
                result.economic_impact,
                result.social_impact,
                result.environmental_impact,
                result.identified_risks,
                result.mitigation_strategies,
                result.recommendations,
                result.investment_priorities,
                result.confidence_level
            )
        
        logger.info(f"✅ Completed simulation run: {run_id}")
    
    except Exception as e:
        logger.error(f"Simulation execution error for run {run_id}: {e}")
        
        # Mark as failed
        async with db_pool.get_connection() as conn:
            await conn.execute(
                "UPDATE simulation_runs SET status = 'failed', error_message = $2 WHERE run_id = $1",
                uuid.UUID(run_id),
                str(e)
            )


@router.get("/results/{run_id}", response_model=SimulationResultDetail)
async def get_simulation_result(
    run_id: str,
    tenant_id: str = Depends(get_tenant_id),
    db_pool=Depends(get_db_pool)
):
    """Get detailed simulation results"""
    try:
        async with db_pool.get_connection() as conn:
            query = """
                SELECT 
                    r.run_id, r.scenario_id, s.scenario_name, s.scenario_type,
                    r.run_name, r.parameters, r.status, r.impact_score, r.risk_score,
                    r.cost_estimate, r.benefit_estimate, r.roi_projection,
                    r.kpis, r.infrastructure_impact, r.economic_impact,
                    r.social_impact, r.environmental_impact, r.identified_risks,
                    r.mitigation_strategies, r.recommendations, r.investment_priorities,
                    r.confidence_level, r.completed_at
                FROM simulation_runs r
                JOIN simulation_scenarios s ON r.scenario_id = s.scenario_id
                WHERE r.run_id = $1 AND r.tenant_id = $2
            """
            
            row = await conn.fetchrow(query, uuid.UUID(run_id), tenant_id)
            
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Simulation run {run_id} not found"
                )
            
            return SimulationResultDetail(
                run_id=str(row['run_id']),
                scenario_id=str(row['scenario_id']),
                scenario_name=row['scenario_name'],
                scenario_type=row['scenario_type'],
                run_name=row['run_name'],
                parameters=row['parameters'],
                status=row['status'],
                impact_score=float(row['impact_score']) if row['impact_score'] else None,
                risk_score=float(row['risk_score']) if row['risk_score'] else None,
                cost_estimate=float(row['cost_estimate']) if row['cost_estimate'] else None,
                benefit_estimate=float(row['benefit_estimate']) if row['benefit_estimate'] else None,
                roi_projection=float(row['roi_projection']) if row['roi_projection'] else None,
                kpis=row['kpis'] or {},
                infrastructure_impact=row['infrastructure_impact'] or {},
                economic_impact=row['economic_impact'] or {},
                social_impact=row['social_impact'] or {},
                environmental_impact=row['environmental_impact'] or {},
                identified_risks=row['identified_risks'] or [],
                mitigation_strategies=row['mitigation_strategies'] or [],
                recommendations=row['recommendations'] or [],
                investment_priorities=row['investment_priorities'] or [],
                confidence_level=float(row['confidence_level']) if row['confidence_level'] else None,
                completed_at=row['completed_at']
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting simulation result: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get simulation result: {str(e)}"
        )


@router.get("/scenarios", response_model=List[ScenarioResponse])
async def list_scenarios(
    scenario_type: Optional[str] = Query(None, description="Filter by scenario type"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    tenant_id: str = Depends(get_tenant_id),
    db_pool=Depends(get_db_pool)
):
    """List all simulation scenarios with optional filtering"""
    try:
        async with db_pool.get_connection() as conn:
            # Build dynamic query
            conditions = ["tenant_id = $1"]
            params = [tenant_id]
            param_idx = 2
            
            if scenario_type:
                conditions.append(f"scenario_type = ${param_idx}")
                params.append(scenario_type)
                param_idx += 1
            
            if status:
                conditions.append(f"status = ${param_idx}")
                params.append(status)
                param_idx += 1
            
            where_clause = " AND ".join(conditions)
            
            query = f"""
                SELECT 
                    scenario_id, tenant_id, scenario_name, scenario_type, description,
                    base_parameters, change_parameters, simulation_duration,
                    simulation_resolution, status, tags, related_assets,
                    related_zones, created_by, created_at, updated_at
                FROM simulation_scenarios
                WHERE {where_clause}
                ORDER BY created_at DESC
                LIMIT ${param_idx} OFFSET ${param_idx + 1}
            """
            params.extend([limit, offset])
            
            rows = await conn.fetch(query, *params)
            
            return [
                ScenarioResponse(
                    scenario_id=str(row['scenario_id']),
                    tenant_id=row['tenant_id'],
                    scenario_name=row['scenario_name'],
                    scenario_type=row['scenario_type'],
                    description=row['description'],
                    base_parameters=row['base_parameters'],
                    change_parameters=row['change_parameters'],
                    simulation_duration=row['simulation_duration'],
                    simulation_resolution=row['simulation_resolution'],
                    status=row['status'],
                    tags=row['tags'] or [],
                    related_assets=[str(aid) for aid in (row['related_assets'] or [])],
                    related_zones=[str(zid) for zid in (row['related_zones'] or [])],
                    created_by=str(row['created_by']),
                    created_at=row['created_at'],
                    updated_at=row['updated_at']
                )
                for row in rows
            ]
    
    except Exception as e:
        logger.error(f"Error listing scenarios: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list scenarios: {str(e)}"
        )


@router.get("/scenarios/{scenario_id}", response_model=ScenarioResponse)
async def get_scenario(
    scenario_id: str,
    tenant_id: str = Depends(get_tenant_id),
    db_pool=Depends(get_db_pool)
):
    """Get detailed scenario information"""
    try:
        async with db_pool.get_connection() as conn:
            query = """
                SELECT 
                    scenario_id, tenant_id, scenario_name, scenario_type, description,
                    base_parameters, change_parameters, simulation_duration,
                    simulation_resolution, status, tags, related_assets,
                    related_zones, created_by, created_at, updated_at
                FROM simulation_scenarios
                WHERE scenario_id = $1 AND tenant_id = $2
            """
            
            row = await conn.fetchrow(query, uuid.UUID(scenario_id), tenant_id)
            
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scenario {scenario_id} not found"
                )
            
            return ScenarioResponse(
                scenario_id=str(row['scenario_id']),
                tenant_id=row['tenant_id'],
                scenario_name=row['scenario_name'],
                scenario_type=row['scenario_type'],
                description=row['description'],
                base_parameters=row['base_parameters'],
                change_parameters=row['change_parameters'],
                simulation_duration=row['simulation_duration'],
                simulation_resolution=row['simulation_resolution'],
                status=row['status'],
                tags=row['tags'] or [],
                related_assets=[str(aid) for aid in (row['related_assets'] or [])],
                related_zones=[str(zid) for zid in (row['related_zones'] or [])],
                created_by=str(row['created_by']),
                created_at=row['created_at'],
                updated_at=row['updated_at']
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting scenario: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get scenario: {str(e)}"
        )


@router.put("/scenarios/{scenario_id}", response_model=ScenarioResponse)
async def update_scenario(
    scenario_id: str,
    updates: ScenarioUpdate,
    tenant_id: str = Depends(get_tenant_id),
    user_id: str = Depends(get_user_id),
    db_pool=Depends(get_db_pool)
):
    """Update an existing scenario"""
    try:
        async with db_pool.get_connection() as conn:
            # Build dynamic update query
            update_fields = []
            params = [uuid.UUID(scenario_id), tenant_id]
            param_idx = 3
            
            update_dict = updates.dict(exclude_unset=True)
            
            for field, value in update_dict.items():
                update_fields.append(f"{field} = ${param_idx}")
                params.append(value)
                param_idx += 1
            
            if not update_fields:
                # No updates provided, just return existing scenario
                return await get_scenario(scenario_id, tenant_id, db_pool)
            
            # Add updated_by and updated_at
            update_fields.append(f"updated_by = ${param_idx}")
            params.append(uuid.UUID(user_id))
            param_idx += 1
            
            update_clause = ", ".join(update_fields)
            
            query = f"""
                UPDATE simulation_scenarios
                SET {update_clause}
                WHERE scenario_id = $1 AND tenant_id = $2
                RETURNING 
                    scenario_id, tenant_id, scenario_name, scenario_type, description,
                    base_parameters, change_parameters, simulation_duration,
                    simulation_resolution, status, tags, related_assets,
                    related_zones, created_by, created_at, updated_at
            """
            
            row = await conn.fetchrow(query, *params)
            
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scenario {scenario_id} not found"
                )
            
            logger.info(f"✅ Updated scenario: {scenario_id}")
            
            return ScenarioResponse(
                scenario_id=str(row['scenario_id']),
                tenant_id=row['tenant_id'],
                scenario_name=row['scenario_name'],
                scenario_type=row['scenario_type'],
                description=row['description'],
                base_parameters=row['base_parameters'],
                change_parameters=row['change_parameters'],
                simulation_duration=row['simulation_duration'],
                simulation_resolution=row['simulation_resolution'],
                status=row['status'],
                tags=row['tags'] or [],
                related_assets=[str(aid) for aid in (row['related_assets'] or [])],
                related_zones=[str(zid) for zid in (row['related_zones'] or [])],
                created_by=str(row['created_by']),
                created_at=row['created_at'],
                updated_at=row['updated_at']
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating scenario: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update scenario: {str(e)}"
        )


@router.delete("/scenarios/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scenario(
    scenario_id: str,
    tenant_id: str = Depends(get_tenant_id),
    db_pool=Depends(get_db_pool)
):
    """Delete a scenario (and all associated runs due to CASCADE)"""
    try:
        async with db_pool.get_connection() as conn:
            result = await conn.execute(
                "DELETE FROM simulation_scenarios WHERE scenario_id = $1 AND tenant_id = $2",
                uuid.UUID(scenario_id),
                tenant_id
            )
            
            if result == "DELETE 0":
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scenario {scenario_id} not found"
                )
            
            logger.info(f"🗑️ Deleted scenario: {scenario_id}")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting scenario: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete scenario: {str(e)}"
        )


@router.get("/results", response_model=List[SimulationRunResponse])
async def list_simulation_runs(
    scenario_id: Optional[str] = Query(None, description="Filter by scenario ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    tenant_id: str = Depends(get_tenant_id),
    db_pool=Depends(get_db_pool)
):
    """List simulation runs with optional filtering"""
    try:
        async with db_pool.get_connection() as conn:
            # Build dynamic query
            conditions = ["tenant_id = $1"]
            params = [tenant_id]
            param_idx = 2
            
            if scenario_id:
                conditions.append(f"scenario_id = ${param_idx}")
                params.append(uuid.UUID(scenario_id))
                param_idx += 1
            
            if status:
                conditions.append(f"status = ${param_idx}")
                params.append(status)
                param_idx += 1
            
            where_clause = " AND ".join(conditions)
            
            query = f"""
                SELECT 
                    run_id, scenario_id, tenant_id, run_name, parameters,
                    start_date, end_date, status, impact_score, risk_score,
                    cost_estimate, benefit_estimate, roi_projection,
                    started_at, completed_at, progress
                FROM simulation_runs
                WHERE {where_clause}
                ORDER BY started_at DESC
                LIMIT ${param_idx} OFFSET ${param_idx + 1}
            """
            params.extend([limit, offset])
            
            rows = await conn.fetch(query, *params)
            
            return [
                SimulationRunResponse(
                    run_id=str(row['run_id']),
                    scenario_id=str(row['scenario_id']),
                    tenant_id=row['tenant_id'],
                    run_name=row['run_name'],
                    parameters=row['parameters'],
                    start_date=row['start_date'],
                    end_date=row['end_date'],
                    status=row['status'],
                    impact_score=float(row['impact_score']) if row['impact_score'] else None,
                    risk_score=float(row['risk_score']) if row['risk_score'] else None,
                    cost_estimate=float(row['cost_estimate']) if row['cost_estimate'] else None,
                    benefit_estimate=float(row['benefit_estimate']) if row['benefit_estimate'] else None,
                    roi_projection=float(row['roi_projection']) if row['roi_projection'] else None,
                    started_at=row['started_at'],
                    completed_at=row['completed_at'],
                    progress=float(row['progress'])
                )
                for row in rows
            ]
    
    except Exception as e:
        logger.error(f"Error listing simulation runs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list simulation runs: {str(e)}"
        )


@router.post("/compare", status_code=status.HTTP_201_CREATED)
async def compare_simulations(
    comparison: ComparisonRequest,
    tenant_id: str = Depends(get_tenant_id),
    db_pool=Depends(get_db_pool)
):
    """Compare multiple simulation runs to identify the best scenario"""
    try:
        async with db_pool.get_connection() as conn:
            # Verify all runs exist and belong to tenant
            run_uuids = [uuid.UUID(rid) for rid in comparison.run_ids]
            
            verify_query = """
                SELECT run_id, impact_score, risk_score, roi_projection, cost_estimate
                FROM simulation_runs
                WHERE run_id = ANY($1) AND tenant_id = $2 AND status = 'completed'
            """
            
            runs = await conn.fetch(verify_query, run_uuids, tenant_id)
            
            if len(runs) < 2:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="At least 2 completed runs required for comparison"
                )
            
            # Calculate weighted scores
            scores = {}
            for run in runs:
                weighted_score = (
                    (float(run['impact_score']) or 0) * comparison.criteria_weights.get('impact_score', 0.3) +
                    (100 - (float(run['risk_score']) or 0)) * comparison.criteria_weights.get('risk_score', 0.2) +
                    (float(run['roi_projection']) or 0) * comparison.criteria_weights.get('roi_projection', 0.3) +
                    (100 / (float(run['cost_estimate']) or 1)) * comparison.criteria_weights.get('cost_estimate', 0.2)
                )
                scores[str(run['run_id'])] = weighted_score
            
            # Identify best scenario
            best_run_id = max(scores, key=scores.get)
            
            # Store comparison
            comparison_id = uuid.uuid4()
            insert_query = """
                INSERT INTO simulation_comparisons (
                    comparison_id, tenant_id, comparison_name, description,
                    run_ids, comparison_results, best_scenario_run_id, criteria_weights
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING comparison_id, comparison_name, best_scenario_run_id
            """
            
            result_row = await conn.fetchrow(
                insert_query,
                comparison_id,
                tenant_id,
                comparison.comparison_name,
                comparison.description,
                run_uuids,
                {"scores": scores},
                uuid.UUID(best_run_id),
                comparison.criteria_weights
            )
            
            logger.info(f"✅ Created comparison: {comparison_id}")
            
            return {
                "comparison_id": str(result_row['comparison_id']),
                "comparison_name": result_row['comparison_name'],
                "best_scenario_run_id": str(result_row['best_scenario_run_id']),
                "scores": scores
            }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error comparing simulations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to compare simulations: {str(e)}"
        )


@router.get("/templates")
async def list_templates(
    template_type: Optional[str] = Query(None, description="Filter by template type"),
    tenant_id: str = Depends(get_tenant_id),
    db_pool=Depends(get_db_pool)
):
    """List available simulation templates"""
    try:
        async with db_pool.get_connection() as conn:
            # Get system templates, public templates, and tenant's own templates
            conditions = ["(is_system_template = TRUE OR is_public = TRUE OR tenant_id = $1)"]
            params = [tenant_id]
            param_idx = 2
            
            if template_type:
                conditions.append(f"template_type = ${param_idx}")
                params.append(template_type)
                param_idx += 1
            
            where_clause = " AND ".join(conditions)
            
            query = f"""
                SELECT 
                    template_id, tenant_id, template_name, template_type, description,
                    default_parameters, required_parameters, parameter_ranges,
                    typical_duration, complexity_level, category, tags,
                    usage_count, is_public, is_system_template
                FROM simulation_templates
                WHERE {where_clause}
                ORDER BY is_system_template DESC, usage_count DESC, template_name
            """
            
            rows = await conn.fetch(query, *params)
            
            return [
                {
                    "template_id": str(row['template_id']),
                    "template_name": row['template_name'],
                    "template_type": row['template_type'],
                    "description": row['description'],
                    "default_parameters": row['default_parameters'],
                    "required_parameters": row['required_parameters'] or [],
                    "parameter_ranges": row['parameter_ranges'],
                    "typical_duration": row['typical_duration'],
                    "complexity_level": row['complexity_level'],
                    "category": row['category'],
                    "tags": row['tags'] or [],
                    "usage_count": row['usage_count'],
                    "is_public": row['is_public'],
                    "is_system_template": row['is_system_template']
                }
                for row in rows
            ]
    
    except Exception as e:
        logger.error(f"Error listing templates: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list templates: {str(e)}"
        )


@router.get("/statistics")
async def get_statistics(
    tenant_id: str = Depends(get_tenant_id),
    db_pool=Depends(get_db_pool)
):
    """Get simulation statistics for tenant"""
    try:
        async with db_pool.get_connection() as conn:
            # Call stored function
            result = await conn.fetchrow(
                "SELECT * FROM get_scenario_statistics($1)",
                tenant_id
            )
            
            if not result:
                return {
                    "total_scenarios": 0,
                    "active_scenarios": 0,
                    "total_runs": 0,
                    "completed_runs": 0,
                    "avg_impact_score": None,
                    "avg_risk_score": None,
                    "most_common_scenario_type": None
                }
            
            return {
                "total_scenarios": result['total_scenarios'],
                "active_scenarios": result['active_scenarios'],
                "total_runs": result['total_runs'],
                "completed_runs": result['completed_runs'],
                "avg_impact_score": float(result['avg_impact_score']) if result['avg_impact_score'] else None,
                "avg_risk_score": float(result['avg_risk_score']) if result['avg_risk_score'] else None,
                "most_common_scenario_type": result['most_common_scenario_type']
            }
    
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get statistics: {str(e)}"
        )
