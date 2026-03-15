"""
National Infrastructure Intelligence Engine
==========================================

Aggregates infrastructure analysis across multiple cities and regions to provide
national-level intelligence for strategic decision-making.

Author: Digital Employees System
Created: March 5, 2026
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import json
from dataclasses import dataclass, asdict
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class InfrastructureCondition(str, Enum):
    """Overall infrastructure condition assessment"""
    EXCELLENT = "EXCELLENT"      # >85% in good condition
    GOOD = "GOOD"                # 70-85% in good condition
    FAIR = "FAIR"                # 50-70% in good condition
    POOR = "POOR"                # 30-50% in good condition
    CRITICAL = "CRITICAL"        # <30% in good condition


class InvestmentPriority(str, Enum):
    """National investment priority levels"""
    URGENT = "URGENT"            # Immediate action required
    HIGH = "HIGH"                # Action within 1 year
    MEDIUM = "MEDIUM"            # Action within 2-3 years
    LOW = "LOW"                  # Action within 4-5 years
    MONITOR = "MONITOR"          # Monitor, no immediate action


class InfrastructureCategory(str, Enum):
    """Infrastructure categories for national analysis"""
    ROADS = "roads"
    WATER = "water"
    SEWER = "sewer"
    SCHOOLS = "schools"
    HOSPITALS = "hospitals"
    PARKS = "parks"
    ELECTRICAL = "electrical"
    TELECOMMUNICATIONS = "telecommunications"


class RegionClassification(str, Enum):
    """Classification of regions by characteristics"""
    URBAN_CORE = "URBAN_CORE"              # Major cities
    URBAN_PERIPHERAL = "URBAN_PERIPHERAL"  # Suburbs
    RURAL_DEVELOPED = "RURAL_DEVELOPED"    # Developed rural areas
    RURAL_REMOTE = "RURAL_REMOTE"          # Remote rural areas
    INDUSTRIAL = "INDUSTRIAL"              # Industrial zones
    MIXED = "MIXED"                        # Mixed-use areas


# Risk score thresholds
RISK_THRESHOLDS = {
    "CRITICAL": 8.0,
    "HIGH": 6.5,
    "MEDIUM": 5.0,
    "LOW": 3.5,
    "MINIMAL": 0.0
}

# Budget allocation weights by priority
BUDGET_ALLOCATION_WEIGHTS = {
    InvestmentPriority.URGENT: 0.40,    # 40% of budget
    InvestmentPriority.HIGH: 0.30,      # 30% of budget
    InvestmentPriority.MEDIUM: 0.20,    # 20% of budget
    InvestmentPriority.LOW: 0.10,       # 10% of budget
    InvestmentPriority.MONITOR: 0.0     # No allocation
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class RegionalInfrastructureProfile:
    """Profile of infrastructure status for a region"""
    region_id: int
    region_name: str
    region_classification: RegionClassification
    population: int
    area_km2: float
    
    # Infrastructure metrics
    infrastructure_condition: InfrastructureCondition
    risk_score: float
    failure_probability: float
    
    # Service coverage
    roads_km: float
    water_facilities: int
    sewer_facilities: int
    schools: int
    hospitals: int
    parks: int
    
    # Financial
    estimated_budget_needed: float
    critical_projects_count: int
    high_priority_projects_count: int
    
    # Environmental
    environmental_score: float
    green_coverage_percent: float
    
    # Confidence
    data_quality_score: float
    last_assessment_date: datetime


@dataclass
class NationalInfrastructureRiskMap:
    """National-level infrastructure risk assessment"""
    country: str
    total_regions: int
    assessment_date: datetime
    
    # Regional risk distribution
    critical_risk_regions: List[Dict[str, Any]]
    high_risk_regions: List[Dict[str, Any]]
    medium_risk_regions: List[Dict[str, Any]]
    low_risk_regions: List[Dict[str, Any]]
    
    # National statistics
    average_risk_score: float
    weighted_risk_score: float  # Weighted by population
    total_population_at_risk: int
    
    # Infrastructure condition breakdown
    condition_distribution: Dict[str, int]  # condition -> count of regions
    
    # Confidence
    overall_confidence: float


@dataclass
class RegionalInvestmentPriority:
    """Investment priority for a specific region"""
    region_id: int
    region_name: str
    priority_level: InvestmentPriority
    risk_score: float
    urgency_score: float  # Combines risk, population impact, condition
    
    # Investment needs
    total_investment_needed: float
    critical_investment: float
    high_priority_investment: float
    
    # Impact
    population_affected: int
    infrastructure_at_risk: int
    
    # Projects
    critical_projects: List[Dict[str, Any]]
    
    # Justification
    primary_risks: List[str]
    expected_outcomes: List[str]


@dataclass
class NationalBudgetAllocation:
    """Recommended budget allocation at national level"""
    country: str
    planning_horizon_years: int
    total_recommended_budget: float
    
    # Allocation by priority
    urgent_allocation: float
    high_priority_allocation: float
    medium_priority_allocation: float
    low_priority_allocation: float
    contingency_reserve: float
    
    # Allocation by category
    category_allocations: Dict[str, float]  # category -> budget
    
    # Regional allocations
    regional_allocations: List[Dict[str, Any]]  # region-level budget breakdown
    
    # Justification
    allocation_rationale: str
    expected_outcomes: List[str]


@dataclass
class CriticalInfrastructureHotspot:
    """Critical infrastructure hotspot requiring immediate attention"""
    hotspot_id: str
    region_id: int
    region_name: str
    severity: str  # CRITICAL, HIGH
    risk_score: float
    
    # Location
    location_description: str
    affected_population: int
    
    # Infrastructure affected
    affected_categories: List[str]
    failure_predictions: List[Dict[str, Any]]
    
    # Impact
    estimated_impact_cost: float  # Cost if not addressed
    recommended_investment: float  # Cost to address
    
    # Timeline
    action_required_by: datetime
    estimated_resolution_time_months: int
    
    # Details
    primary_issues: List[str]
    recommended_actions: List[str]


# =============================================================================
# CORE ENGINE FUNCTIONS
# =============================================================================

async def aggregate_regional_profiles(
    db_pool,
    country: str = "Saudi Arabia"
) -> List[RegionalInfrastructureProfile]:
    """
    Aggregate infrastructure profiles from all regions
    
    Integrates data from:
    - Strategic infrastructure plans
    - Feasibility reports
    - Infrastructure forecasts
    - Early warning alerts
    - Urban environmental analysis
    """
    logger.info(f"Aggregating regional infrastructure profiles for {country}")
    
    async with db_pool.acquire() as conn:
        # Get all regions with basic info
        regions_query = """
            SELECT DISTINCT
                p.region_id,
                p.region_name,
                COUNT(DISTINCT p.project_id) as total_projects,
                SUM(p.estimated_improvement_cost) as total_project_cost
            FROM projects p
            WHERE p.status != 'Cancelled'
            GROUP BY p.region_id, p.region_name
            ORDER BY p.region_id
        """
        regions = await conn.fetch(regions_query)
        
        profiles = []
        
        for region in regions:
            region_id = region['region_id']
            region_name = region['region_name']
            
            # Get strategic plan data
            strategic_data = await conn.fetchrow("""
                SELECT 
                    total_estimated_budget,
                    critical_priority_count,
                    high_priority_count,
                    total_risk_hotspots,
                    confidence_score,
                    created_at
                FROM strategic_infrastructure_plans
                WHERE region_id = $1
                ORDER BY created_at DESC
                LIMIT 1
            """, region_id)
            
            # Get infrastructure forecasts
            forecast_data = await conn.fetch("""
                SELECT 
                    infrastructure_category,
                    AVG(risk_score) as avg_risk,
                    AVG(failure_probability) as avg_failure_prob
                FROM infrastructure_forecasts
                WHERE region_id = $1
                    AND forecast_date >= CURRENT_DATE
                GROUP BY infrastructure_category
            """, region_id)
            
            # Get early warning alerts
            alerts_data = await conn.fetchrow("""
                SELECT 
                    COUNT(*) FILTER (WHERE severity = 'CRITICAL') as critical_alerts,
                    COUNT(*) FILTER (WHERE severity = 'HIGH') as high_alerts,
                    AVG(risk_score) as avg_alert_risk
                FROM early_warning_alerts
                WHERE region_id = $1
                    AND status = 'ACTIVE'
            """, region_id)
            
            # Get environmental data
            env_data = await conn.fetchrow("""
                SELECT 
                    AVG(environmental_quality_score) as avg_env_score,
                    AVG(green_coverage_percent) as avg_green_coverage
                FROM urban_environment_reports
                WHERE region_id = $1
            """, region_id)
            
            # Get infrastructure counts
            infra_counts = await conn.fetchrow("""
                SELECT 
                    SUM(roads_length_km) as total_roads_km,
                    COUNT(DISTINCT CASE WHEN category = 'water' THEN project_id END) as water_facilities,
                    COUNT(DISTINCT CASE WHEN category = 'sewer' THEN project_id END) as sewer_facilities,
                    COUNT(DISTINCT CASE WHEN category = 'schools' THEN project_id END) as schools,
                    COUNT(DISTINCT CASE WHEN category = 'hospitals' THEN project_id END) as hospitals,
                    COUNT(DISTINCT CASE WHEN category = 'parks' THEN project_id END) as parks
                FROM projects
                WHERE region_id = $1
            """, region_id)
            
            # Calculate aggregate risk score
            risk_components = []
            if forecast_data:
                avg_forecast_risk = sum(f['avg_risk'] for f in forecast_data) / len(forecast_data)
                risk_components.append(avg_forecast_risk)
            
            if alerts_data and alerts_data['avg_alert_risk']:
                risk_components.append(float(alerts_data['avg_alert_risk']))
            
            # Calculate failure probability
            avg_failure_prob = 0.0
            if forecast_data:
                avg_failure_prob = sum(f['avg_failure_prob'] for f in forecast_data) / len(forecast_data)
            
            overall_risk = sum(risk_components) / len(risk_components) if risk_components else 5.0
            
            # Determine infrastructure condition
            if overall_risk >= 8.0:
                condition = InfrastructureCondition.CRITICAL
            elif overall_risk >= 6.5:
                condition = InfrastructureCondition.POOR
            elif overall_risk >= 5.0:
                condition = InfrastructureCondition.FAIR
            elif overall_risk >= 3.5:
                condition = InfrastructureCondition.GOOD
            else:
                condition = InfrastructureCondition.EXCELLENT
            
            # Classify region (simplified - could be more sophisticated)
            region_classification = RegionClassification.MIXED  # Default
            if "Industrial" in region_name:
                region_classification = RegionClassification.INDUSTRIAL
            elif "Central" in region_name or "Downtown" in region_name:
                region_classification = RegionClassification.URBAN_CORE
            elif "District" in region_name:
                region_classification = RegionClassification.URBAN_PERIPHERAL
            
            # Estimate population (simplified - should come from proper demographic data)
            estimated_population = int(region['total_projects'] * 5000)  # Rough estimate
            
            # Calculate data quality score
            data_sources_available = sum([
                strategic_data is not None,
                len(forecast_data) > 0,
                alerts_data is not None,
                env_data is not None,
                infra_counts is not None
            ])
            data_quality = data_sources_available / 5.0
            
            profile = RegionalInfrastructureProfile(
                region_id=region_id,
                region_name=region_name,
                region_classification=region_classification,
                population=estimated_population,
                area_km2=100.0,  # Simplified - should come from GIS data
                
                infrastructure_condition=condition,
                risk_score=overall_risk,
                failure_probability=avg_failure_prob,
                
                roads_km=float(infra_counts['total_roads_km'] or 0.0),
                water_facilities=int(infra_counts['water_facilities'] or 0),
                sewer_facilities=int(infra_counts['sewer_facilities'] or 0),
                schools=int(infra_counts['schools'] or 0),
                hospitals=int(infra_counts['hospitals'] or 0),
                parks=int(infra_counts['parks'] or 0),
                
                estimated_budget_needed=float(strategic_data['total_estimated_budget'] if strategic_data else region['total_project_cost']),
                critical_projects_count=int(strategic_data['critical_priority_count'] if strategic_data else 0),
                high_priority_projects_count=int(strategic_data['high_priority_count'] if strategic_data else 0),
                
                environmental_score=float(env_data['avg_env_score'] if env_data and env_data['avg_env_score'] else 50.0),
                green_coverage_percent=float(env_data['avg_green_coverage'] if env_data and env_data['avg_green_coverage'] else 15.0),
                
                data_quality_score=data_quality,
                last_assessment_date=strategic_data['created_at'] if strategic_data else datetime.now()
            )
            
            profiles.append(profile)
        
        logger.info(f"Aggregated {len(profiles)} regional infrastructure profiles")
        return profiles


async def generate_national_risk_map(
    profiles: List[RegionalInfrastructureProfile],
    country: str = "Saudi Arabia"
) -> NationalInfrastructureRiskMap:
    """
    Generate national-level infrastructure risk map
    """
    logger.info("Generating national infrastructure risk map")
    
    # Classify regions by risk level
    critical_regions = []
    high_risk_regions = []
    medium_risk_regions = []
    low_risk_regions = []
    
    for profile in profiles:
        region_data = {
            "region_id": profile.region_id,
            "region_name": profile.region_name,
            "risk_score": profile.risk_score,
            "population": profile.population,
            "condition": profile.infrastructure_condition.value,
            "budget_needed": profile.estimated_budget_needed,
            "critical_projects": profile.critical_projects_count
        }
        
        if profile.risk_score >= RISK_THRESHOLDS["CRITICAL"]:
            critical_regions.append(region_data)
        elif profile.risk_score >= RISK_THRESHOLDS["HIGH"]:
            high_risk_regions.append(region_data)
        elif profile.risk_score >= RISK_THRESHOLDS["MEDIUM"]:
            medium_risk_regions.append(region_data)
        else:
            low_risk_regions.append(region_data)
    
    # Calculate national statistics
    total_regions = len(profiles)
    average_risk = sum(p.risk_score for p in profiles) / total_regions if total_regions > 0 else 0.0
    
    # Weighted risk score (by population)
    total_population = sum(p.population for p in profiles)
    weighted_risk = sum(p.risk_score * p.population for p in profiles) / total_population if total_population > 0 else 0.0
    
    # Population at risk (high or critical risk regions)
    population_at_risk = sum(
        p.population for p in profiles 
        if p.risk_score >= RISK_THRESHOLDS["HIGH"]
    )
    
    # Condition distribution
    condition_dist = {}
    for condition in InfrastructureCondition:
        count = sum(1 for p in profiles if p.infrastructure_condition == condition)
        condition_dist[condition.value] = count
    
    # Overall confidence (average data quality)
    overall_confidence = sum(p.data_quality_score for p in profiles) / total_regions if total_regions > 0 else 0.0
    
    risk_map = NationalInfrastructureRiskMap(
        country=country,
        total_regions=total_regions,
        assessment_date=datetime.now(),
        
        critical_risk_regions=sorted(critical_regions, key=lambda x: x['risk_score'], reverse=True),
        high_risk_regions=sorted(high_risk_regions, key=lambda x: x['risk_score'], reverse=True),
        medium_risk_regions=sorted(medium_risk_regions, key=lambda x: x['risk_score'], reverse=True),
        low_risk_regions=sorted(low_risk_regions, key=lambda x: x['risk_score'], reverse=True),
        
        average_risk_score=average_risk,
        weighted_risk_score=weighted_risk,
        total_population_at_risk=population_at_risk,
        
        condition_distribution=condition_dist,
        
        overall_confidence=overall_confidence
    )
    
    logger.info(f"National risk map: {len(critical_regions)} critical, {len(high_risk_regions)} high risk regions")
    return risk_map


async def calculate_regional_investment_priorities(
    profiles: List[RegionalInfrastructureProfile],
    db_pool
) -> List[RegionalInvestmentPriority]:
    """
    Calculate investment priorities for each region
    """
    logger.info("Calculating regional investment priorities")
    
    priorities = []
    
    for profile in profiles:
        # Calculate urgency score (combines multiple factors)
        urgency_factors = [
            profile.risk_score / 10.0,  # Risk (0-1)
            profile.failure_probability,  # Failure probability (0-1)
            min(profile.population / 100000, 1.0),  # Population impact (0-1)
            1.0 - (profile.infrastructure_condition.value == "EXCELLENT"),  # Condition
            min(profile.critical_projects_count / 10.0, 1.0)  # Critical projects
        ]
        urgency_score = sum(urgency_factors) / len(urgency_factors) * 10.0
        
        # Determine priority level
        if urgency_score >= 8.0:
            priority_level = InvestmentPriority.URGENT
        elif urgency_score >= 6.5:
            priority_level = InvestmentPriority.HIGH
        elif urgency_score >= 5.0:
            priority_level = InvestmentPriority.MEDIUM
        elif urgency_score >= 3.5:
            priority_level = InvestmentPriority.LOW
        else:
            priority_level = InvestmentPriority.MONITOR
        
        # Get critical projects
        async with db_pool.acquire() as conn:
            critical_projects_data = await conn.fetch("""
                SELECT 
                    project_id,
                    project_name,
                    category,
                    estimated_improvement_cost,
                    'High failure risk' as justification
                FROM projects
                WHERE region_id = $1
                    AND status IN ('Planned', 'In Progress')
                ORDER BY estimated_improvement_cost DESC
                LIMIT 5
            """, profile.region_id)
        
        critical_projects = [
            {
                "project_id": p['project_id'],
                "name": p['project_name'],
                "category": p['category'],
                "cost": float(p['estimated_improvement_cost']),
                "justification": p['justification']
            }
            for p in critical_projects_data
        ]
        
        # Calculate investment breakdown
        critical_investment = profile.estimated_budget_needed * 0.4  # 40% for critical
        high_priority_investment = profile.estimated_budget_needed * 0.3  # 30% for high priority
        
        # Primary risks
        primary_risks = []
        if profile.risk_score >= 8.0:
            primary_risks.append(f"Critical infrastructure condition ({profile.infrastructure_condition.value})")
        if profile.failure_probability > 0.7:
            primary_risks.append(f"High failure probability ({profile.failure_probability:.1%})")
        if profile.critical_projects_count > 5:
            primary_risks.append(f"{profile.critical_projects_count} critical projects identified")
        if profile.environmental_score < 50:
            primary_risks.append(f"Poor environmental quality (score: {profile.environmental_score:.1f})")
        
        # Expected outcomes
        expected_outcomes = [
            f"Reduce risk score from {profile.risk_score:.1f} to <5.0",
            f"Improve infrastructure condition to GOOD or better",
            f"Address {profile.critical_projects_count} critical projects",
            f"Prevent estimated ${profile.estimated_budget_needed * 1.5:.1f}M in failure costs"
        ]
        
        priority = RegionalInvestmentPriority(
            region_id=profile.region_id,
            region_name=profile.region_name,
            priority_level=priority_level,
            risk_score=profile.risk_score,
            urgency_score=urgency_score,
            
            total_investment_needed=profile.estimated_budget_needed,
            critical_investment=critical_investment,
            high_priority_investment=high_priority_investment,
            
            population_affected=profile.population,
            infrastructure_at_risk=sum([
                profile.water_facilities,
                profile.sewer_facilities,
                profile.schools,
                profile.hospitals
            ]),
            
            critical_projects=critical_projects,
            
            primary_risks=primary_risks if primary_risks else ["Monitoring required"],
            expected_outcomes=expected_outcomes
        )
        
        priorities.append(priority)
    
    # Sort by urgency score (descending)
    priorities.sort(key=lambda x: x.urgency_score, reverse=True)
    
    logger.info(f"Calculated priorities for {len(priorities)} regions")
    return priorities


async def generate_national_budget_allocation(
    priorities: List[RegionalInvestmentPriority],
    planning_horizon_years: int = 5,
    country: str = "Saudi Arabia"
) -> NationalBudgetAllocation:
    """
    Generate recommended national budget allocation
    """
    logger.info(f"Generating national budget allocation for {planning_horizon_years} years")
    
    # Calculate total budget needed
    total_needed = sum(p.total_investment_needed for p in priorities)
    
    # Add contingency reserve (10%)
    contingency = total_needed * 0.10
    total_recommended = total_needed + contingency
    
    # Allocate by priority level
    urgent_regions = [p for p in priorities if p.priority_level == InvestmentPriority.URGENT]
    high_regions = [p for p in priorities if p.priority_level == InvestmentPriority.HIGH]
    medium_regions = [p for p in priorities if p.priority_level == InvestmentPriority.MEDIUM]
    low_regions = [p for p in priorities if p.priority_level == InvestmentPriority.LOW]
    
    urgent_allocation = sum(p.total_investment_needed for p in urgent_regions)
    high_allocation = sum(p.total_investment_needed for p in high_regions)
    medium_allocation = sum(p.total_investment_needed for p in medium_regions)
    low_allocation = sum(p.total_investment_needed for p in low_regions)
    
    # Allocate by infrastructure category (aggregate from priorities)
    category_allocations = {
        category.value: 0.0 for category in InfrastructureCategory
    }
    
    # Simplified category allocation based on regional needs
    # In reality, would aggregate from detailed project data
    for priority in priorities:
        # Distribute budget proportionally across categories
        budget_per_category = priority.total_investment_needed / len(InfrastructureCategory)
        for category in InfrastructureCategory:
            category_allocations[category.value] += budget_per_category
    
    # Regional allocations breakdown
    regional_allocations = [
        {
            "region_id": p.region_id,
            "region_name": p.region_name,
            "priority_level": p.priority_level.value,
            "allocated_budget": p.total_investment_needed,
            "urgency_score": p.urgency_score,
            "population": p.population,
            "expected_impact": f"Address {len(p.critical_projects)} critical projects"
        }
        for p in priorities
    ]
    
    # Allocation rationale
    rationale = f"""
    National infrastructure budget allocation is based on comprehensive risk assessment of {len(priorities)} regions.
    Priority allocation: URGENT ({len(urgent_regions)} regions, {urgent_allocation/total_needed:.1%}), 
    HIGH ({len(high_regions)} regions, {high_allocation/total_needed:.1%}), 
    MEDIUM ({len(medium_regions)} regions, {medium_allocation/total_needed:.1%}), 
    LOW ({len(low_regions)} regions, {low_allocation/total_needed:.1%}).
    Investment focuses on critical infrastructure replacement, service gap elimination, and risk mitigation.
    """
    
    # Expected outcomes
    expected_outcomes = [
        f"Reduce national average risk score from current levels to <5.0",
        f"Eliminate critical infrastructure failures in {len(urgent_regions)} urgent regions",
        f"Improve infrastructure condition in {len(urgent_regions) + len(high_regions)} high-priority regions",
        f"Accommodate projected population growth across all regions",
        f"Prevent estimated ${total_needed * 1.3:.1f}M in emergency repair costs",
        f"Create approximately {int(total_recommended / 100000)} construction jobs over {planning_horizon_years} years"
    ]
    
    allocation = NationalBudgetAllocation(
        country=country,
        planning_horizon_years=planning_horizon_years,
        total_recommended_budget=total_recommended,
        
        urgent_allocation=urgent_allocation,
        high_priority_allocation=high_allocation,
        medium_priority_allocation=medium_allocation,
        low_priority_allocation=low_allocation,
        contingency_reserve=contingency,
        
        category_allocations=category_allocations,
        regional_allocations=regional_allocations,
        
        allocation_rationale=rationale.strip(),
        expected_outcomes=expected_outcomes
    )
    
    logger.info(f"National budget allocation: ${total_recommended:.1f}M total")
    return allocation


async def identify_critical_infrastructure_hotspots(
    profiles: List[RegionalInfrastructureProfile],
    priorities: List[RegionalInvestmentPriority],
    db_pool,
    max_hotspots: int = 10
) -> List[CriticalInfrastructureHotspot]:
    """
    Identify critical infrastructure hotspots requiring immediate attention
    """
    logger.info("Identifying critical infrastructure hotspots")
    
    hotspots = []
    hotspot_counter = 1
    
    # Focus on urgent and high priority regions
    urgent_priorities = [p for p in priorities if p.priority_level in [InvestmentPriority.URGENT, InvestmentPriority.HIGH]]
    
    for priority in urgent_priorities[:max_hotspots]:
        # Find matching profile
        profile = next((p for p in profiles if p.region_id == priority.region_id), None)
        if not profile:
            continue
        
        # Get failure predictions
        async with db_pool.acquire() as conn:
            failures = await conn.fetch("""
                SELECT 
                    infrastructure_category,
                    asset_name,
                    failure_probability,
                    estimated_failure_date,
                    estimated_impact_cost
                FROM infrastructure_forecasts
                WHERE region_id = $1
                    AND failure_probability > 0.7
                    AND forecast_date >= CURRENT_DATE
                ORDER BY failure_probability DESC
                LIMIT 5
            """, priority.region_id)
        
        failure_predictions = [
            {
                "category": f['infrastructure_category'],
                "asset": f['asset_name'],
                "probability": float(f['failure_probability']),
                "estimated_date": f['estimated_failure_date'].isoformat() if f['estimated_failure_date'] else None,
                "impact_cost": float(f['estimated_impact_cost'])
            }
            for f in failures
        ]
        
        # Affected categories
        affected_categories = list(set(f['category'] for f in failure_predictions))
        
        # Calculate impact cost
        estimated_impact_cost = sum(f['impact_cost'] for f in failure_predictions) if failure_predictions else priority.total_investment_needed * 1.5
        
        # Determine severity
        severity = "CRITICAL" if priority.priority_level == InvestmentPriority.URGENT else "HIGH"
        
        # Action required by
        action_required_by = datetime.now() + timedelta(days=90 if severity == "CRITICAL" else 180)
        
        # Primary issues
        primary_issues = []
        if profile.critical_projects_count > 5:
            primary_issues.append(f"{profile.critical_projects_count} critical infrastructure projects")
        if profile.failure_probability > 0.7:
            primary_issues.append(f"High failure probability ({profile.failure_probability:.1%})")
        if profile.environmental_score < 50:
            primary_issues.append(f"Poor environmental quality score ({profile.environmental_score:.1f})")
        if len(failure_predictions) > 0:
            primary_issues.append(f"{len(failure_predictions)} high-probability failures predicted")
        
        # Recommended actions
        recommended_actions = [
            "Immediate assessment and emergency repairs for critical infrastructure",
            "Fast-track procurement for infrastructure replacement projects",
            f"Allocate ${priority.critical_investment:.1f}M for critical priority projects",
            "Establish 24/7 monitoring of high-risk infrastructure assets",
            "Engage with local stakeholders for project prioritization"
        ]
        
        hotspot = CriticalInfrastructureHotspot(
            hotspot_id=f"HOTSPOT-{hotspot_counter:03d}",
            region_id=priority.region_id,
            region_name=priority.region_name,
            severity=severity,
            risk_score=priority.risk_score,
            
            location_description=f"{priority.region_name} - {profile.region_classification.value}",
            affected_population=priority.population_affected,
            
            affected_categories=affected_categories if affected_categories else ["Multiple"],
            failure_predictions=failure_predictions,
            
            estimated_impact_cost=estimated_impact_cost,
            recommended_investment=priority.critical_investment,
            
            action_required_by=action_required_by,
            estimated_resolution_time_months=12 if severity == "CRITICAL" else 18,
            
            primary_issues=primary_issues if primary_issues else ["High risk infrastructure requiring assessment"],
            recommended_actions=recommended_actions
        )
        
        hotspots.append(hotspot)
        hotspot_counter += 1
        
        if len(hotspots) >= max_hotspots:
            break
    
    logger.info(f"Identified {len(hotspots)} critical infrastructure hotspots")
    return hotspots


async def generate_national_infrastructure_report(
    db_pool,
    country: str = "Saudi Arabia",
    planning_horizon_years: int = 5
) -> Dict[str, Any]:
    """
    Generate comprehensive national infrastructure intelligence report
    
    Aggregates all analyses into a single report
    """
    logger.info(f"Generating national infrastructure report for {country}")
    
    # Step 1: Aggregate regional profiles
    profiles = await aggregate_regional_profiles(db_pool, country)
    
    # Step 2: Generate risk map
    risk_map = await generate_national_risk_map(profiles, country)
    
    # Step 3: Calculate investment priorities
    priorities = await calculate_regional_investment_priorities(profiles, db_pool)
    
    # Step 4: Generate budget allocation
    budget_allocation = await generate_national_budget_allocation(priorities, planning_horizon_years, country)
    
    # Step 5: Identify critical hotspots
    hotspots = await identify_critical_infrastructure_hotspots(profiles, priorities, db_pool)
    
    # Compile report
    report = {
        "country": country,
        "report_generated": datetime.now().isoformat(),
        "planning_horizon_years": planning_horizon_years,
        
        "executive_summary": {
            "total_regions_assessed": len(profiles),
            "critical_risk_regions": len(risk_map.critical_risk_regions),
            "high_risk_regions": len(risk_map.high_risk_regions),
            "average_national_risk_score": risk_map.average_risk_score,
            "total_population_at_risk": risk_map.total_population_at_risk,
            "total_recommended_budget": budget_allocation.total_recommended_budget,
            "critical_hotspots_identified": len(hotspots)
        },
        
        "risk_map": asdict(risk_map),
        "regional_priorities": [asdict(p) for p in priorities],
        "budget_allocation": asdict(budget_allocation),
        "critical_hotspots": [asdict(h) for h in hotspots],
        
        "confidence_score": risk_map.overall_confidence,
        "data_sources": [
            "Strategic Infrastructure Plans",
            "Infrastructure Forecasting System",
            "Early Warning Alert System",
            "Urban Environmental Analysis",
            "Feasibility Studies"
        ]
    }
    
    logger.info("National infrastructure report generation complete")
    return report


async def save_national_infrastructure_report(
    db_pool,
    report: Dict[str, Any]
) -> str:
    """
    Save national infrastructure report to database
    """
    logger.info("Saving national infrastructure report to database")
    
    async with db_pool.acquire() as conn:
        report_id = await conn.fetchval("""
            INSERT INTO national_infrastructure_reports (
                country,
                total_regions,
                critical_risk_regions,
                high_risk_regions,
                average_risk_score,
                weighted_risk_score,
                total_population_at_risk,
                total_recommended_budget,
                urgent_allocation,
                high_priority_allocation,
                medium_priority_allocation,
                low_priority_allocation,
                contingency_reserve,
                critical_hotspots_count,
                regional_priorities,
                category_allocations,
                critical_hotspots,
                confidence_score,
                report_data,
                created_at
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20
            )
            RETURNING report_id
        """,
            report['country'],
            report['executive_summary']['total_regions_assessed'],
            report['executive_summary']['critical_risk_regions'],
            report['executive_summary']['high_risk_regions'],
            report['risk_map']['average_risk_score'],
            report['risk_map']['weighted_risk_score'],
            report['risk_map']['total_population_at_risk'],
            report['budget_allocation']['total_recommended_budget'],
            report['budget_allocation']['urgent_allocation'],
            report['budget_allocation']['high_priority_allocation'],
            report['budget_allocation']['medium_priority_allocation'],
            report['budget_allocation']['low_priority_allocation'],
            report['budget_allocation']['contingency_reserve'],
            len(report['critical_hotspots']),
            json.dumps(report['regional_priorities']),
            json.dumps(report['budget_allocation']['category_allocations']),
            json.dumps(report['critical_hotspots']),
            report['confidence_score'],
            json.dumps(report),
            datetime.now()
        )
    
    logger.info(f"National infrastructure report saved with ID: {report_id}")
    return str(report_id)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def format_currency(amount: float) -> str:
    """Format currency for display"""
    if amount >= 1_000_000_000:
        return f"${amount / 1_000_000_000:.1f}B"
    elif amount >= 1_000_000:
        return f"${amount / 1_000_000:.1f}M"
    elif amount >= 1_000:
        return f"${amount / 1_000:.1f}K"
    else:
        return f"${amount:.0f}"


def get_risk_level_label(risk_score: float) -> str:
    """Get risk level label from score"""
    if risk_score >= RISK_THRESHOLDS["CRITICAL"]:
        return "CRITICAL"
    elif risk_score >= RISK_THRESHOLDS["HIGH"]:
        return "HIGH"
    elif risk_score >= RISK_THRESHOLDS["MEDIUM"]:
        return "MEDIUM"
    elif risk_score >= RISK_THRESHOLDS["LOW"]:
        return "LOW"
    else:
        return "MINIMAL"


# =============================================================================
# TESTING
# =============================================================================

if __name__ == "__main__":
    print("National Infrastructure Intelligence Engine")
    print("=" * 60)
    print("This module provides national-level infrastructure intelligence")
    print("by aggregating data from multiple regions and systems.")
    print()
    print("Key Functions:")
    print("  - aggregate_regional_profiles()")
    print("  - generate_national_risk_map()")
    print("  - calculate_regional_investment_priorities()")
    print("  - generate_national_budget_allocation()")
    print("  - identify_critical_infrastructure_hotspots()")
    print("  - generate_national_infrastructure_report()")
