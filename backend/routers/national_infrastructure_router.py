"""
National Infrastructure Intelligence Router
==========================================

FastAPI router for national-level infrastructure intelligence endpoints.
Provides aggregated analysis across multiple regions and cities.

Author: Digital Employees System
Created: March 5, 2026
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum
import logging
import json

# Database connection
from main import db_pool, POOL_AVAILABLE

# Import engine functions
from national_infrastructure_engine import (
    generate_national_infrastructure_report,
    save_national_infrastructure_report,
    InfrastructureCondition,
    InvestmentPriority,
    InfrastructureCategory,
    RegionClassification,
    format_currency,
    get_risk_level_label
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(
    prefix="/api/v1/national-infrastructure",
    tags=["National Infrastructure Intelligence"]
)


# =============================================================================
# PYDANTIC MODELS
# =============================================================================

class RiskLevel(str, Enum):
    """Risk level classifications"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    MINIMAL = "MINIMAL"


class RegionRiskSummary(BaseModel):
    """Summary of risk for a single region"""
    region_id: int
    region_name: str
    risk_score: float = Field(ge=0, le=10)
    population: int
    condition: str
    budget_needed: float
    critical_projects: int


class NationalRiskMapResponse(BaseModel):
    """Response model for national risk map"""
    country: str
    total_regions: int
    assessment_date: datetime
    
    # Regional risk distribution
    critical_risk_regions: List[RegionRiskSummary]
    high_risk_regions: List[RegionRiskSummary]
    medium_risk_regions: List[RegionRiskSummary]
    low_risk_regions: List[RegionRiskSummary]
    
    # National statistics
    average_risk_score: float
    weighted_risk_score: float
    total_population_at_risk: int
    
    # Condition distribution
    condition_distribution: Dict[str, int]
    
    # Confidence
    overall_confidence: float
    
    # Summary statistics
    summary: Dict[str, Any]


class RegionalPriority(BaseModel):
    """Regional investment priority"""
    region_id: int
    region_name: str
    priority_level: str
    risk_score: float
    urgency_score: float
    total_investment_needed: float
    population_affected: int
    primary_risks: List[str]
    critical_projects_count: int


class InvestmentPrioritiesResponse(BaseModel):
    """Response model for investment priorities"""
    country: str
    total_regions: int
    assessment_date: datetime
    
    # Priority groups
    urgent_priorities: List[RegionalPriority]
    high_priorities: List[RegionalPriority]
    medium_priorities: List[RegionalPriority]
    low_priorities: List[RegionalPriority]
    
    # Summary statistics
    total_investment_needed: float
    urgent_investment: float
    high_priority_investment: float
    regions_requiring_urgent_action: int
    
    # Recommendations
    top_5_priorities: List[RegionalPriority]


class CategoryAllocation(BaseModel):
    """Budget allocation for infrastructure category"""
    category: str
    allocated_budget: float
    percentage: float


class RegionalAllocation(BaseModel):
    """Budget allocation for a region"""
    region_id: int
    region_name: str
    priority_level: str
    allocated_budget: float
    urgency_score: float
    population: int


class BudgetAllocationResponse(BaseModel):
    """Response model for budget allocation"""
    country: str
    planning_horizon_years: int
    total_recommended_budget: float
    
    # Allocation by priority
    urgent_allocation: float
    high_priority_allocation: float
    medium_priority_allocation: float
    low_priority_allocation: float
    contingency_reserve: float
    
    # Percentages
    urgent_percent: float
    high_priority_percent: float
    medium_priority_percent: float
    low_priority_percent: float
    contingency_percent: float
    
    # Category allocations
    category_allocations: List[CategoryAllocation]
    
    # Top regional allocations
    top_regional_allocations: List[RegionalAllocation]
    
    # Allocation rationale
    allocation_rationale: str
    expected_outcomes: List[str]


class CriticalHotspot(BaseModel):
    """Critical infrastructure hotspot"""
    hotspot_id: str
    region_id: int
    region_name: str
    severity: str
    risk_score: float
    affected_population: int
    estimated_impact_cost: float
    recommended_investment: float
    action_required_by: datetime
    primary_issues: List[str]
    affected_categories: List[str]


class NationalSummaryResponse(BaseModel):
    """Response model for national summary"""
    country: str
    report_date: datetime
    
    # Overview statistics
    total_regions_assessed: int
    critical_risk_regions: int
    high_risk_regions: int
    average_national_risk_score: float
    total_population_at_risk: int
    
    # Infrastructure condition
    excellent_condition_count: int
    good_condition_count: int
    fair_condition_count: int
    poor_condition_count: int
    critical_condition_count: int
    
    # Budget
    total_recommended_budget: float
    urgent_allocation: float
    high_priority_allocation: float
    
    # Critical hotspots
    critical_hotspots_count: int
    urgent_action_required_regions: int
    top_3_hotspots: List[CriticalHotspot]
    
    # Trends (if historical data available)
    risk_trend: Optional[str] = None  # INCREASING, DECREASING, STABLE
    budget_trend: Optional[str] = None
    
    # Confidence
    confidence_score: float
    
    # Key insights
    key_insights: List[str]


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    engine_available: bool
    database_available: bool
    total_reports: int
    latest_report_date: Optional[datetime]
    timestamp: datetime


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

async def get_country_name() -> str:
    """Get country name (could be from config or database)"""
    return "Saudi Arabia"


# =============================================================================
# API ENDPOINTS
# =============================================================================

@router.get(
    "/risk-map",
    response_model=NationalRiskMapResponse,
    summary="Get National Infrastructure Risk Map",
    description="Retrieves comprehensive national-level infrastructure risk assessment"
)
async def get_national_risk_map(
    country: Optional[str] = Query(None, description="Country name (default: Saudi Arabia)"),
    save_report: bool = Query(False, description="Save report to database")
):
    """
    Generate and retrieve national infrastructure risk map
    
    Aggregates infrastructure risk data from all regions to provide:
    - Regional risk distribution (critical, high, medium, low)
    - National risk statistics
    - Infrastructure condition overview
    - Population at risk assessment
    """
    try:
        if not POOL_AVAILABLE:
            raise HTTPException(status_code=503, detail="Database connection not available")
        
        # Use default country if not provided
        if not country:
            country = await get_country_name()
        
        logger.info(f"Generating national risk map for {country}")
        
        # Generate comprehensive report
        report = await generate_national_infrastructure_report(
            db_pool=db_pool,
            country=country
        )
        
        # Save to database if requested
        if save_report:
            report_id = await save_national_infrastructure_report(db_pool, report)
            logger.info(f"Saved national report with ID: {report_id}")
        
        # Extract risk map data
        risk_map_data = report['risk_map']
        
        # Convert to response model
        response = NationalRiskMapResponse(
            country=country,
            total_regions=risk_map_data['total_regions'],
            assessment_date=datetime.fromisoformat(report['report_generated']),
            
            critical_risk_regions=[
                RegionRiskSummary(**region) for region in risk_map_data['critical_risk_regions']
            ],
            high_risk_regions=[
                RegionRiskSummary(**region) for region in risk_map_data['high_risk_regions']
            ],
            medium_risk_regions=[
                RegionRiskSummary(**region) for region in risk_map_data['medium_risk_regions']
            ],
            low_risk_regions=[
                RegionRiskSummary(**region) for region in risk_map_data['low_risk_regions']
            ],
            
            average_risk_score=risk_map_data['average_risk_score'],
            weighted_risk_score=risk_map_data['weighted_risk_score'],
            total_population_at_risk=risk_map_data['total_population_at_risk'],
            
            condition_distribution=risk_map_data['condition_distribution'],
            
            overall_confidence=risk_map_data['overall_confidence'],
            
            summary={
                "critical_regions_count": len(risk_map_data['critical_risk_regions']),
                "high_risk_regions_count": len(risk_map_data['high_risk_regions']),
                "risk_level": get_risk_level_label(risk_map_data['average_risk_score']),
                "population_at_risk_percent": round(
                    risk_map_data['total_population_at_risk'] / 
                    sum(r['population'] for r in 
                        risk_map_data['critical_risk_regions'] + 
                        risk_map_data['high_risk_regions'] + 
                        risk_map_data['medium_risk_regions'] + 
                        risk_map_data['low_risk_regions']
                    ) * 100, 1
                ) if risk_map_data['total_regions'] > 0 else 0
            }
        )
        
        logger.info(f"Risk map generated: {len(risk_map_data['critical_risk_regions'])} critical, "
                   f"{len(risk_map_data['high_risk_regions'])} high risk regions")
        
        return response
        
    except Exception as e:
        logger.error(f"Error generating risk map: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate risk map: {str(e)}")


@router.get(
    "/investment-priorities",
    response_model=InvestmentPrioritiesResponse,
    summary="Get Regional Investment Priorities",
    description="Retrieves ranked list of regional investment priorities"
)
async def get_investment_priorities(
    country: Optional[str] = Query(None, description="Country name (default: Saudi Arabia)"),
    priority_level: Optional[str] = Query(None, description="Filter by priority level (URGENT, HIGH, MEDIUM, LOW)"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of priorities to return")
):
    """
    Get regional investment priorities ranked by urgency
    
    Provides:
    - Ranked list of regions by investment priority
    - Investment amounts needed by priority level
    - Critical projects per region
    - Population impact assessment
    """
    try:
        if not POOL_AVAILABLE:
            raise HTTPException(status_code=503, detail="Database connection not available")
        
        # Use default country if not provided
        if not country:
            country = await get_country_name()
        
        logger.info(f"Retrieving investment priorities for {country}")
        
        # Generate comprehensive report
        report = await generate_national_infrastructure_report(
            db_pool=db_pool,
            country=country
        )
        
        # Extract priorities data
        priorities_data = report['regional_priorities']
        
        # Group by priority level
        urgent = [p for p in priorities_data if p['priority_level'] == 'URGENT']
        high = [p for p in priorities_data if p['priority_level'] == 'HIGH']
        medium = [p for p in priorities_data if p['priority_level'] == 'MEDIUM']
        low = [p for p in priorities_data if p['priority_level'] == 'LOW']
        
        # Filter by priority level if specified
        if priority_level:
            priority_map = {
                'URGENT': urgent,
                'HIGH': high,
                'MEDIUM': medium,
                'LOW': low
            }
            filtered_priorities = priority_map.get(priority_level.upper(), [])
        else:
            filtered_priorities = priorities_data
        
        # Apply limit
        filtered_priorities = filtered_priorities[:limit]
        
        # Calculate totals
        total_investment = sum(p['total_investment_needed'] for p in priorities_data)
        urgent_investment = sum(p['total_investment_needed'] for p in urgent)
        high_investment = sum(p['total_investment_needed'] for p in high)
        
        # Top 5 priorities by urgency
        top_5 = sorted(priorities_data, key=lambda x: x['urgency_score'], reverse=True)[:5]
        
        # Convert to response model
        response = InvestmentPrioritiesResponse(
            country=country,
            total_regions=len(priorities_data),
            assessment_date=datetime.fromisoformat(report['report_generated']),
            
            urgent_priorities=[RegionalPriority(**p) for p in urgent],
            high_priorities=[RegionalPriority(**p) for p in high],
            medium_priorities=[RegionalPriority(**p) for p in medium],
            low_priorities=[RegionalPriority(**p) for p in low],
            
            total_investment_needed=total_investment,
            urgent_investment=urgent_investment,
            high_priority_investment=high_investment,
            regions_requiring_urgent_action=len(urgent),
            
            top_5_priorities=[RegionalPriority(**p) for p in top_5]
        )
        
        logger.info(f"Investment priorities: {len(urgent)} urgent, {len(high)} high, "
                   f"{len(medium)} medium, {len(low)} low priority regions")
        
        return response
        
    except Exception as e:
        logger.error(f"Error retrieving investment priorities: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve priorities: {str(e)}")


@router.get(
    "/budget-allocation",
    response_model=BudgetAllocationResponse,
    summary="Get National Budget Allocation",
    description="Retrieves recommended national-level budget allocation"
)
async def get_budget_allocation(
    country: Optional[str] = Query(None, description="Country name (default: Saudi Arabia)"),
    planning_horizon_years: int = Query(5, ge=1, le=20, description="Planning horizon in years")
):
    """
    Get recommended national budget allocation
    
    Provides:
    - Total recommended budget
    - Allocation by priority level (urgent, high, medium, low)
    - Allocation by infrastructure category
    - Regional budget breakdown
    - Expected outcomes and ROI
    """
    try:
        if not POOL_AVAILABLE:
            raise HTTPException(status_code=503, detail="Database connection not available")
        
        # Use default country if not provided
        if not country:
            country = await get_country_name()
        
        logger.info(f"Generating budget allocation for {country} ({planning_horizon_years} years)")
        
        # Generate comprehensive report
        report = await generate_national_infrastructure_report(
            db_pool=db_pool,
            country=country,
            planning_horizon_years=planning_horizon_years
        )
        
        # Extract budget allocation data
        budget_data = report['budget_allocation']
        
        # Calculate percentages
        total_budget = budget_data['total_recommended_budget']
        urgent_percent = (budget_data['urgent_allocation'] / total_budget * 100) if total_budget > 0 else 0
        high_percent = (budget_data['high_priority_allocation'] / total_budget * 100) if total_budget > 0 else 0
        medium_percent = (budget_data['medium_priority_allocation'] / total_budget * 100) if total_budget > 0 else 0
        low_percent = (budget_data['low_priority_allocation'] / total_budget * 100) if total_budget > 0 else 0
        contingency_percent = (budget_data['contingency_reserve'] / total_budget * 100) if total_budget > 0 else 0
        
        # Convert category allocations to list
        category_allocations_list = [
            CategoryAllocation(
                category=cat,
                allocated_budget=amount,
                percentage=round((amount / total_budget * 100), 1) if total_budget > 0 else 0
            )
            for cat, amount in budget_data['category_allocations'].items()
        ]
        category_allocations_list.sort(key=lambda x: x.allocated_budget, reverse=True)
        
        # Top 10 regional allocations
        top_regional_allocations = sorted(
            budget_data['regional_allocations'],
            key=lambda x: x['allocated_budget'],
            reverse=True
        )[:10]
        
        # Convert to response model
        response = BudgetAllocationResponse(
            country=country,
            planning_horizon_years=planning_horizon_years,
            total_recommended_budget=total_budget,
            
            urgent_allocation=budget_data['urgent_allocation'],
            high_priority_allocation=budget_data['high_priority_allocation'],
            medium_priority_allocation=budget_data['medium_priority_allocation'],
            low_priority_allocation=budget_data['low_priority_allocation'],
            contingency_reserve=budget_data['contingency_reserve'],
            
            urgent_percent=round(urgent_percent, 1),
            high_priority_percent=round(high_percent, 1),
            medium_priority_percent=round(medium_percent, 1),
            low_priority_percent=round(low_percent, 1),
            contingency_percent=round(contingency_percent, 1),
            
            category_allocations=category_allocations_list,
            
            top_regional_allocations=[
                RegionalAllocation(**alloc) for alloc in top_regional_allocations
            ],
            
            allocation_rationale=budget_data['allocation_rationale'],
            expected_outcomes=budget_data['expected_outcomes']
        )
        
        logger.info(f"Budget allocation: {format_currency(total_budget)} total, "
                   f"{format_currency(budget_data['urgent_allocation'])} urgent")
        
        return response
        
    except Exception as e:
        logger.error(f"Error generating budget allocation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate budget allocation: {str(e)}")


@router.get(
    "/summary",
    response_model=NationalSummaryResponse,
    summary="Get National Infrastructure Summary",
    description="Retrieves high-level national infrastructure intelligence summary"
)
async def get_national_summary(
    country: Optional[str] = Query(None, description="Country name (default: Saudi Arabia)")
):
    """
    Get national infrastructure intelligence summary
    
    Provides high-level overview of:
    - National risk assessment
    - Budget recommendations
    - Critical hotspots
    - Infrastructure condition distribution
    - Key insights and trends
    """
    try:
        if not POOL_AVAILABLE:
            raise HTTPException(status_code=503, detail="Database connection not available")
        
        # Use default country if not provided
        if not country:
            country = await get_country_name()
        
        logger.info(f"Generating national summary for {country}")
        
        # Check if recent report exists in database
        async with db_pool.acquire() as conn:
            latest_report = await conn.fetchrow("""
                SELECT 
                    report_id,
                    country,
                    total_regions,
                    critical_risk_regions,
                    high_risk_regions,
                    medium_risk_regions,
                    low_risk_regions,
                    average_risk_score,
                    total_population_at_risk,
                    excellent_condition_count,
                    good_condition_count,
                    fair_condition_count,
                    poor_condition_count,
                    critical_condition_count,
                    total_recommended_budget,
                    urgent_allocation,
                    high_priority_allocation,
                    critical_hotspots_count,
                    urgent_action_required_regions,
                    critical_hotspots,
                    confidence_score,
                    created_at
                FROM national_infrastructure_reports
                WHERE country = $1
                ORDER BY created_at DESC
                LIMIT 1
            """, country)
            
            # Get previous report for trend analysis
            previous_report = await conn.fetchrow("""
                SELECT average_risk_score, total_recommended_budget
                FROM national_infrastructure_reports
                WHERE country = $1
                ORDER BY created_at DESC
                OFFSET 1 LIMIT 1
            """, country)
        
        # If no recent report, generate new one
        if not latest_report:
            logger.info("No existing report found, generating new report")
            full_report = await generate_national_infrastructure_report(
                db_pool=db_pool,
                country=country
            )
            
            # Extract summary data from generated report
            exec_summary = full_report['executive_summary']
            risk_map = full_report['risk_map']
            budget = full_report['budget_allocation']
            hotspots = full_report['critical_hotspots']
            
            response = NationalSummaryResponse(
                country=country,
                report_date=datetime.fromisoformat(full_report['report_generated']),
                
                total_regions_assessed=exec_summary['total_regions_assessed'],
                critical_risk_regions=exec_summary['critical_risk_regions'],
                high_risk_regions=exec_summary['high_risk_regions'],
                average_national_risk_score=exec_summary['average_national_risk_score'],
                total_population_at_risk=exec_summary['total_population_at_risk'],
                
                excellent_condition_count=risk_map['condition_distribution'].get('EXCELLENT', 0),
                good_condition_count=risk_map['condition_distribution'].get('GOOD', 0),
                fair_condition_count=risk_map['condition_distribution'].get('FAIR', 0),
                poor_condition_count=risk_map['condition_distribution'].get('POOR', 0),
                critical_condition_count=risk_map['condition_distribution'].get('CRITICAL', 0),
                
                total_recommended_budget=budget['total_recommended_budget'],
                urgent_allocation=budget['urgent_allocation'],
                high_priority_allocation=budget['high_priority_allocation'],
                
                critical_hotspots_count=len(hotspots),
                urgent_action_required_regions=sum(1 for h in hotspots if h['severity'] == 'CRITICAL'),
                top_3_hotspots=[CriticalHotspot(**h) for h in hotspots[:3]],
                
                risk_trend=None,
                budget_trend=None,
                
                confidence_score=full_report['confidence_score'],
                
                key_insights=[
                    f"{exec_summary['critical_risk_regions']} regions at critical risk requiring immediate action",
                    f"Total infrastructure investment needed: {format_currency(budget['total_recommended_budget'])}",
                    f"{exec_summary['total_population_at_risk']:,} people in high-risk regions",
                    f"National average risk score: {exec_summary['average_national_risk_score']:.1f}/10"
                ]
            )
        else:
            # Use existing report from database
            # Parse critical hotspots from JSONB
            hotspots_data = json.loads(latest_report['critical_hotspots']) if latest_report['critical_hotspots'] else []
            top_3_hotspots = [CriticalHotspot(**h) for h in hotspots_data[:3]]
            
            # Determine trends
            risk_trend = None
            budget_trend = None
            if previous_report:
                if latest_report['average_risk_score'] > previous_report['average_risk_score'] + 0.5:
                    risk_trend = "INCREASING"
                elif latest_report['average_risk_score'] < previous_report['average_risk_score'] - 0.5:
                    risk_trend = "DECREASING"
                else:
                    risk_trend = "STABLE"
                
                if latest_report['total_recommended_budget'] > previous_report['total_recommended_budget'] * 1.1:
                    budget_trend = "INCREASING"
                elif latest_report['total_recommended_budget'] < previous_report['total_recommended_budget'] * 0.9:
                    budget_trend = "DECREASING"
                else:
                    budget_trend = "STABLE"
            
            response = NationalSummaryResponse(
                country=country,
                report_date=latest_report['created_at'],
                
                total_regions_assessed=latest_report['total_regions'],
                critical_risk_regions=latest_report['critical_risk_regions'],
                high_risk_regions=latest_report['high_risk_regions'],
                average_national_risk_score=float(latest_report['average_risk_score']),
                total_population_at_risk=latest_report['total_population_at_risk'],
                
                excellent_condition_count=latest_report['excellent_condition_count'],
                good_condition_count=latest_report['good_condition_count'],
                fair_condition_count=latest_report['fair_condition_count'],
                poor_condition_count=latest_report['poor_condition_count'],
                critical_condition_count=latest_report['critical_condition_count'],
                
                total_recommended_budget=float(latest_report['total_recommended_budget']),
                urgent_allocation=float(latest_report['urgent_allocation']),
                high_priority_allocation=float(latest_report['high_priority_allocation']),
                
                critical_hotspots_count=latest_report['critical_hotspots_count'],
                urgent_action_required_regions=latest_report['urgent_action_required_regions'],
                top_3_hotspots=top_3_hotspots,
                
                risk_trend=risk_trend,
                budget_trend=budget_trend,
                
                confidence_score=float(latest_report['confidence_score']),
                
                key_insights=[
                    f"{latest_report['critical_risk_regions']} regions at critical risk requiring immediate action",
                    f"Total infrastructure investment needed: {format_currency(float(latest_report['total_recommended_budget']))}",
                    f"{latest_report['total_population_at_risk']:,} people in high-risk regions",
                    f"National average risk score: {float(latest_report['average_risk_score']):.1f}/10",
                    f"Risk trend: {risk_trend}" if risk_trend else "First assessment - no trend data"
                ]
            )
        
        logger.info(f"National summary generated for {country}")
        return response
        
    except Exception as e:
        logger.error(f"Error generating national summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate summary: {str(e)}")


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    summary="Health Check",
    description="Check health status of national infrastructure intelligence system"
)
async def health_check():
    """
    Health check endpoint for monitoring
    """
    try:
        # Check database connectivity
        db_available = POOL_AVAILABLE
        
        # Check if reports exist
        total_reports = 0
        latest_date = None
        
        if db_available:
            async with db_pool.acquire() as conn:
                count_result = await conn.fetchval(
                    "SELECT COUNT(*) FROM national_infrastructure_reports"
                )
                total_reports = count_result or 0
                
                if total_reports > 0:
                    latest = await conn.fetchval(
                        "SELECT MAX(created_at) FROM national_infrastructure_reports"
                    )
                    latest_date = latest
        
        # Check engine availability
        engine_available = True  # Engine is always available as a Python module
        
        # Overall status
        status = "healthy" if (db_available and engine_available) else "degraded"
        
        return HealthCheckResponse(
            status=status,
            engine_available=engine_available,
            database_available=db_available,
            total_reports=total_reports,
            latest_report_date=latest_date,
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Health check error: {str(e)}")
        return HealthCheckResponse(
            status="unhealthy",
            engine_available=False,
            database_available=False,
            total_reports=0,
            latest_report_date=None,
            timestamp=datetime.now()
        )


# =============================================================================
# ROUTER METADATA
# =============================================================================

logger.info("National Infrastructure Intelligence Router initialized")
