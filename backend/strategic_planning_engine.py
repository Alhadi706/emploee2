"""
============================================================================
PHASE 25: STRATEGIC INFRASTRUCTURE PLANNING ENGINE
============================================================================
Purpose: Generate long-term infrastructure investment and budget planning
         by integrating forecasts, alerts, feasibility studies, and
         environmental analysis
         
Key Features:
- 5-year and 10-year infrastructure investment plans
- Budget estimation (repair, replacement, expansion, environmental)
- Priority region identification
- Risk-based investment recommendations
- Multi-source data integration
============================================================================
"""

import asyncpg
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
import json
import uuid

logger = logging.getLogger(__name__)

# ============================================================================
# ENUMS AND CONSTANTS
# ============================================================================

class InvestmentPriority(Enum):
    """Investment priority levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class InfrastructureCategory(Enum):
    """Infrastructure categories"""
    ROADS = "roads"
    WATER = "water"
    SEWER = "sewer"
    SCHOOLS = "schools"
    HOSPITALS = "hospitals"
    PARKS = "parks"
    ELECTRICAL = "electrical"
    TELECOMMUNICATIONS = "telecommunications"

class PlanningHorizon(Enum):
    """Planning time horizons"""
    SHORT_TERM = "2_years"  # Immediate priorities
    MEDIUM_TERM = "5_years"  # 5-year plan
    LONG_TERM = "10_years"  # 10-year forecast

# Cost estimation factors (per unit/km/facility)
COST_FACTORS = {
    'roads': {
        'repair_per_km': 50000,  # USD per km
        'replacement_per_km': 500000,
        'new_construction_per_km': 750000,
        'environmental_mitigation': 0.15  # 15% of total
    },
    'water': {
        'repair_per_facility': 100000,
        'replacement_per_facility': 500000,
        'new_facility': 2000000,
        'network_expansion_per_km': 300000,
        'environmental_mitigation': 0.10
    },
    'sewer': {
        'repair_per_facility': 150000,
        'replacement_per_facility': 600000,
        'new_facility': 2500000,
        'network_expansion_per_km': 400000,
        'environmental_mitigation': 0.20
    },
    'schools': {
        'repair_per_facility': 500000,
        'replacement_per_facility': 5000000,
        'new_facility': 8000000,
        'expansion_per_classroom': 200000,
        'environmental_mitigation': 0.05
    },
    'hospitals': {
        'repair_per_facility': 2000000,
        'replacement_per_facility': 15000000,
        'new_facility': 25000000,
        'expansion_per_bed': 100000,
        'environmental_mitigation': 0.08
    },
    'parks': {
        'repair_per_hectare': 20000,
        'new_park_per_hectare': 100000,
        'tree_planting_per_tree': 150,
        'environmental_benefit': -0.10  # Parks provide environmental benefit
    },
    'electrical': {
        'repair_per_km': 30000,
        'replacement_per_km': 200000,
        'new_construction_per_km': 350000,
        'environmental_mitigation': 0.05
    },
    'telecommunications': {
        'repair_per_km': 10000,
        'replacement_per_km': 80000,
        'new_construction_per_km': 150000,
        'environmental_mitigation': 0.02
    }
}

# Priority scoring weights
PRIORITY_WEIGHTS = {
    'critical_failures': 40,  # Early warnings with critical severity
    'condition_score': 25,    # Infrastructure condition from forecasts
    'service_gaps': 20,       # Service coverage gaps from urban analysis
    'population_growth': 10,  # Population growth rate
    'environmental_risk': 5   # Environmental and heat risks
}

# ============================================================================
# MAIN STRATEGIC PLANNING FUNCTION
# ============================================================================

async def generate_strategic_plan(
    conn: asyncpg.Connection,
    region_id: Optional[str] = None,
    planning_horizon: str = "10_years",
    include_environmental: bool = True
) -> Dict[str, Any]:
    """
    Generate comprehensive strategic infrastructure investment plan.
    
    Args:
        conn: Database connection
        region_id: Specific region to analyze (None = all regions)
        planning_horizon: "2_years", "5_years", or "10_years"
        include_environmental: Include environmental mitigation costs
        
    Returns:
        Strategic plan with budget forecasts, priorities, and recommendations
    """
    
    logger.info(f"Generating strategic plan: region={region_id}, horizon={planning_horizon}")
    start_time = datetime.now()
    
    try:
        # Step 1: Gather data from all sources
        forecasts_data = await _query_infrastructure_forecasts(conn, region_id)
        alerts_data = await _query_early_warning_alerts(conn, region_id)
        feasibility_data = await _query_feasibility_reports(conn, region_id)
        environmental_data = await _query_environmental_analysis(conn, region_id)
        population_data = await _estimate_population_growth(conn, region_id)
        
        # Step 2: Analyze current infrastructure state
        infrastructure_state = await _analyze_infrastructure_state(
            forecasts_data, alerts_data, environmental_data
        )
        
        # Step 3: Identify priority regions and projects
        priority_regions = await _identify_priority_regions(
            infrastructure_state, alerts_data, environmental_data, population_data
        )
        
        # Step 4: Generate investment projects by category
        investment_projects = await _generate_investment_projects(
            infrastructure_state, priority_regions, feasibility_data, environmental_data
        )
        
        # Step 5: Estimate budgets (2-year, 5-year, 10-year)
        budget_forecast = await _estimate_budget_requirements(
            investment_projects, planning_horizon, include_environmental
        )
        
        # Step 6: Create phased implementation plan
        implementation_phases = await _create_implementation_phases(
            investment_projects, budget_forecast, planning_horizon
        )
        
        # Step 7: Identify risk hotspots
        risk_hotspots = await _identify_risk_hotspots(
            alerts_data, forecasts_data, environmental_data, priority_regions
        )
        
        # Step 8: Generate recommendations
        strategic_recommendations = await _generate_strategic_recommendations(
            infrastructure_state, priority_regions, budget_forecast, risk_hotspots
        )
        
        # Step 9: Calculate confidence score
        confidence = await _calculate_plan_confidence(
            forecasts_data, alerts_data, feasibility_data, environmental_data
        )
        
        duration = (datetime.now() - start_time).total_seconds()
        
        # Assemble strategic plan
        strategic_plan = {
            'plan_id': str(uuid.uuid4()),
            'region_id': region_id or 'ALL_REGIONS',
            'planning_horizon': planning_horizon,
            'generated_at': datetime.now().isoformat(),
            'generation_duration_seconds': round(duration, 2),
            
            # Infrastructure State Assessment
            'infrastructure_state': infrastructure_state,
            
            # Priority Analysis
            'priority_regions': priority_regions,
            'risk_hotspots': risk_hotspots,
            
            # Investment Projects
            'investment_projects': investment_projects,
            'total_projects': len(investment_projects),
            
            # Budget Forecasts
            'budget_forecast': budget_forecast,
            
            # Implementation Plan
            'implementation_phases': implementation_phases,
            
            # Strategic Recommendations
            'recommendations': strategic_recommendations,
            
            # Confidence and Metadata
            'confidence_score': confidence,
            'data_sources': {
                'infrastructure_forecasts': len(forecasts_data),
                'early_warnings': len(alerts_data),
                'feasibility_reports': len(feasibility_data),
                'environmental_analyses': len(environmental_data),
                'population_estimates': len(population_data)
            },
            
            'status': 'success'
        }
        
        logger.info(f"Strategic plan generated successfully in {duration:.2f}s: {len(investment_projects)} projects, confidence={confidence:.2f}")
        return strategic_plan
        
    except Exception as e:
        logger.error(f"Error generating strategic plan: {e}", exc_info=True)
        return {
            'status': 'error',
            'message': f"Strategic planning failed: {str(e)}",
            'plan_id': None,
            'generated_at': datetime.now().isoformat()
        }

# ============================================================================
# DATA COLLECTION FUNCTIONS
# ============================================================================

async def _query_infrastructure_forecasts(
    conn: asyncpg.Connection,
    region_id: Optional[str]
) -> List[Dict[str, Any]]:
    """Query infrastructure forecasts from database"""
    
    try:
        query = """
            SELECT 
                forecast_id,
                asset_id,
                asset_type,
                asset_name,
                current_condition_score,
                predicted_condition_scores,
                predicted_failure_dates,
                risk_level,
                recommended_actions,
                confidence_score,
                forecast_date
            FROM infrastructure_forecasts
            WHERE forecast_date >= NOW() - INTERVAL '90 days'
        """
        
        if region_id:
            query += " AND asset_id IN (SELECT project_id FROM projects WHERE metadata->>'region' = $1)"
            rows = await conn.fetch(query, region_id)
        else:
            rows = await conn.fetch(query)
        
        forecasts = []
        for row in rows:
            forecasts.append({
                'forecast_id': row['forecast_id'],
                'asset_id': row['asset_id'],
                'asset_type': row['asset_type'],
                'asset_name': row['asset_name'],
                'current_condition': row['current_condition_score'],
                'predicted_conditions': row['predicted_condition_scores'],
                'predicted_failures': row['predicted_failure_dates'],
                'risk_level': row['risk_level'],
                'recommended_actions': row['recommended_actions'],
                'confidence': row['confidence_score'],
                'forecast_date': row['forecast_date']
            })
        
        logger.info(f"Retrieved {len(forecasts)} infrastructure forecasts")
        return forecasts
        
    except Exception as e:
        logger.error(f"Error querying infrastructure forecasts: {e}")
        return []

async def _query_early_warning_alerts(
    conn: asyncpg.Connection,
    region_id: Optional[str]
) -> List[Dict[str, Any]]:
    """Query early warning alerts from database"""
    
    try:
        query = """
            SELECT 
                alert_id,
                asset_id,
                asset_type,
                alert_type,
                severity,
                predicted_failure_date,
                confidence_level,
                recommended_action,
                estimated_cost,
                created_at
            FROM early_warning_alerts
            WHERE status = 'ACTIVE'
            AND created_at >= NOW() - INTERVAL '180 days'
        """
        
        if region_id:
            query += " AND asset_id IN (SELECT project_id FROM projects WHERE metadata->>'region' = $1)"
            rows = await conn.fetch(query, region_id)
        else:
            rows = await conn.fetch(query)
        
        alerts = []
        for row in rows:
            alerts.append({
                'alert_id': row['alert_id'],
                'asset_id': row['asset_id'],
                'asset_type': row['asset_type'],
                'alert_type': row['alert_type'],
                'severity': row['severity'],
                'predicted_failure_date': row['predicted_failure_date'],
                'confidence': row['confidence_level'],
                'recommended_action': row['recommended_action'],
                'estimated_cost': float(row['estimated_cost']) if row['estimated_cost'] else 0,
                'created_at': row['created_at']
            })
        
        logger.info(f"Retrieved {len(alerts)} early warning alerts")
        return alerts
        
    except Exception as e:
        logger.error(f"Error querying early warning alerts: {e}")
        return []

async def _query_feasibility_reports(
    conn: asyncpg.Connection,
    region_id: Optional[str]
) -> List[Dict[str, Any]]:
    """Query feasibility reports from database"""
    
    try:
        query = """
            SELECT 
                report_id,
                project_id,
                project_name,
                overall_rating,
                regulatory_compliance,
                cost_estimate,
                implementation_timeline,
                confidence_score,
                generated_at
            FROM feasibility_reports
            WHERE generated_at >= NOW() - INTERVAL '180 days'
            AND overall_rating IN ('HIGHLY_FEASIBLE', 'FEASIBLE')
        """
        
        if region_id:
            query += " AND project_id IN (SELECT project_id FROM projects WHERE metadata->>'region' = $1)"
            rows = await conn.fetch(query, region_id)
        else:
            rows = await conn.fetch(query)
        
        reports = []
        for row in rows:
            reports.append({
                'report_id': row['report_id'],
                'project_id': row['project_id'],
                'project_name': row['project_name'],
                'rating': row['overall_rating'],
                'compliance': row['regulatory_compliance'],
                'cost_estimate': row['cost_estimate'],
                'timeline': row['implementation_timeline'],
                'confidence': row['confidence_score'],
                'generated_at': row['generated_at']
            })
        
        logger.info(f"Retrieved {len(reports)} feasibility reports")
        return reports
        
    except Exception as e:
        logger.error(f"Error querying feasibility reports: {e}")
        return []

async def _query_environmental_analysis(
    conn: asyncpg.Connection,
    region_id: Optional[str]
) -> List[Dict[str, Any]]:
    """Query environmental analysis from database"""
    
    try:
        query = """
            SELECT 
                em.analysis_id,
                em.area_id,
                em.area_name,
                em.environmental_score,
                em.urban_quality_score,
                em.green_coverage_percentage,
                em.heat_risk_level,
                em.air_quality_index,
                sd.service_accessibility_score,
                sd.critical_gaps_count,
                sd.service_coverage_gaps,
                em.created_at
            FROM urban_environment_metrics em
            LEFT JOIN urban_service_distribution sd 
                ON em.area_id = sd.area_id 
                AND DATE(em.created_at) = DATE(sd.created_at)
            WHERE em.created_at >= NOW() - INTERVAL '90 days'
        """
        
        if region_id:
            query += " AND em.area_id IN (SELECT project_id FROM projects WHERE metadata->>'region' = $1)"
            rows = await conn.fetch(query, region_id)
        else:
            rows = await conn.fetch(query)
        
        analyses = []
        for row in rows:
            analyses.append({
                'analysis_id': row['analysis_id'],
                'area_id': row['area_id'],
                'area_name': row['area_name'],
                'environmental_score': float(row['environmental_score']) if row['environmental_score'] else 0,
                'urban_quality_score': float(row['urban_quality_score']) if row['urban_quality_score'] else 0,
                'green_coverage': float(row['green_coverage_percentage']) if row['green_coverage_percentage'] else 0,
                'heat_risk': row['heat_risk_level'],
                'air_quality_index': float(row['air_quality_index']) if row['air_quality_index'] else 0,
                'accessibility_score': float(row['service_accessibility_score']) if row['service_accessibility_score'] else 0,
                'critical_gaps': row['critical_gaps_count'] or 0,
                'service_gaps': row['service_coverage_gaps'],
                'created_at': row['created_at']
            })
        
        logger.info(f"Retrieved {len(analyses)} environmental analyses")
        return analyses
        
    except Exception as e:
        logger.error(f"Error querying environmental analysis: {e}")
        return []

async def _estimate_population_growth(
    conn: asyncpg.Connection,
    region_id: Optional[str]
) -> List[Dict[str, Any]]:
    """Estimate population growth trends"""
    
    try:
        query = """
            SELECT 
                project_id,
                project_name,
                metadata->>'region' as region,
                metadata->>'population' as current_population,
                metadata->>'population_growth_rate' as growth_rate,
                created_at
            FROM projects
            WHERE project_type IN ('city', 'district', 'municipality', 'area')
        """
        
        if region_id:
            query += " AND metadata->>'region' = $1"
            rows = await conn.fetch(query, region_id)
        else:
            rows = await conn.fetch(query)
        
        population_data = []
        for row in rows:
            current_pop = int(row['current_population']) if row['current_population'] else 0
            growth_rate = float(row['growth_rate']) if row['growth_rate'] else 0.02  # Default 2% annual growth
            
            # Calculate projections
            pop_2yr = int(current_pop * ((1 + growth_rate) ** 2))
            pop_5yr = int(current_pop * ((1 + growth_rate) ** 5))
            pop_10yr = int(current_pop * ((1 + growth_rate) ** 10))
            
            population_data.append({
                'area_id': row['project_id'],
                'area_name': row['project_name'],
                'region': row['region'],
                'current_population': current_pop,
                'growth_rate': growth_rate,
                'projected_2yr': pop_2yr,
                'projected_5yr': pop_5yr,
                'projected_10yr': pop_10yr,
                'growth_2yr': pop_2yr - current_pop,
                'growth_5yr': pop_5yr - current_pop,
                'growth_10yr': pop_10yr - current_pop
            })
        
        logger.info(f"Estimated population growth for {len(population_data)} areas")
        return population_data
        
    except Exception as e:
        logger.error(f"Error estimating population growth: {e}")
        return []

# ============================================================================
# ANALYSIS FUNCTIONS
# ============================================================================

async def _analyze_infrastructure_state(
    forecasts: List[Dict],
    alerts: List[Dict],
    environmental: List[Dict]
) -> Dict[str, Any]:
    """Analyze overall infrastructure state"""
    
    # Aggregate by category
    state_by_category = {}
    
    for forecast in forecasts:
        category = forecast['asset_type']
        if category not in state_by_category:
            state_by_category[category] = {
                'total_assets': 0,
                'avg_condition': 0,
                'critical_count': 0,
                'poor_count': 0,
                'fair_count': 0,
                'good_count': 0,
                'conditions': []
            }
        
        state_by_category[category]['total_assets'] += 1
        condition = forecast['current_condition']
        state_by_category[category]['conditions'].append(condition)
        
        if condition < 40:
            state_by_category[category]['critical_count'] += 1
        elif condition < 60:
            state_by_category[category]['poor_count'] += 1
        elif condition < 75:
            state_by_category[category]['fair_count'] += 1
        else:
            state_by_category[category]['good_count'] += 1
    
    # Calculate averages
    for category in state_by_category:
        conditions = state_by_category[category]['conditions']
        if conditions:
            state_by_category[category]['avg_condition'] = sum(conditions) / len(conditions)
    
    # Count alerts by severity
    alert_summary = {
        'CRITICAL': 0,
        'HIGH': 0,
        'MEDIUM': 0,
        'LOW': 0
    }
    
    for alert in alerts:
        severity = alert['severity']
        alert_summary[severity] = alert_summary.get(severity, 0) + 1
    
    # Environmental summary
    env_summary = {
        'avg_environmental_score': 0,
        'avg_urban_quality_score': 0,
        'critical_heat_risk_areas': 0,
        'poor_air_quality_areas': 0,
        'total_service_gaps': 0
    }
    
    if environmental:
        env_summary['avg_environmental_score'] = sum(e['environmental_score'] for e in environmental) / len(environmental)
        env_summary['avg_urban_quality_score'] = sum(e['urban_quality_score'] for e in environmental) / len(environmental)
        env_summary['critical_heat_risk_areas'] = sum(1 for e in environmental if e['heat_risk'] in ['CRITICAL', 'HIGH'])
        env_summary['poor_air_quality_areas'] = sum(1 for e in environmental if e['air_quality_index'] > 150)
        env_summary['total_service_gaps'] = sum(e['critical_gaps'] for e in environmental)
    
    return {
        'by_category': state_by_category,
        'alert_summary': alert_summary,
        'environmental_summary': env_summary,
        'total_forecasts': len(forecasts),
        'total_alerts': len(alerts),
        'total_environmental_analyses': len(environmental)
    }

async def _identify_priority_regions(
    infrastructure_state: Dict,
    alerts: List[Dict],
    environmental: List[Dict],
    population: List[Dict]
) -> List[Dict[str, Any]]:
    """Identify priority regions for investment"""
    
    # Score each region/area
    region_scores = {}
    
    # Score from alerts
    for alert in alerts:
        asset_id = alert['asset_id']
        if asset_id not in region_scores:
            region_scores[asset_id] = {
                'area_id': asset_id,
                'scores': {
                    'critical_failures': 0,
                    'condition_score': 0,
                    'service_gaps': 0,
                    'population_growth': 0,
                    'environmental_risk': 0
                },
                'total_score': 0,
                'priority': None
            }
        
        # Critical failures score
        if alert['severity'] == 'CRITICAL':
            region_scores[asset_id]['scores']['critical_failures'] += 10
        elif alert['severity'] == 'HIGH':
            region_scores[asset_id]['scores']['critical_failures'] += 5
    
    # Score from environmental analysis
    for env in environmental:
        area_id = env['area_id']
        if area_id not in region_scores:
            region_scores[area_id] = {
                'area_id': area_id,
                'area_name': env['area_name'],
                'scores': {
                    'critical_failures': 0,
                    'condition_score': 0,
                    'service_gaps': 0,
                    'population_growth': 0,
                    'environmental_risk': 0
                },
                'total_score': 0,
                'priority': None
            }
        
        # Service gaps score (inverse of scores)
        region_scores[area_id]['scores']['service_gaps'] = max(0, 100 - env['urban_quality_score']) / 5
        
        # Environmental risk score
        heat_risk_score = {'CRITICAL': 20, 'HIGH': 15, 'MODERATE': 10, 'LOW': 5, 'NONE': 0}
        region_scores[area_id]['scores']['environmental_risk'] = heat_risk_score.get(env['heat_risk'], 0)
        
        if env['air_quality_index'] > 150:
            region_scores[area_id]['scores']['environmental_risk'] += 10
    
    # Score from population growth
    for pop in population:
        area_id = pop['area_id']
        if area_id not in region_scores:
            region_scores[area_id] = {
                'area_id': area_id,
                'area_name': pop['area_name'],
                'scores': {
                    'critical_failures': 0,
                    'condition_score': 0,
                    'service_gaps': 0,
                    'population_growth': 0,
                    'environmental_risk': 0
                },
                'total_score': 0,
                'priority': None
            }
        
        # Population growth score (higher growth = higher priority)
        if pop['growth_rate'] > 0.05:  # > 5% annual growth
            region_scores[area_id]['scores']['population_growth'] = 20
        elif pop['growth_rate'] > 0.03:  # > 3%
            region_scores[area_id]['scores']['population_growth'] = 15
        elif pop['growth_rate'] > 0.02:  # > 2%
            region_scores[area_id]['scores']['population_growth'] = 10
        else:
            region_scores[area_id]['scores']['population_growth'] = 5
    
    # Calculate total weighted scores
    for area_id in region_scores:
        scores = region_scores[area_id]['scores']
        total = (
            scores['critical_failures'] * PRIORITY_WEIGHTS['critical_failures'] / 100 +
            scores['condition_score'] * PRIORITY_WEIGHTS['condition_score'] / 100 +
            scores['service_gaps'] * PRIORITY_WEIGHTS['service_gaps'] / 100 +
            scores['population_growth'] * PRIORITY_WEIGHTS['population_growth'] / 100 +
            scores['environmental_risk'] * PRIORITY_WEIGHTS['environmental_risk'] / 100
        )
        region_scores[area_id]['total_score'] = round(total, 2)
        
        # Assign priority level
        if total >= 70:
            region_scores[area_id]['priority'] = InvestmentPriority.CRITICAL.value
        elif total >= 50:
            region_scores[area_id]['priority'] = InvestmentPriority.HIGH.value
        elif total >= 30:
            region_scores[area_id]['priority'] = InvestmentPriority.MEDIUM.value
        else:
            region_scores[area_id]['priority'] = InvestmentPriority.LOW.value
    
    # Convert to list and sort by score
    priority_list = list(region_scores.values())
    priority_list.sort(key=lambda x: x['total_score'], reverse=True)
    
    logger.info(f"Identified {len(priority_list)} priority regions")
    return priority_list

async def _generate_investment_projects(
    infrastructure_state: Dict,
    priority_regions: List[Dict],
    feasibility_reports: List[Dict],
    environmental_data: List[Dict]
) -> List[Dict[str, Any]]:
    """Generate specific investment projects"""
    
    projects = []
    project_id_counter = 1
    
    # Generate projects from alerts and forecasts (repairs/replacements)
    for category, state in infrastructure_state['by_category'].items():
        # Critical condition assets - immediate repair/replacement
        critical_count = state['critical_count']
        poor_count = state['poor_count']
        
        if critical_count > 0:
            projects.append({
                'project_id': f"INV_{project_id_counter:04d}",
                'project_type': 'repair_replacement',
                'category': category,
                'description': f"Emergency repair/replacement of {critical_count} critical {category} assets",
                'priority': InvestmentPriority.CRITICAL.value,
'phase': 'SHORT_TERM',
                'estimated_assets': critical_count,
                'estimated_cost': _estimate_project_cost(category, critical_count, 'replacement'),
                'timeline_months': 12,
                'rationale': f"{critical_count} assets in critical condition requiring immediate action"
            })
            project_id_counter += 1
        
        if poor_count > 0:
            projects.append({
                'project_id': f"INV_{project_id_counter:04d}",
                'project_type': 'repair',
                'category': category,
                'description': f"Preventive repair of {poor_count} poor condition {category} assets",
                'priority': InvestmentPriority.HIGH.value,
                'phase': 'MEDIUM_TERM',
                'estimated_assets': poor_count,
                'estimated_cost': _estimate_project_cost(category, poor_count, 'repair'),
                'timeline_months': 24,
                'rationale': f"{poor_count} assets in poor condition requiring preventive maintenance"
            })
            project_id_counter += 1
    
    # Generate projects from service gaps (expansion)
    for env in environmental_data:
        if env['critical_gaps'] > 0 and env['service_gaps']:
            gaps = env['service_gaps']
            
            # Parse gaps to identify needed facilities
            if 'schools' in str(gaps).lower():
                projects.append({
                    'project_id': f"INV_{project_id_counter:04d}",
                    'project_type': 'expansion',
                    'category': 'schools',
                    'description': f"New school construction in {env['area_name']}",
                    'priority': InvestmentPriority.HIGH.value,
                    'phase': 'MEDIUM_TERM',
                    'estimated_assets': 2,  # Estimate 2 schools needed
                    'estimated_cost': _estimate_project_cost('schools', 2, 'new_facility'),
                    'timeline_months': 36,
                    'rationale': "Critical service gap identified in urban environmental analysis",
                    'area_id': env['area_id']
                })
                project_id_counter += 1
            
            if 'hospitals' in str(gaps).lower():
                projects.append({
                    'project_id': f"INV_{project_id_counter:04d}",
                    'project_type': 'expansion',
                    'category': 'hospitals',
                    'description': f"New hospital/clinic in {env['area_name']}",
                    'priority': InvestmentPriority.CRITICAL.value,
                    'phase': 'SHORT_TERM',
                    'estimated_assets': 1,
                    'estimated_cost': _estimate_project_cost('hospitals', 1, 'new_facility'),
                    'timeline_months': 48,
                    'rationale': "Critical healthcare service gap",
                    'area_id': env['area_id']
                })
                project_id_counter += 1
            
            if 'parks' in str(gaps).lower():
                projects.append({
                    'project_id': f"INV_{project_id_counter:04d}",
                    'project_type': 'expansion',
                    'category': 'parks',
                    'description': f"New parks and green spaces in {env['area_name']}",
                    'priority': InvestmentPriority.MEDIUM.value,
                    'phase': 'MEDIUM_TERM',
                    'estimated_assets': 3,  # Estimate 3 parks
                    'estimated_cost': _estimate_project_cost('parks', 3, 'new_facility'),
                    'timeline_months': 24,
                    'rationale': "Insufficient park coverage",
                    'area_id': env['area_id']
                })
                project_id_counter += 1
    
    # Generate environmental mitigation projects
    for env in environmental_data:
        if env['heat_risk'] in ['CRITICAL', 'HIGH']:
            projects.append({
                'project_id': f"INV_{project_id_counter:04d}",
                'project_type': 'environmental_mitigation',
                'category': 'environmental',
                'description': f"Urban heat mitigation program in {env['area_name']}",
                'priority': InvestmentPriority.HIGH.value,
                'phase': 'MEDIUM_TERM',
                'estimated_assets': 1,
                'estimated_cost': 2000000,  # $2M for heat mitigation program
                'timeline_months': 18,
                'rationale': f"{env['heat_risk']} heat risk level detected",
                'area_id': env['area_id']
            })
            project_id_counter += 1
        
        if env['green_coverage'] < 20:
            # Tree planting project
            area_km2 = 10  # Estimate
            trees_needed = int(area_km2 * 200)  # 200 trees per km²
            projects.append({
                'project_id': f"INV_{project_id_counter:04d}",
                'project_type': 'environmental_mitigation',
                'category': 'parks',
                'description': f"Tree planting initiative in {env['area_name']} ({trees_needed:,} trees)",
                'priority': InvestmentPriority.MEDIUM.value,
                'phase': 'MEDIUM_TERM',
                'estimated_assets': trees_needed,
                'estimated_cost': trees_needed * 150,  # $150 per tree
                'timeline_months': 12,
                'rationale': f"Low green coverage ({env['green_coverage']:.1f}%)",
                'area_id': env['area_id']
            })
            project_id_counter += 1
    
    # Add projects from feasibility reports (pre-approved projects)
    for report in feasibility_reports:
        if report['rating'] == 'HIGHLY_FEASIBLE':
            projects.append({
                'project_id': f"INV_{project_id_counter:04d}",
                'project_type': 'new_development',
                'category': 'mixed',
                'description': report['project_name'],
                'priority': InvestmentPriority.HIGH.value,
                'phase': 'MEDIUM_TERM',
                'estimated_assets': 1,
                'estimated_cost': report['cost_estimate'],
                'timeline_months': report['timeline'],
                'rationale': "Pre-approved highly feasible project",
                'feasibility_report_id': report['report_id']
            })
            project_id_counter += 1
    
    # Sort projects by priority and cost
    priority_order = {
        'CRITICAL': 0,
        'HIGH': 1,
        'MEDIUM': 2,
        'LOW': 3
    }
    projects.sort(key=lambda x: (priority_order[x['priority']], -x['estimated_cost']))
    
    logger.info(f"Generated {len(projects)} investment projects")
    return projects

def _estimate_project_cost(
    category: str,
    asset_count: int,
    project_type: str
) -> float:
    """Estimate project cost based on category and type"""
    
    if category not in COST_FACTORS:
        return asset_count * 1000000  # Default $1M per asset
    
    costs = COST_FACTORS[category]
    
    if project_type == 'repair':
        if 'repair_per_facility' in costs:
            return asset_count * costs['repair_per_facility']
        elif 'repair_per_km' in costs:
            return asset_count * costs['repair_per_km'] * 5  # Assume 5km per asset
        elif 'repair_per_hectare' in costs:
            return asset_count * costs['repair_per_hectare'] * 2  # Assume 2 hectares per asset
    
    elif project_type == 'replacement':
        if 'replacement_per_facility' in costs:
            return asset_count * costs['replacement_per_facility']
        elif 'replacement_per_km' in costs:
            return asset_count * costs['replacement_per_km'] * 5
    
    elif project_type == 'new_facility':
        if 'new_facility' in costs:
            return asset_count * costs['new_facility']
        elif 'new_construction_per_km' in costs:
            return asset_count * costs['new_construction_per_km'] * 5
        elif 'new_park_per_hectare' in costs:
            return asset_count * costs['new_park_per_hectare'] * 2
    
    return asset_count * 1000000  # Fallback

async def _estimate_budget_requirements(
    projects: List[Dict],
    planning_horizon: str,
    include_environmental: bool
) -> Dict[str, Any]:
    """Estimate budget requirements by timeframe and category"""
    
    budget = {
        'short_term_2yr': {
            'repair': 0,
            'replacement': 0,
            'expansion': 0,
            'environmental_mitigation': 0,
            'total': 0
        },
        'medium_term_5yr': {
            'repair': 0,
            'replacement': 0,
            'expansion': 0,
            'environmental_mitigation': 0,
            'total': 0
        },
        'long_term_10yr': {
            'repair': 0,
            'replacement': 0,
            'expansion': 0,
            'environmental_mitigation': 0,
            'total': 0
        },
        'by_category': {},
        'by_priority': {
            'CRITICAL': 0,
            'HIGH': 0,
            'MEDIUM': 0,
            'LOW': 0
        }
    }
    
    for project in projects:
        phase = project.get('phase', 'MEDIUM_TERM')
        project_type = project['project_type']
        cost = project['estimated_cost']
        category = project['category']
        priority = project['priority']
        
        # Map project type to budget category
        if 'repair' in project_type:
            budget_category = 'repair'
        elif 'replacement' in project_type:
            budget_category = 'replacement'
        elif 'expansion' in project_type or 'new' in project_type:
            budget_category = 'expansion'
        elif 'environmental' in project_type:
            budget_category = 'environmental_mitigation'
        else:
            budget_category = 'repair'
        
        # Allocate to timeframe
        if phase == 'SHORT_TERM':
            budget['short_term_2yr'][budget_category] += cost
            budget['short_term_2yr']['total'] += cost
            
            if planning_horizon in ['5_years', '10_years']:
                budget['medium_term_5yr'][budget_category] += cost
                budget['medium_term_5yr']['total'] += cost
            
            if planning_horizon == '10_years':
                budget['long_term_10yr'][budget_category] += cost
                budget['long_term_10yr']['total'] += cost
        
        elif phase == 'MEDIUM_TERM':
            if planning_horizon in ['5_years', '10_years']:
                budget['medium_term_5yr'][budget_category] += cost
                budget['medium_term_5yr']['total'] += cost
            
            if planning_horizon == '10_years':
                budget['long_term_10yr'][budget_category] += cost
                budget['long_term_10yr']['total'] += cost
        
        elif phase == 'LONG_TERM':
            if planning_horizon == '10_years':
                budget['long_term_10yr'][budget_category] += cost
                budget['long_term_10yr']['total'] += cost
        
        # By category
        if category not in budget['by_category']:
            budget['by_category'][category] = 0
        budget['by_category'][category] += cost
        
        # By priority
        budget['by_priority'][priority] += cost
    
    # Add environmental mitigation overhead if enabled
    if include_environmental:
        for timeframe in ['short_term_2yr', 'medium_term_5yr', 'long_term_10yr']:
            base_total = (
                budget[timeframe]['repair'] +
                budget[timeframe]['replacement'] +
                budget[timeframe]['expansion']
            )
            # Average 10% environmental mitigation overhead
            env_overhead = base_total * 0.10
            budget[timeframe]['environmental_mitigation'] += env_overhead
            budget[timeframe]['total'] += env_overhead
    
    # Round all values
    for timeframe in ['short_term_2yr', 'medium_term_5yr', 'long_term_10yr']:
        for key in budget[timeframe]:
            budget[timeframe][key] = round(budget[timeframe][key], 2)
    
    for category in budget['by_category']:
        budget['by_category'][category] = round(budget['by_category'][category], 2)
    
    for priority in budget['by_priority']:
        budget['by_priority'][priority] = round(budget['by_priority'][priority], 2)
    
    logger.info(f"Budget estimated: 2yr=${budget['short_term_2yr']['total']:,.0f}, 5yr=${budget['medium_term_5yr']['total']:,.0f}, 10yr=${budget['long_term_10yr']['total']:,.0f}")
    return budget

async def _create_implementation_phases(
    projects: List[Dict],
    budget: Dict,
    planning_horizon: str
) -> Dict[str, Any]:
    """Create phased implementation plan"""
    
    phases = {
        'phase_1_immediate': {
            'timeframe': '0-2 years',
            'projects': [],
            'total_cost': 0,
            'project_count': 0
        },
        'phase_2_medium_term': {
            'timeframe': '2-5 years',
            'projects': [],
            'total_cost': 0,
            'project_count': 0
        },
        'phase_3_long_term': {
            'timeframe': '5-10 years',
            'projects': [],
            'total_cost': 0,
            'project_count': 0
        }
    }
    
    for project in projects:
        phase = project.get('phase', 'MEDIUM_TERM')
        priority = project['priority']
        
        # Phase 1: Immediate (CRITICAL and HIGH priority SHORT_TERM)
        if phase == 'SHORT_TERM' and priority in ['CRITICAL', 'HIGH']:
            phases['phase_1_immediate']['projects'].append({
                'project_id': project['project_id'],
                'description': project['description'],
                'category': project['category'],
                'priority': priority,
                'cost': project['estimated_cost'],
                'timeline_months': project['timeline_months']
            })
            phases['phase_1_immediate']['total_cost'] += project['estimated_cost']
            phases['phase_1_immediate']['project_count'] += 1
        
        # Phase 2: Medium-term (MEDIUM_TERM projects)
        elif phase == 'MEDIUM_TERM' or (phase == 'SHORT_TERM' and priority in ['MEDIUM', 'LOW']):
            phases['phase_2_medium_term']['projects'].append({
                'project_id': project['project_id'],
                'description': project['description'],
                'category': project['category'],
                'priority': priority,
                'cost': project['estimated_cost'],
                'timeline_months': project['timeline_months']
            })
            phases['phase_2_medium_term']['total_cost'] += project['estimated_cost']
            phases['phase_2_medium_term']['project_count'] += 1
        
        # Phase 3: Long-term (LONG_TERM projects)
        elif phase == 'LONG_TERM':
            phases['phase_3_long_term']['projects'].append({
                'project_id': project['project_id'],
                'description': project['description'],
                'category': project['category'],
                'priority': priority,
                'cost': project['estimated_cost'],
                'timeline_months': project['timeline_months']
            })
            phases['phase_3_long_term']['total_cost'] += project['estimated_cost']
            phases['phase_3_long_term']['project_count'] += 1
    
    # Limit projects per phase (top priority)
    for phase_key in phases:
        phases[phase_key]['projects'] = phases[phase_key]['projects'][:20]  # Max 20 projects per phase
        phases[phase_key]['total_cost'] = round(phases[phase_key]['total_cost'], 2)
    
    return phases

async def _identify_risk_hotspots(
    alerts: List[Dict],
    forecasts: List[Dict],
    environmental: List[Dict],
    priority_regions: List[Dict]
) -> List[Dict[str, Any]]:
    """Identify geographic risk hotspots"""
    
    hotspots = []
    
    # Aggregate risks by area
    area_risks = {}
    
    # Critical alerts
    for alert in alerts:
        if alert['severity'] in ['CRITICAL', 'HIGH']:
            asset_id = alert['asset_id']
            if asset_id not in area_risks:
                area_risks[asset_id] = {
                    'area_id': asset_id,
                    'risk_factors': [],
                    'risk_score': 0,
                    'critical_alerts': 0,
                    'infrastructure_at_risk': []
                }
            area_risks[asset_id]['critical_alerts'] += 1
            area_risks[asset_id]['risk_score'] += 20 if alert['severity'] == 'CRITICAL' else 10
            area_risks[asset_id]['infrastructure_at_risk'].append(alert['asset_type'])
            area_risks[asset_id]['risk_factors'].append(f"{alert['severity']} {alert['alert_type']}")
    
    # Poor infrastructure condition
    for forecast in forecasts:
        if forecast['current_condition'] < 50:
            asset_id = forecast['asset_id']
            if asset_id not in area_risks:
                area_risks[asset_id] = {
                    'area_id': asset_id,
                    'risk_factors': [],
                    'risk_score': 0,
                    'critical_alerts': 0,
                    'infrastructure_at_risk': []
                }
            area_risks[asset_id]['risk_score'] += 15
            area_risks[asset_id]['risk_factors'].append(f"Poor {forecast['asset_type']} condition")
    
    # Environmental risks
    for env in environmental:
        area_id = env['area_id']
        if area_id not in area_risks:
            area_risks[area_id] = {
                'area_id': area_id,
                'area_name': env['area_name'],
                'risk_factors': [],
                'risk_score': 0,
                'critical_alerts': 0,
                'infrastructure_at_risk': []
            }
        
        if env['heat_risk'] in ['CRITICAL', 'HIGH']:
            area_risks[area_id]['risk_score'] += 15
            area_risks[area_id]['risk_factors'].append(f"{env['heat_risk']} heat risk")
        
        if env['air_quality_index'] > 150:
            area_risks[area_id]['risk_score'] += 10
            area_risks[area_id]['risk_factors'].append(f"Poor air quality (AQI {env['air_quality_index']:.0f})")
        
        if env['critical_gaps'] > 0:
            area_risks[area_id]['risk_score'] += env['critical_gaps'] * 5
            area_risks[area_id]['risk_factors'].append(f"{env['critical_gaps']} critical service gaps")
    
    # Convert to list and sort by risk score
    for area_id, risk_data in area_risks.items():
        if risk_data['risk_score'] >= 30:  # Only include significant hotspots
            hotspots.append(risk_data)
    
    hotspots.sort(key=lambda x: x['risk_score'], reverse=True)
    
    # Limit to top 15 hotspots
    hotspots = hotspots[:15]
    
    logger.info(f"Identified {len(hotspots)} risk hotspots")
    return hotspots

async def _generate_strategic_recommendations(
    infrastructure_state: Dict,
    priority_regions: List[Dict],
    budget: Dict,
    risk_hotspots: List[Dict]
) -> List[str]:
    """Generate strategic recommendations for decision makers"""
    
    recommendations = []
    
    # Budget recommendations
    total_10yr = budget['long_term_10yr']['total']
    if total_10yr > 1000000000:  # > $1B
        recommendations.append(
            f"💰 Major infrastructure investment required: ${total_10yr/1e9:.2f}B over 10 years. "
            "Consider phased funding approach and PPP opportunities."
        )
    
    # Priority region recommendations
    critical_regions = [r for r in priority_regions if r['priority'] == 'CRITICAL']
    if len(critical_regions) > 0:
        recommendations.append(
            f"🚨 {len(critical_regions)} regions identified as CRITICAL priority. "
            "Immediate intervention required to prevent service disruption."
        )
    
    # Infrastructure condition recommendations
    alert_summary = infrastructure_state.get('alert_summary', {})
    critical_alerts = alert_summary.get('CRITICAL', 0)
    if critical_alerts > 10:
        recommendations.append(
            f"⚠️ {critical_alerts} CRITICAL infrastructure alerts active. "
            "Establish emergency response team and accelerate repair programs."
        )
    
    # Environmental recommendations
    env_summary = infrastructure_state.get('environmental_summary', {})
    heat_risk_areas = env_summary.get('critical_heat_risk_areas', 0)
    if heat_risk_areas > 5:
        recommendations.append(
            f"🌡️ {heat_risk_areas} areas with critical/high heat risk. "
            "Prioritize urban cooling initiatives and green infrastructure."
        )
    
    poor_air_quality = env_summary.get('poor_air_quality_areas', 0)
    if poor_air_quality > 3:
        recommendations.append(
            f"💨 {poor_air_quality} areas with poor air quality. "
            "Implement emission reduction and air quality improvement programs."
        )
    
    service_gaps = env_summary.get('total_service_gaps', 0)
    if service_gaps > 10:
        recommendations.append(
            f"🏥 {service_gaps} critical service gaps identified. "
            "Accelerate school, hospital, and park construction in underserved areas."
        )
    
    # Risk hotspot recommendations
    if len(risk_hotspots) > 0:
        top_hotspot = risk_hotspots[0]
        recommendations.append(
            f"📍 Highest risk area: {top_hotspot.get('area_name', top_hotspot['area_id'])} "
            f"(risk score: {top_hotspot['risk_score']}). Comprehensive intervention package recommended."
        )
    
    # Budget allocation recommendations
    repair_budget = budget['medium_term_5yr']['repair']
    replacement_budget = budget['medium_term_5yr']['replacement']
    expansion_budget = budget['medium_term_5yr']['expansion']
    
    if replacement_budget > repair_budget * 2:
        recommendations.append(
            "🔧 Replacement costs significantly exceed repair costs. "
            "Consider asset lifecycle management program to reduce future replacement needs."
        )
    
    if expansion_budget > (repair_budget + replacement_budget):
        recommendations.append(
            "📈 Expansion investments dominate budget. "
            "Ensure adequate maintenance funding to protect new investments."
        )
    
    # Regional balance recommendations
    if len(priority_regions) > 0:
        avg_score = sum(r['total_score'] for r in priority_regions) / len(priority_regions)
        high_disparity = any(r['total_score'] > avg_score * 2 for r in priority_regions)
        
        if high_disparity:
            recommendations.append(
                "⚖️ Significant regional disparities detected. "
                "Consider equity-focused investment approach to balance development."
            )
    
    # Long-term planning recommendations
    recommendations.append(
        "📊 Establish continuous monitoring and adaptive planning process. "
        "Review and update strategic plan annually based on actual progress and changing conditions."
    )
    
    # If few recommendations, add positive note
    if len(recommendations) < 5:
        recommendations.append(
            "✅ Infrastructure investments well-balanced across repair, replacement, and expansion. "
            "Current approach supports sustainable long-term infrastructure management."
        )
    
    return recommendations[:10]  # Limit to top 10 recommendations

async def _calculate_plan_confidence(
    forecasts: List[Dict],
    alerts: List[Dict],
    feasibility: List[Dict],
    environmental: List[Dict]
) -> float:
    """Calculate confidence score for the strategic plan"""
    
    confidence_factors = {
        'data_availability': 0,
        'data_recency': 0,
        'forecast_confidence': 0,
        'alert_confidence': 0,
        'environmental_confidence': 0
    }
    
    # Data availability (0-20 points)
    data_sources = sum([
        1 if len(forecasts) > 0 else 0,
        1 if len(alerts) > 0 else 0,
        1 if len(feasibility) > 0 else 0,
        1 if len(environmental) > 0 else 0
    ])
    confidence_factors['data_availability'] = (data_sources / 4) * 20
    
    # Data recency (0-20 points)
    now = datetime.now()
    recent_data_count = sum([
        1 if forecasts and any((now - f['forecast_date']).days < 30 for f in forecasts) else 0,
        1 if alerts and any((now - a['created_at']).days < 30 for a in alerts) else 0,
        1 if environmental and any((now - e['created_at']).days < 30 for e in environmental) else 0
    ])
    confidence_factors['data_recency'] = (recent_data_count / 3) * 20
    
    # Forecast confidence (0-20 points)
    if forecasts:
        avg_forecast_conf = sum(f.get('confidence', 0.5) for f in forecasts) / len(forecasts)
        confidence_factors['forecast_confidence'] = avg_forecast_conf * 20
    
    # Alert confidence (0-20 points)
    if alerts:
        avg_alert_conf = sum(a.get('confidence', 0.5) for a in alerts) / len(alerts)
        confidence_factors['alert_confidence'] = avg_alert_conf * 20
    
    # Environmental confidence (0-20 points)
    # Environmental analyses typically have good confidence
    if environmental:
        confidence_factors['environmental_confidence'] = 15
    
    total_confidence = sum(confidence_factors.values())
    confidence_score = min(total_confidence / 100, 0.95)  # Cap at 0.95
    
    return round(confidence_score, 3)

# ============================================================================
# DATABASE PERSISTENCE
# ============================================================================

async def save_strategic_plan(
    conn: asyncpg.Connection,
    strategic_plan: Dict[str, Any]
) -> str:
    """Save strategic plan to database"""
    
    try:
        plan_id = strategic_plan['plan_id']
        
        await conn.execute(
            """
            INSERT INTO strategic_infrastructure_plans (
                plan_id,
                region_id,
                planning_horizon,
                forecast_period,
                estimated_repair_budget,
                estimated_replacement_budget,
                estimated_expansion_budget,
                estimated_environmental_budget,
                total_estimated_budget,
                priority_projects,
                risk_hotspots,
                recommended_investments,
                implementation_phases,
                confidence_score,
                data_sources,
                generated_at,
                created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, NOW())
            """,
            plan_id,
            strategic_plan['region_id'],
            strategic_plan['planning_horizon'],
            strategic_plan['planning_horizon'],  # forecast_period
            strategic_plan['budget_forecast']['long_term_10yr']['repair'] if strategic_plan['planning_horizon'] == '10_years' else strategic_plan['budget_forecast']['medium_term_5yr']['repair'],
            strategic_plan['budget_forecast']['long_term_10yr']['replacement'] if strategic_plan['planning_horizon'] == '10_years' else strategic_plan['budget_forecast']['medium_term_5yr']['replacement'],
            strategic_plan['budget_forecast']['long_term_10yr']['expansion'] if strategic_plan['planning_horizon'] == '10_years' else strategic_plan['budget_forecast']['medium_term_5yr']['expansion'],
            strategic_plan['budget_forecast']['long_term_10yr']['environmental_mitigation'] if strategic_plan['planning_horizon'] == '10_years' else strategic_plan['budget_forecast']['medium_term_5yr']['environmental_mitigation'],
            strategic_plan['budget_forecast']['long_term_10yr']['total'] if strategic_plan['planning_horizon'] == '10_years' else strategic_plan['budget_forecast']['medium_term_5yr']['total'],
            json.dumps(strategic_plan['investment_projects'][:50]),  # Store top 50 projects
            json.dumps(strategic_plan['risk_hotspots']),
            json.dumps(strategic_plan['recommendations']),
            json.dumps(strategic_plan['implementation_phases']),
            strategic_plan['confidence_score'],
            json.dumps(strategic_plan['data_sources']),
            datetime.fromisoformat(strategic_plan['generated_at'])
        )
        
        logger.info(f"Strategic plan saved to database: {plan_id}")
        return plan_id
        
    except Exception as e:
        logger.error(f"Error saving strategic plan: {e}", exc_info=True)
        raise

# ============================================================================
# QUERY FUNCTIONS
# ============================================================================

async def get_latest_strategic_plan(
    conn: asyncpg.Connection,
    region_id: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Retrieve latest strategic plan from database"""
    
    try:
        if region_id:
            row = await conn.fetchrow(
                """
                SELECT * FROM strategic_infrastructure_plans
                WHERE region_id = $1
                ORDER BY created_at DESC
                LIMIT 1
                """,
                region_id
            )
        else:
            row = await conn.fetchrow(
                """
                SELECT * FROM strategic_infrastructure_plans
                WHERE region_id = 'ALL_REGIONS'
                ORDER BY created_at DESC
                LIMIT 1
                """
            )
        
        if not row:
            return None
        
        return dict(row)
        
    except Exception as e:
        logger.error(f"Error retrieving strategic plan: {e}")
        return None

logger.info("✓ Strategic Infrastructure Planning Engine initialized")
