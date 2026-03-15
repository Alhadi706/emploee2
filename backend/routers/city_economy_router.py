"""
City Economy Intelligence Engine - REST API Router
Phase 33: Enterprise Platform - Digital Employees System

This router provides API endpoints for analyzing urban economic activity,
investment patterns, and economic forecasting.

Created: March 7, 2026
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Body, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum
import logging

from city_economy_engine import (
    get_city_economy_engine,
    CityEconomyEngine,
    EconomicIndicatorType,
    InvestmentType,
    InvestmentStatus,
    BusinessSector,
    PropertyType,
    EconomicRiskLevel,
    ForecastConfidence
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/economy", tags=["City Economy Intelligence Engine"])


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class EconomicIndicatorTypeEnum(str, Enum):
    """Economic indicator types"""
    GDP = "gdp"
    EMPLOYMENT = "employment"
    INFLATION = "inflation"
    INVESTMENT = "investment"
    PROPERTY_VALUE = "property_value"
    BUSINESS_ACTIVITY = "business_activity"
    RETAIL_SALES = "retail_sales"
    TAX_REVENUE = "tax_revenue"
    CONSUMER_CONFIDENCE = "consumer_confidence"
    INDUSTRIAL_OUTPUT = "industrial_output"


class InvestmentTypeEnum(str, Enum):
    """Investment types"""
    INFRASTRUCTURE = "infrastructure"
    REAL_ESTATE = "real_estate"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    TECHNOLOGY = "technology"
    TOURISM = "tourism"
    EDUCATION = "education"
    HEALTHCARE = "healthcare"
    ENERGY = "energy"
    TRANSPORTATION = "transportation"


class PropertyTypeEnum(str, Enum):
    """Property types"""
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    MIXED_USE = "mixed_use"
    LAND = "land"
    OFFICE = "office"
    RETAIL_SPACE = "retail_space"
    WAREHOUSE = "warehouse"


class BusinessSectorEnum(str, Enum):
    """Business sectors"""
    RETAIL = "retail"
    SERVICES = "services"
    MANUFACTURING = "manufacturing"
    TECHNOLOGY = "technology"
    FINANCE = "finance"
    HEALTHCARE = "healthcare"
    EDUCATION = "education"
    HOSPITALITY = "hospitality"
    CONSTRUCTION = "construction"
    AGRICULTURE = "agriculture"
    ENERGY = "energy"
    TRANSPORTATION = "transportation"


class EconomicIndicatorResponse(BaseModel):
    """Economic indicator response model"""
    indicator_id: int
    indicator_type: str
    indicator_date: datetime
    value: float
    previous_value: Optional[float]
    change_percentage: Optional[float]
    unit: str
    geographic_scope: str

    class Config:
        schema_extra = {
            "example": {
                "indicator_id": 1001,
                "indicator_type": "gdp",
                "indicator_date": "2026-03-01T00:00:00Z",
                "value": 505000000000,
                "previous_value": 500000000000,
                "change_percentage": 1.0,
                "unit": "USD",
                "geographic_scope": "city"
            }
        }


class InvestmentProjectResponse(BaseModel):
    """Investment project response model"""
    project_id: int
    project_name: str
    investment_type: str
    investment_amount: float
    status: str
    start_date: Optional[datetime]
    completion_date: Optional[datetime]
    expected_jobs: int
    expected_roi: Optional[float]
    economic_impact: Dict[str, Any]

    class Config:
        schema_extra = {
            "example": {
                "project_id": 501,
                "project_name": "City Center Redevelopment",
                "investment_type": "real_estate",
                "investment_amount": 250000000,
                "status": "in_progress",
                "start_date": "2026-01-01T00:00:00Z",
                "completion_date": "2028-12-31T00:00:00Z",
                "expected_jobs": 1500,
                "expected_roi": 15.5,
                "economic_impact": {"multiplier_effect": 2.2}
            }
        }


class InvestmentAnalysisResponse(BaseModel):
    """Investment analysis response model"""
    project_id: int
    project_name: str
    investment_amount: float
    direct_jobs: int
    indirect_jobs: int
    total_economic_output: float
    gdp_contribution: float
    tax_revenue_impact: float
    property_value_uplift: float
    multiplier_effect: float
    payback_period_years: float
    net_present_value: float
    internal_rate_of_return: float
    confidence_score: float

    class Config:
        schema_extra = {
            "example": {
                "project_id": 501,
                "project_name": "City Center Redevelopment",
                "investment_amount": 250000000,
                "direct_jobs": 2500,
                "indirect_jobs": 4500,
                "total_economic_output": 550000000,
                "gdp_contribution": 0.11,
                "tax_revenue_impact": 82500000,
                "property_value_uplift": 30000000,
                "multiplier_effect": 2.2,
                "payback_period_years": 4.5,
                "net_present_value": 85000000,
                "internal_rate_of_return": 0.185,
                "confidence_score": 0.85
            }
        }


class EconomicForecastResponse(BaseModel):
    """Economic forecast response model"""
    forecast_type: str
    forecast_date: datetime
    target_period: datetime
    predicted_value: float
    confidence_level: str
    confidence_score: float
    methodology: str
    scenarios: Optional[Dict[str, Any]]

    class Config:
        schema_extra = {
            "example": {
                "forecast_type": "employment",
                "forecast_date": "2026-03-07T00:00:00Z",
                "target_period": "2027-03-07T00:00:00Z",
                "predicted_value": 1050000,
                "confidence_level": "high",
                "confidence_score": 0.82,
                "methodology": "trend_analysis_with_investment_impact",
                "scenarios": {
                    "pessimistic": 1020000,
                    "base": 1050000,
                    "optimistic": 1100000
                }
            }
        }


class InvestmentOpportunityResponse(BaseModel):
    """Investment opportunity response model"""
    opportunity_id: str
    opportunity_type: str
    description: str
    estimated_investment: float
    expected_return: float
    roi_percentage: float
    job_creation_potential: int
    economic_impact_score: float
    risk_level: str
    priority_score: float
    sector: str
    timeframe: str
    rationale: str

    class Config:
        schema_extra = {
            "example": {
                "opportunity_id": "tech_smart_city_1234567890",
                "opportunity_type": "technology",
                "description": "Smart city technology and digital infrastructure",
                "estimated_investment": 300000000,
                "expected_return": 750000000,
                "roi_percentage": 25.0,
                "job_creation_potential": 1500,
                "economic_impact_score": 88.0,
                "risk_level": "moderate",
                "priority_score": 0.90,
                "sector": "technology",
                "timeframe": "3-5 years",
                "rationale": "Technology investments show highest economic multiplier effects"
            }
        }


class EconomicRiskResponse(BaseModel):
    """Economic risk assessment response model"""
    risk_level: str
    risk_score: float
    risk_factors: List[Dict[str, Any]]
    mitigation_strategies: List[str]
    impact_likelihood: float
    impact_severity: float
    geographic_exposure: Dict[str, float]
    sector_exposure: Dict[str, float]

    class Config:
        schema_extra = {
            "example": {
                "risk_level": "moderate",
                "risk_score": 42.5,
                "risk_factors": [
                    {
                        "factor": "gdp_slow_growth",
                        "severity": "low",
                        "description": "GDP growing slowly at 1.5%"
                    }
                ],
                "mitigation_strategies": [
                    "Diversify economic base to reduce sector concentration",
                    "Stimulate economic activity through targeted investments"
                ],
                "impact_likelihood": 0.425,
                "impact_severity": 0.35,
                "geographic_exposure": {"downtown": 0.35, "suburbs": 0.45},
                "sector_exposure": {"services": 0.40, "retail": 0.25}
            }
        }


class PropertyForecastRequest(BaseModel):
    """Request model for property value forecast"""
    tenant_id: int = Field(..., description="Tenant identifier")
    property_type: PropertyTypeEnum = Field(..., description="Property type to forecast")
    geographic_zone: Optional[str] = Field(None, description="Geographic zone")
    forecast_years: int = Field(5, ge=1, le=10, description="Forecast horizon in years")


class EmploymentForecastRequest(BaseModel):
    """Request model for employment forecast"""
    tenant_id: int = Field(..., description="Tenant identifier")
    forecast_years: int = Field(5, ge=1, le=10, description="Forecast horizon in years")


class BusinessForecastRequest(BaseModel):
    """Request model for business expansion forecast"""
    tenant_id: int = Field(..., description="Tenant identifier")
    sector: BusinessSectorEnum = Field(..., description="Business sector")
    forecast_years: int = Field(3, ge=1, le=7, description="Forecast horizon in years")


class EconomicHealthResponse(BaseModel):
    """Economic health dashboard response"""
    tenant_id: int
    current_gdp: Optional[float]
    gdp_growth: Optional[float]
    unemployment_rate: Optional[float]
    property_growth_3m: Optional[float]
    total_businesses: Optional[int]
    active_investments: Optional[float]
    health_score: float
    health_status: str

    class Config:
        schema_extra = {
            "example": {
                "tenant_id": 1,
                "current_gdp": 505000000000,
                "gdp_growth": 2.5,
                "unemployment_rate": 4.5,
                "property_growth_3m": 6.2,
                "total_businesses": 125000,
                "active_investments": 2500000000,
                "health_score": 78.5,
                "health_status": "healthy"
            }
        }


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

async def get_engine() -> CityEconomyEngine:
    """Get the city economy engine instance"""
    engine = get_city_economy_engine()
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="City economy engine not initialized"
        )
    return engine


# ============================================================================
# ECONOMIC INDICATORS ENDPOINTS
# ============================================================================

@router.get(
    "/indicators",
    response_model=List[EconomicIndicatorResponse],
    summary="Get Economic Indicators",
    description="Retrieve economic indicators with optional filtering"
)
async def get_economic_indicators(
    tenant_id: int = Query(..., description="Tenant identifier"),
    indicator_type: Optional[EconomicIndicatorTypeEnum] = Query(None, description="Filter by indicator type"),
    start_date: Optional[datetime] = Query(None, description="Start date for filtering"),
    end_date: Optional[datetime] = Query(None, description="End date for filtering"),
    limit: int = Query(100, ge=1, le=500, description="Maximum results"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Retrieve economic indicators for analysis and monitoring.
    
    Indicators include GDP, employment, inflation, investment levels,
    property values, business activity, and more.
    """
    try:
        indicator_type_obj = EconomicIndicatorType[indicator_type.value.upper()] if indicator_type else None
        
        indicators = await engine.get_economic_indicators(
            tenant_id=tenant_id,
            indicator_type=indicator_type_obj,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )
        
        return [
            EconomicIndicatorResponse(
                indicator_id=ind.indicator_id,
                indicator_type=ind.indicator_type.value,
                indicator_date=ind.indicator_date,
                value=ind.value,
                previous_value=ind.previous_value,
                change_percentage=ind.change_percentage,
                unit=ind.unit,
                geographic_scope=ind.geographic_scope
            )
            for ind in indicators
        ]
        
    except Exception as e:
        logger.error(f"Error retrieving economic indicators: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve indicators: {str(e)}"
        )


@router.get(
    "/indicators/health",
    response_model=EconomicHealthResponse,
    summary="Get Economic Health Status",
    description="Get comprehensive economic health dashboard"
)
async def get_economic_health(
    tenant_id: int = Query(..., description="Tenant identifier"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Get comprehensive economic health status including GDP, employment,
    property market, business activity, and overall health score.
    """
    try:
        # Get health metrics from view
        health_data = await engine.db_pool.fetchrow("""
            SELECT * FROM v_economic_health WHERE tenant_id = $1
        """, tenant_id)
        
        if not health_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No economic data available for tenant"
            )
        
        # Calculate health score
        health_score_row = await engine.db_pool.fetchval("""
            SELECT calculate_economic_health_score($1)
        """, tenant_id)
        
        health_score = float(health_score_row) if health_score_row else 50.0
        
        # Determine health status
        if health_score >= 75:
            health_status = "excellent"
        elif health_score >= 60:
            health_status = "good"
        elif health_score >= 40:
            health_status = "fair"
        elif health_score >= 25:
            health_status = "poor"
        else:
            health_status = "critical"
        
        return EconomicHealthResponse(
            tenant_id=tenant_id,
            current_gdp=float(health_data['current_gdp']) if health_data['current_gdp'] else None,
            gdp_growth=float(health_data['gdp_growth']) if health_data['gdp_growth'] else None,
            unemployment_rate=float(health_data['unemployment_rate']) if health_data['unemployment_rate'] else None,
            property_growth_3m=float(health_data['property_growth_3m']) if health_data['property_growth_3m'] else None,
            total_businesses=health_data['total_businesses'],
            active_investments=float(health_data['active_investments']) if health_data['active_investments'] else None,
            health_score=health_score,
            health_status=health_status
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving economic health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve economic health"
        )


# ============================================================================
# INVESTMENT ANALYSIS ENDPOINTS
# ============================================================================

@router.post(
    "/analyze",
    response_model=InvestmentAnalysisResponse,
    summary="Analyze Investment Project",
    description="Perform comprehensive economic impact analysis of an investment project"
)
async def analyze_investment(
    project_id: int = Body(..., description="Investment project ID"),
    tenant_id: int = Body(..., description="Tenant identifier"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Analyze the economic impact of an investment project.
    
    Returns comprehensive analysis including job creation, GDP impact,
    tax revenue, property value effects, and financial metrics.
    """
    try:
        analysis = await engine.analyze_investment_project(tenant_id, project_id)
        
        impact = analysis['impact_analysis']
        
        return InvestmentAnalysisResponse(
            project_id=analysis['project_id'],
            project_name=analysis['project_name'],
            investment_amount=analysis['investment_amount'],
            direct_jobs=impact['direct_jobs'],
            indirect_jobs=impact['indirect_jobs'],
            total_economic_output=impact['total_economic_output'],
            gdp_contribution=impact['gdp_contribution'],
            tax_revenue_impact=impact['tax_revenue_impact'],
            property_value_uplift=impact['property_value_uplift'],
            multiplier_effect=impact['multiplier_effect'],
            payback_period_years=impact['payback_period_years'],
            net_present_value=impact['net_present_value'],
            internal_rate_of_return=impact['internal_rate_of_return'],
            confidence_score=impact['confidence_score']
        )
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error analyzing investment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze investment project"
        )


@router.get(
    "/investments",
    response_model=List[InvestmentProjectResponse],
    summary="List Investment Projects",
    description="Retrieve investment projects with optional filtering"
)
async def list_investment_projects(
    tenant_id: int = Query(..., description="Tenant identifier"),
    investment_type: Optional[InvestmentTypeEnum] = Query(None, description="Filter by type"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=200, description="Maximum results"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    List investment projects with optional filtering by type and status.
    """
    try:
        query = """
            SELECT project_id, project_name, investment_type, investment_amount,
                   status, start_date, completion_date, expected_jobs, 
                   expected_roi, economic_impact
            FROM investment_projects
            WHERE tenant_id = $1
        """
        params = [tenant_id]
        param_count = 1
        
        if investment_type:
            param_count += 1
            query += f" AND investment_type = ${param_count}"
            params.append(investment_type.value)
        
        if status:
            param_count += 1
            query += f" AND status = ${param_count}"
            params.append(status)
        
        query += f" ORDER BY created_at DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            InvestmentProjectResponse(
                project_id=row['project_id'],
                project_name=row['project_name'],
                investment_type=row['investment_type'],
                investment_amount=float(row['investment_amount']),
                status=row['status'],
                start_date=row['start_date'],
                completion_date=row['completion_date'],
                expected_jobs=row['expected_jobs'],
                expected_roi=float(row['expected_roi']) if row['expected_roi'] else None,
                economic_impact=row['economic_impact'] if row['economic_impact'] else {}
            )
            for row in rows
        ]
        
    except Exception as e:
        logger.error(f"Error listing investment projects: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list investment projects"
        )


# ============================================================================
# FORECASTING ENDPOINTS
# ============================================================================

@router.get(
    "/forecasts",
    response_model=List[EconomicForecastResponse],
    summary="Get Economic Forecasts",
    description="Retrieve economic forecasts"
)
async def get_forecasts(
    tenant_id: int = Query(..., description="Tenant identifier"),
    forecast_type: Optional[str] = Query(None, description="Filter by forecast type"),
    limit: int = Query(20, ge=1, le=100, description="Maximum results"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Retrieve economic forecasts including employment, property values,
    and business growth predictions.
    """
    try:
        query = """
            SELECT forecast_id, forecast_type, forecast_date, target_period,
                   predicted_value, confidence_level, confidence_score,
                   methodology, scenarios
            FROM economic_forecasts
            WHERE tenant_id = $1
        """
        params = [tenant_id]
        param_count = 1
        
        if forecast_type:
            param_count += 1
            query += f" AND forecast_type = ${param_count}"
            params.append(forecast_type)
        
        query += f" ORDER BY forecast_date DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            EconomicForecastResponse(
                forecast_type=row['forecast_type'],
                forecast_date=row['forecast_date'],
                target_period=row['target_period'],
                predicted_value=float(row['predicted_value']),
                confidence_level=row['confidence_level'],
                confidence_score=float(row['confidence_score']),
                methodology=row['methodology'],
                scenarios=row['scenarios'] if row['scenarios'] else None
            )
            for row in rows
        ]
        
    except Exception as e:
        logger.error(f"Error retrieving forecasts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve forecasts"
        )


@router.post(
    "/forecasts/employment",
    response_model=Dict[str, Any],
    summary="Generate Employment Forecast",
    description="Generate employment growth forecast"
)
async def forecast_employment(
    request: EmploymentForecastRequest,
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Generate employment forecast based on historical trends and
    planned investment projects.
    """
    try:
        forecast = await engine.generate_economic_forecast(
            tenant_id=request.tenant_id,
            forecast_type='employment',
            forecast_years=request.forecast_years
        )
        
        # Get detailed forecast data
        employment_stats = await engine._get_employment_statistics(request.tenant_id)
        project_rows = await engine.db_pool.fetch("""
            SELECT * FROM investment_projects
            WHERE tenant_id = $1 AND status IN ('approved', 'in_progress')
        """, request.tenant_id)
        
        from city_economy_engine import InvestmentProject, InvestmentType, InvestmentStatus
        
        projects = [
            InvestmentProject(
                project_id=row['project_id'],
                tenant_id=row['tenant_id'],
                project_name=row['project_name'],
                investment_type=InvestmentType[row['investment_type']],
                investment_amount=float(row['investment_amount']),
                status=InvestmentStatus[row['status']],
                start_date=row['start_date'],
                completion_date=row['completion_date'],
                expected_jobs=row['expected_jobs']
            )
            for row in project_rows
        ]
        
        forecast_data = engine.employment_model.predict_job_creation(
            historical_employment=employment_stats,
            investment_projects=projects,
            forecast_years=request.forecast_years
        )
        
        return {
            'tenant_id': request.tenant_id,
            'forecast_type': 'employment',
            'forecast_years': request.forecast_years,
            'forecast': forecast_data['forecast'],
            'current_employment': forecast_data.get('current_employment'),
            'annual_growth_rate': forecast_data.get('annual_growth_rate'),
            'confidence': forecast_data['confidence'],
            'methodology': forecast_data['methodology'],
            'generated_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating employment forecast: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate employment forecast"
        )


@router.post(
    "/forecasts/property",
    response_model=Dict[str, Any],
    summary="Generate Property Value Forecast",
    description="Generate property value growth forecast"
)
async def forecast_property_values(
    request: PropertyForecastRequest,
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Generate property value forecast for a specific property type and zone.
    """
    try:
        property_data = await engine._get_property_market_data(request.tenant_id)
        
        project_rows = await engine.db_pool.fetch("""
            SELECT * FROM investment_projects
            WHERE tenant_id = $1 AND status IN ('approved', 'in_progress')
        """, request.tenant_id)
        
        from city_economy_engine import InvestmentProject, InvestmentType, InvestmentStatus, PropertyType
        
        projects = [
            InvestmentProject(
                project_id=row['project_id'],
                investment_type=InvestmentType[row['investment_type']],
                investment_amount=float(row['investment_amount']),
                status=InvestmentStatus[row['status']]
            )
            for row in project_rows
        ]
        
        forecast_data = engine.property_model.predict_property_value_growth(
            historical_data=property_data,
            investment_projects=projects,
            property_type=PropertyType[request.property_type.value.upper()],
            geographic_zone=request.geographic_zone,
            forecast_years=request.forecast_years
        )
        
        return {
            'tenant_id': request.tenant_id,
            'property_type': request.property_type.value,
            'geographic_zone': request.geographic_zone,
            'forecast_years': request.forecast_years,
            **forecast_data,
            'generated_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating property forecast: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate property forecast"
        )


@router.post(
    "/forecasts/business",
    response_model=Dict[str, Any],
    summary="Generate Business Expansion Forecast",
    description="Generate business sector expansion forecast"
)
async def forecast_business_expansion(
    request: BusinessForecastRequest,
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Generate forecast for business expansion in a specific sector.
    """
    try:
        business_activity = await engine._get_business_activity(request.tenant_id)
        indicators = await engine.get_economic_indicators(request.tenant_id)
        
        from city_economy_engine import BusinessSector
        
        forecast_data = engine.business_model.predict_business_expansion(
            historical_activity=business_activity,
            economic_indicators=indicators,
            sector=BusinessSector[request.sector.value.upper()],
            forecast_years=request.forecast_years
        )
        
        return {
            'tenant_id': request.tenant_id,
            'sector': request.sector.value,
            'forecast_years': request.forecast_years,
            **forecast_data,
            'generated_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating business forecast: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate business forecast"
        )


# ============================================================================
# INVESTMENT OPPORTUNITIES ENDPOINTS
# ============================================================================

@router.get(
    "/investment-opportunities",
    response_model=List[InvestmentOpportunityResponse],
    summary="Get Investment Opportunities",
    description="Retrieve identified investment opportunities"
)
async def get_investment_opportunities(
    tenant_id: int = Query(..., description="Tenant identifier"),
    max_results: int = Query(10, ge=1, le=50, description="Maximum opportunities to return"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Get top investment opportunities identified through economic analysis.
    
    Opportunities are ranked by priority score, ROI potential, and
    economic impact.
    """
    try:
        opportunities = await engine.identify_opportunities(tenant_id, max_results)
        
        return [
            InvestmentOpportunityResponse(
                opportunity_id=opp.opportunity_id,
                opportunity_type=opp.opportunity_type,
                description=opp.description,
                estimated_investment=opp.estimated_investment,
                expected_return=opp.expected_return,
                roi_percentage=opp.roi_percentage,
                job_creation_potential=opp.job_creation_potential,
                economic_impact_score=opp.economic_impact_score,
                risk_level=opp.risk_level.value,
                priority_score=opp.priority_score,
                sector=opp.sector,
                timeframe=opp.timeframe,
                rationale=opp.rationale
            )
            for opp in opportunities
        ]
        
    except Exception as e:
        logger.error(f"Error retrieving opportunities: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve investment opportunities"
        )


# ============================================================================
# RISK ASSESSMENT ENDPOINTS
# ============================================================================

@router.get(
    "/risk-assessment",
    response_model=EconomicRiskResponse,
    summary="Assess Economic Risk",
    description="Perform comprehensive economic risk assessment"
)
async def assess_economic_risk(
    tenant_id: int = Query(..., description="Tenant identifier"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Assess overall economic risk based on multiple indicators including
    GDP trends, unemployment, business activity, and property markets.
    """
    try:
        risk_assessment = await engine.assess_economic_risk(tenant_id)
        
        return EconomicRiskResponse(
            risk_level=risk_assessment.risk_level.value,
            risk_score=risk_assessment.risk_score,
            risk_factors=risk_assessment.risk_factors,
            mitigation_strategies=risk_assessment.mitigation_strategies,
            impact_likelihood=risk_assessment.impact_likelihood,
            impact_severity=risk_assessment.impact_severity,
            geographic_exposure=risk_assessment.geographic_exposure,
            sector_exposure=risk_assessment.sector_exposure
        )
        
    except Exception as e:
        logger.error(f"Error assessing economic risk: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to assess economic risk"
        )


# ============================================================================
# BUSINESS ACTIVITY ENDPOINTS
# ============================================================================

@router.get(
    "/business-activity",
    response_model=Dict[str, Any],
    summary="Get Business Activity Data",
    description="Retrieve business activity metrics by sector"
)
async def get_business_activity(
    tenant_id: int = Query(..., description="Tenant identifier"),
    sector: Optional[BusinessSectorEnum] = Query(None, description="Filter by sector"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    limit: int = Query(50, ge=1, le=200, description="Maximum results"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Retrieve business activity data including business counts,
    new registrations, closures, and growth rates.
    """
    try:
        query = """
            SELECT activity_id, sector, activity_date, business_count,
                   new_businesses, closed_businesses, total_revenue,
                   employment_count, growth_rate, geographic_zone
            FROM business_activity
            WHERE tenant_id = $1
        """
        params = [tenant_id]
        param_count = 1
        
        if sector:
            param_count += 1
            query += f" AND sector = ${param_count}"
            params.append(sector.value)
        
        if start_date:
            param_count += 1
            query += f" AND activity_date >= ${param_count}"
            params.append(start_date)
        
        query += f" ORDER BY activity_date DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        rows = await engine.db_pool.fetch(query, *params)
        
        activities = [
            {
                'activity_id': row['activity_id'],
                'sector': row['sector'],
                'activity_date': row['activity_date'].isoformat(),
                'business_count': row['business_count'],
                'new_businesses': row['new_businesses'],
                'closed_businesses': row['closed_businesses'],
                'net_formation': row['new_businesses'] - row['closed_businesses'],
                'total_revenue': float(row['total_revenue']) if row['total_revenue'] else None,
                'employment_count': row['employment_count'],
                'growth_rate': float(row['growth_rate']) if row['growth_rate'] else None,
                'geographic_zone': row['geographic_zone']
            }
            for row in rows
        ]
        
        return {
            'tenant_id': tenant_id,
            'sector': sector.value if sector else 'all',
            'count': len(activities),
            'activities': activities
        }
        
    except Exception as e:
        logger.error(f"Error retrieving business activity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve business activity"
        )


@router.get(
    "/business-activity/sector-health",
    response_model=Dict[str, Any],
    summary="Analyze Business Sector Health",
    description="Analyze health and performance of a business sector"
)
async def analyze_sector_health(
    tenant_id: int = Query(..., description="Tenant identifier"),
    sector: BusinessSectorEnum = Query(..., description="Business sector to analyze"),
    engine: CityEconomyEngine = Depends(get_engine)
):
    """
    Analyze the health of a specific business sector including
    health score, status, growth rate, and business counts.
    """
    try:
        health_row = await engine.db_pool.fetchrow("""
            SELECT * FROM analyze_sector_performance($1, $2)
        """, tenant_id, sector.value)
        
        if not health_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No data found for {sector.value} sector"
            )
        
        return {
            'tenant_id': tenant_id,
            'sector': sector.value,
            'health_score': float(health_row['health_score']),
            'status': health_row['status'],
            'avg_growth_rate': float(health_row['avg_growth_rate']) if health_row['avg_growth_rate'] else 0,
            'business_count': health_row['business_count'],
            'employment_count': health_row['employment_count']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing sector health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze sector health"
        )


# ============================================================================
# HEALTH AND STATUS ENDPOINTS
# ============================================================================

@router.get(
    "/health",
    response_model=Dict[str, Any],
    summary="Health Check",
    description="Check the health status of the city economy engine"
)
async def health_check(engine: CityEconomyEngine = Depends(get_engine)):
    """
    Check the health status of the city economy engine.
    """
    try:
        # Test database connection
        await engine.db_pool.fetchval("SELECT 1")
        
        return {
            "status": "healthy",
            "engine": "City Economy Intelligence Engine",
            "version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat(),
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
