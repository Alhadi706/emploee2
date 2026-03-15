"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧠 AI DECISION INTELLIGENCE ENGINE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Phase 27 Implementation
AI-powered strategic decision intelligence for infrastructure planning, city management,
and operational optimization.

Core Features:
✓ Strategic Decision Models - Infrastructure, service gaps, risk mitigation, growth, optimization
✓ Intelligent Recommendations - Data-driven suggestions with impact scoring
✓ Multi-Factor Analysis - Cost efficiency, risk reduction, population benefit
✓ Future Prediction - Anticipate city needs and growth patterns
✓ Feedback Learning - Improve recommendations based on outcomes
✓ Integration Hub - Connect with Data Lake, Digital Twin, Scenario Simulation

Decision Models:
- Infrastructure Investment: Identify optimal infrastructure projects
- Service Gap Detection: Find underserved areas and populations
- Risk Mitigation: Prioritize risk reduction initiatives
- Urban Growth: Predict and plan for city expansion
- Resource Optimization: Maximize efficiency of city resources

Author: Digital Platform Team
Version: 1.0.0
Created: March 7, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import asyncpg
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass, asdict
import numpy as np
from decimal import Decimal

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class DecisionModelType(str, Enum):
    """Types of decision models"""
    INFRASTRUCTURE_INVESTMENT = "infrastructure_investment"
    SERVICE_GAP_DETECTION = "service_gap_detection"
    RISK_MITIGATION = "risk_mitigation"
    URBAN_GROWTH = "urban_growth"
    RESOURCE_OPTIMIZATION = "resource_optimization"
    BUDGET_ALLOCATION = "budget_allocation"
    MAINTENANCE_PRIORITIZATION = "maintenance_prioritization"

class RecommendationPriority(str, Enum):
    """Recommendation priority levels"""
    CRITICAL = "critical"  # Immediate action required
    HIGH = "high"          # Action within 3 months
    MEDIUM = "medium"      # Action within 6 months
    LOW = "low"            # Consider for future
    OPTIONAL = "optional"  # Nice to have

class RecommendationStatus(str, Enum):
    """Status of recommendations"""
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"

class ImpactCategory(str, Enum):
    """Categories of impact"""
    INFRASTRUCTURE = "infrastructure"
    SERVICE_DELIVERY = "service_delivery"
    FINANCIAL = "financial"
    ENVIRONMENTAL = "environmental"
    SOCIAL = "social"
    ECONOMIC = "economic"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA CLASSES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class DecisionInputs:
    """Input data for decision models"""
    tenant_id: str
    model_type: DecisionModelType
    input_data: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None
    constraints: Optional[Dict[str, Any]] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

@dataclass
class RecommendationScore:
    """Scoring metrics for recommendations"""
    impact_score: float  # 0-100: Expected impact magnitude
    cost_efficiency: float  # 0-100: Value for money
    risk_reduction: float  # 0-100: Risk mitigation level
    population_benefit: float  # 0-100: Number of beneficiaries
    feasibility: float  # 0-100: Implementation feasibility
    urgency: float  # 0-100: Time sensitivity
    
    def overall_score(self) -> float:
        """Calculate weighted overall score"""
        return (
            self.impact_score * 0.25 +
            self.cost_efficiency * 0.20 +
            self.risk_reduction * 0.20 +
            self.population_benefit * 0.20 +
            self.feasibility * 0.10 +
            self.urgency * 0.05
        )

@dataclass
class Recommendation:
    """AI-generated recommendation"""
    recommendation_id: str
    model_type: DecisionModelType
    title: str
    description: str
    priority: RecommendationPriority
    scores: RecommendationScore
    estimated_cost: Decimal
    estimated_duration: int  # days
    affected_population: int
    impact_categories: List[ImpactCategory]
    implementation_steps: List[str]
    risks: List[str]
    dependencies: List[str]
    alternative_options: Optional[List[Dict[str, Any]]] = None
    supporting_data: Optional[Dict[str, Any]] = None

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AI DECISION INTELLIGENCE ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AIDecisionEngine:
    """
    AI Decision Intelligence Engine
    
    Generates strategic recommendations for city management and infrastructure planning.
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.logger = logging.getLogger(__name__)
        
        # Model configurations
        self.model_configs = {
            DecisionModelType.INFRASTRUCTURE_INVESTMENT: {
                "weight_impact": 0.30,
                "weight_cost": 0.25,
                "weight_population": 0.25,
                "weight_urgency": 0.20
            },
            DecisionModelType.SERVICE_GAP_DETECTION: {
                "gap_threshold": 0.3,  # 30% below target
                "population_threshold": 1000,
                "priority_underserved": True
            },
            DecisionModelType.RISK_MITIGATION: {
                "risk_threshold": 0.7,  # 70%+ risk level
                "cost_effectiveness_weight": 0.35,
                "impact_weight": 0.65
            },
            DecisionModelType.URBAN_GROWTH: {
                "growth_horizon_years": 10,
                "confidence_threshold": 0.75,
                "capacity_buffer": 0.2  # 20% buffer
            },
            DecisionModelType.RESOURCE_OPTIMIZATION: {
                "efficiency_threshold": 0.7,
                "roi_minimum": 1.5,
                "payback_period_max": 36  # months
            }
        }
        
        self.logger.info("AI Decision Intelligence Engine initialized")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DECISION MODELS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def infrastructure_investment_model(
        self,
        tenant_id: str,
        inputs: Dict[str, Any]
    ) -> List[Recommendation]:
        """
        Infrastructure Investment Decision Model
        
        Analyzes city data to recommend optimal infrastructure investments.
        Considers:
        - Current infrastructure condition
        - Population growth projections
        - Service demand patterns
        - Budget constraints
        - Strategic priorities
        
        Args:
            tenant_id: City/tenant identifier
            inputs: Model inputs including budget, priorities, constraints
            
        Returns:
            List of infrastructure investment recommendations
        """
        try:
            self.logger.info(f"Running infrastructure investment model for tenant {tenant_id}")
            
            recommendations = []
            
            # Get current infrastructure data
            async with self.db_pool.acquire() as conn:
                # Get aging infrastructure
                aging_assets = await conn.fetch("""
                    SELECT 
                        asset_type,
                        COUNT(*) as count,
                        AVG(age_years) as avg_age,
                        AVG(condition_score) as avg_condition,
                        SUM(estimated_replacement_cost) as total_cost
                    FROM assets
                    WHERE tenant_id = $1 
                    AND condition_score < 60
                    GROUP BY asset_type
                    ORDER BY avg_condition ASC, total_cost DESC
                """, tenant_id)
                
                # Get population growth areas
                growth_areas = await conn.fetch("""
                    SELECT 
                        district,
                        current_population,
                        projected_population_5y,
                        growth_rate,
                        infrastructure_capacity
                    FROM population_projections
                    WHERE tenant_id = $1
                    AND growth_rate > 0.05
                    ORDER BY growth_rate DESC
                """, tenant_id)
                
                # Get service demand data
                service_demand = await conn.fetch("""
                    SELECT 
                        service_type,
                        demand_level,
                        capacity_utilization,
                        wait_times,
                        satisfaction_score
                    FROM service_metrics
                    WHERE tenant_id = $1
                    AND capacity_utilization > 0.85
                """, tenant_id)
            
            # Recommendation 1: Replace aging critical infrastructure
            if aging_assets:
                for asset in aging_assets[:3]:  # Top 3 priorities
                    impact_score = self._calculate_infrastructure_impact(
                        asset['avg_condition'],
                        asset['count'],
                        "critical"
                    )
                    
                    cost_efficiency = self._calculate_cost_efficiency(
                        float(asset['total_cost']),
                        asset['count'],
                        impact_score
                    )
                    
                    rec = Recommendation(
                        recommendation_id=f"INF-{tenant_id}-{asset['asset_type']}-{datetime.now().strftime('%Y%m%d')}",
                        model_type=DecisionModelType.INFRASTRUCTURE_INVESTMENT,
                        title=f"Replace Aging {asset['asset_type'].replace('_', ' ').title()}",
                        description=f"Replace {asset['count']} aging {asset['asset_type']} assets with average condition score of {asset['avg_condition']:.1f}/100. Current infrastructure poses reliability and safety risks.",
                        priority=self._determine_priority(impact_score, asset['avg_condition']),
                        scores=RecommendationScore(
                            impact_score=impact_score,
                            cost_efficiency=cost_efficiency,
                            risk_reduction=85.0,
                            population_benefit=70.0,
                            feasibility=75.0,
                            urgency=self._calculate_urgency(asset['avg_condition'])
                        ),
                        estimated_cost=Decimal(str(asset['total_cost'])),
                        estimated_duration=365,
                        affected_population=inputs.get('total_population', 100000) // 10,
                        impact_categories=[
                            ImpactCategory.INFRASTRUCTURE,
                            ImpactCategory.SERVICE_DELIVERY
                        ],
                        implementation_steps=[
                            "Conduct detailed infrastructure assessment",
                            "Develop replacement timeline and budget",
                            "Secure funding and approvals",
                            "Execute phased replacement program",
                            "Monitor performance and citizen feedback"
                        ],
                        risks=[
                            "Budget overruns",
                            "Service disruptions during replacement",
                            "Contractor delays"
                        ],
                        dependencies=[
                            "Budget approval",
                            "Engineering assessments",
                            "Procurement process"
                        ],
                        supporting_data={
                            "asset_type": asset['asset_type'],
                            "asset_count": asset['count'],
                            "avg_age": float(asset['avg_age']),
                            "avg_condition": float(asset['avg_condition']),
                            "total_cost": float(asset['total_cost'])
                        }
                    )
                    recommendations.append(rec)
            
            # Recommendation 2: Expand infrastructure in growth areas
            if growth_areas:
                for area in growth_areas[:2]:  # Top 2 growth areas
                    population_increase = area['projected_population_5y'] - area['current_population']
                    capacity_gap = population_increase - area['infrastructure_capacity']
                    
                    if capacity_gap > 0:
                        impact_score = min(95.0, (capacity_gap / area['current_population']) * 100)
                        
                        rec = Recommendation(
                            recommendation_id=f"INF-GROWTH-{tenant_id}-{area['district']}-{datetime.now().strftime('%Y%m%d')}",
                            model_type=DecisionModelType.INFRASTRUCTURE_INVESTMENT,
                            title=f"Expand Infrastructure in {area['district']}",
                            description=f"Expand infrastructure to accommodate {population_increase:,} new residents expected in {area['district']}. Current capacity insufficient for projected growth of {area['growth_rate']*100:.1f}%.",
                            priority=RecommendationPriority.HIGH,
                            scores=RecommendationScore(
                                impact_score=impact_score,
                                cost_efficiency=70.0,
                                risk_reduction=60.0,
                                population_benefit=min(95.0, (population_increase / area['current_population']) * 100),
                                feasibility=65.0,
                                urgency=75.0
                            ),
                            estimated_cost=Decimal(str(capacity_gap * 5000)),  # $5k per capita
                            estimated_duration=730,  # 2 years
                            affected_population=population_increase,
                            impact_categories=[
                                ImpactCategory.INFRASTRUCTURE,
                                ImpactCategory.SOCIAL,
                                ImpactCategory.ECONOMIC
                            ],
                            implementation_steps=[
                                "Conduct detailed growth and needs analysis",
                                "Design infrastructure expansion plan",
                                "Secure land and permits",
                                "Phase construction to match growth timeline",
                                "Ensure coordination with utilities and services"
                            ],
                            risks=[
                                "Growth projections may not materialize",
                                "Land acquisition challenges",
                                "Environmental concerns"
                            ],
                            dependencies=[
                                "Urban planning approval",
                                "Environmental impact assessment",
                                "Multi-year budget commitment"
                            ],
                            supporting_data={
                                "district": area['district'],
                                "current_population": area['current_population'],
                                "projected_population": area['projected_population_5y'],
                                "growth_rate": float(area['growth_rate']),
                                "capacity_gap": capacity_gap
                            }
                        )
                        recommendations.append(rec)
            
            # Recommendation 3: Upgrade overutilized services
            if service_demand:
                for service in service_demand[:2]:
                    if service['capacity_utilization'] > 0.85:
                        rec = Recommendation(
                            recommendation_id=f"INF-SERVICE-{tenant_id}-{service['service_type']}-{datetime.now().strftime('%Y%m%d')}",
                            model_type=DecisionModelType.INFRASTRUCTURE_INVESTMENT,
                            title=f"Expand {service['service_type'].replace('_', ' ').title()} Capacity",
                            description=f"Increase capacity for {service['service_type']} currently at {service['capacity_utilization']*100:.1f}% utilization. Wait times and satisfaction scores indicate urgent need.",
                            priority=RecommendationPriority.HIGH if service['capacity_utilization'] > 0.95 else RecommendationPriority.MEDIUM,
                            scores=RecommendationScore(
                                impact_score=min(95.0, service['capacity_utilization'] * 100),
                                cost_efficiency=75.0,
                                risk_reduction=70.0,
                                population_benefit=80.0,
                                feasibility=80.0,
                                urgency=min(95.0, service['capacity_utilization'] * 100)
                            ),
                            estimated_cost=Decimal("2500000"),
                            estimated_duration=180,
                            affected_population=inputs.get('total_population', 100000) // 5,
                            impact_categories=[
                                ImpactCategory.SERVICE_DELIVERY,
                                ImpactCategory.SOCIAL
                            ],
                            implementation_steps=[
                                "Assess current capacity bottlenecks",
                                "Design capacity expansion solution",
                                "Procure additional resources/facilities",
                                "Train staff and implement changes",
                                "Monitor service level improvements"
                            ],
                            risks=[
                                "Demand may continue to outpace capacity",
                                "Staff recruitment challenges"
                            ],
                            dependencies=[
                                "Budget allocation",
                                "Facility availability",
                                "Staff hiring and training"
                            ],
                            supporting_data={
                                "service_type": service['service_type'],
                                "utilization": float(service['capacity_utilization']),
                                "satisfaction": float(service['satisfaction_score'])
                            }
                        )
                        recommendations.append(rec)
            
            # Store recommendations in database
            await self._store_recommendations(tenant_id, recommendations)
            
            self.logger.info(f"Generated {len(recommendations)} infrastructure investment recommendations")
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error in infrastructure investment model: {e}")
            return []

    async def service_gap_detection_model(
        self,
        tenant_id: str,
        inputs: Dict[str, Any]
    ) -> List[Recommendation]:
        """
        Service Gap Detection Model
        
        Identifies underserved areas and populations lacking adequate services.
        Analyzes:
        - Service coverage by district
        - Access times and distances
        - Service quality metrics
        - Demographic equity
        - Citizen complaints and feedback
        
        Args:
            tenant_id: City/tenant identifier
            inputs: Model inputs
            
        Returns:
            List of recommendations to address service gaps
        """
        try:
            self.logger.info(f"Running service gap detection model for tenant {tenant_id}")
            
            recommendations = []
            
            async with self.db_pool.acquire() as conn:
                # Detect geographic service gaps
                service_gaps = await conn.fetch("""
                    SELECT 
                        district,
                        service_type,
                        population,
                        service_count,
                        avg_access_time_minutes,
                        coverage_ratio,
                        complaint_rate
                    FROM service_coverage_analysis
                    WHERE tenant_id = $1
                    AND coverage_ratio < 0.7
                    ORDER BY coverage_ratio ASC, population DESC
                    LIMIT 5
                """, tenant_id)
                
                # Detect demographic gaps
                demographic_gaps = await conn.fetch("""
                    SELECT 
                        demographic_group,
                        service_type,
                        access_rate,
                        satisfaction_score,
                        barrier_factors
                    FROM demographic_service_analysis
                    WHERE tenant_id = $1
                    AND access_rate < 0.6
                    ORDER BY access_rate ASC
                    LIMIT 3
                """, tenant_id)
            
            # Generate geographic gap recommendations
            for gap in service_gaps:
                gap_severity = 1.0 - gap['coverage_ratio']
                
                rec = Recommendation(
                    recommendation_id=f"GAP-GEO-{tenant_id}-{gap['district']}-{gap['service_type']}-{datetime.now().strftime('%Y%m%d')}",
                    model_type=DecisionModelType.SERVICE_GAP_DETECTION,
                    title=f"Address {gap['service_type'].replace('_', ' ').title()} Gap in {gap['district']}",
                    description=f"Establish additional {gap['service_type']} facilities in {gap['district']} where {gap['population']:,} residents have only {gap['coverage_ratio']*100:.1f}% coverage. Average access time is {gap['avg_access_time_minutes']:.0f} minutes.",
                    priority=self._determine_priority_from_gap(gap_severity),
                    scores=RecommendationScore(
                        impact_score=min(95.0, gap_severity * 150),
                        cost_efficiency=65.0,
                        risk_reduction=50.0,
                        population_benefit=min(95.0, (gap['population'] / 10000) * 50),
                        feasibility=70.0,
                        urgency=min(90.0, gap_severity * 120)
                    ),
                    estimated_cost=Decimal("1500000"),
                    estimated_duration=240,
                    affected_population=gap['population'],
                    impact_categories=[
                        ImpactCategory.SERVICE_DELIVERY,
                        ImpactCategory.SOCIAL
                    ],
                    implementation_steps=[
                        f"Identify optimal location in {gap['district']}",
                        "Assess facility requirements and staffing needs",
                        "Secure location and necessary permits",
                        "Establish new service facility",
                        "Launch community outreach and education campaign"
                    ],
                    risks=[
                        "Community resistance to new facilities",
                        "Difficulty finding suitable locations",
                        "Staffing challenges"
                    ],
                    dependencies=[
                        "Real estate availability",
                        "Budget approval",
                        "Staff recruitment"
                    ],
                    supporting_data={
                        "district": gap['district'],
                        "service_type": gap['service_type'],
                        "population": gap['population'],
                        "current_coverage": float(gap['coverage_ratio']),
                        "avg_access_time": float(gap['avg_access_time_minutes'])
                    }
                )
                recommendations.append(rec)
            
            # Generate demographic gap recommendations
            for gap in demographic_gaps:
                rec = Recommendation(
                    recommendation_id=f"GAP-DEMO-{tenant_id}-{gap['demographic_group']}-{gap['service_type']}-{datetime.now().strftime('%Y%m%d')}",
                    model_type=DecisionModelType.SERVICE_GAP_DETECTION,
                    title=f"Improve {gap['service_type'].replace('_', ' ').title()} Access for {gap['demographic_group']}",
                    description=f"Address service barriers preventing {gap['demographic_group']} from accessing {gap['service_type']}. Current access rate is only {gap['access_rate']*100:.1f}% with satisfaction score of {gap['satisfaction_score']:.1f}/100.",
                    priority=RecommendationPriority.HIGH if gap['access_rate'] < 0.4 else RecommendationPriority.MEDIUM,
                    scores=RecommendationScore(
                        impact_score=min(90.0, (1 - gap['access_rate']) * 150),
                        cost_efficiency=75.0,
                        risk_reduction=40.0,
                        population_benefit=85.0,
                        feasibility=75.0,
                        urgency=70.0
                    ),
                    estimated_cost=Decimal("500000"),
                    estimated_duration=120,
                    affected_population=inputs.get('total_population', 100000) // 20,
                    impact_categories=[
                        ImpactCategory.SOCIAL,
                        ImpactCategory.SERVICE_DELIVERY
                    ],
                    implementation_steps=[
                        "Conduct barrier analysis with community engagement",
                        "Design targeted intervention program",
                        "Implement accessibility improvements",
                        "Launch targeted outreach campaign",
                        "Monitor access rate improvements"
                    ],
                    risks=[
                        "Cultural or language barriers may persist",
                        "Limited uptake despite improvements"
                    ],
                    dependencies=[
                        "Community partnerships",
                        "Multilingual staff/materials",
                        "Program budget"
                    ],
                    supporting_data={
                        "demographic_group": gap['demographic_group'],
                        "service_type": gap['service_type'],
                        "access_rate": float(gap['access_rate']),
                        "satisfaction": float(gap['satisfaction_score'])
                    }
                )
                recommendations.append(rec)
            
            await self._store_recommendations(tenant_id, recommendations)
            
            self.logger.info(f"Generated {len(recommendations)} service gap recommendations")
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error in service gap detection model: {e}")
            return []

    async def risk_mitigation_model(
        self,
        tenant_id: str,
        inputs: Dict[str, Any]
    ) -> List[Recommendation]:
        """
        Risk Mitigation Decision Model
        
        Identifies and prioritizes risk reduction initiatives.
        Analyzes:
        - Infrastructure risks
        - Environmental hazards
        - Public safety concerns
        - Financial risks
        - Operational vulnerabilities
        
        Args:
            tenant_id: City/tenant identifier
            inputs: Model inputs
            
        Returns:
            List of risk mitigation recommendations
        """
        try:
            self.logger.info(f"Running risk mitigation model for tenant {tenant_id}")
            
            recommendations = []
            
            async with self.db_pool.acquire() as conn:
                # Get high-risk infrastructure
                infrastructure_risks = await conn.fetch("""
                    SELECT 
                        asset_id,
                        asset_type,
                        risk_level,
                        risk_factors,
                        failure_probability,
                        impact_if_failure,
                        mitigation_cost
                    FROM infrastructure_risk_assessment
                    WHERE tenant_id = $1
                    AND risk_level >= 0.7
                    ORDER BY (failure_probability * impact_if_failure) DESC
                    LIMIT 5
                """, tenant_id)
                
                # Get public safety risks
                safety_risks = await conn.fetch("""
                    SELECT 
                        risk_type,
                        location,
                        severity_score,
                        affected_population,
                        incident_frequency,
                        mitigation_options
                    FROM public_safety_risks
                    WHERE tenant_id = $1
                    AND severity_score >= 70
                    ORDER BY severity_score DESC
                    LIMIT 3
                """, tenant_id)
            
            # Infrastructure risk recommendations
            for risk in infrastructure_risks:
                expected_loss = risk['failure_probability'] * risk['impact_if_failure']
                
                rec = Recommendation(
                    recommendation_id=f"RISK-INF-{tenant_id}-{risk['asset_id']}-{datetime.now().strftime('%Y%m%d')}",
                    model_type=DecisionModelType.RISK_MITIGATION,
                    title=f"Mitigate {risk['asset_type'].replace('_', ' ').title()} Failure Risk",
                    description=f"Address high-risk {risk['asset_type']} (Asset ID: {risk['asset_id']}) with {risk['failure_probability']*100:.1f}% failure probability and potential impact of ${risk['impact_if_failure']:,.0f}.",
                    priority=RecommendationPriority.CRITICAL if risk['risk_level'] > 0.85 else RecommendationPriority.HIGH,
                    scores=RecommendationScore(
                        impact_score=85.0,
                        cost_efficiency=self._calculate_risk_roi(
                            float(risk['mitigation_cost']),
                            expected_loss
                        ),
                        risk_reduction=min(95.0, risk['risk_level'] * 100),
                        population_benefit=60.0,
                        feasibility=70.0,
                        urgency=min(95.0, risk['failure_probability'] * 150)
                    ),
                    estimated_cost=Decimal(str(risk['mitigation_cost'])),
                    estimated_duration=90,
                    affected_population=inputs.get('total_population', 100000) // 50,
                    impact_categories=[
                        ImpactCategory.INFRASTRUCTURE,
                        ImpactCategory.FINANCIAL
                    ],
                    implementation_steps=[
                        "Conduct detailed risk and engineering assessment",
                        "Design mitigation solution",
                        "Schedule implementation to minimize disruption",
                        "Execute mitigation work",
                        "Verify risk reduction through testing"
                    ],
                    risks=[
                        "Failure may occur before mitigation complete",
                        "Mitigation may be more complex than estimated"
                    ],
                    dependencies=[
                        "Technical expertise",
                        "Budget allocation",
                        "Service continuity plan"
                    ],
                    supporting_data={
                        "asset_id": risk['asset_id'],
                        "asset_type": risk['asset_type'],
                        "risk_level": float(risk['risk_level']),
                        "failure_probability": float(risk['failure_probability']),
                        "expected_loss": float(expected_loss)
                    }
                )
                recommendations.append(rec)
            
            # Public safety risk recommendations
            for risk in safety_risks:
                rec = Recommendation(
                    recommendation_id=f"RISK-SAFETY-{tenant_id}-{risk['risk_type']}-{datetime.now().strftime('%Y%m%d')}",
                    model_type=DecisionModelType.RISK_MITIGATION,
                    title=f"Address {risk['risk_type'].replace('_', ' ').title()} Risk at {risk['location']}",
                    description=f"Implement safety measures to reduce {risk['risk_type']} incidents at {risk['location']}. Current severity score is {risk['severity_score']:.0f}/100 with {risk['incident_frequency']} incidents per year affecting {risk['affected_population']:,} residents.",
                    priority=RecommendationPriority.CRITICAL if risk['severity_score'] > 85 else RecommendationPriority.HIGH,
                    scores=RecommendationScore(
                        impact_score=min(95.0, risk['severity_score']),
                        cost_efficiency=70.0,
                        risk_reduction=80.0,
                        population_benefit=min(90.0, (risk['affected_population'] / 1000) * 20),
                        feasibility=75.0,
                        urgency=85.0
                    ),
                    estimated_cost=Decimal("750000"),
                    estimated_duration=120,
                    affected_population=risk['affected_population'],
                    impact_categories=[
                        ImpactCategory.SOCIAL,
                        ImpactCategory.INFRASTRUCTURE
                    ],
                    implementation_steps=[
                        "Conduct comprehensive safety audit",
                        "Engage community in solution design",
                        "Implement physical safety improvements",
                        "Launch safety awareness campaign",
                        "Monitor incident rates"
                    ],
                    risks=[
                        "Community behavior may not change immediately",
                        "Incidents may shift to other locations"
                    ],
                    dependencies=[
                        "Community cooperation",
                        "Multi-agency coordination",
                        "Ongoing monitoring budget"
                    ],
                    supporting_data={
                        "risk_type": risk['risk_type'],
                        "location": risk['location'],
                        "severity": float(risk['severity_score']),
                        "frequency": risk['incident_frequency']
                    }
                )
                recommendations.append(rec)
            
            await self._store_recommendations(tenant_id, recommendations)
            
            self.logger.info(f"Generated {len(recommendations)} risk mitigation recommendations")
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error in risk mitigation model: {e}")
            return []

    async def urban_growth_model(
        self,
        tenant_id: str,
        inputs: Dict[str, Any]
    ) -> List[Recommendation]:
        """
        Urban Growth Decision Model
        
        Predicts city growth patterns and recommends proactive infrastructure planning.
        Analyzes:
        - Population growth trends
        - Economic development indicators
        - Land use patterns
        - Transportation networks
        - Environmental constraints
        
        Args:
            tenant_id: City/tenant identifier
            inputs: Model inputs including growth scenarios
            
        Returns:
            List of growth-related recommendations
        """
        try:
            self.logger.info(f"Running urban growth model for tenant {tenant_id}")
            
            recommendations = []
            horizon_years = inputs.get('horizon_years', 10)
            
            async with self.db_pool.acquire() as conn:
                # Get growth projections
                growth_data = await conn.fetchrow("""
                    SELECT 
                        current_population,
                        projected_population,
                        growth_rate,
                        land_area_sq_km,
                        developed_area_percentage
                    FROM city_metrics
                    WHERE tenant_id = $1
                """, tenant_id)
                
                # Get capacity analysis
                capacity_data = await conn.fetch("""
                    SELECT 
                        infrastructure_type,
                        current_capacity,
                        projected_demand,
                        capacity_gap,
                        expansion_cost_per_unit
                    FROM infrastructure_capacity_analysis
                    WHERE tenant_id = $1
                    AND capacity_gap > 0
                    ORDER BY capacity_gap DESC
                """, tenant_id)
            
            if growth_data:
                population_increase = growth_data['projected_population'] - growth_data['current_population']
                
                # Recommendation: Strategic growth planning
                rec = Recommendation(
                    recommendation_id=f"GROWTH-PLAN-{tenant_id}-{datetime.now().strftime('%Y%m%d')}",
                    model_type=DecisionModelType.URBAN_GROWTH,
                    title=f"Comprehensive Growth Plan for {population_increase:,} New Residents",
                    description=f"Develop integrated urban growth plan to accommodate projected population increase of {population_increase:,} residents ({growth_data['growth_rate']*100:.1f}% growth) over next {horizon_years} years. Current development at {growth_data['developed_area_percentage']:.1f}% of available land.",
                    priority=RecommendationPriority.HIGH,
                    scores=RecommendationScore(
                        impact_score=90.0,
                        cost_efficiency=70.0,
                        risk_reduction=75.0,
                        population_benefit=95.0,
                        feasibility=65.0,
                        urgency=80.0
                    ),
                    estimated_cost=Decimal(str(population_increase * 10000)),  # $10k per capita
                    estimated_duration=365 * horizon_years,
                    affected_population=population_increase,
                    impact_categories=[
                        ImpactCategory.INFRASTRUCTURE,
                        ImpactCategory.SOCIAL,
                        ImpactCategory.ECONOMIC,
                        ImpactCategory.ENVIRONMENTAL
                    ],
                    implementation_steps=[
                        "Conduct comprehensive growth impact analysis",
                        "Develop integrated master plan with community input",
                        "Phase infrastructure investments to match growth timeline",
                        "Implement smart growth policies and zoning",
                        "Monitor and adjust plan based on actual growth patterns"
                    ],
                    risks=[
                        "Growth may not materialize as projected",
                        "Infrastructure may not keep pace with growth",
                        "Environmental degradation concerns"
                    ],
                    dependencies=[
                        "Multi-year budget commitment",
                        "Political will and consistency",
                        "Regional coordination"
                    ],
                    supporting_data={
                        "current_population": growth_data['current_population'],
                        "projected_population": growth_data['projected_population'],
                        "growth_rate": float(growth_data['growth_rate']),
                        "horizon_years": horizon_years
                    }
                )
                recommendations.append(rec)
            
            # Capacity expansion recommendations
            for capacity in capacity_data[:3]:
                expansion_cost = capacity['expansion_cost_per_unit'] * capacity['capacity_gap']
                
                rec = Recommendation(
                    recommendation_id=f"GROWTH-CAP-{tenant_id}-{capacity['infrastructure_type']}-{datetime.now().strftime('%Y%m%d')}",
                    model_type=DecisionModelType.URBAN_GROWTH,
                    title=f"Expand {capacity['infrastructure_type'].replace('_', ' ').title()} Capacity",
                    description=f"Increase {capacity['infrastructure_type']} capacity by {capacity['capacity_gap']:,.0f} units to meet projected demand of {capacity['projected_demand']:,.0f} units. Current capacity of {capacity['current_capacity']:,.0f} units insufficient for growth.",
                    priority=RecommendationPriority.HIGH,
                    scores=RecommendationScore(
                        impact_score=85.0,
                        cost_efficiency=65.0,
                        risk_reduction=70.0,
                        population_benefit=80.0,
                        feasibility=70.0,
                        urgency=75.0
                    ),
                    estimated_cost=Decimal(str(expansion_cost)),
                    estimated_duration=540,  # 18 months
                    affected_population=int(capacity['capacity_gap'] * 100),  # Estimate
                    impact_categories=[
                        ImpactCategory.INFRASTRUCTURE,
                        ImpactCategory.SERVICE_DELIVERY
                    ],
                    implementation_steps=[
                        "Design capacity expansion solution",
                        "Secure land and approvals",
                        "Phase construction to match demand growth",
                        "Ensure operational readiness",
                        "Monitor utilization and adjust capacity as needed"
                    ],
                    risks=[
                        "Demand projections may be inaccurate",
                        "Technology changes may affect requirements"
                    ],
                    dependencies=[
                        "Land availability",
                        "Multi-year funding",
                        "Regulatory approvals"
                    ],
                    supporting_data={
                        "infrastructure_type": capacity['infrastructure_type'],
                        "current_capacity": float(capacity['current_capacity']),
                        "projected_demand": float(capacity['projected_demand']),
                        "capacity_gap": float(capacity['capacity_gap'])
                    }
                )
                recommendations.append(rec)
            
            await self._store_recommendations(tenant_id, recommendations)
            
            self.logger.info(f"Generated {len(recommendations)} urban growth recommendations")
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error in urban growth model: {e}")
            return []

    async def resource_optimization_model(
        self,
        tenant_id: str,
        inputs: Dict[str, Any]
    ) -> List[Recommendation]:
        """
        Resource Optimization Decision Model
        
        Identifies opportunities to improve efficiency and reduce costs.
        Analyzes:
        - Resource utilization rates
        - Operational inefficiencies
        - Cost optimization opportunities
        - Technology improvements
        - Process automation potential
        
        Args:
            tenant_id: City/tenant identifier
            inputs: Model inputs
            
        Returns:
            List of resource optimization recommendations
        """
        try:
            self.logger.info(f"Running resource optimization model for tenant {tenant_id}")
            
            recommendations = []
            
            async with self.db_pool.acquire() as conn:
                # Get resource utilization data
                resource_data = await conn.fetch("""
                    SELECT 
                        resource_type,
                        total_capacity,
                        average_utilization,
                        peak_utilization,
                        cost_per_unit,
                        optimization_potential
                    FROM resource_utilization_analysis
                    WHERE tenant_id = $1
                    AND (average_utilization < 0.6 OR optimization_potential > 0.2)
                    ORDER BY optimization_potential DESC
                    LIMIT 5
                """, tenant_id)
                
                # Get cost reduction opportunities
                cost_opportunities = await conn.fetch("""
                    SELECT 
                        opportunity_type,
                        current_annual_cost,
                        potential_annual_savings,
                        implementation_cost,
                        payback_period_months,
                        risk_level
                    FROM cost_optimization_opportunities
                    WHERE tenant_id = $1
                    AND payback_period_months <= 36
                    ORDER BY potential_annual_savings DESC
                    LIMIT 3
                """, tenant_id)
            
            # Resource utilization recommendations
            for resource in resource_data:
                if resource['average_utilization'] < 0.6:
                    # Underutilization
                    rec = Recommendation(
                        recommendation_id=f"OPT-UTIL-{tenant_id}-{resource['resource_type']}-{datetime.now().strftime('%Y%m%d')}",
                        model_type=DecisionModelType.RESOURCE_OPTIMIZATION,
                        title=f"Optimize Underutilized {resource['resource_type'].replace('_', ' ').title()}",
                        description=f"Improve utilization of {resource['resource_type']} currently at {resource['average_utilization']*100:.1f}% average usage. Total capacity: {resource['total_capacity']:,.0f} units with optimization potential of {resource['optimization_potential']*100:.1f}%.",
                        priority=RecommendationPriority.MEDIUM,
                        scores=RecommendationScore(
                            impact_score=min(85.0, resource['optimization_potential'] * 200),
                            cost_efficiency=80.0,
                            risk_reduction=40.0,
                            population_benefit=60.0,
                            feasibility=85.0,
                            urgency=50.0
                        ),
                        estimated_cost=Decimal("200000"),
                        estimated_duration=90,
                        affected_population=0,  # Operational improvement
                        impact_categories=[
                            ImpactCategory.FINANCIAL,
                            ImpactCategory.INFRASTRUCTURE
                        ],
                        implementation_steps=[
                            "Conduct detailed utilization analysis",
                            "Identify root causes of underutilization",
                            "Implement optimization strategy (consolidation, reallocation, or disposal)",
                            "Monitor utilization improvements",
                            "Reinvest savings in high-priority needs"
                        ],
                        risks=[
                            "May need resources during peak periods",
                            "Change management challenges"
                        ],
                        dependencies=[
                            "Staff cooperation",
                            "Alternative resource availability"
                        ],
                        supporting_data={
                            "resource_type": resource['resource_type'],
                            "utilization": float(resource['average_utilization']),
                            "optimization_potential": float(resource['optimization_potential'])
                        }
                    )
                    recommendations.append(rec)
            
            # Cost reduction recommendations
            for opportunity in cost_opportunities:
                roi = (float(opportunity['potential_annual_savings']) * 5) / float(opportunity['implementation_cost'])
                
                rec = Recommendation(
                    recommendation_id=f"OPT-COST-{tenant_id}-{opportunity['opportunity_type']}-{datetime.now().strftime('%Y%m%d')}",
                    model_type=DecisionModelType.RESOURCE_OPTIMIZATION,
                    title=f"{opportunity['opportunity_type'].replace('_', ' ').title()} Cost Optimization",
                    description=f"Implement {opportunity['opportunity_type']} initiative to save ${opportunity['potential_annual_savings']:,.0f} annually. Current annual cost: ${opportunity['current_annual_cost']:,.0f}. Payback period: {opportunity['payback_period_months']} months.",
                    priority=RecommendationPriority.HIGH if opportunity['payback_period_months'] <= 12 else RecommendationPriority.MEDIUM,
                    scores=RecommendationScore(
                        impact_score=min(90.0, (opportunity['potential_annual_savings'] / opportunity['current_annual_cost']) * 200),
                        cost_efficiency=min(95.0, roi * 10),
                        risk_reduction=30.0,
                        population_benefit=50.0,
                        feasibility=80.0 if opportunity['risk_level'] < 0.5 else 60.0,
                        urgency=65.0
                    ),
                    estimated_cost=Decimal(str(opportunity['implementation_cost'])),
                    estimated_duration=int(opportunity['payback_period_months'] * 30),
                    affected_population=0,
                    impact_categories=[
                        ImpactCategory.FINANCIAL
                    ],
                    implementation_steps=[
                        "Conduct detailed cost-benefit analysis",
                        "Design implementation plan",
                        "Execute optimization initiative",
                        "Monitor cost savings",
                        "Scale successful approaches"
                    ],
                    risks=[
                        "Savings may not materialize as projected",
                        "Service quality concerns"
                    ],
                    dependencies=[
                        "Budget for implementation",
                        "Process change management"
                    ],
                    supporting_data={
                        "opportunity_type": opportunity['opportunity_type'],
                        "current_cost": float(opportunity['current_annual_cost']),
                        "annual_savings": float(opportunity['potential_annual_savings']),
                        "payback_months": opportunity['payback_period_months'],
                        "roi": roi
                    }
                )
                recommendations.append(rec)
            
            await self._store_recommendations(tenant_id, recommendations)
            
            self.logger.info(f"Generated {len(recommendations)} resource optimization recommendations")
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error in resource optimization model: {e}")
            return []

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # RECOMMENDATION GENERATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def generate_recommendations(
        self,
        tenant_id: str,
        model_types: Optional[List[DecisionModelType]] = None,
        inputs: Optional[Dict[str, Any]] = None
    ) -> Dict[str, List[Recommendation]]:
        """
        Generate AI-powered recommendations using specified models.
        
        Args:
            tenant_id: City/tenant identifier
            model_types: List of models to run (None = all models)
            inputs: Model inputs and constraints
            
        Returns:
            Dictionary mapping model type to recommendations
        """
        try:
            if model_types is None:
                model_types = list(DecisionModelType)
            
            if inputs is None:
                inputs = await self._get_default_inputs(tenant_id)
            
            results = {}
            
            for model_type in model_types:
                self.logger.info(f"Running model: {model_type.value}")
                
                if model_type == DecisionModelType.INFRASTRUCTURE_INVESTMENT:
                    recommendations = await self.infrastructure_investment_model(tenant_id, inputs)
                elif model_type == DecisionModelType.SERVICE_GAP_DETECTION:
                    recommendations = await self.service_gap_detection_model(tenant_id, inputs)
                elif model_type == DecisionModelType.RISK_MITIGATION:
                    recommendations = await self.risk_mitigation_model(tenant_id, inputs)
                elif model_type == DecisionModelType.URBAN_GROWTH:
                    recommendations = await self.urban_growth_model(tenant_id, inputs)
                elif model_type == DecisionModelType.RESOURCE_OPTIMIZATION:
                    recommendations = await self.resource_optimization_model(tenant_id, inputs)
                else:
                    recommendations = []
                
                results[model_type.value] = recommendations
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error generating recommendations: {e}")
            return {}

    async def get_recommendations(
        self,
        tenant_id: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Get stored recommendations with optional filters."""
        try:
            async with self.db_pool.acquire() as conn:
                query = """
                    SELECT * FROM decision_recommendations
                    WHERE tenant_id = $1
                """
                params = [tenant_id]
                
                if filters:
                    if 'priority' in filters:
                        query += f" AND priority = ${len(params) + 1}"
                        params.append(filters['priority'])
                    
                    if 'model_type' in filters:
                        query += f" AND model_type = ${len(params) + 1}"
                        params.append(filters['model_type'])
                    
                    if 'status' in filters:
                        query += f" AND status = ${len(params) + 1}"
                        params.append(filters['status'])
                
                query += " ORDER BY overall_score DESC, created_at DESC LIMIT 50"
                
                recommendations = await conn.fetch(query, *params)
                return [dict(r) for r in recommendations]
                
        except Exception as e:
            self.logger.error(f"Error getting recommendations: {e}")
            return []

    async def submit_feedback(
        self,
        recommendation_id: str,
        tenant_id: str,
        feedback: Dict[str, Any]
    ) -> bool:
        """Submit feedback on a recommendation for learning."""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO decision_feedback (
                        recommendation_id, tenant_id, feedback_type,
                        rating, implemented, outcome_description,
                        actual_cost, actual_duration, actual_impact,
                        lessons_learned, metadata
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """,
                    recommendation_id,
                    tenant_id,
                    feedback.get('feedback_type', 'general'),
                    feedback.get('rating'),
                    feedback.get('implemented', False),
                    feedback.get('outcome_description'),
                    feedback.get('actual_cost'),
                    feedback.get('actual_duration'),
                    feedback.get('actual_impact'),
                    feedback.get('lessons_learned'),
                    json.dumps(feedback.get('metadata', {}))
                )
                
                # Update recommendation status if implemented
                if feedback.get('implemented'):
                    await conn.execute("""
                        UPDATE decision_recommendations
                        SET status = 'completed', updated_at = NOW()
                        WHERE recommendation_id = $1
                    """, recommendation_id)
                
                return True
                
        except Exception as e:
            self.logger.error(f"Error submitting feedback: {e}")
            return False

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _get_default_inputs(self, tenant_id: str) -> Dict[str, Any]:
        """Get default inputs for models."""
        async with self.db_pool.acquire() as conn:
            metrics = await conn.fetchrow("""
                SELECT current_population, total_budget, land_area_sq_km
                FROM city_metrics
                WHERE tenant_id = $1
            """, tenant_id)
            
            return {
                'total_population': metrics['current_population'] if metrics else 100000,
                'total_budget': float(metrics['total_budget']) if metrics else 100000000,
                'land_area': float(metrics['land_area_sq_km']) if metrics else 100
            }
    
    def _calculate_infrastructure_impact(
        self,
        condition_score: float,
        asset_count: int,
        criticality: str
    ) -> float:
        """Calculate infrastructure impact score."""
        base_impact = (100 - condition_score)
        count_factor = min(50, asset_count * 2)
        criticality_factor = {'critical': 30, 'high': 20, 'medium': 10, 'low': 5}.get(criticality, 10)
        
        return min(95.0, base_impact + count_factor + criticality_factor)
    
    def _calculate_cost_efficiency(
        self,
        total_cost: float,
        units: int,
        impact: float
    ) -> float:
        """Calculate cost efficiency score."""
        if total_cost == 0:
            return 50.0
        
        cost_per_unit = total_cost / max(units, 1)
        efficiency = (impact / 100) * (1000000 / max(cost_per_unit, 1))
        
        return min(95.0, max(10.0, efficiency * 10))
    
    def _calculate_urgency(self, condition_score: float) -> float:
        """Calculate urgency score from condition."""
        return min(95.0, (100 - condition_score) * 1.5)
    
    def _determine_priority(self, impact_score: float, condition_score: float) -> RecommendationPriority:
        """Determine recommendation priority."""
        if condition_score < 40 or impact_score > 85:
            return RecommendationPriority.CRITICAL
        elif condition_score < 60 or impact_score > 70:
            return RecommendationPriority.HIGH
        elif impact_score > 50:
            return RecommendationPriority.MEDIUM
        else:
            return RecommendationPriority.LOW
    
    def _determine_priority_from_gap(self, gap_severity: float) -> RecommendationPriority:
        """Determine priority from gap severity."""
        if gap_severity > 0.7:
            return RecommendationPriority.CRITICAL
        elif gap_severity > 0.5:
            return RecommendationPriority.HIGH
        elif gap_severity > 0.3:
            return RecommendationPriority.MEDIUM
        else:
            return RecommendationPriority.LOW
    
    def _calculate_risk_roi(self, mitigation_cost: float, expected_loss: float) -> float:
        """Calculate ROI for risk mitigation."""
        if mitigation_cost == 0:
            return 50.0
        
        roi = (expected_loss / mitigation_cost) * 100
        return min(95.0, max(10.0, roi))
    
    async def _store_recommendations(
        self,
        tenant_id: str,
        recommendations: List[Recommendation]
    ):
        """Store recommendations in database."""
        try:
            async with self.db_pool.acquire() as conn:
                for rec in recommendations:
                    await conn.execute("""
                        INSERT INTO decision_recommendations (
                            recommendation_id, tenant_id, model_type, title, description,
                            priority, status, impact_score, cost_efficiency, risk_reduction,
                            population_benefit, feasibility, urgency, overall_score,
                            estimated_cost, estimated_duration, affected_population,
                            impact_categories, implementation_steps, risks, dependencies,
                            alternative_options, supporting_data
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21, $22, $23)
                        ON CONFLICT (recommendation_id) DO UPDATE SET
                            updated_at = NOW(),
                            overall_score = EXCLUDED.overall_score
                    """,
                        rec.recommendation_id,
                        tenant_id,
                        rec.model_type.value,
                        rec.title,
                        rec.description,
                        rec.priority.value,
                        RecommendationStatus.PENDING.value,
                        rec.scores.impact_score,
                        rec.scores.cost_efficiency,
                        rec.scores.risk_reduction,
                        rec.scores.population_benefit,
                        rec.scores.feasibility,
                        rec.scores.urgency,
                        rec.scores.overall_score(),
                        float(rec.estimated_cost),
                        rec.estimated_duration,
                        rec.affected_population,
                        json.dumps([c.value for c in rec.impact_categories]),
                        json.dumps(rec.implementation_steps),
                        json.dumps(rec.risks),
                        json.dumps(rec.dependencies),
                        json.dumps(rec.alternative_options or []),
                        json.dumps(rec.supporting_data or {})
                    )
                    
        except Exception as e:
            self.logger.error(f"Error storing recommendations: {e}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GLOBAL INSTANCE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_ai_decision_engine: Optional[AIDecisionEngine] = None


async def initialize_ai_decision_engine(db_pool: asyncpg.Pool) -> AIDecisionEngine:
    """Initialize the AI Decision Intelligence Engine."""
    global _ai_decision_engine
    
    if _ai_decision_engine is None:
        _ai_decision_engine = AIDecisionEngine(db_pool)
        logging.info("✅ AI Decision Intelligence Engine initialized successfully")
    
    return _ai_decision_engine


def get_ai_decision_engine() -> Optional[AIDecisionEngine]:
    """Get the global AI Decision Engine instance."""
    return _ai_decision_engine
