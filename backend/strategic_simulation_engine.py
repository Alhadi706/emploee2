"""
Strategic Simulation and Policy Engine
Phase 32: Enterprise Platform - Digital Employees System

This engine simulates long-term city strategies, policy decisions, and
infrastructure investments to support urban planning and policy-making.

Created: March 7, 2026
"""

import asyncio
import asyncpg
import json
import logging
import math
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict, field
from enum import Enum

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMERATIONS
# ============================================================================

class PolicyCategory(str, Enum):
    """Policy category types"""
    ECONOMIC = "economic"
    INFRASTRUCTURE = "infrastructure"
    ENVIRONMENTAL = "environmental"
    SOCIAL = "social"
    TRANSPORTATION = "transportation"
    HOUSING = "housing"
    HEALTHCARE = "healthcare"
    EDUCATION = "education"


class SimulationStatus(str, Enum):
    """Simulation execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ImpactLevel(str, Enum):
    """Impact significance level"""
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class TimeHorizon(str, Enum):
    """Simulation time horizon"""
    SHORT_TERM = "short_term"      # 1-2 years
    MEDIUM_TERM = "medium_term"    # 3-5 years
    LONG_TERM = "long_term"        # 6-10 years
    VERY_LONG_TERM = "very_long_term"  # 10+ years


class RecommendationType(str, Enum):
    """Policy recommendation types"""
    IMPLEMENT = "implement"
    MODIFY = "modify"
    DELAY = "delay"
    REJECT = "reject"
    FURTHER_STUDY = "further_study"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class PolicyModel:
    """Policy model definition"""
    model_id: int
    tenant_id: int
    model_name: str
    category: PolicyCategory
    description: str
    parameters: Dict[str, Any]
    simulation_formula: str
    validation_rules: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@dataclass
class SimulationPolicy:
    """Policy to be simulated"""
    policy_id: int
    tenant_id: int
    policy_name: str
    category: PolicyCategory
    description: str
    parameters: Dict[str, Any]
    investment_amount: float
    time_horizon: TimeHorizon
    target_metrics: Dict[str, float] = field(default_factory=dict)
    constraints: Dict[str, Any] = field(default_factory=dict)
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None


@dataclass
class SimulationResult:
    """Simulation execution result"""
    result_id: int
    simulation_id: int
    policy_id: int
    tenant_id: int
    status: SimulationStatus
    execution_time_ms: int
    predicted_outcomes: Dict[str, Any]
    confidence_score: float
    risk_assessment: Dict[str, Any]
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


@dataclass
class PolicyImpact:
    """Detailed policy impact assessment"""
    impact_id: int
    policy_id: int
    impact_category: str
    impact_metric: str
    baseline_value: float
    predicted_value: float
    impact_percentage: float
    impact_level: ImpactLevel
    confidence: float
    timeframe_years: int


@dataclass
class EconomicScenario:
    """Economic simulation scenario"""
    gdp_growth_rate: float
    employment_rate: float
    investment_multiplier: float
    inflation_rate: float
    tax_revenue_growth: float


@dataclass
class InfrastructureScenario:
    """Infrastructure development scenario"""
    project_type: str
    investment_amount: float
    construction_duration_years: int
    maintenance_cost_annual: float
    capacity_increase: float
    expected_utilization: float


@dataclass
class PopulationScenario:
    """Population growth scenario"""
    current_population: int
    growth_rate: float
    migration_rate: float
    birth_rate: float
    death_rate: float
    projected_years: int


@dataclass
class TrafficScenario:
    """Traffic impact scenario"""
    current_traffic_volume: int
    road_capacity: int
    congestion_level: float
    average_speed_kmh: float
    new_infrastructure_impact: float


@dataclass
class EnvironmentalScenario:
    """Environmental impact scenario"""
    carbon_emissions_tons: float
    air_quality_index: float
    green_space_hectares: float
    water_quality_index: float
    policy_reduction_factor: float


@dataclass
class PolicyRecommendation:
    """Strategic policy recommendation"""
    recommendation_id: int
    policy_id: int
    recommendation_type: RecommendationType
    priority_score: float
    reasoning: str
    expected_benefits: Dict[str, Any]
    expected_costs: Dict[str, Any]
    implementation_timeline: str
    prerequisites: List[str] = field(default_factory=list)
    alternatives: List[Dict[str, Any]] = field(default_factory=list)


# ============================================================================
# ECONOMIC SIMULATION
# ============================================================================

class EconomicSimulator:
    """Simulates economic growth and impacts"""
    
    def __init__(self):
        self.multipliers = {
            'infrastructure': 1.8,
            'education': 2.2,
            'healthcare': 1.5,
            'technology': 2.5
        }
    
    async def simulate_economic_growth(
        self,
        scenario: EconomicScenario,
        policy_investment: float,
        policy_category: PolicyCategory,
        years: int
    ) -> Dict[str, Any]:
        """Simulate economic growth over time"""
        try:
            # Get category multiplier
            multiplier = self.multipliers.get(policy_category.value, 1.0)
            
            # Calculate yearly projections
            yearly_projections = []
            cumulative_gdp_impact = 0.0
            
            for year in range(1, years + 1):
                # Base growth
                base_growth = scenario.gdp_growth_rate
                
                # Policy impact (diminishing returns)
                policy_impact = (policy_investment * multiplier) / (1000000 * year ** 0.5)
                
                # Employment effect
                employment_effect = (scenario.employment_rate - 0.95) * 0.02
                
                # Inflation adjustment
                inflation_adjustment = -scenario.inflation_rate * 0.5
                
                # Total growth for the year
                year_growth = base_growth + policy_impact + employment_effect + inflation_adjustment
                cumulative_gdp_impact += year_growth
                
                # Tax revenue projection
                tax_revenue = policy_investment * scenario.tax_revenue_growth * year
                
                yearly_projections.append({
                    'year': year,
                    'gdp_growth': round(year_growth, 2),
                    'cumulative_gdp_impact': round(cumulative_gdp_impact, 2),
                    'employment_rate': min(0.98, scenario.employment_rate + (year * 0.005)),
                    'tax_revenue': round(tax_revenue, 2)
                })
            
            # Calculate overall metrics
            avg_growth = cumulative_gdp_impact / years
            roi = (cumulative_gdp_impact * 1000000) / policy_investment if policy_investment > 0 else 0
            
            return {
                'scenario_type': 'economic_growth',
                'total_years': years,
                'average_annual_growth': round(avg_growth, 2),
                'cumulative_gdp_impact_percent': round(cumulative_gdp_impact, 2),
                'return_on_investment': round(roi, 2),
                'employment_impact': round((yearly_projections[-1]['employment_rate'] - scenario.employment_rate) * 100, 2),
                'yearly_projections': yearly_projections,
                'confidence': 0.75
            }
            
        except Exception as e:
            logger.error(f"Error in economic growth simulation: {e}")
            return {'error': str(e)}
    
    async def calculate_cost_benefit_ratio(
        self,
        total_cost: float,
        annual_benefits: List[float],
        discount_rate: float = 0.05
    ) -> Dict[str, Any]:
        """Calculate cost-benefit ratio with NPV"""
        try:
            # Calculate Net Present Value of benefits
            npv_benefits = sum(
                benefit / ((1 + discount_rate) ** (i + 1))
                for i, benefit in enumerate(annual_benefits)
            )
            
            # Cost-benefit ratio
            cb_ratio = npv_benefits / total_cost if total_cost > 0 else 0
            
            # Payback period
            cumulative = 0
            payback_years = len(annual_benefits)
            for i, benefit in enumerate(annual_benefits):
                cumulative += benefit
                if cumulative >= total_cost:
                    payback_years = i + 1
                    break
            
            return {
                'total_cost': total_cost,
                'npv_benefits': round(npv_benefits, 2),
                'cost_benefit_ratio': round(cb_ratio, 2),
                'payback_period_years': payback_years,
                'net_benefit': round(npv_benefits - total_cost, 2),
                'roi_percentage': round((cb_ratio - 1) * 100, 2) if cb_ratio > 1 else 0
            }
            
        except Exception as e:
            logger.error(f"Error calculating cost-benefit ratio: {e}")
            return {'error': str(e)}


# ============================================================================
# INFRASTRUCTURE SIMULATION
# ============================================================================

class InfrastructureSimulator:
    """Simulates infrastructure investment impacts"""
    
    def __init__(self):
        self.project_types = {
            'roads': {'capacity_multiplier': 1.5, 'maintenance_factor': 0.03},
            'transit': {'capacity_multiplier': 2.0, 'maintenance_factor': 0.05},
            'water': {'capacity_multiplier': 1.3, 'maintenance_factor': 0.02},
            'energy': {'capacity_multiplier': 1.8, 'maintenance_factor': 0.04},
            'telecom': {'capacity_multiplier': 2.5, 'maintenance_factor': 0.06}
        }
    
    async def simulate_infrastructure_investment(
        self,
        scenario: InfrastructureScenario,
        years: int
    ) -> Dict[str, Any]:
        """Simulate infrastructure investment outcomes"""
        try:
            project_config = self.project_types.get(
                scenario.project_type.lower(),
                {'capacity_multiplier': 1.0, 'maintenance_factor': 0.03}
            )
            
            # Calculate capacity improvements
            new_capacity = scenario.capacity_increase * project_config['capacity_multiplier']
            
            # Yearly analysis
            yearly_analysis = []
            for year in range(1, years + 1):
                # Construction phase
                if year <= scenario.construction_duration_years:
                    capacity_available = (year / scenario.construction_duration_years) * new_capacity
                    operational_status = 'under_construction'
                else:
                    capacity_available = new_capacity
                    operational_status = 'operational'
                
                # Utilization ramp-up
                years_operational = max(0, year - scenario.construction_duration_years)
                utilization = min(
                    scenario.expected_utilization,
                    0.3 + (years_operational * 0.15)  # Gradual adoption
                )
                
                # Maintenance costs
                maintenance_cost = scenario.maintenance_cost_annual * (1.02 ** year)  # 2% inflation
                
                # Economic benefit
                economic_benefit = (
                    capacity_available * utilization * 
                    scenario.investment_amount * 0.001
                )
                
                yearly_analysis.append({
                    'year': year,
                    'operational_status': operational_status,
                    'capacity_available': round(capacity_available, 2),
                    'utilization_rate': round(utilization * 100, 2),
                    'maintenance_cost': round(maintenance_cost, 2),
                    'economic_benefit': round(economic_benefit, 2),
                    'net_benefit': round(economic_benefit - maintenance_cost, 2)
                })
            
            # Calculate totals
            total_maintenance = sum(y['maintenance_cost'] for y in yearly_analysis)
            total_benefit = sum(y['economic_benefit'] for y in yearly_analysis)
            net_benefit = total_benefit - total_maintenance - scenario.investment_amount
            
            return {
                'scenario_type': 'infrastructure_investment',
                'project_type': scenario.project_type,
                'total_investment': scenario.investment_amount,
                'capacity_increase': round(new_capacity, 2),
                'construction_years': scenario.construction_duration_years,
                'total_benefits': round(total_benefit, 2),
                'total_maintenance_costs': round(total_maintenance, 2),
                'net_benefit': round(net_benefit, 2),
                'roi_percentage': round((net_benefit / scenario.investment_amount) * 100, 2),
                'yearly_analysis': yearly_analysis,
                'confidence': 0.70
            }
            
        except Exception as e:
            logger.error(f"Error in infrastructure simulation: {e}")
            return {'error': str(e)}
    
    async def recommend_infrastructure_projects(
        self,
        budget: float,
        priorities: Dict[str, float],
        constraints: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Recommend infrastructure projects based on priorities"""
        try:
            recommendations = []
            
            # Define project options
            projects = [
                {
                    'name': 'Metro Line Extension',
                    'type': 'transit',
                    'cost': budget * 0.4,
                    'capacity_increase': 50000,
                    'duration': 4,
                    'priority_score': priorities.get('transportation', 0.5) * 1.8
                },
                {
                    'name': 'Smart Traffic System',
                    'type': 'roads',
                    'cost': budget * 0.15,
                    'capacity_increase': 20000,
                    'duration': 2,
                    'priority_score': priorities.get('transportation', 0.5) * 1.5
                },
                {
                    'name': 'Water Treatment Plant',
                    'type': 'water',
                    'cost': budget * 0.25,
                    'capacity_increase': 100000,
                    'duration': 3,
                    'priority_score': priorities.get('environmental', 0.5) * 1.7
                },
                {
                    'name': 'Renewable Energy Grid',
                    'type': 'energy',
                    'cost': budget * 0.35,
                    'capacity_increase': 300,  # MW
                    'duration': 3,
                    'priority_score': priorities.get('environmental', 0.5) * 2.0
                },
                {
                    'name': '5G Network Expansion',
                    'type': 'telecom',
                    'cost': budget * 0.2,
                    'capacity_increase': 1000000,  # connections
                    'duration': 2,
                    'priority_score': priorities.get('economic', 0.5) * 1.6
                }
            ]
            
            # Sort by priority score
            projects.sort(key=lambda x: x['priority_score'], reverse=True)
            
            # Select projects within budget
            remaining_budget = budget
            for project in projects:
                if project['cost'] <= remaining_budget:
                    recommendations.append({
                        'project_name': project['name'],
                        'project_type': project['type'],
                        'estimated_cost': project['cost'],
                        'duration_years': project['duration'],
                        'capacity_increase': project['capacity_increase'],
                        'priority_score': round(project['priority_score'], 2),
                        'recommendation': 'implement'
                    })
                    remaining_budget -= project['cost']
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error recommending infrastructure projects: {e}")
            return []


# ============================================================================
# POPULATION SIMULATION
# ============================================================================

class PopulationSimulator:
    """Simulates population growth and demographics"""
    
    async def simulate_population_growth(
        self,
        scenario: PopulationScenario
    ) -> Dict[str, Any]:
        """Simulate population growth over time"""
        try:
            yearly_projections = []
            current_pop = scenario.current_population
            
            for year in range(1, scenario.projected_years + 1):
                # Natural growth (births - deaths)
                natural_growth_rate = scenario.birth_rate - scenario.death_rate
                natural_growth = current_pop * natural_growth_rate
                
                # Migration
                migration = current_pop * scenario.migration_rate
                
                # Total growth
                total_growth = natural_growth + migration
                growth_rate = total_growth / current_pop
                
                # Update population
                current_pop += total_growth
                
                yearly_projections.append({
                    'year': year,
                    'population': int(current_pop),
                    'growth': int(total_growth),
                    'growth_rate_percent': round(growth_rate * 100, 2),
                    'natural_growth': int(natural_growth),
                    'migration': int(migration)
                })
            
            # Calculate demographics
            total_growth_percent = (
                (current_pop - scenario.current_population) / 
                scenario.current_population * 100
            )
            
            return {
                'scenario_type': 'population_growth',
                'initial_population': scenario.current_population,
                'final_population': int(current_pop),
                'total_growth': int(current_pop - scenario.current_population),
                'total_growth_percent': round(total_growth_percent, 2),
                'average_annual_growth_rate': round(total_growth_percent / scenario.projected_years, 2),
                'yearly_projections': yearly_projections,
                'confidence': 0.65
            }
            
        except Exception as e:
            logger.error(f"Error in population simulation: {e}")
            return {'error': str(e)}
    
    async def predict_urban_expansion(
        self,
        current_population: int,
        projected_population: int,
        current_area_km2: float,
        density_target: float = 5000  # people per km²
    ) -> Dict[str, Any]:
        """Predict urban expansion requirements"""
        try:
            population_increase = projected_population - current_population
            
            # Calculate area requirements
            required_area = projected_population / density_target
            area_expansion = max(0, required_area - current_area_km2)
            
            # Estimate infrastructure needs
            housing_units = population_increase / 3.5  # Average household size
            new_roads_km = area_expansion * 8  # 8 km of roads per km²
            new_schools = population_increase / 5000  # 1 school per 5000 people
            new_hospitals = population_increase / 50000  # 1 hospital per 50000
            
            return {
                'current_population': current_population,
                'projected_population': projected_population,
                'population_increase': population_increase,
                'current_area_km2': current_area_km2,
                'required_area_km2': round(required_area, 2),
                'area_expansion_km2': round(area_expansion, 2),
                'expansion_percentage': round((area_expansion / current_area_km2) * 100, 2),
                'infrastructure_requirements': {
                    'housing_units': int(housing_units),
                    'roads_km': round(new_roads_km, 2),
                    'schools': int(math.ceil(new_schools)),
                    'hospitals': int(math.ceil(new_hospitals)),
                    'parks_hectares': round(area_expansion * 100 * 0.1, 2)  # 10% green space
                },
                'estimated_density': round(projected_population / required_area, 2)
            }
            
        except Exception as e:
            logger.error(f"Error predicting urban expansion: {e}")
            return {'error': str(e)}


# ============================================================================
# TRAFFIC SIMULATION
# ============================================================================

class TrafficSimulator:
    """Simulates traffic impacts and congestion"""
    
    async def simulate_traffic_impact(
        self,
        scenario: TrafficScenario,
        years: int,
        population_growth_rate: float = 0.02
    ) -> Dict[str, Any]:
        """Simulate traffic impacts over time"""
        try:
            yearly_analysis = []
            current_volume = scenario.current_traffic_volume
            current_capacity = scenario.road_capacity
            
            for year in range(1, years + 1):
                # Traffic volume growth
                volume_growth = current_volume * population_growth_rate * 1.5  # Traffic grows faster
                current_volume += volume_growth
                
                # Infrastructure impact
                if scenario.new_infrastructure_impact > 0:
                    capacity_increase = scenario.road_capacity * scenario.new_infrastructure_impact
                    current_capacity += capacity_increase / years  # Gradual rollout
                
                # Calculate congestion
                utilization = current_volume / current_capacity
                congestion_level = max(0, min(1, (utilization - 0.7) / 0.3))  # 0-1 scale
                
                # Average speed calculation
                base_speed = scenario.average_speed_kmh
                if congestion_level > 0:
                    speed_reduction = base_speed * congestion_level * 0.5
                    avg_speed = max(10, base_speed - speed_reduction)
                else:
                    avg_speed = base_speed
                
                # Economic cost of congestion
                congestion_cost = current_volume * congestion_level * 365 * 0.5  # Daily cost
                
                yearly_analysis.append({
                    'year': year,
                    'traffic_volume': int(current_volume),
                    'road_capacity': int(current_capacity),
                    'utilization_percent': round(utilization * 100, 2),
                    'congestion_level': round(congestion_level, 2),
                    'average_speed_kmh': round(avg_speed, 2),
                    'annual_congestion_cost': round(congestion_cost, 2)
                })
            
            # Overall metrics
            avg_congestion = sum(y['congestion_level'] for y in yearly_analysis) / years
            total_congestion_cost = sum(y['annual_congestion_cost'] for y in yearly_analysis)
            
            return {
                'scenario_type': 'traffic_impact',
                'simulation_years': years,
                'initial_volume': scenario.current_traffic_volume,
                'final_volume': int(current_volume),
                'initial_capacity': scenario.road_capacity,
                'final_capacity': int(current_capacity),
                'average_congestion_level': round(avg_congestion, 2),
                'total_congestion_cost': round(total_congestion_cost, 2),
                'infrastructure_effectiveness': round(scenario.new_infrastructure_impact * 100, 2),
                'yearly_analysis': yearly_analysis,
                'confidence': 0.70
            }
            
        except Exception as e:
            logger.error(f"Error in traffic simulation: {e}")
            return {'error': str(e)}


# ============================================================================
# ENVIRONMENTAL SIMULATION
# ============================================================================

class EnvironmentalSimulator:
    """Simulates environmental impacts"""
    
    async def simulate_environmental_impact(
        self,
        scenario: EnvironmentalScenario,
        years: int,
        policy_effectiveness: float = 0.5
    ) -> Dict[str, Any]:
        """Simulate environmental impacts over time"""
        try:
            yearly_analysis = []
            
            for year in range(1, years + 1):
                # Carbon emissions reduction
                reduction_rate = scenario.policy_reduction_factor * policy_effectiveness
                emissions = scenario.carbon_emissions_tons * (1 - reduction_rate) ** year
                emissions_reduction = scenario.carbon_emissions_tons - emissions
                
                # Air quality improvement
                air_quality = min(100, scenario.air_quality_index + (year * reduction_rate * 10))
                
                # Green space expansion
                green_space = scenario.green_space_hectares * (1 + (year * 0.05))
                
                # Water quality
                water_quality = min(100, scenario.water_quality_index + (year * reduction_rate * 5))
                
               # Calculate environmental health score
                health_score = (
                    (100 - emissions / scenario.carbon_emissions_tons * 100) * 0.3 +
                    air_quality * 0.3 +
                    water_quality * 0.2 +
                    min(100, green_space / scenario.green_space_hectares * 80) * 0.2
                )
                
                yearly_analysis.append({
                    'year': year,
                    'carbon_emissions_tons': round(emissions, 2),
                    'emissions_reduction_percent': round((emissions_reduction / scenario.carbon_emissions_tons) * 100, 2),
                    'air_quality_index': round(air_quality, 2),
                    'green_space_hectares': round(green_space, 2),
                    'water_quality_index': round(water_quality, 2),
                    'environmental_health_score': round(health_score, 2)
                })
            
            # Overall impact
            final_year = yearly_analysis[-1]
            total_emissions_saved = scenario.carbon_emissions_tons * years - sum(
                y['carbon_emissions_tons'] for y in yearly_analysis
            )
            
            return {
                'scenario_type': 'environmental_impact',
                'simulation_years': years,
                'initial_emissions': scenario.carbon_emissions_tons,
                'final_emissions': final_year['carbon_emissions_tons'],
                'total_emissions_saved': round(total_emissions_saved, 2),
                'air_quality_improvement': round(
                    final_year['air_quality_index'] - scenario.air_quality_index, 2
                ),
                'green_space_expansion': round(
                    final_year['green_space_hectares'] - scenario.green_space_hectares, 2
                ),
                'water_quality_improvement': round(
                    final_year['water_quality_index'] - scenario.water_quality_index, 2
                ),
                'final_health_score': final_year['environmental_health_score'],
                'yearly_analysis': yearly_analysis,
                'confidence': 0.65
            }
            
        except Exception as e:
            logger.error(f"Error in environmental simulation: {e}")
            return {'error': str(e)}


# ============================================================================
# POLICY IMPACT ANALYZER
# ============================================================================

class PolicyImpactAnalyzer:
    """Analyzes comprehensive policy impacts"""
    
    def __init__(self):
        self.economic_sim = EconomicSimulator()
        self.infrastructure_sim = InfrastructureSimulator()
        self.population_sim = PopulationSimulator()
        self.traffic_sim = TrafficSimulator()
        self.environmental_sim = EnvironmentalSimulator()
    
    async def analyze_comprehensive_impact(
        self,
        policy: SimulationPolicy,
        context_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze comprehensive impact across all dimensions"""
        try:
            impacts = {
                'policy_id': policy.policy_id,
                'policy_name': policy.policy_name,
                'category': policy.category.value,
                'investment': policy.investment_amount,
                'time_horizon': policy.time_horizon.value
            }
            
            # Determine simulation years
            years_map = {
                TimeHorizon.SHORT_TERM: 2,
                TimeHorizon.MEDIUM_TERM: 5,
                TimeHorizon.LONG_TERM: 10,
                TimeHorizon.VERY_LONG_TERM: 20
            }
            years = years_map.get(policy.time_horizon, 5)
            
            # Economic impact
            if 'economic' in context_data:
                economic_scenario = EconomicScenario(**context_data['economic'])
                economic_impact = await self.economic_sim.simulate_economic_growth(
                    economic_scenario,
                    policy.investment_amount,
                    policy.category,
                    years
                )
                impacts['economic_impact'] = economic_impact
            
            # Social impact (based on category)
            social_score = self._calculate_social_impact(policy, years)
            impacts['social_impact'] = social_score
            
            # Environmental impact
            if 'environmental' in context_data:
                env_scenario = EnvironmentalScenario(**context_data['environmental'])
                env_impact = await self.environmental_sim.simulate_environmental_impact(
                    env_scenario,
                    years,
                    policy_effectiveness=0.6
                )
                impacts['environmental_impact'] = env_impact
            
            # Cost-benefit analysis
            annual_benefits = self._estimate_annual_benefits(
                policy,
                impacts.get('economic_impact', {}),
                years
            )
            cost_benefit = await self.economic_sim.calculate_cost_benefit_ratio(
                policy.investment_amount,
                annual_benefits
            )
            impacts['cost_benefit_analysis'] = cost_benefit
            
            # Overall impact score
            impacts['overall_impact_score'] = self._calculate_overall_score(impacts)
            
            return impacts
            
        except Exception as e:
            logger.error(f"Error analyzing comprehensive impact: {e}")
            return {'error': str(e)}
    
    def _calculate_social_impact(
        self,
        policy: SimulationPolicy,
        years: int
    ) -> Dict[str, Any]:
        """Calculate social impact metrics"""
        category_impacts = {
            PolicyCategory.EDUCATION: {
                'literacy_improvement': 15.0,
                'employment_boost': 10.0,
                'social_mobility': 8.0
            },
            PolicyCategory.HEALTHCARE: {
                'life_expectancy_increase': 2.0,
                'disease_prevention': 20.0,
                'healthcare_access': 25.0
            },
            PolicyCategory.HOUSING: {
                'homelessness_reduction': 30.0,
                'affordability_improvement': 15.0,
                'quality_of_life': 12.0
            },
            PolicyCategory.SOCIAL: {
                'community_cohesion': 10.0,
                'crime_reduction': 15.0,
                'civic_engagement': 8.0
            }
        }
        
        impacts = category_impacts.get(
            policy.category,
            {'general_welfare': 10.0, 'quality_of_life': 8.0}
        )
        
        # Scale by investment and time
        scaling_factor = min(2.0, (policy.investment_amount / 10000000) * (years / 5))
        
        scaled_impacts = {
            key: round(value * scaling_factor, 2)
            for key, value in impacts.items()
        }
        
        # Calculate overall social score
        social_score = sum(scaled_impacts.values()) / len(scaled_impacts)
        
        return {
            'impacts': scaled_impacts,
            'overall_social_score': round(social_score, 2),
            'confidence': 0.60
        }
    
    def _estimate_annual_benefits(
        self,
        policy: SimulationPolicy,
        economic_impact: Dict[str, Any],
        years: int
    ) -> List[float]:
        """Estimate annual benefit flows"""
        base_benefit = policy.investment_amount * 0.15  # 15% annual return baseline
        
        # Adjust based on category
        category_multipliers = {
            PolicyCategory.INFRASTRUCTURE: 1.2,
            PolicyCategory.EDUCATION: 1.5,
            PolicyCategory.ECONOMIC: 1.8,
            PolicyCategory.HEALTHCARE: 1.3
        }
        multiplier = category_multipliers.get(policy.category, 1.0)
        
        # Generate benefit stream with growth
        annual_benefits = []
        for year in range(years):
            # Benefits grow over time but with diminishing returns
            year_multiplier = 1 + (year * 0.1) - (year ** 2 * 0.005)
            benefit = base_benefit * multiplier * year_multiplier
            annual_benefits.append(max(0, benefit))
        
        return annual_benefits
    
    def _calculate_overall_score(self, impacts: Dict[str, Any]) -> float:
        """Calculate overall policy impact score (0-100)"""
        scores = []
        
        # Economic score
        if 'economic_impact' in impacts and 'return_on_investment' in impacts['economic_impact']:
            roi = impacts['economic_impact']['return_on_investment']
            economic_score = min(100, max(0, roi * 10))
            scores.append(economic_score * 0.35)  # 35% weight
        
        # Social score
        if 'social_impact' in impacts and 'overall_social_score' in impacts['social_impact']:
            social_score = impacts['social_impact']['overall_social_score']
            scores.append(social_score * 0.25)  # 25% weight
        
        # Environmental score
        if 'environmental_impact' in impacts and 'final_health_score' in impacts['environmental_impact']:
            env_score = impacts['environmental_impact']['final_health_score']
            scores.append(env_score * 0.20)  # 20% weight
        
        # Cost-benefit score
        if 'cost_benefit_analysis' in impacts and 'cost_benefit_ratio' in impacts['cost_benefit_analysis']:
            cb_ratio = impacts['cost_benefit_analysis']['cost_benefit_ratio']
            cb_score = min(100, max(0, (cb_ratio - 1) * 50))
            scores.append(cb_score * 0.20)  # 20% weight
        
        return round(sum(scores), 2) if scores else 50.0


# ============================================================================
# POLICY RECOMMENDATION GENERATOR
# ============================================================================

class PolicyRecommendationGenerator:
    """Generates strategic policy recommendations"""
    
    def __init__(self, impact_analyzer: PolicyImpactAnalyzer):
        self.impact_analyzer = impact_analyzer
    
    async def generate_recommendations(
        self,
        policies: List[SimulationPolicy],
        simulation_results: List[Dict[str, Any]],
        budget_constraint: float,
        priorities: Dict[str, float]
    ) -> List[PolicyRecommendation]:
        """Generate policy recommendations based on simulations"""
        try:
            recommendations = []
            
            for i, policy in enumerate(policies):
                if i >= len(simulation_results):
                    continue
                
                result = simulation_results[i]
                
                # Determine recommendation type
                overall_score = result.get('overall_impact_score', 50)
                cb_ratio = result.get('cost_benefit_analysis', {}).get('cost_benefit_ratio', 1.0)
                
                if overall_score >= 75 and cb_ratio > 1.5:
                    rec_type = RecommendationType.IMPLEMENT
                    priority = 0.9
                elif overall_score >= 60 and cb_ratio > 1.2:
                    rec_type = RecommendationType.IMPLEMENT
                    priority = 0.7
                elif overall_score >= 45:
                    rec_type = RecommendationType.MODIFY
                    priority = 0.5
                elif overall_score >= 30:
                    rec_type = RecommendationType.FURTHER_STUDY
                    priority = 0.3
                else:
                    rec_type = RecommendationType.DELAY
                    priority = 0.2
                
                # Adjust for budget constraints
                if policy.investment_amount > budget_constraint * 0.5:
                    if rec_type == RecommendationType.IMPLEMENT:
                        rec_type = RecommendationType.MODIFY
                    reasoning_addition = " Consider phasing or reducing scope due to budget constraints."
                else:
                    reasoning_addition = ""
                
                # Generate reasoning
                reasoning = self._generate_reasoning(policy, result, rec_type)
                reasoning += reasoning_addition
                
                # Extract benefits and costs
                expected_benefits = self._extract_benefits(result)
                expected_costs = self._extract_costs(policy, result)
                
                # Implementation timeline
                timeline = self._generate_timeline(policy, rec_type)
                
                # Prerequisites
                prerequisites = self._identify_prerequisites(policy, result)
                
                # Alternatives
                alternatives = self._suggest_alternatives(policy, result, rec_type)
                
                recommendation = PolicyRecommendation(
                    recommendation_id=i + 1,
                    policy_id=policy.policy_id,
                    recommendation_type=rec_type,
                    priority_score=priority,
                    reasoning=reasoning,
                    expected_benefits=expected_benefits,
                    expected_costs=expected_costs,
                    implementation_timeline=timeline,
                    prerequisites=prerequisites,
                    alternatives=alternatives
                )
                
                recommendations.append(recommendation)
            
            # Sort by priority
            recommendations.sort(key=lambda x: x.priority_score, reverse=True)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return []
    
    def _generate_reasoning(
        self,
        policy: SimulationPolicy,
        result: Dict[str, Any],
        rec_type: RecommendationType
    ) -> str:
        """Generate reasoning for recommendation"""
        overall_score = result.get('overall_impact_score', 50)
        cb_ratio = result.get('cost_benefit_analysis', {}).get('cost_benefit_ratio', 1.0)
        
        if rec_type == RecommendationType.IMPLEMENT:
            return (
                f"Strong recommendation to implement {policy.policy_name}. "
                f"Overall impact score of {overall_score}/100 and cost-benefit ratio of {cb_ratio:.2f} "
                f"indicate significant positive outcomes across economic, social, and environmental dimensions."
            )
        elif rec_type == RecommendationType.MODIFY:
            return (
                f"Recommend implementing {policy.policy_name} with modifications. "
                f"Impact score of {overall_score}/100 suggests potential benefits, "
                f"but adjustments could improve effectiveness or reduce costs."
            )
        elif rec_type == RecommendationType.DELAY:
            return (
                f"Recommend delaying {policy.policy_name}. "
                f"Impact score of {overall_score}/100 and cost-benefit ratio of {cb_ratio:.2f} "
                f"suggest limited returns at this time. Consider revisiting when conditions improve."
            )
        elif rec_type == RecommendationType.FURTHER_STUDY:
            return (
                f"Recommend further study of {policy.policy_name}. "
                f"Moderate impact score of {overall_score}/100 indicates uncertainty. "
                f"Additional analysis needed before commitment."
            )
        else:
            return (
                f"Recommend rejecting {policy.policy_name}. "
                f"Low impact score of {overall_score}/100 and poor cost-benefit ratio "
                f"suggest resources better allocated elsewhere."
            )
    
    def _extract_benefits(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Extract expected benefits from simulation result"""
        benefits = {}
        
        if 'economic_impact' in result:
            eco = result['economic_impact']
            benefits['economic'] = {
                'gdp_growth': eco.get('average_annual_growth', 0),
                'roi': eco.get('return_on_investment', 0),
                'employment_impact': eco.get('employment_impact', 0)
            }
        
        if 'social_impact' in result:
            benefits['social'] = result['social_impact'].get('impacts', {})
        
        if 'environmental_impact' in result:
            env = result['environmental_impact']
            benefits['environmental'] = {
                'emissions_saved': env.get('total_emissions_saved', 0),
                'air_quality_improvement': env.get('air_quality_improvement', 0),
                'health_score': env.get('final_health_score', 0)
            }
        
        return benefits
    
    def _extract_costs(
        self,
        policy: SimulationPolicy,
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract expected costs"""
        costs = {
            'initial_investment': policy.investment_amount,
            'time_horizon': policy.time_horizon.value
        }
        
        if 'cost_benefit_analysis' in result:
            cb = result['cost_benefit_analysis']
            costs['total_cost'] = cb.get('total_cost', policy.investment_amount)
            costs['payback_period_years'] = cb.get('payback_period_years', 10)
        
        return costs
    
    def _generate_timeline(
        self,
        policy: SimulationPolicy,
        rec_type: RecommendationType
    ) -> str:
        """Generate implementation timeline"""
        if rec_type == RecommendationType.IMPLEMENT:
            if policy.time_horizon == TimeHorizon.SHORT_TERM:
                return "Immediate implementation recommended (6-12 months)"
            elif policy.time_horizon == TimeHorizon.MEDIUM_TERM:
                return "Phased implementation over 2-3 years"
            else:
                return "Long-term phased implementation over 5-10 years"
        elif rec_type == RecommendationType.MODIFY:
            return "6-12 months for redesign, then phased implementation"
        elif rec_type == RecommendationType.FURTHER_STUDY:
            return "6-12 months additional study before decision"
        else:
            return "Delay or reject at this time"
    
    def _identify_prerequisites(
        self,
        policy: SimulationPolicy,
        result: Dict[str, Any]
    ) -> List[str]:
        """Identify prerequisites for policy implementation"""
        prerequisites = []
        
        # Budget prerequisite
        if policy.investment_amount > 50000000:
            prerequisites.append("Secure funding approval from city council")
        
        # Category-specific prerequisites
        if policy.category == PolicyCategory.INFRASTRUCTURE:
            prerequisites.extend([
                "Complete environmental impact assessment",
                "Obtain necessary permits and approvals",
                "Finalize engineering designs"
            ])
        elif policy.category == PolicyCategory.ENVIRONMENTAL:
            prerequisites.extend([
                "Establish baseline environmental metrics",
                "Engage community stakeholders"
            ])
        elif policy.category == PolicyCategory.SOCIAL:
            prerequisites.extend([
                "Conduct community needs assessment",
                "Establish partnerships with social service organizations"
            ])
        
        return prerequisites
    
    def _suggest_alternatives(
        self,
        policy: SimulationPolicy,
        result: Dict[str, Any],
        rec_type: RecommendationType
    ) -> List[Dict[str, Any]]:
        """Suggest alternative approaches"""
        alternatives = []
        
        if rec_type in [RecommendationType.MODIFY, RecommendationType.DELAY]:
            # Suggest scaled-down version
            alternatives.append({
                'name': f"Scaled {policy.policy_name}",
                'description': "Implement at 50% scale to reduce cost and risk",
                'estimated_cost': policy.investment_amount * 0.5,
                'expected_benefit_reduction': "30-40%"
            })
            
            # Suggest phased approach
            alternatives.append({
                'name': f"Phased {policy.policy_name}",
                'description': "Implement in multiple phases over extended timeline",
                'estimated_cost': policy.investment_amount,
                'expected_benefit_reduction': "10-20% initially"
            })
        
        if policy.category == PolicyCategory.INFRASTRUCTURE:
            alternatives.append({
                'name': "Public-Private Partnership",
                'description': "Reduce public investment through PPP model",
                'estimated_cost': policy.investment_amount * 0.6,
                'expected_benefit_reduction': "Minimal"
            })
        
        return alternatives


# ============================================================================
# MAIN ENGINE
# ============================================================================

class StrategicSimulationEngine:
    """
    Main Strategic Simulation and Policy Engine
    
    Simulates long-term city strategies, policy decisions, and
    infrastructure investments to support urban planning.
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        
        # Sub-components
        self.economic_sim = EconomicSimulator()
        self.infrastructure_sim = InfrastructureSimulator()
        self.population_sim = PopulationSimulator()
        self.traffic_sim = TrafficSimulator()
        self.environmental_sim = EnvironmentalSimulator()
        self.impact_analyzer = PolicyImpactAnalyzer()
        self.recommendation_generator = PolicyRecommendationGenerator(self.impact_analyzer)
        
        # Cache
        self._policy_cache: Dict[int, SimulationPolicy] = {}
        
        logger.info("Strategic Simulation Engine initialized")
    
    async def create_policy(
        self,
        tenant_id: int,
        policy_name: str,
        category: PolicyCategory,
        description: str,
        parameters: Dict[str, Any],
        investment_amount: float,
        time_horizon: TimeHorizon,
        created_by: str
    ) -> SimulationPolicy:
        """Create a new policy for simulation"""
        try:
            query = """
            INSERT INTO simulation_policies (
                tenant_id, policy_name, category, description,
                parameters, investment_amount, time_horizon, created_by
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING policy_id, created_at
            """
            
            row = await self.db_pool.fetchrow(
                query,
                tenant_id,
                policy_name,
                category.value,
                description,
                json.dumps(parameters),
                investment_amount,
                time_horizon.value,
                created_by
            )
            
            policy = SimulationPolicy(
                policy_id=row['policy_id'],
                tenant_id=tenant_id,
                policy_name=policy_name,
                category=category,
                description=description,
                parameters=parameters,
                investment_amount=investment_amount,
                time_horizon=time_horizon,
                created_by=created_by,
                created_at=row['created_at']
            )
            
            self._policy_cache[policy.policy_id] = policy
            logger.info(f"Created policy: {policy_name}")
            
            return policy
            
        except Exception as e:
            logger.error(f"Error creating policy: {e}")
            raise
    
    async def simulate_policy(
        self,
        policy_id: int,
        context_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run comprehensive policy simulation"""
        try:
            # Get policy
            policy = await self._get_policy(policy_id)
            if not policy:
                raise ValueError(f"Policy {policy_id} not found")
            
            # Create simulation record
            simulation_id = await self._create_simulation_record(policy)
            
            start_time = datetime.utcnow()
            
            # Run comprehensive impact analysis
            impacts = await self.impact_analyzer.analyze_comprehensive_impact(
                policy,
                context_data
            )
            
            end_time = datetime.utcnow()
            execution_time = int((end_time - start_time).total_seconds() * 1000)
            
            # Calculate confidence score
            confidence_scores = []
            for key in ['economic_impact', 'social_impact', 'environmental_impact']:
                if key in impacts and 'confidence' in impacts[key]:
                    confidence_scores.append(impacts[key]['confidence'])
            
            overall_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.5
            
            # Store simulation result
            await self._store_simulation_result(
                simulation_id,
                policy_id,
                policy.tenant_id,
                impacts,
                overall_confidence,
                execution_time,
                start_time,
                end_time
            )
            
            # Store detailed impacts
            await self._store_policy_impacts(policy_id, impacts)
            
            logger.info(f"Completed simulation for policy {policy_id}")
            
            return {
                'simulation_id': simulation_id,
                'policy_id': policy_id,
                'status': 'completed',
                'execution_time_ms': execution_time,
                'impacts': impacts,
                'confidence_score': round(overall_confidence, 2)
            }
            
        except Exception as e:
            logger.error(f"Error simulating policy: {e}")
            raise
    
    async def get_simulation_results(
        self,
        tenant_id: int,
        policy_id: Optional[int] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Retrieve simulation results"""
        try:
            if policy_id:
                query = """
                SELECT simulation_id, policy_id, status, execution_time_ms,
                       predicted_outcomes, confidence_score, start_time, end_time
                FROM simulation_results
                WHERE tenant_id = $1 AND policy_id = $2
                ORDER BY start_time DESC
                LIMIT $3
                """
                rows = await self.db_pool.fetch(query, tenant_id, policy_id, limit)
            else:
                query = """
                SELECT simulation_id, policy_id, status, execution_time_ms,
                       predicted_outcomes, confidence_score, start_time, end_time
                FROM simulation_results
                WHERE tenant_id = $1
                ORDER BY start_time DESC
                LIMIT $2
                """
                rows = await self.db_pool.fetch(query, tenant_id, limit)
            
            results = []
            for row in rows:
                results.append({
                    'simulation_id': row['simulation_id'],
                    'policy_id': row['policy_id'],
                    'status': row['status'],
                    'execution_time_ms': row['execution_time_ms'],
                    'predicted_outcomes': json.loads(row['predicted_outcomes']),
                    'confidence_score': float(row['confidence_score']),
                    'start_time': row['start_time'].isoformat() if row['start_time'] else None,
                    'end_time': row['end_time'].isoformat() if row['end_time'] else None
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving simulation results: {e}")
            return []
    
    async def generate_policy_recommendations(
        self,
        tenant_id: int,
        budget_constraint: float,
        priorities: Dict[str, float]
    ) -> List[Dict[str, Any]]:
        """Generate strategic policy recommendations"""
        try:
            # Get recent policies
            policies_query = """
            SELECT policy_id, tenant_id, policy_name, category, description,
                   parameters, investment_amount, time_horizon, created_by
            FROM simulation_policies
            WHERE tenant_id = $1
            ORDER BY created_at DESC
            LIMIT 20
            """
            policy_rows = await self.db_pool.fetch(policies_query, tenant_id)
            
            policies = []
            for row in policy_rows:
                policy = SimulationPolicy(
                    policy_id=row['policy_id'],
                    tenant_id=row['tenant_id'],
                    policy_name=row['policy_name'],
                    category=PolicyCategory(row['category']),
                    description=row['description'],
                    parameters=json.loads(row['parameters']),
                    investment_amount=float(row['investment_amount']),
                    time_horizon=TimeHorizon(row['time_horizon']),
                    created_by=row['created_by']
                )
                policies.append(policy)
            
            # Get latest simulation results for each policy
            simulation_results = []
            for policy in policies:
                results = await self.get_simulation_results(tenant_id, policy.policy_id, limit=1)
                if results:
                    simulation_results.append(results[0]['predicted_outcomes'])
                else:
                    # No simulation yet, skip
                    continue
            
            # Generate recommendations
            recommendations = await self.recommendation_generator.generate_recommendations(
                policies[:len(simulation_results)],
                simulation_results,
                budget_constraint,
                priorities
            )
            
            # Convert to dict format
            recommendation_dicts = []
            for rec in recommendations:
                recommendation_dicts.append({
                    'recommendation_id': rec.recommendation_id,
                    'policy_id': rec.policy_id,
                    'recommendation_type': rec.recommendation_type.value,
                    'priority_score': rec.priority_score,
                    'reasoning': rec.reasoning,
                    'expected_benefits': rec.expected_benefits,
                    'expected_costs': rec.expected_costs,
                    'implementation_timeline': rec.implementation_timeline,
                    'prerequisites': rec.prerequisites,
                    'alternatives': rec.alternatives
                })
            
            logger.info(f"Generated {len(recommendation_dicts)} recommendations")
            
            return recommendation_dicts
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return []
    
    async def _get_policy(self, policy_id: int) -> Optional[SimulationPolicy]:
        """Get policy by ID"""
        if policy_id in self._policy_cache:
            return self._policy_cache[policy_id]
        
        try:
            query = """
            SELECT policy_id, tenant_id, policy_name, category, description,
                   parameters, investment_amount, time_horizon, created_by, created_at
            FROM simulation_policies
            WHERE policy_id = $1
            """
            
            row = await self.db_pool.fetchrow(query, policy_id)
            if not row:
                return None
            
            policy = SimulationPolicy(
                policy_id=row['policy_id'],
                tenant_id=row['tenant_id'],
                policy_name=row['policy_name'],
                category=PolicyCategory(row['category']),
                description=row['description'],
                parameters=json.loads(row['parameters']),
                investment_amount=float(row['investment_amount']),
                time_horizon=TimeHorizon(row['time_horizon']),
                created_by=row['created_by'],
                created_at=row['created_at']
            )
            
            self._policy_cache[policy_id] = policy
            return policy
            
        except Exception as e:
            logger.error(f"Error getting policy: {e}")
            return None
    
    async def _create_simulation_record(self, policy: SimulationPolicy) -> int:
        """Create simulation execution record"""
        try:
            query = """
            INSERT INTO simulation_history (
                tenant_id, policy_id, status, start_time
            )
            VALUES ($1, $2, $3, NOW())
            RETURNING simulation_id
            """
            
            row = await self.db_pool.fetchrow(
                query,
                policy.tenant_id,
                policy.policy_id,
                SimulationStatus.RUNNING.value
            )
            
            return row['simulation_id']
            
        except Exception as e:
            logger.error(f"Error creating simulation record: {e}")
            raise
    
    async def _store_simulation_result(
        self,
        simulation_id: int,
        policy_id: int,
        tenant_id: int,
        impacts: Dict[str, Any],
        confidence_score: float,
        execution_time_ms: int,
        start_time: datetime,
        end_time: datetime
    ):
        """Store simulation result"""
        try:
            query = """
            INSERT INTO simulation_results (
                simulation_id, policy_id, tenant_id, status,
                execution_time_ms, predicted_outcomes, confidence_score,
                start_time, end_time
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """
            
            await self.db_pool.execute(
                query,
                simulation_id,
                policy_id,
                tenant_id,
                SimulationStatus.COMPLETED.value,
                execution_time_ms,
                json.dumps(impacts),
                confidence_score,
                start_time,
                end_time
            )
            
            # Update simulation history
            update_query = """
            UPDATE simulation_history
            SET status = $1, end_time = $2, execution_time_ms = $3
            WHERE simulation_id = $4
            """
            
            await self.db_pool.execute(
                update_query,
                SimulationStatus.COMPLETED.value,
                end_time,
                execution_time_ms,
                simulation_id
            )
            
        except Exception as e:
            logger.error(f"Error storing simulation result: {e}")
            raise
    
    async def _store_policy_impacts(
        self,
        policy_id: int,
        impacts: Dict[str, Any]
    ):
        """Store detailed policy impacts"""
        try:
            impact_records = []
            
            # Economic impacts
            if 'economic_impact' in impacts:
                eco = impacts['economic_impact']
                if 'average_annual_growth' in eco:
                    impact_records.append({
                        'category': 'economic',
                        'metric': 'gdp_growth',
                        'baseline': 2.0,
                        'predicted': eco['average_annual_growth'],
                        'impact_pct': eco['average_annual_growth'] - 2.0
                    })
            
            # Environmental impacts
            if 'environmental_impact' in impacts:
                env = impacts['environmental_impact']
                if 'total_emissions_saved' in env:
                    impact_records.append({
                        'category': 'environmental',
                        'metric': 'carbon_emissions',
                        'baseline': 100000,
                        'predicted': 100000 - env['total_emissions_saved'],
                        'impact_pct': (env['total_emissions_saved'] / 100000) * 100
                    })
            
            # Store impacts
            for record in impact_records:
                query = """
                INSERT INTO policy_impacts (
                    policy_id, impact_category, impact_metric,
                    baseline_value, predicted_value, impact_percentage,
                    confidence
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """
                
                await self.db_pool.execute(
                    query,
                    policy_id,
                    record['category'],
                    record['metric'],
                    record['baseline'],
                    record['predicted'],
                    record['impact_pct'],
                    0.70
                )
            
        except Exception as e:
            logger.error(f"Error storing policy impacts: {e}")


# ============================================================================
# INITIALIZATION
# ============================================================================

_engine_instance: Optional[StrategicSimulationEngine] = None


async def initialize_strategic_simulation_engine(db_pool: asyncpg.Pool) -> StrategicSimulationEngine:
    """Initialize the Strategic Simulation Engine"""
    global _engine_instance
    
    if _engine_instance is None:
        _engine_instance = StrategicSimulationEngine(db_pool)
        logger.info("Strategic Simulation Engine initialized")
    
    return _engine_instance


def get_strategic_simulation_engine() -> Optional[StrategicSimulationEngine]:
    """Get the initialized engine instance"""
    return _engine_instance
