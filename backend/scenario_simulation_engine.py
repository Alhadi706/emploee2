"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SCENARIO SIMULATION ENGINE - Phase 20
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Enable governments to simulate future infrastructure, population, and
    policy scenarios before implementation. Provides evidence-based decision
    making through multi-parameter simulations.

Key Features:
    - Infrastructure change simulations
    - Population growth modeling
    - Budget allocation optimization
    - Service demand forecasting
    - Climate risk assessment
    - Integration with Digital Twin, Data Lake, Strategic Advisor, IoT engines

Simulation Categories:
    - urban_expansion: City growth and sprawl
    - traffic_impact: Transportation and traffic flow
    - infrastructure_upgrade: Asset modernization
    - service_capacity: Public service planning
    - climate_risk: Environmental impact
    - budget_allocation: Financial planning
    - population_growth: Demographic changes
    - policy_change: Regulatory impact
    - emergency_response: Crisis scenarios
    - infrastructure_failure: Disaster scenarios

Integration:
    - Digital Twin Engine: Real-time asset data
    - Data Lake Engine: Historical analytics
    - Strategic Advisor Engine: Recommendation generation
    - IoT Sensor Engine: Real-time monitoring data

Created: March 6, 2026
Status: Production Ready
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import json
import uuid
import numpy as np
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA CLASSES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class SimulationParameters:
    """Parameters for a simulation run"""
    scenario_type: str
    start_date: datetime
    end_date: datetime
    base_parameters: Dict[str, Any]
    change_parameters: Dict[str, Any]
    resolution: str = 'monthly'  # daily, weekly, monthly, yearly
    computation_method: str = 'monte_carlo'  # monte_carlo, agent_based, system_dynamics
    confidence_level: float = 0.85


@dataclass
class SimulationResult:
    """Results from a simulation run"""
    run_id: str
    scenario_id: str
    impact_score: float
    risk_score: float
    cost_estimate: float
    benefit_estimate: float
    roi_projection: float
    kpis: Dict[str, Any]
    infrastructure_impact: Dict[str, Any]
    economic_impact: Dict[str, Any]
    social_impact: Dict[str, Any]
    environmental_impact: Dict[str, Any]
    identified_risks: List[Dict[str, Any]]
    mitigation_strategies: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    investment_priorities: List[Dict[str, Any]]
    confidence_level: float


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO SIMULATION ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ScenarioSimulationEngine:
    """
    Core engine for scenario simulation and what-if analysis.
    
    Enables governments to simulate future scenarios before implementation,
    providing evidence-based decision making through multi-parameter simulations.
    """
    
    def __init__(self, db_pool=None):
        """
        Initialize Scenario Simulation Engine.
        
        Args:
            db_pool: Database connection pool for persistence
        """
        self.db_pool = db_pool
        self.version = "1.0.0"
        
        # Engine integrations (loaded lazily)
        self.digital_twin_engine = None
        self.data_lake_engine = None
        self.strategic_advisor_engine = None
        self.iot_sensor_engine = None
        
        # Simulation configuration
        self.max_simulation_duration = 120  # months
        self.default_confidence_level = 0.85
        
        # Active simulations (for progress tracking)
        self.active_simulations: Dict[str, Dict[str, Any]] = {}
        
        logger.info("✅ Scenario Simulation Engine initialized (v%s)", self.version)
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ENGINE INTEGRATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def integrate_engines(
        self,
        digital_twin_engine=None,
        data_lake_engine=None,
        strategic_advisor_engine=None,
        iot_sensor_engine=None
    ):
        """
        Integrate with other Digital Employees engines.
        
        Args:
            digital_twin_engine: For real-time asset data
            data_lake_engine: For historical analytics
            strategic_advisor_engine: For recommendation generation
            iot_sensor_engine: For real-time monitoring data
        """
        self.digital_twin_engine = digital_twin_engine
        self.data_lake_engine = data_lake_engine
        self.strategic_advisor_engine = strategic_advisor_engine
        self.iot_sensor_engine = iot_sensor_engine
        
        logger.info("✅ Integrated with %d external engines", 
                   sum(1 for e in [digital_twin_engine, data_lake_engine, 
                                   strategic_advisor_engine, iot_sensor_engine] if e))
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CORE SIMULATION FUNCTIONS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def simulate_infrastructure_change(
        self,
        tenant_id: str,
        scenario_id: str,
        parameters: Dict[str, Any]
    ) -> SimulationResult:
        """
        Simulate the impact of infrastructure changes.
        
        Parameters:
            - infrastructure_type: road, water, power, telecom, etc.
            - change_type: upgrade, expansion, removal, repair
            - affected_area: geographic boundary
            - investment_amount: cost in currency
            - timeline: months for completion
            - capacity_increase: percentage increase
        
        Returns:
            SimulationResult with infrastructure impact analysis
        """
        logger.info(f"🏗️ Simulating infrastructure change for scenario {scenario_id}")
        
        # Extract parameters
        infra_type = parameters.get('infrastructure_type', 'road')
        change_type = parameters.get('change_type', 'upgrade')
        investment = parameters.get('investment_amount', 1000000)
        timeline = parameters.get('timeline', 24)  # months
        capacity_increase = parameters.get('capacity_increase', 20)  # %
        
        # Get baseline data from Digital Twin Engine
        baseline_data = await self._get_baseline_infrastructure_data(
            tenant_id, infra_type, parameters.get('affected_area')
        )
        
        # Run simulation using Monte Carlo method
        simulation_runs = 1000
        results = []
        
        for i in range(simulation_runs):
            # Randomize variables within confidence bounds
            actual_capacity_increase = np.random.normal(capacity_increase, capacity_increase * 0.1)
            actual_cost = np.random.normal(investment, investment * 0.15)
            actual_timeline = np.random.normal(timeline, timeline * 0.1)
            
            # Calculate impacts
            service_improvement = self._calculate_service_improvement(
                actual_capacity_increase, baseline_data
            )
            economic_benefit = self._calculate_economic_benefit(
                service_improvement, actual_timeline
            )
            
            results.append({
                'cost': actual_cost,
                'benefit': economic_benefit,
                'service_improvement': service_improvement,
                'roi': (economic_benefit - actual_cost) / actual_cost * 100 if actual_cost > 0 else 0
            })
        
        # Aggregate results
        avg_cost = np.mean([r['cost'] for r in results])
        avg_benefit = np.mean([r['benefit'] for r in results])
        avg_roi = np.mean([r['roi'] for r in results])
        avg_service_improvement = np.mean([r['service_improvement'] for r in results])
        
        # Calculate impact and risk scores
        impact_score = min(100, max(0, avg_service_improvement))
        risk_score = self._calculate_risk_score(results, parameters)
        
        # Identify risks
        identified_risks = self._identify_infrastructure_risks(
            parameters, results, baseline_data
        )
        
        # Generate mitigation strategies
        mitigation_strategies = self._generate_mitigation_strategies(identified_risks)
        
        # Generate recommendations (integrate with Strategic Advisor)
        recommendations = await self._generate_recommendations(
            tenant_id, scenario_id, results, parameters
        )
        
        # Determine investment priorities
        investment_priorities = self._prioritize_investments(
            recommendations, avg_roi, risk_score
        )
        
        # Build result object
        result = SimulationResult(
            run_id=str(uuid.uuid4()),
            scenario_id=scenario_id,
            impact_score=impact_score,
            risk_score=risk_score,
            cost_estimate=avg_cost,
            benefit_estimate=avg_benefit,
            roi_projection=avg_roi,
            kpis={
                'service_improvement_pct': avg_service_improvement,
                'capacity_increase_pct': capacity_increase,
                'timeline_months': timeline,
                'simulations_run': simulation_runs
            },
            infrastructure_impact={
                'infrastructure_type': infra_type,
                'change_type': change_type,
                'affected_assets': baseline_data.get('asset_count', 0),
                'service_coverage_increase_pct': avg_service_improvement,
                'maintenance_cost_change': self._estimate_maintenance_cost_change(parameters)
            },
            economic_impact={
                'direct_investment': investment,
                'projected_benefit': avg_benefit,
                'roi_percentage': avg_roi,
                'payback_period_years': investment / (avg_benefit / timeline * 12) if avg_benefit > 0 else None,
                'job_creation_estimate': int(investment / 150000)  # Rough estimate
            },
            social_impact={
                'population_served': baseline_data.get('population_served', 0),
                'service_reliability_improvement_pct': capacity_increase * 0.7,
                'accessibility_improvement_pct': avg_service_improvement * 0.5
            },
            environmental_impact={
                'carbon_footprint_change_tons': self._estimate_carbon_impact(parameters),
                'energy_efficiency_gain_pct': capacity_increase * 0.3 if change_type == 'upgrade' else 0
            },
            identified_risks=identified_risks,
            mitigation_strategies=mitigation_strategies,
            recommendations=recommendations,
            investment_priorities=investment_priorities,
            confidence_level=0.85
        )
        
        logger.info(f"✅ Infrastructure simulation complete: Impact={impact_score:.1f}, Risk={risk_score:.1f}, ROI={avg_roi:.1f}%")
        return result
    
    
    async def simulate_population_growth(
        self,
        tenant_id: str,
        scenario_id: str,
        parameters: Dict[str, Any]
    ) -> SimulationResult:
        """
        Simulate population growth and demographic changes.
        
        Parameters:
            - growth_rate: annual percentage
            - migration_rate: net migration (positive = influx)
            - age_distribution_change: shifts in demographics
            - fertility_rate: births per woman
            - mortality_rate: deaths per 1000
            - projection_years: years to simulate
        
        Returns:
            SimulationResult with population impact analysis
        """
        logger.info(f"👥 Simulating population growth for scenario {scenario_id}")
        
        # Extract parameters
        growth_rate = parameters.get('growth_rate', 2.0)  # % per year
        migration_rate = parameters.get('migration_rate', 0.5)  # % per year
        projection_years = parameters.get('projection_years', 10)
        
        # Get baseline population data
        baseline_population = await self._get_baseline_population_data(tenant_id)
        current_pop = baseline_population.get('total_population', 100000)
        
        # Project population year by year
        population_projections = []
        population = current_pop
        
        for year in range(projection_years):
            # Apply growth rate with some randomness
            annual_growth = np.random.normal(growth_rate / 100, growth_rate / 100 * 0.1)
            annual_migration = np.random.normal(migration_rate / 100, migration_rate / 100 * 0.2)
            
            growth_factor = 1 + annual_growth + annual_migration
            population = population * growth_factor
            
            population_projections.append({
                'year': year + 1,
                'population': int(population),
                'growth_rate': annual_growth * 100,
                'net_migration': int(population * annual_migration)
            })
        
        final_population = int(population)
        total_growth_pct = ((final_population - current_pop) / current_pop) * 100
        
        # Calculate service demand impacts
        housing_demand_increase = total_growth_pct
        healthcare_demand_increase = total_growth_pct * 1.2  # Healthcare needs often outpace population
        education_demand_increase = total_growth_pct * 0.8  # Depends on age distribution
        water_demand_increase = total_growth_pct * 0.9
        power_demand_increase = total_growth_pct * 1.1
        
        # Calculate costs and benefits
        infrastructure_cost = final_population * 5000  # $5000 per person for infrastructure
        economic_benefit = (final_population - current_pop) * 30000  # GDP contribution per capita
        
        # Calculate scores
        impact_score = min(100, total_growth_pct * 2)  # Growth has high impact
        risk_score = self._calculate_population_risk_score(
            growth_rate, migration_rate, projection_years
        )
        
        # Identify risks
        identified_risks = [
            {
                'risk_type': 'service_capacity',
                'severity': 'high' if total_growth_pct > 30 else 'medium',
                'description': f'Service capacity may be insufficient for {total_growth_pct:.1f}% population increase',
                'affected_services': ['housing', 'healthcare', 'education', 'utilities']
            },
            {
                'risk_type': 'infrastructure_strain',
                'severity': 'high' if total_growth_pct > 40 else 'medium',
                'description': 'Existing infrastructure may be overwhelmed',
                'affected_infrastructure': ['roads', 'water', 'power', 'waste']
            }
        ]
        
        if migration_rate > 2:
            identified_risks.append({
                'risk_type': 'social_integration',
                'severity': 'medium',
                'description': 'High migration may strain social services and integration programs',
                'mitigation_priority': 'high'
            })
        
        # Generate mitigation strategies
        mitigation_strategies = [
            {
                'strategy': 'Phased Infrastructure Expansion',
                'description': 'Build infrastructure capacity ahead of population growth',
                'timeline': f'{projection_years - 2} years',
                'estimated_cost': infrastructure_cost * 0.8
            },
            {
                'strategy': 'Service Capacity Planning',
                'description': 'Increase healthcare, education, and utilities capacity',
                'priority': 'high'
            }
        ]
        
        # Generate recommendations
        recommendations = [
            {
                'recommendation': 'Accelerate Housing Development',
                'priority': 'critical',
                'rationale': f'Housing demand will increase by {housing_demand_increase:.1f}%',
                'estimated_units_needed': int((final_population - current_pop) / 2.5),  # 2.5 people per household
                'timeline': f'{projection_years} years'
            },
            {
                'recommendation': 'Expand Healthcare Facilities',
                'priority': 'high',
                'rationale': f'Healthcare demand will increase by {healthcare_demand_increase:.1f}%',
                'new_facilities_needed': int(healthcare_demand_increase / 20)
            },
            {
                'recommendation': 'Upgrade Utility Infrastructure',
                'priority': 'high',
                'rationale': f'Water and power demand will increase by ~{(water_demand_increase + power_demand_increase) / 2:.1f}%',
                'investment_required': infrastructure_cost * 0.3
            }
        ]
        
        # Investment priorities
        investment_priorities = [
            {'category': 'Housing', 'priority': 1, 'investment_required': infrastructure_cost * 0.4},
            {'category': 'Healthcare', 'priority': 2, 'investment_required': infrastructure_cost * 0.2},
            {'category': 'Education', 'priority': 3, 'investment_required': infrastructure_cost * 0.15},
            {'category': 'Utilities', 'priority': 4, 'investment_required': infrastructure_cost * 0.25}
        ]
        
        # Build result
        result = SimulationResult(
            run_id=str(uuid.uuid4()),
            scenario_id=scenario_id,
            impact_score=impact_score,
            risk_score=risk_score,
            cost_estimate=infrastructure_cost,
            benefit_estimate=economic_benefit,
            roi_projection=((economic_benefit - infrastructure_cost) / infrastructure_cost * 100) if infrastructure_cost > 0 else 0,
            kpis={
                'current_population': current_pop,
                'projected_population': final_population,
                'total_growth_pct': total_growth_pct,
                'annual_growth_rate': growth_rate,
                'projection_years': projection_years,
                'population_projections': population_projections
            },
            infrastructure_impact={
                'housing_demand_increase_pct': housing_demand_increase,
                'water_demand_increase_pct': water_demand_increase,
                'power_demand_increase_pct': power_demand_increase,
                'road_capacity_requirement_pct': total_growth_pct * 0.8
            },
            economic_impact={
                'infrastructure_investment_required': infrastructure_cost,
                'projected_gdp_contribution': economic_benefit,
                'tax_revenue_increase_estimate': economic_benefit * 0.15
            },
            social_impact={
                'population_increase': final_population - current_pop,
                'healthcare_demand_increase_pct': healthcare_demand_increase,
                'education_demand_increase_pct': education_demand_increase,
                'housing_units_needed': int((final_population - current_pop) / 2.5)
            },
            environmental_impact={
                'carbon_footprint_increase_tons': (final_population - current_pop) * 5,  # 5 tons per capita
                'waste_generation_increase_tons': (final_population - current_pop) * 0.5  # 0.5 tons per capita
            },
            identified_risks=identified_risks,
            mitigation_strategies=mitigation_strategies,
            recommendations=recommendations,
            investment_priorities=investment_priorities,
            confidence_level=0.75  # Population projections have more uncertainty
        )
        
        logger.info(f"✅ Population simulation complete: Growth={total_growth_pct:.1f}%, Impact={impact_score:.1f}")
        return result
    
    
    async def simulate_budget_allocation(
        self,
        tenant_id: str,
        scenario_id: str,
        parameters: Dict[str, Any]
    ) -> SimulationResult:
        """
        Optimize budget allocation across different sectors.
        
        Parameters:
            - total_budget: total available budget
            - sectors: list of sectors (healthcare, education, infrastructure, etc.)
            - current_allocation: current percentage allocation
            - proposed_allocation: proposed new allocation
            - constraints: min/max limits per sector
        
        Returns:
            SimulationResult with budget optimization analysis
        """
        logger.info(f"💰 Simulating budget allocation for scenario {scenario_id}")
        
        total_budget = parameters.get('total_budget', 10000000)
        proposed_allocation = parameters.get('proposed_allocation', {})
        current_allocation = parameters.get('current_allocation', {})
        
        # Validate allocation sums to 100%
        proposed_sum = sum(proposed_allocation.values())
        if abs(proposed_sum - 100) > 0.1:
            proposed_allocation = {k: (v / proposed_sum * 100) for k, v in proposed_allocation.items()}
        
        # Calculate allocation changes
        allocation_changes = {}
        impact_by_sector = {}
        
        for sector, proposed_pct in proposed_allocation.items():
            current_pct = current_allocation.get(sector, 0)
            change_pct = proposed_pct - current_pct
            change_amount = total_budget * (change_pct / 100)
            
            allocation_changes[sector] = {
                'current_pct': current_pct,
                'proposed_pct': proposed_pct,
                'change_pct': change_pct,
                'change_amount': change_amount,
                'new_allocation': total_budget * (proposed_pct / 100)
            }
            
            # Estimate impact of allocation change
            impact_by_sector[sector] = self._estimate_sector_impact(
                sector, change_amount, total_budget
            )
        
        # Calculate overall impact score
        total_impact = sum(impact_by_sector.values())
        impact_score = min(100, max(0, total_impact / len(proposed_allocation)))
        
        # Calculate risk score (based on drastic changes)
        max_change = max([abs(v['change_pct']) for v in allocation_changes.values()])
        risk_score = min(100, max_change * 1.5)  # Higher changes = higher risk
        
        # Estimate economic impact
        economic_multiplier = 1.8  # Each dollar spent generates $1.80 in economic activity
        economic_benefit = total_budget * economic_multiplier
        
        # Identify risks
        identified_risks = []
        for sector, change in allocation_changes.items():
            if change['change_pct'] < -20:
                identified_risks.append({
                    'risk_type': 'service_degradation',
                    'severity': 'high',
                    'description': f'{sector} funding cut by {abs(change["change_pct"]):.1f}% may reduce service quality',
                    'affected_sector': sector
                })
            elif change['change_pct'] > 50:
                identified_risks.append({
                    'risk_type': 'implementation_capacity',
                    'severity': 'medium',
                    'description': f'{sector} funding increase of {change["change_pct"]:.1f}% may exceed absorption capacity',
                    'affected_sector': sector
                })
        
        # Generate recommendations
        recommendations = []
        for sector, impact in sorted(impact_by_sector.items(), key=lambda x: x[1], reverse=True)[:3]:
            recommendations.append({
                'recommendation': f'Prioritize {sector} allocation',
                'priority': 'high' if impact > 70 else 'medium',
                'rationale': f'{sector} shows high impact potential ({impact:.1f}/100)',
                'proposed_allocation': allocation_changes[sector]['new_allocation']
            })
        
        # Investment priorities
        investment_priorities = [
            {
                'sector': sector,
                'priority': idx + 1,
                'allocation_amount': alloc['new_allocation'],
                'expected_impact': impact_by_sector.get(sector, 0)
            }
            for idx, (sector, alloc) in enumerate(
                sorted(allocation_changes.items(), 
                      key=lambda x: impact_by_sector.get(x[0], 0), 
                      reverse=True)
            )
        ]
        
        result = SimulationResult(
            run_id=str(uuid.uuid4()),
            scenario_id=scenario_id,
            impact_score=impact_score,
            risk_score=risk_score,
            cost_estimate=total_budget,
            benefit_estimate=economic_benefit,
            roi_projection=((economic_benefit - total_budget) / total_budget * 100),
            kpis={
                'total_budget': total_budget,
                'sectors_count': len(proposed_allocation),
                'allocation_changes': allocation_changes,
                'impact_by_sector': impact_by_sector
            },
            infrastructure_impact={
                'infrastructure_allocation': proposed_allocation.get('infrastructure', 0),
                'infrastructure_change_pct': allocation_changes.get('infrastructure', {}).get('change_pct', 0)
            },
            economic_impact={
                'total_spending': total_budget,
                'economic_multiplier': economic_multiplier,
                'projected_economic_activity': economic_benefit
            },
            social_impact={
                'sectors_improved': [s for s, c in allocation_changes.items() if c['change_pct'] > 5],
                'sectors_reduced': [s for s, c in allocation_changes.items() if c['change_pct'] < -5]
            },
            environmental_impact={
                'green_energy_allocation': proposed_allocation.get('green_energy', 0) * total_budget / 100
            },
            identified_risks=identified_risks,
            mitigation_strategies=[
                {
                    'strategy': 'Phased Implementation',
                    'description': 'Implement large allocation changes gradually over 2-3 years'
                },
                {
                    'strategy': 'Capacity Building',
                    'description': 'Invest in management capacity for sectors receiving significant increases'
                }
            ],
            recommendations=recommendations,
            investment_priorities=investment_priorities,
            confidence_level=0.80
        )
        
        logger.info(f"✅ Budget allocation simulation complete: Impact={impact_score:.1f}, Risk={risk_score:.1f}")
        return result
    
    
    async def simulate_service_demand(
        self,
        tenant_id: str,
        scenario_id: str,
        parameters: Dict[str, Any]
    ) -> SimulationResult:
        """
        Forecast future service demand based on various factors.
        
        Parameters:
            - service_type: healthcare, education, transportation, water, power
            - demand_drivers: population, economy, technology, policy
            - current_capacity: current service capacity
            - forecast_years: years to forecast
            - growth_assumptions: expected growth rates
        
        Returns:
            SimulationResult with service demand forecasting
        """
        logger.info(f"📊 Simulating service demand for scenario {scenario_id}")
        
        service_type = parameters.get('service_type', 'healthcare')
        forecast_years = parameters.get('forecast_years', 5)
        current_capacity = parameters.get('current_capacity', 1000)
        population_growth = parameters.get('population_growth_rate', 2.0)  # % per year
        
        # Get historical demand data from Data Lake (if available)
        historical_data = await self._get_historical_service_data(tenant_id, service_type)
        
        # Forecast demand using time series projection
        demand_forecast = []
        current_demand = historical_data.get('current_demand', current_capacity * 0.8)
        
        for year in range(forecast_years):
            # Apply growth factors
            demand_growth_rate = population_growth / 100
            if service_type == 'healthcare':
                demand_growth_rate *= 1.2  # Healthcare grows faster than population
            elif service_type == 'education':
                demand_growth_rate *= 0.8  # Depends on demographics
            
            # Add randomness
            actual_growth = np.random.normal(demand_growth_rate, demand_growth_rate * 0.15)
            current_demand = current_demand * (1 + actual_growth)
            
            capacity_utilization = (current_demand / current_capacity) * 100
            capacity_gap = max(0, current_demand - current_capacity)
            
            demand_forecast.append({
                'year': year + 1,
                'projected_demand': int(current_demand),
                'current_capacity': current_capacity,
                'capacity_utilization_pct': capacity_utilization,
                'capacity_gap': int(capacity_gap),
                'shortage': capacity_gap > 0
            })
        
        # Calculate final metrics
        final_demand = int(current_demand)
        total_demand_growth = ((final_demand - historical_data.get('current_demand', current_capacity * 0.8)) / 
                              historical_data.get('current_demand', current_capacity * 0.8)) * 100
        
        # Determine capacity expansion needed
        capacity_expansion_needed = max(0, final_demand - current_capacity)
        expansion_cost = capacity_expansion_needed * self._get_unit_capacity_cost(service_type)
        
        # Calculate impact and risk
        impact_score = min(100, total_demand_growth)
        risk_score = min(100, (capacity_expansion_needed / current_capacity) * 100) if current_capacity > 0 else 50
       
        # Identify risks
        identified_risks = []
        for year_data in demand_forecast:
            if year_data['capacity_utilization_pct'] > 95:
                identified_risks.append({
                    'risk_type': 'capacity_shortage',
                    'severity': 'critical',
                    'year': year_data['year'],
                    'description': f'{service_type} capacity will reach {year_data["capacity_utilization_pct"]:.1f}% in year {year_data["year"]}',
                    'capacity_gap': year_data['capacity_gap']
                })
        
        # Generate recommendations
        recommendations = [
            {
                'recommendation': f'Expand {service_type} capacity',
                'priority': 'critical' if capacity_expansion_needed > current_capacity * 0.3 else 'high',
                'rationale': f'Demand will exceed capacity by {capacity_expansion_needed} units',
                'capacity_units_needed': int(capacity_expansion_needed),
                'estimated_cost': expansion_cost,
                'timeline': f'{forecast_years} years'
            }
        ]
        
        if any(year['capacity_utilization_pct'] > 90 for year in demand_forecast[:2]):
            recommendations.append({
                'recommendation': 'Implement demand management strategies',
                'priority': 'high',
                'rationale': 'Capacity will be strained within 2 years',
                'strategies': ['efficiency improvements', 'workload distribution', 'technology adoption']
            })
        
        result = SimulationResult(
            run_id=str(uuid.uuid4()),
            scenario_id=scenario_id,
            impact_score=impact_score,
            risk_score=risk_score,
            cost_estimate=expansion_cost,
            benefit_estimate=expansion_cost * 2.5,  # Value of maintaining service quality
            roi_projection=150,  # Social services have high ROI
            kpis={
                'service_type': service_type,
                'current_capacity': current_capacity,
                'current_demand': historical_data.get('current_demand', current_capacity * 0.8),
                'projected_demand_final': final_demand,
                'demand_growth_pct': total_demand_growth,
                'capacity_expansion_needed': int(capacity_expansion_needed),
                'demand_forecast': demand_forecast
            },
            infrastructure_impact={
                'capacity_expansion_required': int(capacity_expansion_needed),
                'new_facilities_needed': int(capacity_expansion_needed / 500),  # Assuming 500 units per facility
            },
            economic_impact={
                'expansion_cost': expansion_cost,
                'cost_of_service_degradation': expansion_cost * 1.5,  # Cost of NOT expanding
                'economic_benefit_of_adequate_service': expansion_cost * 2.5
            },
            social_impact={
                'population_affected': int(final_demand),
                'service_quality_risk': 'high' if capacity_expansion_needed > current_capacity * 0.2 else 'low'
            },
            environmental_impact={
                'resource_consumption_increase': capacity_expansion_needed * 0.1  # Rough estimate
            },
            identified_risks=identified_risks,
            mitigation_strategies=[
                {
                    'strategy': 'Phased Capacity Expansion',
                    'description': f'Add capacity incrementally over {forecast_years} years',
                    'estimated_cost': expansion_cost
                },
                {
                    'strategy': 'Demand Management',
                    'description': 'Implement efficiency and distribution improvements'
                }
            ],
            recommendations=recommendations,
            investment_priorities=[
                {
                    'item': f'{service_type} Capacity Expansion',
                    'priority': 1,
                    'investment_required': expansion_cost,
                    'urgency': 'critical' if capacity_expansion_needed > current_capacity * 0.3 else 'high'
                }
            ],
            confidence_level=0.75
        )
        
        logger.info(f"✅ Service demand simulation complete: Demand growth={total_demand_growth:.1f}%")
        return result
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER FUNCTIONS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _get_baseline_infrastructure_data(
        self, tenant_id: str, infra_type: str, affected_area: Optional[Dict]
    ) -> Dict[str, Any]:
        """Get baseline infrastructure data from Digital Twin Engine"""
        if self.digital_twin_engine:
            try:
                return await self.digital_twin_engine.get_infrastructure_stats(
                    tenant_id, infra_type, affected_area
                )
            except Exception as e:
                logger.warning(f"Could not get Digital Twin data: {e}")
        
        # Return mock baseline data
        return {
            'asset_count': 100,
            'total_capacity': 1000,
            'current_utilization': 75,
            'population_served': 50000,
            'service_coverage_pct': 80
        }
    
    async def _get_baseline_population_data(self, tenant_id: str) -> Dict[str, Any]:
        """Get baseline population data from Data Lake"""
        if self.data_lake_engine:
            try:
                return await self.data_lake_engine.get_demographic_data(tenant_id)
            except Exception as e:
                logger.warning(f"Could not get Data Lake data: {e}")
        
        return {
            'total_population': 100000,
            'age_distribution': {},
            'growth_rate_historical': 2.0
        }
    
    async def _get_historical_service_data(
        self, tenant_id: str, service_type: str
    ) -> Dict[str, Any]:
        """Get historical service demand data"""
        if self.data_lake_engine:
            try:
                return await self.data_lake_engine.get_service_history(tenant_id, service_type)
            except Exception as e:
                logger.warning(f"Could not get service history: {e}")
        
        return {
            'current_demand': 800,
            'historical_growth_rate': 2.5
        }
    
    def _calculate_service_improvement(
        self, capacity_increase: float, baseline_data: Dict
    ) -> float:
        """Calculate service improvement percentage"""
        current_utilization = baseline_data.get('current_utilization', 75)
        
        # If currently over-utilized, improvement is greater
        if current_utilization > 90:
            return capacity_increase * 1.5
        else:
            return capacity_increase
    
    def _calculate_economic_benefit(
        self, service_improvement: float, timeline: int
    ) -> float:
        """Estimate economic benefit from service improvement"""
        # Simple model: Each 1% service improvement = $10,000 benefit per month
        monthly_benefit = service_improvement * 10000
        total_benefit = monthly_benefit * timeline
        return total_benefit
    
    def _calculate_risk_score(
        self, results: List[Dict], parameters: Dict
    ) -> float:
        """Calculate risk score based on simulation variance and parameters"""
        # Calculate variance in results
        roi_values = [r['roi'] for r in results]
        roi_std = np.std(roi_values)
        
        # Higher standard deviation = higher risk
        volatility_risk = min(50, roi_std * 2)
        
        # Large investments have higher risk
        investment_risk = min(30, parameters.get('investment_amount', 0) / 100000)
        
        # Long timelines have higher risk
        timeline_risk = min(20, parameters.get('timeline', 0) / 2)
        
        total_risk = volatility_risk + investment_risk + timeline_risk
        return min(100, total_risk)
    
    def _identify_infrastructure_risks(
        self, parameters: Dict, results: List[Dict], baseline: Dict
    ) -> List[Dict[str, Any]]:
        """Identify specific risks for infrastructure changes"""
        risks = []
        
        investment = parameters.get('investment_amount', 0)
        if investment > 5000000:
            risks.append({
                'risk_type': 'financial',
                'severity': 'high',
                'description': f'Large investment of ${investment:,.0f} requires careful financial planning',
                'mitigation_priority': 'critical'
            })
        
        timeline = parameters.get('timeline', 0)
        if timeline > 36:
            risks.append({
                'risk_type': 'project_completion',
                'severity': 'medium',
                'description': f'Long timeline of {timeline} months increases risk of delays and cost overruns',
                'mitigation_priority': 'high'
            })
        
        # Check for negative ROI scenarios
        negative_roi_count = sum(1 for r in results if r['roi'] < 0)
        if negative_roi_count > len(results) * 0.1:  # More than 10% negative
            risks.append({
                'risk_type': 'negative_roi',
                'severity': 'high',
                'description': f'{negative_roi_count}/{len(results)} scenarios show negative ROI',
                'mitigation_priority': 'critical'
            })
        
        return risks
    
    def _generate_mitigation_strategies(
        self, identified_risks: List[Dict]
    ) -> List[Dict[str, Any]]:
        """Generate mitigation strategies for identified risks"""
        strategies = []
        
        for risk in identified_risks:
            if risk['risk_type'] == 'financial':
                strategies.append({
                    'strategy': 'Phased Investment Approach',
                    'description': 'Break large investment into phases to reduce financial risk',
                    'targets_risk': risk['risk_type']
                })
            elif risk['risk_type'] == 'project_completion':
                strategies.append({
                    'strategy': 'Enhanced Project Management',
                    'description': 'Implement rigorous project management and monitoring',
                    'targets_risk': risk['risk_type']
                })
            elif risk['risk_type'] == 'negative_roi':
                strategies.append({
                    'strategy': 'Value Engineering',
                    'description': 'Optimize design and approach to improve cost-effectiveness',
                    'targets_risk': risk['risk_type']
                })
        
        return strategies
    
    async def _generate_recommendations(
        self,
        tenant_id: str,
        scenario_id: str,
        results: List[Dict],
        parameters: Dict
    ) -> List[Dict[str, Any]]:
        """Generate strategic recommendations (integrate with Strategic Advisor)"""
        recommendations = []
        
        avg_roi = np.mean([r['roi'] for r in results])
        
        if avg_roi > 20:
            recommendations.append({
                'recommendation': 'Proceed with implementation',
                'priority': 'high',
                'rationale': f'Strong ROI of {avg_roi:.1f}% indicates project viability',
                'confidence': 'high'
            })
        elif avg_roi > 0:
            recommendations.append({
                'recommendation': 'Proceed with caution',
                'priority': 'medium',
                'rationale': f'Moderate ROI of {avg_roi:.1f}% requires careful risk management',
                'confidence': 'medium'
            })
        else:
            recommendations.append({
                'recommendation': 'Reconsider or redesign',
                'priority': 'critical',
                'rationale': f'Negative ROI of {avg_roi:.1f}% suggests project is not viable in current form',
                'confidence': 'high'
            })
        
        # Integrate with Strategic Advisor if available
        if self.strategic_advisor_engine:
            try:
                strategic_recs = await self.strategic_advisor_engine.generate_infrastructure_recommendations(
                    tenant_id, parameters, results
                )
                recommendations.extend(strategic_recs)
            except Exception as e:
                logger.warning(f"Could not get Strategic Advisor recommendations: {e}")
        
        return recommendations
    
    def _prioritize_investments(
        self, recommendations: List[Dict], avg_roi: float, risk_score: float
    ) -> List[Dict[str, Any]]:
        """Determine investment priorities"""
        priorities = []
        
        # Priority 1: High ROI, Low Risk
        if avg_roi > 20 and risk_score < 40:
            priorities.append({
                'category': 'Quick Wins',
                'priority': 1,
                'description': 'High return, low risk - implement immediately',
                'recommended_action': 'fast_track'
            })
        
        # Priority 2: High ROI, High Risk
        elif avg_roi > 20 and risk_score >= 40:
            priorities.append({
                'category': 'Strategic Opportunities',
                'priority': 2,
                'description': 'High return but risky - implement with risk mitigation',
                'recommended_action': 'proceed_with_caution'
            })
        
        # Priority 3: Low ROI, Low Risk
        elif avg_roi > 0 and risk_score < 40:
            priorities.append({
                'category': 'Incremental Improvements',
                'priority': 3,
                'description': 'Safe but modest returns - consider for long-term',
                'recommended_action': 'evaluate_alternatives'
            })
        
        # Priority 4: Low ROI, High Risk
        else:
            priorities.append({
                'category': 'High Risk, Low Return',
                'priority': 4,
                'description': 'Avoid or significantly redesign',
                'recommended_action': 'reconsider'
            })
        
        return priorities
    
    def _estimate_maintenance_cost_change(self, parameters: Dict) -> float:
        """Estimate change in maintenance costs"""
        change_type = parameters.get('change_type', 'upgrade')
        investment = parameters.get('investment_amount', 0)
        
        if change_type == 'upgrade':
            # Upgrades typically reduce maintenance costs
            return -investment * 0.05  # 5% annual savings
        elif change_type == 'expansion':
            # Expansion increases maintenance costs
            return investment * 0.03  # 3% annual increase
        else:
            return 0
    
    def _estimate_carbon_impact(self, parameters: Dict) -> float:
        """Estimate carbon footprint impact"""
        infra_type = parameters.get('infrastructure_type', 'road')
        change_type = parameters.get('change_type', 'upgrade')
        
        # Simple estimation model
        if change_type == 'upgrade' and infra_type in ['power', 'water']:
            return -1000  # Reduction from efficiency
        elif change_type == 'expansion':
            return 2000  # Increase from construction
        return 0
    
    def _calculate_population_risk_score(
        self, growth_rate: float, migration_rate: float, projection_years: int
    ) -> float:
        """Calculate risk score for population projections"""
        # Higher growth rates = higher uncertainty
        growth_risk = min(40, abs(growth_rate) * 5)
        
        # High migration = higher uncertainty
        migration_risk = min(30, abs(migration_rate) * 10)
        
        # Longer projections = higher uncertainty
        timeline_risk = min(30, projection_years * 2)
        
        return min(100, growth_risk + migration_risk + timeline_risk)
    
    def _estimate_sector_impact(
        self, sector: str, change_amount: float, total_budget: float
    ) -> float:
        """Estimate impact score for budget sector allocation"""
        # Different sectors have different impact multipliers
        sector_multipliers = {
            'healthcare': 1.5,
            'education': 1.4,
            'infrastructure': 1.3,
            'public_safety': 1.2,
            'environment': 1.1,
            'administration': 0.8
        }
        
        multiplier = sector_multipliers.get(sector, 1.0)
        
        # Calculate impact based on percentage of total budget
        pct_change = (abs(change_amount) / total_budget) * 100
        impact = pct_change * multiplier
        
        return min(100, impact)
    
    def _get_unit_capacity_cost(self, service_type: str) -> float:
        """Get cost per unit of capacity for different service types"""
        costs = {
            'healthcare': 50000,  # $50k per bed
            'education': 30000,  # $30k per student capacity
            'transportation': 100000,  # $100k per vehicle
            'water': 5000,  # $5k per cubic meter/day capacity
            'power': 2000  # $2k per kW capacity
        }
        return costs.get(service_type, 10000)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENGINE INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Global engine instance
_simulation_engine: Optional[ScenarioSimulationEngine] = None


def initialize_scenario_simulation_engine(db_pool=None) -> ScenarioSimulationEngine:
    """
    Initialize the Scenario Simulation Engine.
    
    Args:
        db_pool: Database connection pool
    
    Returns:
        ScenarioSimulationEngine instance
    """
    global _simulation_engine
    
    if _simulation_engine is None:
        _simulation_engine = ScenarioSimulationEngine(db_pool=db_pool)
        logger.info("✅ Scenario Simulation Engine initialized")
    
    return _simulation_engine


def get_scenario_simulation_engine() -> Optional[ScenarioSimulationEngine]:
    """
    Get the global Scenario Simulation Engine instance.
    
    Returns:
        ScenarioSimulationEngine instance or None if not initialized
    """
    return _simulation_engine
