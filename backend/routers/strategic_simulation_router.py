"""
Strategic Simulation and Policy Engine - REST API Router
Phase 32: Enterprise Platform - Digital Employees System

This router provides API endpoints for simulating long-term city strategies,
policy decisions, and infrastructure investments.

Created: March 7, 2026
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Body, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import logging

from strategic_simulation_engine import (
    get_strategic_simulation_engine,
    StrategicSimulationEngine,
    PolicyCategory,
    SimulationStatus,
    TimeHorizon,
    RecommendationType
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/strategy", tags=["Strategic Simulation and Policy Engine"])


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class PolicyCategoryEnum(str, Enum):
    """Policy category enumeration for API"""
    economic = "economic"
    infrastructure = "infrastructure"
    environmental = "environmental"
    social = "social"
    transportation = "transportation"
    housing = "housing"
    healthcare = "healthcare"
    education = "education"


class TimeHorizonEnum(str, Enum):
    """Time horizon enumeration for API"""
    short_term = "short_term"
    medium_term = "medium_term"
    long_term = "long_term"
    very_long_term = "very_long_term"


class RecommendationTypeEnum(str, Enum):
    """Recommendation type enumeration for API"""
    implement = "implement"
    modify = "modify"
    delay = "delay"
    reject = "reject"
    further_study = "further_study"


class PolicyCreateRequest(BaseModel):
    """Request model for creating a new policy"""
    tenant_id: int = Field(..., description="Tenant identifier")
    policy_name: str = Field(..., min_length=3, max_length=200, description="Policy name")
    category: PolicyCategoryEnum = Field(..., description="Policy category")
    description: str = Field(..., min_length=10, description="Policy description")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Policy parameters")
    investment_amount: float = Field(..., gt=0, description="Total investment required")
    time_horizon: TimeHorizonEnum = Field(..., description="Planning time horizon")
    target_metrics: Dict[str, Any] = Field(default_factory=dict, description="Target performance metrics")
    constraints: Dict[str, Any] = Field(default_factory=dict, description="Policy constraints")

    class Config:
        schema_extra = {
            "example": {
                "tenant_id": 1,
                "policy_name": "Metro Line Expansion Phase 3",
                "category": "infrastructure",
                "description": "Expand metro network with new line connecting eastern suburbs to city center",
                "parameters": {
                    "line_length_km": 25,
                    "stations": 18,
                    "capacity_per_hour": 50000,
                    "construction_years": 4
                },
                "investment_amount": 3500000000,
                "time_horizon": "long_term",
                "target_metrics": {
                    "congestion_reduction": 0.25,
                    "ridership_target": 200000
                },
                "constraints": {
                    "budget_limit": 4000000000,
                    "completion_deadline": "2030-12-31"
                }
            }
        }


class PolicyResponse(BaseModel):
    """Response model for policy information"""
    policy_id: int
    policy_name: str
    category: str
    description: str
    parameters: Dict[str, Any]
    investment_amount: float
    time_horizon: str
    target_metrics: Dict[str, Any]
    constraints: Dict[str, Any]
    created_at: datetime

    class Config:
        schema_extra = {
            "example": {
                "policy_id": 101,
                "policy_name": "Metro Line Expansion Phase 3",
                "category": "infrastructure",
                "description": "Expand metro network with new line connecting eastern suburbs",
                "parameters": {"line_length_km": 25, "stations": 18},
                "investment_amount": 3500000000,
                "time_horizon": "long_term",
                "target_metrics": {"congestion_reduction": 0.25},
                "constraints": {"budget_limit": 4000000000},
                "created_at": "2026-03-07T10:00:00Z"
            }
        }


class SimulationRequest(BaseModel):
    """Request model for running a simulation"""
    policy_id: int = Field(..., description="Policy ID to simulate")
    tenant_id: int = Field(..., description="Tenant identifier")
    context_data: Dict[str, Any] = Field(default_factory=dict, description="Additional context for simulation")

    @validator('context_data')
    def validate_context(cls, v):
        """Validate context data structure"""
        allowed_keys = ['current_gdp', 'population', 'infrastructure_capacity', 
                       'environmental_baseline', 'traffic_volume', 'budget_constraints']
        invalid = set(v.keys()) - set(allowed_keys)
        if invalid:
            raise ValueError(f"Invalid context keys: {invalid}")
        return v

    class Config:
        schema_extra = {
            "example": {
                "policy_id": 101,
                "tenant_id": 1,
                "context_data": {
                    "current_gdp": 500000000000,
                    "population": 5000000,
                    "infrastructure_capacity": 0.75,
                    "environmental_baseline": {
                        "emissions_tons": 100000,
                        "air_quality_index": 65
                    },
                    "traffic_volume": 2500000
                }
            }
        }


class SimulationResultResponse(BaseModel):
    """Response model for simulation results"""
    result_id: int
    simulation_id: int
    policy_id: int
    status: str
    predicted_outcomes: Dict[str, Any]
    confidence_score: float
    risk_assessment: Dict[str, Any]
    execution_time_ms: Optional[int]
    start_time: datetime
    end_time: Optional[datetime]

    class Config:
        schema_extra = {
            "example": {
                "result_id": 501,
                "simulation_id": 301,
                "policy_id": 101,
                "status": "completed",
                "predicted_outcomes": {
                    "economic_impact": {
                        "gdp_growth": 0.025,
                        "job_creation": 15000,
                        "roi_percentage": 18.5
                    },
                    "social_impact": {
                        "accessibility_improvement": 0.35,
                        "quality_of_life_score": 0.82
                    },
                    "traffic_impact": {
                        "congestion_reduction": 0.23,
                        "travel_time_saved_hours": 5000000
                    }
                },
                "confidence_score": 0.87,
                "risk_assessment": {
                    "financial_risk": "medium",
                    "implementation_risk": "low",
                    "operational_risk": "low"
                },
                "execution_time_ms": 2450,
                "start_time": "2026-03-07T10:05:00Z",
                "end_time": "2026-03-07T10:05:02Z"
            }
        }


class PolicyRecommendationResponse(BaseModel):
    """Response model for policy recommendations"""
    recommendation_id: int
    policy_id: int
    policy_name: str
    recommendation_type: str
    priority_score: float
    reasoning: str
    expected_benefits: Dict[str, Any]
    expected_costs: Dict[str, Any]
    implementation_timeline: Optional[str]
    prerequisites: List[str]
    alternatives: List[Dict[str, Any]]
    risk_factors: List[str]
    generated_at: datetime

    class Config:
        schema_extra = {
            "example": {
                "recommendation_id": 201,
                "policy_id": 101,
                "policy_name": "Metro Line Expansion Phase 3",
                "recommendation_type": "implement",
                "priority_score": 0.92,
                "reasoning": "High economic and social impact with manageable implementation risk",
                "expected_benefits": {
                    "economic": {"roi": 18.5, "job_creation": 15000},
                    "social": {"accessibility": 0.35, "quality_of_life": 0.82}
                },
                "expected_costs": {
                    "capital": 3500000000,
                    "annual_maintenance": 85000000
                },
                "implementation_timeline": "4 years from approval",
                "prerequisites": ["Environmental impact assessment", "Land acquisition"],
                "alternatives": [
                    {"type": "phased", "description": "Implement in 3 phases over 6 years"},
                    {"type": "ppp", "description": "Public-private partnership model"}
                ],
                "risk_factors": ["Construction delays", "Budget overruns"],
                "generated_at": "2026-03-07T10:10:00Z"
            }
        }


class PolicyComparisonRequest(BaseModel):
    """Request model for comparing multiple policies"""
    tenant_id: int = Field(..., description="Tenant identifier")
    policy_ids: List[int] = Field(..., min_items=2, max_items=10, description="Policies to compare")
    comparison_criteria: List[str] = Field(
        default=["economic_impact", "social_impact", "environmental_impact", "roi"],
        description="Criteria for comparison"
    )

    class Config:
        schema_extra = {
            "example": {
                "tenant_id": 1,
                "policy_ids": [101, 102, 103],
                "comparison_criteria": ["economic_impact", "social_impact", "roi", "implementation_time"]
            }
        }


class SimulationSummaryResponse(BaseModel):
    """Response model for simulation summary statistics"""
    tenant_id: int
    total_simulations: int
    completed_simulations: int
    failed_simulations: int
    avg_execution_time_ms: float
    avg_confidence: float
    top_category: Optional[str]

    class Config:
        schema_extra = {
            "example": {
                "tenant_id": 1,
                "total_simulations": 247,
                "completed_simulations": 235,
                "failed_simulations": 12,
                "avg_execution_time_ms": 2350.5,
                "avg_confidence": 0.84,
                "top_category": "infrastructure"
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

async def get_engine() -> StrategicSimulationEngine:
    """Get the strategic simulation engine instance"""
    engine = get_strategic_simulation_engine()
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Strategic simulation engine not initialized"
        )
    return engine


# ============================================================================
# POLICY MANAGEMENT ENDPOINTS
# ============================================================================

@router.post(
    "/policies",
    response_model=PolicyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create New Policy",
    description="Create a new policy for strategic simulation"
)
async def create_policy(
    request: PolicyCreateRequest,
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Create a new policy for strategic simulation.
    
    This endpoint allows you to define a policy with its parameters,
    investment amount, and time horizon for simulation.
    """
    try:
        policy_id = await engine.create_policy(
            tenant_id=request.tenant_id,
            policy_name=request.policy_name,
            category=PolicyCategory[request.category.value],
            description=request.description,
            parameters=request.parameters,
            investment_amount=request.investment_amount,
            time_horizon=TimeHorizon[request.time_horizon.value],
            target_metrics=request.target_metrics,
            constraints=request.constraints
        )
        
        # Fetch created policy
        policy = await engine._get_policy(policy_id)
        
        return PolicyResponse(
            policy_id=policy.policy_id,
            policy_name=policy.policy_name,
            category=policy.category.value,
            description=policy.description,
            parameters=policy.parameters,
            investment_amount=policy.investment_amount,
            time_horizon=policy.time_horizon.value,
            target_metrics=policy.target_metrics,
            constraints=policy.constraints,
            created_at=policy.created_at
        )
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating policy: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create policy")


@router.get(
    "/policies/{policy_id}",
    response_model=PolicyResponse,
    summary="Get Policy Details",
    description="Retrieve detailed information about a specific policy"
)
async def get_policy(
    policy_id: int,
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Get detailed information about a specific policy.
    """
    try:
        policy = await engine._get_policy(policy_id)
        
        return PolicyResponse(
            policy_id=policy.policy_id,
            policy_name=policy.policy_name,
            category=policy.category.value,
            description=policy.description,
            parameters=policy.parameters,
            investment_amount=policy.investment_amount,
            time_horizon=policy.time_horizon.value,
            target_metrics=policy.target_metrics,
            constraints=policy.constraints,
            created_at=policy.created_at
        )
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving policy: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve policy")


@router.get(
    "/policies",
    response_model=List[PolicyResponse],
    summary="List Policies",
    description="Retrieve a list of policies with optional filtering"
)
async def list_policies(
    tenant_id: int = Query(..., description="Tenant identifier"),
    category: Optional[PolicyCategoryEnum] = Query(None, description="Filter by category"),
    time_horizon: Optional[TimeHorizonEnum] = Query(None, description="Filter by time horizon"),
    limit: int = Query(50, ge=1, le=500, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Retrieve a list of policies with optional filtering by category and time horizon.
    """
    try:
        query = """
            SELECT policy_id, policy_name, category, description, parameters,
                   investment_amount, time_horizon, target_metrics, constraints, created_at
            FROM simulation_policies
            WHERE tenant_id = $1
        """
        params = [tenant_id]
        param_count = 1
        
        if category:
            param_count += 1
            query += f" AND category = ${param_count}"
            params.append(category.value)
        
        if time_horizon:
            param_count += 1
            query += f" AND time_horizon = ${param_count}"
            params.append(time_horizon.value)
        
        query += f" ORDER BY created_at DESC LIMIT ${param_count + 1} OFFSET ${param_count + 2}"
        params.extend([limit, offset])
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            PolicyResponse(
                policy_id=row['policy_id'],
                policy_name=row['policy_name'],
                category=row['category'],
                description=row['description'],
                parameters=row['parameters'],
                investment_amount=float(row['investment_amount']),
                time_horizon=row['time_horizon'],
                target_metrics=row['target_metrics'],
                constraints=row['constraints'],
                created_at=row['created_at']
            )
            for row in rows
        ]
        
    except Exception as e:
        logger.error(f"Error listing policies: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to list policies")


# ============================================================================
# SIMULATION EXECUTION ENDPOINTS
# ============================================================================

@router.post(
    "/simulate",
    response_model=SimulationResultResponse,
    status_code=status.HTTP_200_OK,
    summary="Run Policy Simulation",
    description="Execute a comprehensive strategic simulation for a policy"
)
async def simulate_policy(
    request: SimulationRequest,
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Execute a comprehensive strategic simulation for a policy.
    
    This endpoint runs the simulation using all available simulators (economic,
    infrastructure, population, traffic, environmental) and generates
    comprehensive impact analysis.
    """
    try:
        result = await engine.simulate_policy(
            policy_id=request.policy_id,
            tenant_id=request.tenant_id,
            context_data=request.context_data
        )
        
        return SimulationResultResponse(
            result_id=result.result_id,
            simulation_id=result.simulation_id,
            policy_id=result.policy_id,
            status=result.status.value,
            predicted_outcomes=result.predicted_outcomes,
            confidence_score=result.confidence_score,
            risk_assessment=result.risk_assessment,
            execution_time_ms=result.execution_time_ms,
            start_time=result.start_time,
            end_time=result.end_time
        )
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error running simulation: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Simulation failed: {str(e)}")


@router.get(
    "/results/{simulation_id}",
    response_model=SimulationResultResponse,
    summary="Get Simulation Results",
    description="Retrieve detailed results from a specific simulation"
)
async def get_simulation_result(
    simulation_id: int,
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Retrieve detailed results from a specific simulation execution.
    """
    try:
        results = await engine.get_simulation_results(simulation_id=simulation_id)
        
        if not results:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
        
        result = results[0]
        
        return SimulationResultResponse(
            result_id=result.result_id,
            simulation_id=result.simulation_id,
            policy_id=result.policy_id,
            status=result.status.value,
            predicted_outcomes=result.predicted_outcomes,
            confidence_score=result.confidence_score,
            risk_assessment=result.risk_assessment,
            execution_time_ms=result.execution_time_ms,
            start_time=result.start_time,
            end_time=result.end_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving simulation result: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve result")


@router.get(
    "/results",
    response_model=List[SimulationResultResponse],
    summary="List Simulation Results",
    description="Retrieve simulation results with optional filtering"
)
async def list_simulation_results(
    tenant_id: int = Query(..., description="Tenant identifier"),
    policy_id: Optional[int] = Query(None, description="Filter by policy ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=500, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Retrieve a list of simulation results with optional filtering.
    """
    try:
        results = await engine.get_simulation_results(
            tenant_id=tenant_id,
            policy_id=policy_id,
            status=SimulationStatus[status] if status else None,
            limit=limit,
            offset=offset
        )
        
        return [
            SimulationResultResponse(
                result_id=result.result_id,
                simulation_id=result.simulation_id,
                policy_id=result.policy_id,
                status=result.status.value,
                predicted_outcomes=result.predicted_outcomes,
                confidence_score=result.confidence_score,
                risk_assessment=result.risk_assessment,
                execution_time_ms=result.execution_time_ms,
                start_time=result.start_time,
                end_time=result.end_time
            )
            for result in results
        ]
        
    except Exception as e:
        logger.error(f"Error listing simulation results: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to list results")


# ============================================================================
# RECOMMENDATION ENDPOINTS
# ============================================================================

@router.get(
    "/recommendations",
    response_model=List[PolicyRecommendationResponse],
    summary="Get Policy Recommendations",
    description="Retrieve strategic policy recommendations based on simulations"
)
async def get_recommendations(
    tenant_id: int = Query(..., description="Tenant identifier"),
    policy_id: Optional[int] = Query(None, description="Filter by specific policy"),
    recommendation_type: Optional[RecommendationTypeEnum] = Query(None, description="Filter by recommendation type"),
    min_priority: float = Query(0.0, ge=0.0, le=1.0, description="Minimum priority score"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Retrieve strategic policy recommendations based on simulation results.
    
    Recommendations are ranked by priority score and filtered by criteria.
    """
    try:
        query = """
            SELECT r.recommendation_id, r.policy_id, p.policy_name,
                   r.recommendation_type, r.priority_score, r.reasoning,
                   r.expected_benefits, r.expected_costs, r.implementation_timeline,
                   r.prerequisites, r.alternatives, r.risk_factors, r.generated_at
            FROM policy_recommendations r
            JOIN simulation_policies p ON r.policy_id = p.policy_id
            WHERE r.tenant_id = $1 AND r.priority_score >= $2
        """
        params = [tenant_id, min_priority]
        param_count = 2
        
        if policy_id:
            param_count += 1
            query += f" AND r.policy_id = ${param_count}"
            params.append(policy_id)
        
        if recommendation_type:
            param_count += 1
            query += f" AND r.recommendation_type = ${param_count}"
            params.append(recommendation_type.value)
        
        query += f" ORDER BY r.priority_score DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            PolicyRecommendationResponse(
                recommendation_id=row['recommendation_id'],
                policy_id=row['policy_id'],
                policy_name=row['policy_name'],
                recommendation_type=row['recommendation_type'],
                priority_score=float(row['priority_score']),
                reasoning=row['reasoning'],
                expected_benefits=row['expected_benefits'],
                expected_costs=row['expected_costs'],
                implementation_timeline=row['implementation_timeline'],
                prerequisites=list(row['prerequisites']) if row['prerequisites'] else [],
                alternatives=row['alternatives'] if row['alternatives'] else [],
                risk_factors=list(row['risk_factors']) if row['risk_factors'] else [],
                generated_at=row['generated_at']
            )
            for row in rows
        ]
        
    except Exception as e:
        logger.error(f"Error retrieving recommendations: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve recommendations")


@router.post(
    "/recommendations/generate",
    response_model=List[PolicyRecommendationResponse],
    summary="Generate New Recommendations",
    description="Generate fresh policy recommendations based on latest simulation results"
)
async def generate_recommendations(
    tenant_id: int = Body(..., description="Tenant identifier"),
    policy_ids: Optional[List[int]] = Body(None, description="Specific policies to evaluate"),
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Generate new policy recommendations based on latest simulation results.
    
    This endpoint analyzes recent simulation results and generates strategic
    recommendations for policy implementation, modification, or rejection.
    """
    try:
        recommendations = await engine.generate_policy_recommendations(
            tenant_id=tenant_id,
            policy_ids=policy_ids
        )
        
        if not recommendations:
            return []
        
        return [
            PolicyRecommendationResponse(
                recommendation_id=rec.recommendation_id,
                policy_id=rec.policy_id,
                policy_name=rec.policy_name,
                recommendation_type=rec.recommendation_type.value,
                priority_score=rec.priority_score,
                reasoning=rec.reasoning,
                expected_benefits=rec.expected_benefits,
                expected_costs=rec.expected_costs,
                implementation_timeline=rec.implementation_timeline,
                prerequisites=rec.prerequisites,
                alternatives=rec.alternatives,
                risk_factors=rec.risk_factors,
                generated_at=rec.generated_at
            )
            for rec in recommendations
        ]
        
    except Exception as e:
        logger.error(f"Error generating recommendations: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to generate recommendations")


# ============================================================================
# COMPARISON AND ANALYSIS ENDPOINTS
# ============================================================================

@router.post(
    "/compare",
    response_model=Dict[str, Any],
    summary="Compare Multiple Policies",
    description="Compare multiple policies side-by-side across various dimensions"
)
async def compare_policies(
    request: PolicyComparisonRequest,
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Compare multiple policies side-by-side across various dimensions.
    
    Returns a comprehensive comparison including economic impact, social benefits,
    environmental effects, and implementation feasibility.
    """
    try:
        # Call database function for comparison
        query = "SELECT * FROM compare_policies($1)"
        rows = await engine.db_pool.fetch(query, request.policy_ids)
        
        policies_data = []
        for row in rows:
            policy_data = {
                "policy_id": row['policy_id'],
                "policy_name": row['policy_name'],
                "investment_amount": float(row['investment_amount']),
                "impact_score": float(row['impact_score']) if row['impact_score'] else 0,
                "confidence_score": float(row['confidence_score']) if row['confidence_score'] else 0,
                "recommendation": row['recommendation'],
                "rank": row['rank']
            }
            policies_data.append(policy_data)
        
        # Calculate comparison metrics
        comparison_result = {
            "tenant_id": request.tenant_id,
            "comparison_date": datetime.utcnow(),
            "policies_compared": len(policies_data),
            "policies": policies_data,
            "summary": {
                "highest_impact": max(policies_data, key=lambda x: x['impact_score']) if policies_data else None,
                "best_value": min(policies_data, key=lambda x: x['investment_amount']) if policies_data else None,
                "most_confident": max(policies_data, key=lambda x: x['confidence_score']) if policies_data else None,
                "total_investment": sum(p['investment_amount'] for p in policies_data)
            }
        }
        
        return comparison_result
        
    except Exception as e:
        logger.error(f"Error comparing policies: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to compare policies")


@router.get(
    "/dashboard",
    response_model=Dict[str, Any],
    summary="Get Strategic Dashboard",
    description="Retrieve comprehensive dashboard data for strategic planning"
)
async def get_dashboard(
    tenant_id: int = Query(..., description="Tenant identifier"),
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Retrieve comprehensive dashboard data for strategic planning.
    
    Includes policy performance metrics, recent simulations, top recommendations,
    and investment portfolio analysis.
    """
    try:
        # Get policy performance
        policy_performance = await engine.db_pool.fetch("""
            SELECT * FROM v_policy_performance
            WHERE tenant_id = $1
            ORDER BY avg_impact_score DESC NULLS LAST
            LIMIT 10
        """, tenant_id)
        
        # Get impact summary
        impact_summary = await engine.db_pool.fetch("""
            SELECT * FROM v_impact_summary
            WHERE tenant_id = $1
        """, tenant_id)
        
        # Get top recommendations
        recommendations = await engine.db_pool.fetch("""
            SELECT * FROM v_recommended_policies
            WHERE tenant_id = $1
            LIMIT 5
        """, tenant_id)
        
        # Get simulation metrics
        sim_metrics_row = await engine.db_pool.fetchrow("""
            SELECT * FROM get_simulation_summary($1, 30)
        """, tenant_id)
        
        # Get investment portfolio
        portfolio = await engine.db_pool.fetch("""
            SELECT * FROM v_investment_portfolio
            WHERE tenant_id = $1
        """, tenant_id)
        
        dashboard = {
            "tenant_id": tenant_id,
            "generated_at": datetime.utcnow(),
            "simulation_metrics": {
                "total_simulations": sim_metrics_row['total_simulations'] if sim_metrics_row else 0,
                "completed_simulations": sim_metrics_row['completed_simulations'] if sim_metrics_row else 0,
                "failed_simulations": sim_metrics_row['failed_simulations'] if sim_metrics_row else 0,
                "avg_execution_time_ms": float(sim_metrics_row['avg_execution_time_ms']) if sim_metrics_row and sim_metrics_row['avg_execution_time_ms'] else 0,
                "avg_confidence": float(sim_metrics_row['avg_confidence']) if sim_metrics_row and sim_metrics_row['avg_confidence'] else 0,
                "top_category": sim_metrics_row['top_category'] if sim_metrics_row else None
            },
            "top_policies": [
                {
                    "policy_id": p['policy_id'],
                    "policy_name": p['policy_name'],
                    "category": p['category'],
                    "simulation_count": p['simulation_count'],
                    "avg_confidence": float(p['avg_confidence']) if p['avg_confidence'] else 0,
                    "avg_impact_score": float(p['avg_impact_score']) if p['avg_impact_score'] else 0
                }
                for p in policy_performance
            ],
            "impact_overview": [
                {
                    "category": imp['impact_category'],
                    "total_impacts": imp['total_impacts'],
                    "positive_impacts": imp['positive_impacts'],
                    "negative_impacts": imp['negative_impacts'],
                    "avg_impact_percentage": float(imp['avg_impact_percentage']) if imp['avg_impact_percentage'] else 0
                }
                for imp in impact_summary
            ],
            "top_recommendations": [
                {
                    "policy_id": rec['policy_id'],
                    "policy_name": rec['policy_name'],
                    "category": rec['category'],
                    "recommendation_type": rec['recommendation_type'],
                    "priority_score": float(rec['priority_score']),
                    "implementation_timeline": rec['implementation_timeline']
                }
                for rec in recommendations
            ],
            "investment_portfolio": [
                {
                    "category": port['category'],
                    "policy_count": port['policy_count'],
                    "total_investment": float(port['total_investment']),
                    "avg_impact_score": float(port['avg_impact_score']) if port['avg_impact_score'] else 0
                }
                for port in portfolio
            ]
        }
        
        return dashboard
        
    except Exception as e:
        logger.error(f"Error generating dashboard: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to generate dashboard")


@router.get(
    "/summary",
    response_model=SimulationSummaryResponse,
    summary="Get Simulation Summary",
    description="Retrieve summary statistics for simulations over a time period"
)
async def get_simulation_summary(
    tenant_id: int = Query(..., description="Tenant identifier"),
    days: int = Query(30, ge=1, le=365, description="Number of days to include in summary"),
    engine: StrategicSimulationEngine = Depends(get_engine)
):
    """
    Retrieve summary statistics for simulations over a specified time period.
    """
    try:
        row = await engine.db_pool.fetchrow("""
            SELECT * FROM get_simulation_summary($1, $2)
        """, tenant_id, days)
        
        if not row:
            return SimulationSummaryResponse(
                tenant_id=tenant_id,
                total_simulations=0,
                completed_simulations=0,
                failed_simulations=0,
                avg_execution_time_ms=0.0,
                avg_confidence=0.0,
                top_category=None
            )
        
        return SimulationSummaryResponse(
            tenant_id=tenant_id,
            total_simulations=row['total_simulations'],
            completed_simulations=row['completed_simulations'],
            failed_simulations=row['failed_simulations'],
            avg_execution_time_ms=float(row['avg_execution_time_ms']) if row['avg_execution_time_ms'] else 0.0,
            avg_confidence=float(row['avg_confidence']) if row['avg_confidence'] else 0.0,
            top_category=row['top_category']
        )
        
    except Exception as e:
        logger.error(f"Error retrieving simulation summary: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve summary")


# ============================================================================
# HEALTH AND STATUS ENDPOINTS
# ============================================================================

@router.get(
    "/health",
    response_model=Dict[str, Any],
    summary="Health Check",
    description="Check the health status of the strategic simulation engine"
)
async def health_check(engine: StrategicSimulationEngine = Depends(get_engine)):
    """
    Check the health status of the strategic simulation engine.
    """
    try:
        # Test database connection
        await engine.db_pool.fetchval("SELECT 1")
        
        return {
            "status": "healthy",
            "engine": "Strategic Simulation and Policy Engine",
            "version": "1.0.0",
            "timestamp": datetime.utcnow(),
            "database": "connected"
        }
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@router.exception_handler(ValueError)
async def value_error_handler(request, exc):
    """Handle validation errors"""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=ErrorResponse(
            error="Validation Error",
            detail=str(exc)
        ).dict()
    )


@router.exception_handler(Exception)
async def generic_error_handler(request, exc):
    """Handle unexpected errors"""
    logger.error(f"Unexpected error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error="Internal Server Error",
            detail="An unexpected error occurred"
        ).dict()
    )
