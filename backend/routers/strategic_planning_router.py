"""
============================================================================
PHASE 25: STRATEGIC INFRASTRUCTURE PLANNING ROUTER
============================================================================
Purpose: REST API endpoints for long-term infrastructure investment planning
Endpoints:
    - GET /api/v1/strategic-planning/budget-forecast
    - GET /api/v1/strategic-planning/infrastructure-priorities
    - GET /api/v1/strategic-planning/summary
    - GET /api/v1/strategic-planning/health
============================================================================
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging
import time

# Database connection
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

# Import strategic planning engine
from strategic_planning_engine import (
    generate_strategic_plan,
    get_infrastructure_priorities,
    get_planning_summary,
    save_strategic_plan,
    InvestmentPriority,
    InfrastructureCategory,
    PlanningHorizon
)

# Configure logging
logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(
    prefix="/api/v1/strategic-planning",
    tags=["Strategic Infrastructure Planning"]
)

# ============================================================================
# PYDANTIC MODELS - REQUEST
# ============================================================================

class BudgetForecastRequest(BaseModel):
    """Request parameters for budget forecast"""
    region_id: Optional[str] = Field(
        default=None,
        description="Region ID (if None, generates municipality-wide forecast)"
    )
    planning_horizon: str = Field(
        default="5_years",
        description="Planning horizon: 2_years, 5_years, or 10_years"
    )
    include_environmental_mitigation: bool = Field(
        default=True,
        description="Include environmental mitigation costs"
    )
    save_to_database: bool = Field(
        default=True,
        description="Save plan to database"
    )

# ============================================================================
# PYDANTIC MODELS - RESPONSE COMPONENTS
# ============================================================================

class BudgetBreakdown(BaseModel):
    """Budget breakdown by category"""
    repair_costs: float
    replacement_costs: float
    expansion_costs: float
    environmental_mitigation_costs: float
    total_costs: float

class InfrastructureBudget(BaseModel):
    """Budget for specific infrastructure category"""
    category: str
    repair_costs: float
    replacement_costs: float
    expansion_costs: float
    environmental_costs: float
    total_costs: float
    priority_level: str
    projects_count: int

class RiskHotspot(BaseModel):
    """High-risk area requiring investment"""
    region_id: str
    region_name: Optional[str]
    risk_score: float
    risk_level: str
    primary_risks: List[str]
    affected_infrastructure: List[str]
    estimated_impact_cost: float
    recommended_investment: float
    urgency: str

class PriorityProject(BaseModel):
    """Priority infrastructure project"""
    project_id: str
    project_name: Optional[str]
    category: str
    region_id: str
    priority: str
    estimated_cost: float
    expected_completion_years: float
    rationale: str
    expected_benefits: List[str]

class RecommendedInvestment(BaseModel):
    """Recommended investment allocation"""
    category: str
    short_term_investment: float  # 0-2 years
    medium_term_investment: float  # 2-5 years
    long_term_investment: float  # 5-10 years
    total_investment: float
    justification: str
    expected_outcomes: List[str]

# ============================================================================
# PYDANTIC MODELS - MAIN RESPONSES
# ============================================================================

class BudgetForecastResponse(BaseModel):
    """Complete budget forecast response"""
    plan_id: Optional[str] = None
    region_id: Optional[str] = None
    region_name: Optional[str] = None
    planning_horizon: str
    forecast_period_years: int
    
    # Overall Budget
    total_budget: BudgetBreakdown
    
    # Budget by Category
    infrastructure_budgets: List[InfrastructureBudget]
    
    # Risk Areas
    risk_hotspots: List[RiskHotspot]
    
    # Priority Projects
    priority_projects: List[PriorityProject]
    
    # Recommended Investments
    recommended_investments: List[RecommendedInvestment]
    
    # Metadata
    confidence_score: float
    data_sources: List[str]
    analysis_date: datetime
    status: str = "success"

class InfrastructurePriority(BaseModel):
    """Infrastructure investment priority"""
    priority_rank: int
    category: str
    region_id: Optional[str]
    region_name: Optional[str]
    priority_level: str
    estimated_investment: float
    urgency_score: float
    rationale: str
    key_projects: List[str]
    expected_timeline: str

class InfrastructurePrioritiesResponse(BaseModel):
    """Infrastructure priorities response"""
    total_priorities: int
    critical_priorities: int
    high_priorities: int
    priorities: List[InfrastructurePriority]
    total_estimated_investment: float
    analysis_date: datetime
    status: str = "success"

class PlanSummary(BaseModel):
    """Summary statistics for a strategic plan"""
    total_budget: float
    repair_budget: float
    replacement_budget: float
    expansion_budget: float
    environmental_budget: float
    critical_projects: int
    high_priority_projects: int
    risk_hotspots_count: int
    regions_analyzed: int

class PlanningSummaryResponse(BaseModel):
    """System-wide planning summary"""
    total_plans: int
    plans_last_30_days: int
    latest_plan_date: Optional[datetime]
    
    # Aggregate Statistics
    short_term_summary: Optional[PlanSummary]
    medium_term_summary: Optional[PlanSummary]
    long_term_summary: Optional[PlanSummary]
    
    # Top Investment Categories
    top_investment_categories: List[Dict[str, Any]]
    
    # Critical Regions
    critical_regions: List[Dict[str, Any]]
    
    status: str = "success"

class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    engine_available: bool
    database_available: bool
    total_plans: int
    latest_plan_date: Optional[datetime]
    timestamp: datetime

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def get_region_name(conn: asyncpg.Connection, region_id: str) -> Optional[str]:
    """Get region name from projects table"""
    try:
        result = await conn.fetchval(
            """
            SELECT project_name 
            FROM projects 
            WHERE project_id = $1
            LIMIT 1
            """,
            region_id
        )
        return result
    except Exception as e:
        logger.warning(f"Could not fetch region name for {region_id}: {e}")
        return None

# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get(
    "/budget-forecast",
    response_model=BudgetForecastResponse,
    summary="Generate Budget Forecast",
    description="Generate comprehensive infrastructure investment budget forecast for 2, 5, or 10 years"
)
async def generate_budget_forecast(
    region_id: Optional[str] = Query(
        default=None,
        description="Region ID (if None, generates municipality-wide forecast)"
    ),
    planning_horizon: str = Query(
        default="5_years",
        description="Planning horizon: 2_years, 5_years, or 10_years"
    ),
    include_environmental_mitigation: bool = Query(
        default=True,
        description="Include environmental mitigation costs"
    ),
    save_to_database: bool = Query(
        default=True,
        description="Save plan to database"
    )
):
    """
    Generate comprehensive infrastructure investment budget forecast.
    
    Integrates data from:
    - Infrastructure forecasting (failure predictions)
    - Early warning system (critical alerts)
    - Feasibility reports (project readiness)
    - Urban environmental analysis (environmental needs)
    - Population growth trends (demand projections)
    
    Returns:
    - Total budget breakdown (repair, replacement, expansion, environmental)
    - Budget by infrastructure category
    - Risk hotspots requiring investment
    - Priority projects with estimated costs
    - Recommended investment allocation over time
    """
    
    if not POOL_AVAILABLE:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    # Validate planning horizon
    valid_horizons = ["2_years", "5_years", "10_years"]
    if planning_horizon not in valid_horizons:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid planning horizon. Must be one of: {', '.join(valid_horizons)}"
        )
    
    try:
        async with db_pool.acquire() as conn:
            # Get region name if specified
            region_name = None
            if region_id:
                region_name = await get_region_name(conn, region_id)
            
            # Generate strategic plan
            logger.info(
                f"Starting strategic planning: region={region_id or 'ALL'}, "
                f"horizon={planning_horizon}"
            )
            start_time = time.time()
            
            plan = await generate_strategic_plan(
                conn=conn,
                region_id=region_id,
                planning_horizon=planning_horizon,
                include_environmental_costs=include_environmental_mitigation
            )
            
            duration = time.time() - start_time
            
            # Check if plan generation was successful
            if plan.get('status') == 'error':
                raise HTTPException(
                    status_code=404,
                    detail=plan.get('message', 'Strategic plan generation failed')
                )
            
            # Save to database if requested
            plan_id = None
            if save_to_database:
                try:
                    plan_id = await save_strategic_plan(conn, plan)
                    logger.info(f"Saved strategic plan to database: {plan_id}")
                except Exception as e:
                    logger.error(f"Failed to save strategic plan: {e}")
                    # Don't fail the request if saving fails
            
            # Convert to response model
            response = BudgetForecastResponse(
                plan_id=plan_id,
                region_id=region_id,
                region_name=region_name,
                planning_horizon=planning_horizon,
                forecast_period_years=plan['forecast_period_years'],
                total_budget=BudgetBreakdown(**plan['total_budget']),
                infrastructure_budgets=[
                    InfrastructureBudget(**budget)
                    for budget in plan['infrastructure_budgets']
                ],
                risk_hotspots=[
                    RiskHotspot(**hotspot)
                    for hotspot in plan['risk_hotspots']
                ],
                priority_projects=[
                    PriorityProject(**project)
                    for project in plan['priority_projects']
                ],
                recommended_investments=[
                    RecommendedInvestment(**investment)
                    for investment in plan['recommended_investments']
                ],
                confidence_score=plan['confidence_score'],
                data_sources=plan['data_sources'],
                analysis_date=datetime.now()
            )
            
            logger.info(
                f"Strategic plan completed: "
                f"Total budget=${response.total_budget.total_costs:,.0f}, "
                f"Priority projects={len(response.priority_projects)}, "
                f"Duration={duration:.2f}s"
            )
            
            return response
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating budget forecast: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Budget forecast generation failed: {str(e)}"
        )

@router.get(
    "/infrastructure-priorities",
    response_model=InfrastructurePrioritiesResponse,
    summary="Get Infrastructure Priorities",
    description="Get ranked list of infrastructure investment priorities across all categories and regions"
)
async def get_infrastructure_investment_priorities(
    region_id: Optional[str] = Query(
        default=None,
        description="Filter by region ID"
    ),
    priority_level: Optional[str] = Query(
        default=None,
        description="Filter by priority level: CRITICAL, HIGH, MEDIUM, LOW"
    ),
    category: Optional[str] = Query(
        default=None,
        description="Filter by infrastructure category"
    ),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
        description="Maximum number of priorities to return"
    )
):
    """
    Get ranked infrastructure investment priorities.
    
    Returns prioritized list of infrastructure investments based on:
    - Failure risk and criticality
    - Environmental impact and needs
    - Service coverage gaps
    - Population growth projections
    - Cost-benefit analysis
    
    Priorities are ranked by urgency score combining all factors.
    """
    
    if not POOL_AVAILABLE:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    try:
        async with db_pool.acquire() as conn:
            # Get priorities from engine
            priorities = await get_infrastructure_priorities(
                conn=conn,
                region_id=region_id,
                priority_level=priority_level,
                category=category,
                limit=limit
            )
            
            # Calculate totals
            total_investment = sum(p['estimated_investment'] for p in priorities)
            critical_count = sum(1 for p in priorities if p['priority_level'] == 'CRITICAL')
            high_count = sum(1 for p in priorities if p['priority_level'] == 'HIGH')
            
            response = InfrastructurePrioritiesResponse(
                total_priorities=len(priorities),
                critical_priorities=critical_count,
                high_priorities=high_count,
                priorities=[
                    InfrastructurePriority(**priority)
                    for priority in priorities
                ],
                total_estimated_investment=total_investment,
                analysis_date=datetime.now()
            )
            
            logger.info(
                f"Retrieved {len(priorities)} infrastructure priorities: "
                f"CRITICAL={critical_count}, HIGH={high_count}, "
                f"Total investment=${total_investment:,.0f}"
            )
            
            return response
            
    except Exception as e:
        logger.error(f"Error retrieving infrastructure priorities: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve priorities: {str(e)}"
        )

@router.get(
    "/summary",
    response_model=PlanningSummaryResponse,
    summary="Get Planning Summary",
    description="Get system-wide strategic planning summary statistics"
)
async def get_strategic_planning_summary():
    """
    System-wide strategic planning summary.
    
    Returns:
    - Total plans generated
    - Aggregate budget statistics by time horizon
    - Top investment categories
    - Critical regions requiring investment
    """
    
    if not POOL_AVAILABLE:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    try:
        async with db_pool.acquire() as conn:
            summary_data = await get_planning_summary(conn)
            
            # Convert to response model
            response = PlanningSummaryResponse(
                total_plans=summary_data['total_plans'],
                plans_last_30_days=summary_data['plans_last_30_days'],
                latest_plan_date=summary_data.get('latest_plan_date'),
                short_term_summary=PlanSummary(**summary_data['short_term_summary']) if summary_data.get('short_term_summary') else None,
                medium_term_summary=PlanSummary(**summary_data['medium_term_summary']) if summary_data.get('medium_term_summary') else None,
                long_term_summary=PlanSummary(**summary_data['long_term_summary']) if summary_data.get('long_term_summary') else None,
                top_investment_categories=summary_data['top_investment_categories'],
                critical_regions=summary_data['critical_regions']
            )
            
            return response
            
    except Exception as e:
        logger.error(f"Error retrieving planning summary: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve summary: {str(e)}"
        )

@router.get(
    "/health",
    response_model=HealthCheckResponse,
    summary="Health Check",
    description="Check health status of Strategic Infrastructure Planning Engine"
)
async def health_check():
    """
    Health check endpoint for monitoring.
    
    Returns:
    - Engine availability status
    - Database connectivity status
    - Total plans count
    - Latest plan timestamp
    """
    
    engine_available = True
    database_available = False
    total_plans = 0
    latest_plan_date = None
    
    # Check database
    if POOL_AVAILABLE:
        try:
            async with db_pool.acquire() as conn:
                result = await conn.fetchrow(
                    """
                    SELECT 
                        COUNT(*) as total,
                        MAX(created_at) as latest
                    FROM strategic_infrastructure_plans
                    """
                )
                database_available = True
                total_plans = result['total']
                latest_plan_date = result['latest']
        except Exception as e:
            logger.error(f"Health check database error: {e}")
            database_available = False
    
    status = "healthy" if (engine_available and database_available) else "degraded"
    
    return HealthCheckResponse(
        status=status,
        engine_available=engine_available,
        database_available=database_available,
        total_plans=total_plans,
        latest_plan_date=latest_plan_date,
        timestamp=datetime.now()
    )

# ============================================================================
# ROUTER INITIALIZATION
# ============================================================================

logger.info("✓ Strategic Infrastructure Planning Router initialized")
