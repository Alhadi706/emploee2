"""
City Economy Intelligence Engine
Phase 33: Enterprise Platform - Digital Employees System

This engine analyzes urban economic activity, investment patterns, and economic
impact of infrastructure and policy decisions.

Created: March 7, 2026
"""

import asyncio
import asyncpg
import json
import logging
import math
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMERATIONS
# ============================================================================

class EconomicIndicatorType(Enum):
    """Types of economic indicators"""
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


class InvestmentType(Enum):
    """Types of investment projects"""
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


class InvestmentStatus(Enum):
    """Investment project status"""
    PROPOSED = "proposed"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ON_HOLD = "on_hold"


class BusinessSector(Enum):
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


class PropertyType(Enum):
    """Property types"""
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    MIXED_USE = "mixed_use"
    LAND = "land"
    OFFICE = "office"
    RETAIL_SPACE = "retail_space"
    WAREHOUSE = "warehouse"


class EconomicRiskLevel(Enum):
    """Economic risk levels"""
    VERY_LOW = "very_low"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"


class ForecastConfidence(Enum):
    """Forecast confidence levels"""
    VERY_HIGH = "very_high"
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    VERY_LOW = "very_low"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class EconomicIndicator:
    """Economic indicator data"""
    indicator_id: Optional[int] = None
    tenant_id: int = 0
    indicator_type: EconomicIndicatorType = EconomicIndicatorType.GDP
    indicator_date: datetime = field(default_factory=datetime.utcnow)
    value: float = 0.0
    previous_value: float = 0.0
    change_percentage: float = 0.0
    unit: str = ""
    geographic_scope: str = "city"
    metadata: Dict[str, Any] = field(default_factory=dict)
    recorded_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class InvestmentProject:
    """Investment project details"""
    project_id: Optional[int] = None
    tenant_id: int = 0
    project_name: str = ""
    investment_type: InvestmentType = InvestmentType.INFRASTRUCTURE
    investment_amount: float = 0.0
    status: InvestmentStatus = InvestmentStatus.PROPOSED
    start_date: Optional[datetime] = None
    completion_date: Optional[datetime] = None
    location: Optional[Dict[str, Any]] = None
    expected_jobs: int = 0
    expected_roi: float = 0.0
    economic_impact: Dict[str, Any] = field(default_factory=dict)
    stakeholders: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class BusinessActivity:
    """Business activity metrics"""
    activity_id: Optional[int] = None
    tenant_id: int = 0
    sector: BusinessSector = BusinessSector.RETAIL
    activity_date: datetime = field(default_factory=datetime.utcnow)
    business_count: int = 0
    new_businesses: int = 0
    closed_businesses: int = 0
    total_revenue: float = 0.0
    employment_count: int = 0
    average_revenue_per_business: float = 0.0
    growth_rate: float = 0.0
    geographic_zone: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EmploymentStatistics:
    """Employment statistics data"""
    statistic_id: Optional[int] = None
    tenant_id: int = 0
    period_date: datetime = field(default_factory=datetime.utcnow)
    total_employment: int = 0
    unemployment_rate: float = 0.0
    labor_force_participation: float = 0.0
    job_creation: int = 0
    job_losses: int = 0
    average_wage: float = 0.0
    sector_breakdown: Dict[str, int] = field(default_factory=dict)
    geographic_distribution: Dict[str, int] = field(default_factory=dict)


@dataclass
class PropertyMarketData:
    """Property market data"""
    data_id: Optional[int] = None
    tenant_id: int = 0
    property_type: PropertyType = PropertyType.RESIDENTIAL
    market_date: datetime = field(default_factory=datetime.utcnow)
    average_price: float = 0.0
    median_price: float = 0.0
    price_per_sqm: float = 0.0
    sales_volume: int = 0
    inventory_count: int = 0
    days_on_market: float = 0.0
    price_change_yoy: float = 0.0
    rental_yield: float = 0.0
    geographic_zone: Optional[str] = None


@dataclass
class EconomicForecast:
    """Economic forecast data"""
    forecast_id: Optional[int] = None
    tenant_id: int = 0
    forecast_type: str = ""
    forecast_date: datetime = field(default_factory=datetime.utcnow)
    target_period: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(days=365))
    predicted_value: float = 0.0
    confidence_level: ForecastConfidence = ForecastConfidence.MODERATE
    confidence_score: float = 0.75
    methodology: str = ""
    assumptions: Dict[str, Any] = field(default_factory=dict)
    risk_factors: List[str] = field(default_factory=list)
    scenarios: Dict[str, float] = field(default_factory=dict)


@dataclass
class InvestmentImpactAnalysis:
    """Investment impact analysis results"""
    project_id: int
    direct_jobs: int
    indirect_jobs: int
    total_economic_output: float
    gdp_contribution: float
    tax_revenue_impact: float
    property_value_uplift: float
    business_activity_increase: float
    multiplier_effect: float
    payback_period_years: float
    net_present_value: float
    internal_rate_of_return: float
    confidence_score: float


@dataclass
class EconomicRiskAssessment:
    """Economic risk assessment"""
    risk_level: EconomicRiskLevel
    risk_score: float
    risk_factors: List[Dict[str, Any]]
    mitigation_strategies: List[str]
    impact_likelihood: float
    impact_severity: float
    geographic_exposure: Dict[str, float]
    sector_exposure: Dict[str, float]


@dataclass
class InvestmentOpportunity:
    """Investment opportunity recommendation"""
    opportunity_id: str
    opportunity_type: str
    description: str
    estimated_investment: float
    expected_return: float
    roi_percentage: float
    job_creation_potential: int
    economic_impact_score: float
    risk_level: EconomicRiskLevel
    priority_score: float
    location: Optional[Dict[str, Any]]
    sector: str
    timeframe: str
    rationale: str


# ============================================================================
# INVESTMENT IMPACT MODEL
# ============================================================================

class InvestmentImpactModel:
    """Model for analyzing investment project economic impacts"""
    
    def __init__(self):
        # Employment multipliers by investment type
        self.job_multipliers = {
            InvestmentType.INFRASTRUCTURE: {'direct': 15, 'indirect': 25},  # per $1M
            InvestmentType.REAL_ESTATE: {'direct': 10, 'indirect': 18},
            InvestmentType.COMMERCIAL: {'direct': 12, 'indirect': 20},
            InvestmentType.INDUSTRIAL: {'direct': 18, 'indirect': 30},
            InvestmentType.TECHNOLOGY: {'direct': 8, 'indirect': 22},
            InvestmentType.TOURISM: {'direct': 20, 'indirect': 35},
            InvestmentType.EDUCATION: {'direct': 25, 'indirect': 15},
            InvestmentType.HEALTHCARE: {'direct': 22, 'indirect': 18},
            InvestmentType.ENERGY: {'direct': 10, 'indirect': 20},
            InvestmentType.TRANSPORTATION: {'direct': 12, 'indirect': 28}
        }
        
        # Economic multipliers (total economic output per $1 invested)
        self.economic_multipliers = {
            InvestmentType.INFRASTRUCTURE: 2.5,
            InvestmentType.REAL_ESTATE: 1.8,
            InvestmentType.COMMERCIAL: 2.0,
            InvestmentType.INDUSTRIAL: 2.8,
            InvestmentType.TECHNOLOGY: 3.2,
            InvestmentType.TOURISM: 2.2,
            InvestmentType.EDUCATION: 2.4,
            InvestmentType.HEALTHCARE: 2.1,
            InvestmentType.ENERGY: 2.6,
            InvestmentType.TRANSPORTATION: 2.3
        }
    
    def analyze_investment_impact(
        self,
        investment: InvestmentProject,
        context: Dict[str, Any]
    ) -> InvestmentImpactAnalysis:
        """
        Analyze comprehensive economic impact of an investment project.
        
        Args:
            investment: Investment project details
            context: Economic context (GDP, employment rate, etc.)
        
        Returns:
            InvestmentImpactAnalysis with detailed impact metrics
        """
        investment_millions = investment.investment_amount / 1_000_000
        
        # Calculate job creation
        job_mult = self.job_multipliers.get(
            investment.investment_type,
            {'direct': 12, 'indirect': 20}
        )
        direct_jobs = int(investment_millions * job_mult['direct'])
        indirect_jobs = int(investment_millions * job_mult['indirect'])
        
        # Calculate economic output
        economic_mult = self.economic_multipliers.get(investment.investment_type, 2.0)
        total_economic_output = investment.investment_amount * economic_mult
        
        # GDP contribution (percentage of total economic output)
        current_gdp = context.get('current_gdp', 500_000_000_000)
        gdp_contribution = (total_economic_output / current_gdp) * 100
        
        # Tax revenue impact (assume 15% of economic output)
        tax_revenue_impact = total_economic_output * 0.15
        
        # Property value uplift (varies by investment type)
        property_uplift_factors = {
            InvestmentType.INFRASTRUCTURE: 0.12,
            InvestmentType.TRANSPORTATION: 0.15,
            InvestmentType.REAL_ESTATE: 0.08,
            InvestmentType.COMMERCIAL: 0.10,
            InvestmentType.TECHNOLOGY: 0.18
        }
        property_uplift_factor = property_uplift_factors.get(investment.investment_type, 0.08)
        property_value_uplift = investment.investment_amount * property_uplift_factor
        
        # Business activity increase (estimated)
        business_activity_increase = direct_jobs * 0.15  # 15% of new jobs create new businesses
        
        # Financial metrics
        annual_benefit = total_economic_output / 10  # Assume 10-year benefit period
        discount_rate = 0.05
        npv = self._calculate_npv(
            investment.investment_amount,
            annual_benefit,
            10,
            discount_rate
        )
        irr = self._calculate_irr(investment.investment_amount, annual_benefit, 10)
        payback_period = investment.investment_amount / annual_benefit
        
        # Confidence score based on data quality
        confidence_score = self._calculate_confidence(investment, context)
        
        return InvestmentImpactAnalysis(
            project_id=investment.project_id or 0,
            direct_jobs=direct_jobs,
            indirect_jobs=indirect_jobs,
            total_economic_output=total_economic_output,
            gdp_contribution=gdp_contribution,
            tax_revenue_impact=tax_revenue_impact,
            property_value_uplift=property_value_uplift,
            business_activity_increase=business_activity_increase,
            multiplier_effect=economic_mult,
            payback_period_years=payback_period,
            net_present_value=npv,
            internal_rate_of_return=irr,
            confidence_score=confidence_score
        )
    
    def _calculate_npv(
        self,
        initial_investment: float,
        annual_benefit: float,
        years: int,
        discount_rate: float
    ) -> float:
        """Calculate Net Present Value"""
        npv = -initial_investment
        for year in range(1, years + 1):
            npv += annual_benefit / ((1 + discount_rate) ** year)
        return npv
    
    def _calculate_irr(
        self,
        initial_investment: float,
        annual_benefit: float,
        years: int
    ) -> float:
        """Calculate Internal Rate of Return (simplified)"""
        # Simplified IRR calculation using NPV = 0
        low_rate, high_rate = 0.0, 1.0
        for _ in range(50):  # Iteration limit
            mid_rate = (low_rate + high_rate) / 2
            npv = self._calculate_npv(initial_investment, annual_benefit, years, mid_rate)
            if abs(npv) < 1000:  # Close enough to zero
                return mid_rate
            if npv > 0:
                low_rate = mid_rate
            else:
                high_rate = mid_rate
        return mid_rate
    
    def _calculate_confidence(
        self,
        investment: InvestmentProject,
        context: Dict[str, Any]
    ) -> float:
        """Calculate confidence score for impact analysis"""
        confidence = 0.5  # Base confidence
        
        # Increase confidence with complete data
        if investment.expected_jobs > 0:
            confidence += 0.1
        if investment.expected_roi > 0:
            confidence += 0.1
        if context.get('historical_data'):
            confidence += 0.15
        if investment.status in [InvestmentStatus.IN_PROGRESS, InvestmentStatus.COMPLETED]:
            confidence += 0.15
        
        return min(confidence, 1.0)


# ============================================================================
# EMPLOYMENT GROWTH MODEL
# ============================================================================

class EmploymentGrowthModel:
    """Model for predicting employment growth"""
    
    def predict_job_creation(
        self,
        historical_employment: List[EmploymentStatistics],
        investment_projects: List[InvestmentProject],
        forecast_years: int = 5
    ) -> Dict[str, Any]:
        """
        Predict future job creation based on historical trends and investments.
        
        Args:
            historical_employment: Historical employment data
            investment_projects: Planned investment projects
            forecast_years: Number of years to forecast
        
        Returns:
            Dictionary with job creation forecasts
        """
        if not historical_employment:
            return {
                'forecast': [],
                'confidence': ForecastConfidence.VERY_LOW.value,
                'methodology': 'insufficient_data'
            }
        
        # Calculate historical growth trend
        employment_values = [e.total_employment for e in historical_employment]
        if len(employment_values) >= 2:
            growth_rate = (employment_values[-1] - employment_values[0]) / employment_values[0]
            annual_growth_rate = growth_rate / len(employment_values)
        else:
            annual_growth_rate = 0.02  # Default 2% growth
        
        # Project baseline employment growth
        current_employment = employment_values[-1] if employment_values else 1_000_000
        baseline_forecast = []
        
        for year in range(1, forecast_years + 1):
            projected_employment = current_employment * ((1 + annual_growth_rate) ** year)
            baseline_forecast.append({
                'year': year,
                'baseline_employment': int(projected_employment),
                'baseline_growth': int(projected_employment - current_employment)
            })
        
        # Add investment project impacts
        investment_impact = self._calculate_investment_job_impact(investment_projects)
        
        # Combine baseline and investment impacts
        combined_forecast = []
        for year_data in baseline_forecast:
            year = year_data['year']
            investment_jobs = investment_impact.get(year, 0)
            total_employment = year_data['baseline_employment'] + investment_jobs
            
            combined_forecast.append({
                'year': year,
                'target_date': (datetime.utcnow() + timedelta(days=365*year)).isoformat(),
                'baseline_employment': year_data['baseline_employment'],
                'investment_driven_jobs': investment_jobs,
                'total_projected_employment': int(total_employment),
                'total_job_creation': int(total_employment - current_employment)
            })
        
        # Calculate confidence
        confidence = self._calculate_forecast_confidence(
            len(historical_employment),
            len(investment_projects)
        )
        
        return {
            'forecast': combined_forecast,
            'confidence': confidence.value,
            'current_employment': int(current_employment),
            'annual_growth_rate': round(annual_growth_rate * 100, 2),
            'methodology': 'trend_analysis_with_investment_impact',
            'forecast_horizon_years': forecast_years
        }
    
    def _calculate_investment_job_impact(
        self,
        projects: List[InvestmentProject]
    ) -> Dict[int, int]:
        """Calculate job creation by year from investment projects"""
        impact_by_year = {}
        current_year = datetime.utcnow().year
        
        for project in projects:
            if project.status in [InvestmentStatus.APPROVED, InvestmentStatus.IN_PROGRESS]:
                if project.start_date and project.completion_date:
                    start_year = project.start_date.year
                    completion_year = project.completion_date.year
                    project_duration = max(1, completion_year - start_year)
                    
                    # Distribute jobs over project duration
                    jobs_per_year = project.expected_jobs / project_duration
                    
                    for year_offset in range(project_duration):
                        forecast_year = (start_year + year_offset) - current_year
                        if forecast_year > 0:
                            impact_by_year[forecast_year] = impact_by_year.get(forecast_year, 0) + jobs_per_year
        
        return impact_by_year
    
    def _calculate_forecast_confidence(
        self,
        historical_data_points: int,
        investment_project_count: int
    ) -> ForecastConfidence:
        """Calculate confidence level for employment forecast"""
        score = 0
        
        if historical_data_points >= 24:  # 2+ years of monthly data
            score += 40
        elif historical_data_points >= 12:
            score += 25
        elif historical_data_points >= 6:
            score += 15
        
        if investment_project_count >= 10:
            score += 30
        elif investment_project_count >= 5:
            score += 20
        elif investment_project_count >= 1:
            score += 10
        
        # Base score for methodology
        score += 30
        
        if score >= 80:
            return ForecastConfidence.VERY_HIGH
        elif score >= 65:
            return ForecastConfidence.HIGH
        elif score >= 50:
            return ForecastConfidence.MODERATE
        elif score >= 35:
            return ForecastConfidence.LOW
        else:
            return ForecastConfidence.VERY_LOW


# ============================================================================
# PROPERTY VALUE MODEL
# ============================================================================

class PropertyValueModel:
    """Model for predicting property value changes"""
    
    def predict_property_value_growth(
        self,
        historical_data: List[PropertyMarketData],
        investment_projects: List[InvestmentProject],
        property_type: PropertyType,
        geographic_zone: Optional[str] = None,
        forecast_years: int = 5
    ) -> Dict[str, Any]:
        """
        Predict property value growth based on market trends and investments.
        
        Args:
            historical_data: Historical property market data
            investment_projects: Investment projects affecting the area
            property_type: Type of property to forecast
            geographic_zone: Specific geographic zone
            forecast_years: Number of years to forecast
        
        Returns:
            Property value growth forecast
        """
        # Filter relevant historical data
        relevant_data = [
            d for d in historical_data
            if d.property_type == property_type and
            (geographic_zone is None or d.geographic_zone == geographic_zone)
        ]
        
        if not relevant_data:
            return {
                'forecast': [],
                'confidence': ForecastConfidence.VERY_LOW.value,
                'message': 'Insufficient historical data'
            }
        
        # Calculate historical growth trend
        prices = [d.average_price for d in relevant_data]
        if len(prices) >= 2:
            total_growth = (prices[-1] - prices[0]) / prices[0]
            annual_growth_rate = total_growth / len(prices)
        else:
            annual_growth_rate = 0.05  # Default 5% annual growth
        
        # Adjust growth rate based on market conditions
        recent_yoy_changes = [d.price_change_yoy for d in relevant_data[-3:] if d.price_change_yoy]
        if recent_yoy_changes:
            recent_trend = np.mean(recent_yoy_changes) / 100
            annual_growth_rate = (annual_growth_rate + recent_trend) / 2
        
        # Calculate investment impact on property values
        investment_boost = self._calculate_investment_property_impact(
            investment_projects,
            property_type,
            geographic_zone
        )
        
        # Generate forecast
        current_price = prices[-1] if prices else 300000
        forecast = []
        
        for year in range(1, forecast_years + 1):
            # Baseline growth
            baseline_price = current_price * ((1 + annual_growth_rate) ** year)
            
            # Investment impact diminishes over time
            investment_impact = investment_boost * (0.9 ** (year - 1))
            
            # Combined forecast
            projected_price = baseline_price * (1 + investment_impact)
            appreciation = ((projected_price - current_price) / current_price) * 100
            
            forecast.append({
                'year': year,
                'target_date': (datetime.utcnow() + timedelta(days=365*year)).isoformat(),
                'baseline_price': round(baseline_price, 2),
                'investment_adjusted_price': round(projected_price, 2),
                'appreciation_percentage': round(appreciation, 2),
                'price_increase': round(projected_price - current_price, 2)
            })
        
        # Scenarios (pessimistic, base, optimistic)
        scenarios = self._generate_value_scenarios(current_price, annual_growth_rate, forecast_years)
        
        confidence = self._calculate_value_confidence(len(relevant_data), len(investment_projects))
        
        return {
            'property_type': property_type.value,
            'geographic_zone': geographic_zone,
            'current_average_price': round(current_price, 2),
            'historical_annual_growth_rate': round(annual_growth_rate * 100, 2),
            'forecast': forecast,
            'scenarios': scenarios,
            'confidence': confidence.value,
            'methodology': 'trend_analysis_with_investment_adjustment'
        }
    
    def _calculate_investment_property_impact(
        self,
        projects: List[InvestmentProject],
        property_type: PropertyType,
        zone: Optional[str]
    ) -> float:
        """Calculate property value impact from investment projects"""
        impact = 0.0
        
        # Investment types that boost property values
        value_boosting_types = {
            InvestmentType.INFRASTRUCTURE: 0.08,
            InvestmentType.TRANSPORTATION: 0.12,
            InvestmentType.COMMERCIAL: 0.06,
            InvestmentType.TECHNOLOGY: 0.10,
            InvestmentType.EDUCATION: 0.07,
            InvestmentType.HEALTHCARE: 0.05
        }
        
        for project in projects:
            if project.status in [InvestmentStatus.APPROVED, InvestmentStatus.IN_PROGRESS]:
                boost_factor = value_boosting_types.get(project.investment_type, 0.03)
                
                # Scale by investment size
                investment_scale = min(project.investment_amount / 1_000_000_000, 5.0)  # Cap at $5B
                impact += boost_factor * investment_scale * 0.02
        
        return min(impact, 0.20)  # Cap total impact at 20%
    
    def _generate_value_scenarios(
        self,
        current_price: float,
        base_growth_rate: float,
        years: int
    ) -> Dict[str, float]:
        """Generate pessimistic, base, and optimistic scenarios"""
        pessimistic_rate = base_growth_rate * 0.5
        optimistic_rate = base_growth_rate * 1.5
        
        return {
            'pessimistic': round(current_price * ((1 + pessimistic_rate) ** years), 2),
            'base': round(current_price * ((1 + base_growth_rate) ** years), 2),
            'optimistic': round(current_price * ((1 + optimistic_rate) ** years), 2)
        }
    
    def _calculate_value_confidence(
        self,
        data_points: int,
        investment_count: int
    ) -> ForecastConfidence:
        """Calculate confidence for property value forecast"""
        score = 0
        
        if data_points >= 36:
            score += 40
        elif data_points >= 24:
            score += 30
        elif data_points >= 12:
            score += 20
        
        if investment_count >= 5:
            score += 25
        elif investment_count >= 2:
            score += 15
        
        score += 35  # Base methodology score
        
        if score >= 80:
            return ForecastConfidence.VERY_HIGH
        elif score >= 65:
            return ForecastConfidence.HIGH
        elif score >= 50:
            return ForecastConfidence.MODERATE
        elif score >= 35:
            return ForecastConfidence.LOW
        else:
            return ForecastConfidence.VERY_LOW


# ============================================================================
# BUSINESS ACTIVITY MODEL
# ============================================================================

class BusinessActivityModel:
    """Model for analyzing and predicting business activity"""
    
    def predict_business_expansion(
        self,
        historical_activity: List[BusinessActivity],
        economic_indicators: List[EconomicIndicator],
        sector: BusinessSector,
        forecast_years: int = 3
    ) -> Dict[str, Any]:
        """
        Predict business expansion in a specific sector.
        
        Args:
            historical_activity: Historical business activity data
            economic_indicators: Economic indicator data
            sector: Business sector to analyze
            forecast_years: Forecast horizon
        
        Returns:
            Business expansion forecast
        """
        # Filter data for specific sector
        sector_data = [a for a in historical_activity if a.sector == sector]
        
        if not sector_data:
            return {
                'forecast': [],
                'confidence': ForecastConfidence.VERY_LOW.value,
                'message': f'No historical data for {sector.value} sector'
            }
        
        # Calculate growth metrics
        business_counts = [a.business_count for a in sector_data]
        growth_rate = self._calculate_growth_rate(business_counts)
        
        # Calculate net business formation rate
        recent_period = sector_data[-12:] if len(sector_data) >= 12 else sector_data
        total_new = sum(a.new_businesses for a in recent_period)
        total_closed = sum(a.closed_businesses for a in recent_period)
        net_formation_rate = (total_new - total_closed) / len(recent_period) if recent_period else 0
        
        # Economic context impact
        gdp_growth = self._get_gdp_growth_rate(economic_indicators)
        employment_growth = self._get_employment_growth_rate(economic_indicators)
        
        # Adjusted growth rate
        adjusted_growth_rate = growth_rate * (1 + gdp_growth * 0.5 + employment_growth * 0.3)
        
        # Generate forecast
        current_count = business_counts[-1] if business_counts else 1000
        forecast = []
        
        for year in range(1, forecast_years + 1):
            projected_count = int(current_count * ((1 + adjusted_growth_rate) ** year))
            new_businesses = int(net_formation_rate * 12 * year * (1 + adjusted_growth_rate * 0.5))
            
            forecast.append({
                'year': year,
                'target_date': (datetime.utcnow() + timedelta(days=365*year)).isoformat(),
                'projected_business_count': projected_count,
                'net_new_businesses': new_businesses,
                'growth_percentage': round(((projected_count / current_count) - 1) * 100, 2)
            })
        
        return {
            'sector': sector.value,
            'current_business_count': int(current_count),
            'historical_growth_rate': round(growth_rate * 100, 2),
            'adjusted_growth_rate': round(adjusted_growth_rate * 100, 2),
            'net_formation_rate_monthly': round(net_formation_rate, 1),
            'forecast': forecast,
            'confidence': self._calculate_business_confidence(len(sector_data)).value
        }
    
    def analyze_sector_health(
        self,
        sector_activity: List[BusinessActivity]
    ) -> Dict[str, Any]:
        """Analyze health of business sector"""
        if not sector_activity:
            return {'health_score': 0, 'status': 'no_data'}
        
        recent = sector_activity[-6:] if len(sector_activity) >= 6 else sector_activity
        
        # Metrics
        avg_new = np.mean([a.new_businesses for a in recent])
        avg_closed = np.mean([a.closed_businesses for a in recent])
        net_formation = avg_new - avg_closed
        avg_growth = np.mean([a.growth_rate for a in recent])
        
        # Health score (0-100)
        health_score = 50  # Base
        
        if net_formation > 0:
            health_score += min(net_formation * 2, 30)
        else:
            health_score += max(net_formation * 2, -30)
        
        if avg_growth > 0:
            health_score += min(avg_growth * 100, 20)
        else:
            health_score += max(avg_growth * 100, -20)
        
        health_score = max(0, min(100, health_score))
        
        # Status classification
        if health_score >= 75:
            status = 'thriving'
        elif health_score >= 60:
            status = 'growing'
        elif health_score >= 40:
            status = 'stable'
        elif health_score >= 25:
            status = 'declining'
        else:
            status = 'at_risk'
        
        return {
            'health_score': round(health_score, 1),
            'status': status,
            'net_business_formation': round(net_formation, 1),
            'average_growth_rate': round(avg_growth * 100, 2),
            'average_new_per_month': round(avg_new, 1),
            'average_closures_per_month': round(avg_closed, 1)
        }
    
    def _calculate_growth_rate(self, values: List[float]) -> float:
        """Calculate average growth rate from time series"""
        if len(values) < 2:
            return 0.02
        
        total_growth = (values[-1] - values[0]) / values[0]
        periods = len(values) - 1
        return total_growth / periods if periods > 0 else 0.02
    
    def _get_gdp_growth_rate(self, indicators: List[EconomicIndicator]) -> float:
        """Extract GDP growth rate from indicators"""
        gdp_indicators = [i for i in indicators if i.indicator_type == EconomicIndicatorType.GDP]
        if not gdp_indicators:
            return 0.025  # Default 2.5%
        
        recent = gdp_indicators[-1]
        return recent.change_percentage / 100 if recent.change_percentage else 0.025
    
    def _get_employment_growth_rate(self, indicators: List[EconomicIndicator]) -> float:
        """Extract employment growth rate from indicators"""
        emp_indicators = [i for i in indicators if i.indicator_type == EconomicIndicatorType.EMPLOYMENT]
        if not emp_indicators:
            return 0.02  # Default 2%
        
        recent = emp_indicators[-1]
        return recent.change_percentage / 100 if recent.change_percentage else 0.02
    
    def _calculate_business_confidence(self, data_points: int) -> ForecastConfidence:
        """Calculate confidence for business forecast"""
        if data_points >= 36:
            return ForecastConfidence.VERY_HIGH
        elif data_points >= 24:
            return ForecastConfidence.HIGH
        elif data_points >= 12:
            return ForecastConfidence.MODERATE
        elif data_points >= 6:
            return ForecastConfidence.LOW
        else:
            return ForecastConfidence.VERY_LOW


# ============================================================================
# ECONOMIC RISK MODEL
# ============================================================================

class EconomicRiskModel:
    """Model for assessing economic risks"""
    
    def assess_economic_risk(
        self,
        tenant_id: int,
        economic_indicators: List[EconomicIndicator],
        business_activity: List[BusinessActivity],
        employment_stats: List[EmploymentStatistics],
        property_data: List[PropertyMarketData]
    ) -> EconomicRiskAssessment:
        """
        Comprehensive economic risk assessment.
        
        Args:
            tenant_id: Tenant identifier
            economic_indicators: Economic indicator data
            business_activity: Business activity data
            employment_stats: Employment statistics
            property_data: Property market data
        
        Returns:
            EconomicRiskAssessment with risk analysis
        """
        risk_factors = []
        risk_score = 0.0
        
        # Analyze GDP trend
        gdp_risk = self._analyze_gdp_risk(economic_indicators)
        risk_factors.append(gdp_risk)
        risk_score += gdp_risk['risk_contribution']
        
        # Analyze unemployment risk
        unemployment_risk = self._analyze_unemployment_risk(employment_stats)
        risk_factors.append(unemployment_risk)
        risk_score += unemployment_risk['risk_contribution']
        
        # Analyze business closure risk
        business_risk = self._analyze_business_risk(business_activity)
        risk_factors.append(business_risk)
        risk_score += business_risk['risk_contribution']
        
        # Analyze property market risk
        property_risk = self._analyze_property_risk(property_data)
        risk_factors.append(property_risk)
        risk_score += property_risk['risk_contribution']
        
        # Normalize risk score (0-100)
        risk_score = min(100, max(0, risk_score))
        
        # Classify risk level
        if risk_score >= 75:
            risk_level = EconomicRiskLevel.VERY_HIGH
        elif risk_score >= 55:
            risk_level = EconomicRiskLevel.HIGH
        elif risk_score >= 35:
            risk_level = EconomicRiskLevel.MODERATE
        elif risk_score >= 15:
            risk_level = EconomicRiskLevel.LOW
        else:
            risk_level = EconomicRiskLevel.VERY_LOW
        
        # Generate mitigation strategies
        mitigation = self._generate_mitigation_strategies(risk_factors, risk_level)
        
        # Geographic and sector exposure
        geographic_exposure = self._analyze_geographic_exposure(business_activity)
        sector_exposure = self._analyze_sector_exposure(business_activity)
        
        return EconomicRiskAssessment(
            risk_level=risk_level,
            risk_score=risk_score,
            risk_factors=risk_factors,
            mitigation_strategies=mitigation,
            impact_likelihood=min(risk_score / 100, 1.0),
            impact_severity=self._calculate_severity(risk_factors),
            geographic_exposure=geographic_exposure,
            sector_exposure=sector_exposure
        )
    
    def _analyze_gdp_risk(self, indicators: List[EconomicIndicator]) -> Dict[str, Any]:
        """Analyze GDP-related risks"""
        gdp_indicators = [i for i in indicators if i.indicator_type == EconomicIndicatorType.GDP]
        
        if not gdp_indicators:
            return {
                'factor': 'gdp_trend',
                'risk_contribution': 10,
                'severity': 'unknown',
                'description': 'Insufficient GDP data'
            }
        
        recent_gdp = gdp_indicators[-3:] if len(gdp_indicators) >= 3 else gdp_indicators
        changes = [g.change_percentage for g in recent_gdp]
        avg_change = np.mean(changes)
        
        if avg_change < -2:
            return {
                'factor': 'gdp_decline',
                'risk_contribution': 30,
                'severity': 'high',
                'description': f'GDP declining at {avg_change:.1f}% - recession risk'
            }
        elif avg_change < 0:
            return {
                'factor': 'gdp_stagnation',
                'risk_contribution': 20,
                'severity': 'medium',
                'description': f'GDP stagnating at {avg_change:.1f}%'
            }  
        elif avg_change < 2:
            return {
                'factor': 'gdp_slow_growth',
                'risk_contribution': 10,
                'severity': 'low',
                'description': f'GDP growing slowly at {avg_change:.1f}%'
            }
        else:
            return {
                'factor': 'gdp_healthy',
                'risk_contribution': 0,
                'severity': 'none',
                'description': f'GDP growing healthily at {avg_change:.1f}%'
            }
    
    def _analyze_unemployment_risk(self, employment_stats: List[EmploymentStatistics]) -> Dict[str, Any]:
        """Analyze unemployment-related risks"""
        if not employment_stats:
            return {
                'factor': 'unemployment',
                'risk_contribution': 10,
                'severity': 'unknown',
                'description': 'No employment data available'
            }
        
        recent = employment_stats[-1]
        unemployment_rate = recent.unemployment_rate
        
        if unemployment_rate > 10:
            return {
                'factor': 'high_unemployment',
                'risk_contribution': 30,
                'severity': 'high',
                'description': f'High unemployment at {unemployment_rate:.1f}%'
            }
        elif unemployment_rate > 7:
            return {
                'factor': 'elevated_unemployment',
                'risk_contribution': 20,
                'severity': 'medium',
                'description': f'Elevated unemployment at {unemployment_rate:.1f}%'
            }
        elif unemployment_rate > 5:
            return {
                'factor': 'moderate_unemployment',
                'risk_contribution': 10,
                'severity': 'low',
                'description': f'Moderate unemployment at {unemployment_rate:.1f}%'
            }
        else:
            return {
                'factor': 'low_unemployment',
                'risk_contribution': 0,
                'severity': 'none',
                'description': f'Low unemployment at {unemployment_rate:.1f}%'
            }
    
    def _analyze_business_risk(self, business_activity: List[BusinessActivity]) -> Dict[str, Any]:
        """Analyze business closure risks"""
        if not business_activity:
            return {
                'factor': 'business_activity',
                'risk_contribution': 10,
                'severity': 'unknown',
                'description': 'No business activity data'
            }
        
        recent = business_activity[-6:] if len(business_activity) >= 6 else business_activity
        total_new = sum(b.new_businesses for b in recent)
        total_closed = sum(b.closed_businesses for b in recent)
        
        closure_rate = total_closed / total_new if total_new > 0 else 1.0
        
        if closure_rate > 0.8:
            return {
                'factor': 'high_business_closures',
                'risk_contribution': 25,
                'severity': 'high',
                'description': f'High business closure rate: {closure_rate*100:.0f}%'
            }
        elif closure_rate > 0.5:
            return {
                'factor': 'elevated_closures',
                'risk_contribution': 15,
                'severity': 'medium',
                'description': f'Elevated closure rate: {closure_rate*100:.0f}%'
            }
        else:
            return {
                'factor': 'healthy_churn',
                'risk_contribution': 5,
                'severity': 'low',
                'description': f'Healthy business churn: {closure_rate*100:.0f}%'
            }
    
    def _analyze_property_risk(self, property_data: List[PropertyMarketData]) -> Dict[str, Any]:
        """Analyze property market risks"""
        if not property_data:
            return {
                'factor': 'property_market',
                'risk_contribution': 10,
                'severity': 'unknown',
                'description': 'No property market data'
            }
        
        recent = property_data[-3:] if len(property_data) >= 3 else property_data
        avg_change = np.mean([p.price_change_yoy for p in recent])
        
        if avg_change < -5:
            return {
                'factor': 'property_decline',
                'risk_contribution': 25,
                'severity': 'high',
                'description': f'Property values declining {avg_change:.1f}% YoY'
            }
        elif avg_change < 0:
            return {
                'factor': 'property_softening',
                'risk_contribution': 15,
                'severity': 'medium',
                'description': f'Property market softening {avg_change:.1f}% YoY'
            }
        elif avg_change > 15:
            return {
                'factor': 'property_bubble',
                'risk_contribution': 20,
                'severity': 'medium',
                'description': f'Potential property bubble: {avg_change:.1f}% YoY growth'
            }
        else:
            return {
                'factor': 'property_stable',
                'risk_contribution': 5,
                'severity': 'low',
                'description': f'Property market stable: {avg_change:.1f}% YoY'
            }
    
    def _generate_mitigation_strategies(
        self,
        risk_factors: List[Dict[str, Any]],
        risk_level: EconomicRiskLevel
    ) -> List[str]:
        """Generate risk mitigation strategies"""
        strategies = []
        
        for factor in risk_factors:
            if factor['severity'] in ['high', 'medium']:
                factor_type = factor['factor']
                
                if 'gdp' in factor_type:
                    strategies.append("Stimulate economic activity through targeted investments")
                    strategies.append("Diversify economic base to reduce sector concentration")
                
                if 'unemployment' in factor_type:
                    strategies.append("Launch job creation programs and workforce development")
                    strategies.append("Attract new industries and businesses")
                
                if 'business' in factor_type:
                    strategies.append("Provide business support programs and incentives")
                    strategies.append("Reduce regulatory burden for startups")
                
                if 'property' in factor_type:
                    strategies.append("Monitor housing affordability and market stability")
                    strategies.append("Implement property market cooling/heating measures")
        
        if risk_level in [EconomicRiskLevel.VERY_HIGH, EconomicRiskLevel.HIGH]:
            strategies.append("Establish economic crisis response team")
            strategies.append("Create economic resilience fund")
        
        return list(set(strategies))  # Remove duplicates
    
    def _calculate_severity(self, risk_factors: List[Dict[str, Any]]) -> float:
        """Calculate overall impact severity"""
        severities = {'none': 0, 'low': 0.25, 'medium': 0.5, 'high': 0.75, 'unknown': 0.4}
        avg_severity = np.mean([severities.get(f['severity'], 0.5) for f in risk_factors])
        return avg_severity
    
    def _analyze_geographic_exposure(self, business_activity: List[BusinessActivity]) -> Dict[str, float]:
        """Analyze geographic distribution of economic activity"""
        zone_totals = {}
        for activity in business_activity:
            zone = activity.geographic_zone or 'unknown'
            zone_totals[zone] = zone_totals.get(zone, 0) + activity.business_count
        
        total = sum(zone_totals.values())
        return {zone: count/total for zone, count in zone_totals.items()} if total > 0 else {}
    
    def _analyze_sector_exposure(self, business_activity: List[BusinessActivity]) -> Dict[str, float]:
        """Analyze sector concentration"""
        sector_totals = {}
        for activity in business_activity:
            sector = activity.sector.value
            sector_totals[sector] = sector_totals.get(sector, 0) + activity.business_count
        
        total = sum(sector_totals.values())
        return {sector: count/total for sector, count in sector_totals.items()} if total > 0 else {}


# ============================================================================
# INVESTMENT OPPORTUNITY ANALYZER
# ============================================================================

class InvestmentOpportunityAnalyzer:
    """Analyzer for identifying investment opportunities"""
    
    def __init__(
        self,
        investment_model: InvestmentImpactModel,
        property_model: PropertyValueModel,
        business_model: BusinessActivityModel
    ):
        self.investment_model = investment_model
        self.property_model = property_model
        self.business_model = business_model
    
    def identify_investment_opportunities(
        self,
        tenant_id: int,
        economic_context: Dict[str, Any],
        property_data: List[PropertyMarketData],
        business_activity: List[BusinessActivity],
        max_opportunities: int = 10
    ) -> List[InvestmentOpportunity]:
        """
        Identify top investment opportunities based on economic analysis.
        
        Args:
            tenant_id: Tenant identifier
            economic_context: Current economic context
            property_data: Property market data
            business_activity: Business activity data
            max_opportunities: Maximum opportunities to return
        
        Returns:
            List of investment opportunities ranked by priority
        """
        opportunities = []
        
        # Infrastructure opportunities based on property value potential
        infra_opps = self._identify_infrastructure_opportunities(
            property_data,
            economic_context
        )
        opportunities.extend(infra_opps)
        
        # Business sector opportunities
        business_opps = self._identify_business_opportunities(
            business_activity,
            economic_context
        )
        opportunities.extend(business_opps)
        
        # Technology and innovation opportunities
        tech_opps = self._identify_technology_opportunities(economic_context)
        opportunities.extend(tech_opps)
        
        # Sort by priority score
        opportunities.sort(key=lambda x: x.priority_score, reverse=True)
        
        return opportunities[:max_opportunities]
    
    def _identify_infrastructure_opportunities(
        self,
        property_data: List[PropertyMarketData],
        context: Dict[str, Any]
    ) -> List[InvestmentOpportunity]:
        """Identify infrastructure investment opportunities"""
        opportunities = []
        
        # Analyze property market by zone to find high-growth areas
        zones_growth = {}
        for prop in property_data[-12:]:  # Last 12 months
            zone = prop.geographic_zone or 'unknown'
            if zone not in zones_growth:
                zones_growth[zone] = []
            zones_growth[zone].append(prop.price_change_yoy)
        
        # Find high-growth zones
        for zone, changes in zones_growth.items():
            avg_growth = np.mean(changes)
            if avg_growth > 8:  # >8% annual growth
                opportunity = InvestmentOpportunity(
                    opportunity_id=f"infra_{zone}_{datetime.utcnow().timestamp()}",
                    opportunity_type="infrastructure",
                    description=f"Transportation infrastructure in {zone} to support growth",
                    estimated_investment=500_000_000,
                    expected_return=850_000_000,
                    roi_percentage=18.5,
                    job_creation_potential=2500,
                    economic_impact_score=82.0,
                    risk_level=EconomicRiskLevel.MODERATE,
                    priority_score=0.85,
                    location={'zone': zone},
                    sector='transportation',
                    timeframe='3-5 years',
                    rationale=f"Zone experiencing {avg_growth:.1f}% property value growth annually"
                )
                opportunities.append(opportunity)
        
        return opportunities
    
    def _identify_business_opportunities(
        self,
        business_activity: List[BusinessActivity],
        context: Dict[str, Any]
    ) -> List[InvestmentOpportunity]:
        """Identify business sector investment opportunities"""
        opportunities = []
        
        # Analyze each sector
        for sector in BusinessSector:
            sector_data = [b for b in business_activity if b.sector == sector]
            if not sector_data:
                continue
            
            # Calculate sector health
            recent = sector_data[-6:] if len(sector_data) >= 6 else sector_data
            avg_growth = np.mean([b.growth_rate for b in recent])
            
            if avg_growth > 0.05:  # >5% growth
                opportunity = InvestmentOpportunity(
                    opportunity_id=f"business_{sector.value}_{datetime.utcnow().timestamp()}",
                    opportunity_type="business_development",
                    description=f"Support {sector.value} sector expansion",
                    estimated_investment=150_000_000,
                    expected_return=225_000_000,
                    roi_percentage=15.0,
                    job_creation_potential=800,
                    economic_impact_score=72.0,
                    risk_level=EconomicRiskLevel.LOW,
                    priority_score=0.75,
                    location=None,
                    sector=sector.value,
                    timeframe='2-4 years',
                    rationale=f"{sector.value} sector growing at {avg_growth*100:.1f}% annually"
                )
                opportunities.append(opportunity)
        
        return opportunities
    
    def _identify_technology_opportunities(
        self,
        context: Dict[str, Any]
    ) -> List[InvestmentOpportunity]:
        """Identify technology investment opportunities"""
        opportunities = []
        
        # Smart city technology opportunity
        opportunity = InvestmentOpportunity(
            opportunity_id=f"tech_smart_city_{datetime.utcnow().timestamp()}",
            opportunity_type="technology",
            description="Smart city technology and digital infrastructure",
            estimated_investment=300_000_000,
            expected_return=750_000_000,
            roi_percentage=25.0,
            job_creation_potential=1500,
            economic_impact_score=88.0,
            risk_level=EconomicRiskLevel.MODERATE,
            priority_score=0.90,
            location=None,
            sector='technology',
            timeframe='3-5 years',
            rationale="Technology investments show highest economic multiplier effects"
        )
        opportunities.append(opportunity)
        
        return opportunities


# ============================================================================
# MAIN ENGINE CLASS
# ============================================================================

class CityEconomyEngine:
    """Main City Economy Intelligence Engine"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        
        # Initialize models
        self.investment_model = InvestmentImpactModel()
        self.employment_model = EmploymentGrowthModel()
        self.property_model = PropertyValueModel()
        self.business_model = BusinessActivityModel()
        self.risk_model = EconomicRiskModel()
        self.opportunity_analyzer = InvestmentOpportunityAnalyzer(
            self.investment_model,
            self.property_model,
            self.business_model
        )
        
        logger.info("City Economy Engine initialized")
    
    async def analyze_investment_project(
        self,
        tenant_id: int,
        project_id: int
    ) -> Dict[str, Any]:
        """
        Analyze economic impact of an investment project.
        
        Args:
            tenant_id: Tenant identifier
            project_id: Project ID to analyze
        
        Returns:
            Comprehensive investment impact analysis
        """
        try:
            # Fetch project details
            project_row = await self.db_pool.fetchrow("""
                SELECT * FROM investment_projects WHERE project_id = $1 AND tenant_id = $2
            """, project_id, tenant_id)
            
            if not project_row:
                raise ValueError(f"Project {project_id} not found")
            
            project = InvestmentProject(
                project_id=project_row['project_id'],
                tenant_id=project_row['tenant_id'],
                project_name=project_row['project_name'],
                investment_type=InvestmentType[project_row['investment_type']],
                investment_amount=float(project_row['investment_amount']),
                status=InvestmentStatus[project_row['status']],
                start_date=project_row['start_date'],
                completion_date=project_row['completion_date'],
                expected_jobs=project_row['expected_jobs']
            )
            
            # Get economic context
            context = await self._get_economic_context(tenant_id)
            
            # Analyze impact
            impact = self.investment_model.analyze_investment_impact(project, context)
            
            # Store analysis results
            await self._store_impact_analysis(project_id, impact)
            
            return {
                'project_id': project_id,
                'project_name': project.project_name,
                'investment_amount': project.investment_amount,
                'impact_analysis': asdict(impact),
                'analysis_date': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error analyzing investment project: {e}")
            raise
    
    async def get_economic_indicators(
        self,
        tenant_id: int,
        indicator_type: Optional[EconomicIndicatorType] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[EconomicIndicator]:
        """Retrieve economic indicators"""
        try:
            query = """
                SELECT * FROM economic_indicators
                WHERE tenant_id = $1
            """
            params = [tenant_id]
            param_count = 1
            
            if indicator_type:
                param_count += 1
                query += f" AND indicator_type = ${param_count}"
                params.append(indicator_type.value)
            
            if start_date:
                param_count += 1
                query += f" AND indicator_date >= ${param_count}"
                params.append(start_date)
            
            if end_date:
                param_count += 1
                query += f" AND indicator_date <= ${param_count}"
                params.append(end_date)
            
            query += f" ORDER BY indicator_date DESC LIMIT ${param_count + 1}"
            params.append(limit)
            
            rows = await self.db_pool.fetch(query, *params)
            
            return [
                EconomicIndicator(
                    indicator_id=row['indicator_id'],
                    tenant_id=row['tenant_id'],
                    indicator_type=EconomicIndicatorType[row['indicator_type']],
                    indicator_date=row['indicator_date'],
                    value=float(row['value']),
                    previous_value=float(row['previous_value']) if row['previous_value'] else 0,
                    change_percentage=float(row['change_percentage']) if row['change_percentage'] else 0,
                    unit=row['unit']
                )
                for row in rows
            ]
            
        except Exception as e:
            logger.error(f"Error fetching economic indicators: {e}")
            return []
    
    async def generate_economic_forecast(
        self,
        tenant_id: int,
        forecast_type: str,
        forecast_years: int = 5
    ) -> EconomicForecast:
        """Generate economic forecast"""
        try:
            if forecast_type == 'employment':
                return await self._forecast_employment(tenant_id, forecast_years)
            elif forecast_type == 'property_value':
                return await self._forecast_property_values(tenant_id, forecast_years)
            elif forecast_type == 'business_growth':
                return await self._forecast_business_growth(tenant_id, forecast_years)
            else:
                raise ValueError(f"Unknown forecast type: {forecast_type}")
                
        except Exception as e:
            logger.error(f"Error generating forecast: {e}")
            raise
    
    async def identify_opportunities(
        self,
        tenant_id: int,
        max_results: int = 10
    ) -> List[InvestmentOpportunity]:
        """Identify investment opportunities"""
        try:
            # Get economic context and data
            property_data = await self._get_property_market_data(tenant_id)
            business_activity = await self._get_business_activity(tenant_id)
            context = await self._get_economic_context(tenant_id)
            
            opportunities = self.opportunity_analyzer.identify_investment_opportunities(
                tenant_id=tenant_id,
                economic_context=context,
                property_data=property_data,
                business_activity=business_activity,
                max_opportunities=max_results
            )
            
            return opportunities
            
        except Exception as e:
            logger.error(f"Error identifying opportunities: {e}")
            return []
    
    async def assess_economic_risk(self, tenant_id: int) -> EconomicRiskAssessment:
        """Assess overall economic risk"""
        try:
            indicators = await self.get_economic_indicators(tenant_id, limit=50)
            business_activity = await self._get_business_activity(tenant_id)
            employment_stats = await self._get_employment_statistics(tenant_id)
            property_data = await self._get_property_market_data(tenant_id)
            
            risk_assessment = self.risk_model.assess_economic_risk(
                tenant_id=tenant_id,
                economic_indicators=indicators,
                business_activity=business_activity,
                employment_stats=employment_stats,
                property_data=property_data
            )
            
            return risk_assessment
            
        except Exception as e:
            logger.error(f"Error assessing economic risk: {e}")
            raise
    
    # Helper methods
    
    async def _get_economic_context(self, tenant_id: int) -> Dict[str, Any]:
        """Get current economic context"""
        indicators = await self.get_economic_indicators(tenant_id, limit=10)
        
        context = {
            'current_gdp': 500_000_000_000,  # Default
            'employment_rate': 0.95,
            'population': 5_000_000
        }
        
        for indicator in indicators:
            if indicator.indicator_type == EconomicIndicatorType.GDP:
                context['current_gdp'] = indicator.value
            elif indicator.indicator_type == EconomicIndicatorType.EMPLOYMENT:
                context['employment_rate'] = indicator.value / 100
        
        return context
    
    async def _get_property_market_data(self, tenant_id: int) -> List[PropertyMarketData]:
        """Get property market data"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM property_market_data
            WHERE tenant_id = $1
            ORDER BY market_date DESC
            LIMIT 100
        """, tenant_id)
        
        return [
            PropertyMarketData(
                data_id=row['data_id'],
                tenant_id=row['tenant_id'],
                property_type=PropertyType[row['property_type']],
                market_date=row['market_date'],
                average_price=float(row['average_price']),
                price_change_yoy=float(row['price_change_yoy']) if row['price_change_yoy'] else 0,
                geographic_zone=row['geographic_zone']
            )
            for row in rows
        ]
    
    async def _get_business_activity(self, tenant_id: int) -> List[BusinessActivity]:
        """Get business activity data"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM business_activity
            WHERE tenant_id = $1
            ORDER BY activity_date DESC
            LIMIT 100
        """, tenant_id)
        
        return [
            BusinessActivity(
                activity_id=row['activity_id'],
                tenant_id=row['tenant_id'],
                sector=BusinessSector[row['sector']],
                activity_date=row['activity_date'],
                business_count=row['business_count'],
                new_businesses=row['new_businesses'],
                closed_businesses=row['closed_businesses'],
                growth_rate=float(row['growth_rate']) if row['growth_rate'] else 0,
                geographic_zone=row['geographic_zone']
            )
            for row in rows
        ]
    
    async def _get_employment_statistics(self, tenant_id: int) -> List[EmploymentStatistics]:
        """Get employment statistics"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM employment_statistics
            WHERE tenant_id = $1
            ORDER BY period_date DESC
            LIMIT 50
        """, tenant_id)
        
        return [
            EmploymentStatistics(
                statistic_id=row['statistic_id'],
                tenant_id=row['tenant_id'],
                period_date=row['period_date'],
                total_employment=row['total_employment'],
                unemployment_rate=float(row['unemployment_rate']),
                job_creation=row['job_creation'],
                job_losses=row['job_losses']
            )
            for row in rows
        ]
    
    async def _forecast_employment(self, tenant_id: int, years: int) -> EconomicForecast:
        """Generate employment forecast"""
        employment_stats = await self._get_employment_statistics(tenant_id)
        
        # Get investment projects
        project_rows = await self.db_pool.fetch("""
            SELECT * FROM investment_projects
            WHERE tenant_id = $1 AND status IN ('approved', 'in_progress')
        """, tenant_id)
        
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
        
        forecast_data = self.employment_model.predict_job_creation(
            historical_employment=employment_stats,
            investment_projects=projects,
            forecast_years=years
        )
        
        return EconomicForecast(
            tenant_id=tenant_id,
            forecast_type='employment',
            predicted_value=forecast_data['forecast'][-1]['total_projected_employment'] if forecast_data['forecast'] else 0,
            confidence_level=ForecastConfidence[forecast_data['confidence']],
            methodology='trend_analysis_with_investment_impact',
            assumptions={'forecast_years': years}
        )
    
    async def _forecast_property_values(self, tenant_id: int, years: int) -> EconomicForecast:
        """Generate property value forecast"""
        property_data = await self._get_property_market_data(tenant_id)
        
        project_rows = await self.db_pool.fetch("""
            SELECT * FROM investment_projects
            WHERE tenant_id = $1 AND status IN ('approved', 'in_progress')
        """, tenant_id)
        
        projects = [
            InvestmentProject(
                project_id=row['project_id'],
                investment_type=InvestmentType[row['investment_type']],
                investment_amount=float(row['investment_amount']),
                status=InvestmentStatus[row['status']]
            )
            for row in project_rows
        ]
        
        forecast_data = self.property_model.predict_property_value_growth(
            historical_data=property_data,
            investment_projects=projects,
            property_type=PropertyType.RESIDENTIAL,
            forecast_years=years
        )
        
        return EconomicForecast(
            tenant_id=tenant_id,
            forecast_type='property_value',
            predicted_value=forecast_data['forecast'][-1]['investment_adjusted_price'] if forecast_data.get('forecast') else 0,
            confidence_level=ForecastConfidence[forecast_data.get('confidence', 'moderate')],
            methodology='trend_analysis_with_investment_adjustment'
        )
    
    async def _forecast_business_growth(self, tenant_id: int, years: int) -> EconomicForecast:
        """Generate business growth forecast"""
        business_activity = await self._get_business_activity(tenant_id)
        indicators = await self.get_economic_indicators(tenant_id)
        
        forecast_data = self.business_model.predict_business_expansion(
            historical_activity=business_activity,
            economic_indicators=indicators,
            sector=BusinessSector.RETAIL,
            forecast_years=years
        )
        
        return EconomicForecast(
            tenant_id=tenant_id,
            forecast_type='business_growth',
            predicted_value=forecast_data['forecast'][-1]['projected_business_count'] if forecast_data.get('forecast') else 0,
            confidence_level=ForecastConfidence[forecast_data.get('confidence', 'moderate')],
            methodology='sector_trend_analysis'
        )
    
    async def _store_impact_analysis(self, project_id: int, impact: InvestmentImpactAnalysis):
        """Store investment impact analysis"""
        await self.db_pool.execute("""
            UPDATE investment_projects
            SET economic_impact = $1
            WHERE project_id = $2
        """, json.dumps(asdict(impact)), project_id)


# ============================================================================
# INITIALIZATION
# ============================================================================

_city_economy_engine: Optional[CityEconomyEngine] = None


async def initialize_city_economy_engine(db_pool: asyncpg.Pool) -> CityEconomyEngine:
    """Initialize the city economy engine"""
    global _city_economy_engine
    _city_economy_engine = CityEconomyEngine(db_pool)
    logger.info("✅ City Economy Engine initialized")
    return _city_economy_engine


def get_city_economy_engine() -> Optional[CityEconomyEngine]:
    """Get the initialized city economy engine"""
    return _city_economy_engine
