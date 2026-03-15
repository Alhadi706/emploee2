"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AI STRATEGIC ADVISOR ENGINE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Provides data-driven strategic recommendations for government
    infrastructure and service management.

Features:
    - Infrastructure risk analysis
    - Investment opportunity detection
    - Future demand prediction
    - Strategic recommendation generation
    - Multi-engine data integration

Integration:
    - Digital Twin Engine (infrastructure state)
    - Data Lake Engine (historical analytics)
    - IoT Sensor Engine (real-time monitoring)
    - Executive Command Center (executive dashboards)
    - Workflow Engine (implementation tracking)

Author: Digital Employees Development Team
Version: 1.0
Date: March 6, 2026
"""

import asyncio
import asyncpg
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import json
import logging

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STRATEGIC ADVISOR ENGINE CLASS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class StrategicAdvisorEngine:
    """
    AI-powered strategic advisor for government infrastructure management.
    
    Analyzes data from multiple sources to generate actionable strategic
    recommendations for executives and decision-makers.
    """
    
    def __init__(
        self,
        db_pool: asyncpg.Pool,
        digital_twin_engine=None,
        data_lake_engine=None,
        iot_sensor_engine=None,
        executive_center=None,
        workflow_engine=None
    ):
        """
        Initialize Strategic Advisor Engine.
        
        Args:
            db_pool: Database connection pool
            digital_twin_engine: Digital Twin Engine instance
            data_lake_engine: Data Lake Engine instance
            iot_sensor_engine: IoT Sensor Engine instance
            executive_center: Executive Command Center instance
            workflow_engine: Workflow Engine instance
        """
        self.db_pool = db_pool
        self.digital_twin = digital_twin_engine
        self.data_lake = data_lake_engine
        self.iot_sensor = iot_sensor_engine
        self.executive_center = executive_center
        self.workflow_engine = workflow_engine
        
        logger.info("✅ Strategic Advisor Engine initialized")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # INFRASTRUCTURE RISK ANALYSIS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def analyze_infrastructure_risks(
        self,
        tenant_id: str,
        scope: str = "city-wide",
        time_period: str = "last_90_days"
    ) -> Dict[str, Any]:
        """
        Analyze infrastructure for potential risks and failures.
        
        Data sources:
            - Digital Twin: Asset condition data
            - IoT Sensors: Real-time sensor readings
            - Data Lake: Historical incident data
            - Workflow Engine: Maintenance history
        
        Args:
            tenant_id: Tenant identifier
            scope: Analysis scope (city-wide, district-specific)
            time_period: Time period to analyze
            
        Returns:
            Dictionary with risk analysis results and recommendations
        """
        logger.info(f"🔍 Analyzing infrastructure risks for tenant {tenant_id}")
        
        start_time = datetime.now()
        risks_identified = []
        recommendations_created = []
        
        try:
            async with self.db_pool.acquire() as conn:
                # 1. Analyze Digital Twin data for asset condition
                if self.digital_twin:
                    logger.info("  📊 Analyzing Digital Twin asset conditions...")
                    twin_risks = await self._analyze_digital_twin_risks(tenant_id, conn)
                    risks_identified.extend(twin_risks)
                
                # 2. Analyze IoT sensor anomalies
                if self.iot_sensor:
                    logger.info("  📡 Analyzing IoT sensor anomalies...")
                    sensor_risks = await self._analyze_sensor_anomalies(tenant_id, conn)
                    risks_identified.extend(sensor_risks)
                
                # 3. Analyze historical failure patterns
                logger.info("  📈 Analyzing historical failure patterns...")
                historical_risks = await self._analyze_historical_failures(
                    tenant_id, conn, time_period
                )
                risks_identified.extend(historical_risks)
                
                # 4. Create risk predictions and recommendations
                for risk in risks_identified:
                    prediction_id = await self._create_risk_prediction(tenant_id, risk, conn)
                    
                    # Create recommendation for high/critical risks
                    if risk['risk_level'] in ['high', 'critical']:
                        rec_id = await self._create_risk_mitigation_recommendation(
                            tenant_id, risk, prediction_id, conn
                        )
                        recommendations_created.append(rec_id)
                
                # 5. Create alerts for critical risks
                critical_risks = [r for r in risks_identified if r['risk_level'] == 'critical']
                for risk in critical_risks:
                    await self._create_strategic_alert(
                        tenant_id, risk, 'critical_risk', conn
                    )
                
                # 6. Log analysis execution
                execution_time = (datetime.now() - start_time).total_seconds() * 1000
                analysis_id = await self._log_analysis_execution(
                    tenant_id=tenant_id,
                    analysis_type='infrastructure_risk',
                    scope=scope,
                    time_period=time_period,
                    recommendations_generated=len(recommendations_created),
                    high_priority_count=len([r for r in risks_identified if r['risk_level'] == 'high']),
                    critical_priority_count=len(critical_risks),
                    execution_time_ms=int(execution_time),
                    data_points_analyzed=len(risks_identified),
                    conn=conn
                )
                
                logger.info(f"✅ Infrastructure risk analysis complete: {len(risks_identified)} risks identified")
                
                return {
                    "success": True,
                    "analysis_id": analysis_id,
                    "risks_identified": len(risks_identified),
                    "critical_risks": len(critical_risks),
                    "high_risks": len([r for r in risks_identified if r['risk_level'] == 'high']),
                    "recommendations_created": len(recommendations_created),
                    "execution_time_ms": int(execution_time),
                    "risks": risks_identified[:10],  # Return top 10
                    "recommendation_ids": recommendations_created
                }
                
        except Exception as e:
            logger.error(f"❌ Infrastructure risk analysis failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    
    async def _analyze_digital_twin_risks(
        self,
        tenant_id: str,
        conn: asyncpg.Connection
    ) -> List[Dict[str, Any]]:
        """Analyze Digital Twin data for infrastructure risks."""
        risks = []
        
        try:
            # Query infrastructure assets with poor condition
            assets = await conn.fetch("""
                SELECT 
                    asset_id,
                    asset_type,
                    asset_name,
                    condition_score,
                    last_maintenance,
                    geographic_location
                FROM infrastructure_assets
                WHERE tenant_id = $1
                    AND condition_score < 60  -- Poor condition threshold
                ORDER BY condition_score ASC
                LIMIT 50
            """, tenant_id)
            
            for asset in assets:
                # Calculate risk based on condition and age
                condition = float(asset['condition_score'] or 50)
                days_since_maintenance = (
                    datetime.now() - asset['last_maintenance']
                ).days if asset['last_maintenance'] else 365
                
                # Risk scoring
                likelihood_score = min(100, (100 - condition) + (days_since_maintenance / 365 * 20))
                severity_score = self._calculate_asset_severity(asset['asset_type'])
                risk_score = (likelihood_score * severity_score) / 100
                
                risk_level = self._determine_risk_level(risk_score)
                
                risks.append({
                    "risk_type": "infrastructure_failure",
                    "risk_category": "operational",
                    "title": f"{asset['asset_type']} at risk: {asset['asset_name']}",
                    "description": f"Infrastructure asset showing poor condition (score: {condition:.1f}/100) and requires immediate attention.",
                    "affected_infrastructure": [
                        {
                            "asset_id": asset['asset_id'],
                            "asset_type": asset['asset_type'],
                            "asset_name": asset['asset_name']
                        }
                    ],
                    "likelihood_score": round(likelihood_score, 2),
                    "severity_score": round(severity_score, 2),
                    "risk_score": round(risk_score, 2),
                    "risk_level": risk_level,
                    "predicted_occurrence_date": datetime.now() + timedelta(days=int(100 - likelihood_score)),
                    "potential_cost": self._estimate_failure_cost(asset['asset_type']),
                    "mitigation_cost": self._estimate_maintenance_cost(asset['asset_type']),
                    "recommended_actions": [
                        "Schedule immediate inspection",
                        "Perform preventive maintenance",
                        "Consider replacement if cost-effective"
                    ],
                    "data_sources": ["digital_twin", "asset_management"],
                    "confidence_level": 75.0
                })
            
            return risks
            
        except Exception as e:
            logger.error(f"Error analyzing Digital Twin risks: {e}")
            return []
    
    
    async def _analyze_sensor_anomalies(
        self,
        tenant_id: str,
        conn: asyncpg.Connection
    ) -> List[Dict[str, Any]]:
        """Analyze IoT sensor data for anomalies indicating risks."""
        risks = []
        
        try:
            # Query recent sensor anomalies
            anomalies = await conn.fetch("""
                SELECT 
                    sensor_id,
                    sensor_type,
                    location,
                    anomaly_type,
                    severity,
                    anomaly_score,
                    readings_data,
                    detected_at
                FROM sensor_anomalies
                WHERE tenant_id = $1
                    AND detected_at > NOW() - INTERVAL '7 days'
                    AND severity IN ('high', 'critical')
                ORDER BY anomaly_score DESC
                LIMIT 30
            """, tenant_id)
            
            for anomaly in anomalies:
                anomaly_score = float(anomaly['anomaly_score'] or 50)
                
                # Map anomaly to risk
                risk_type = self._map_anomaly_to_risk_type(anomaly['anomaly_type'])
                
                risks.append({
                    "risk_type": risk_type,
                    "risk_category": "operational",
                    "title": f"Sensor anomaly detected: {anomaly['sensor_type']} at {anomaly['location']}",
                    "description": f"IoT sensor showing {anomaly['anomaly_type']} anomaly with severity: {anomaly['severity']}",
                    "affected_infrastructure": [{
                        "sensor_id": anomaly['sensor_id'],
                        "location": anomaly['location']
                    }],
                    "likelihood_score": min(100, anomaly_score),
                    "severity_score": 70.0 if anomaly['severity'] == 'critical' else 50.0,
                    "risk_score": min(100, anomaly_score * 0.7),
                    "risk_level": anomaly['severity'],
                    "predicted_occurrence_date": datetime.now() + timedelta(days=7),
                    "potential_cost": Decimal('50000.00'),
                    "mitigation_cost": Decimal('10000.00'),
                    "recommended_actions": [
                        "Investigate sensor readings immediately",
                        "Dispatch maintenance team",
                        "Monitor related sensors"
                    ],
                    "early_warning_indicators": anomaly['readings_data'],
                    "data_sources": ["iot_sensors"],
                    "confidence_level": 80.0
                })
            
            return risks
            
        except Exception as e:
            logger.error(f"Error analyzing sensor anomalies: {e}")
            return []
    
    
    async def _analyze_historical_failures(
        self,
        tenant_id: str,
        conn: asyncpg.Connection,
        time_period: str
    ) -> List[Dict[str, Any]]:
        """Analyze historical failure patterns to predict future risks."""
        risks = []
        
        try:
            # Calculate time window
            days = {"last_30_days": 30, "last_90_days": 90, "last_year": 365}.get(time_period, 90)
            
            # Query incident patterns
            patterns = await conn.fetch("""
                SELECT 
                    incident_type,
                    infrastructure_type,
                    COUNT(*) as incident_count,
                    AVG(resolution_time_hours) as avg_resolution_time,
                    SUM(estimated_cost) as total_cost,
                    array_agg(DISTINCT location) as affected_locations
                FROM incidents
                WHERE tenant_id = $1
                    AND created_at > NOW() - INTERVAL '1 day' * $2
                    AND status = 'resolved'
                GROUP BY incident_type, infrastructure_type
                HAVING COUNT(*) >= 3  -- Pattern threshold
                ORDER BY COUNT(*) DESC
            """, tenant_id, days)
            
            for pattern in patterns:
                incident_count = pattern['incident_count']
                frequency_score = min(100, (incident_count / days) * 30 * 100)  # Incidents per day * 30
                
                risks.append({
                    "risk_type": "recurring_incident",
                    "risk_category": "operational",
                    "title": f"Recurring {pattern['incident_type']} pattern in {pattern['infrastructure_type']}",
                    "description": f"{incident_count} similar incidents in last {days} days, indicating systemic issue.",
                    "affected_infrastructure": pattern['infrastructure_type'],
                    "geographic_area": ", ".join(pattern['affected_locations'][:5]) if pattern['affected_locations'] else "Multiple areas",
                    "likelihood_score": round(frequency_score, 2),
                    "severity_score": 60.0,
                    "risk_score": round(frequency_score * 0.6, 2),
                    "risk_level": self._determine_risk_level(frequency_score * 0.6),
                    "potential_cost": pattern['total_cost'] or Decimal('0'),
                    "mitigation_cost": Decimal('75000.00'),
                    "recommended_actions": [
                        "Root cause analysis required",
                        "Infrastructure upgrade recommended",
                        "Preventive maintenance program"
                    ],
                    "supporting_evidence": {
                        "incident_count": incident_count,
                        "avg_resolution_time": float(pattern['avg_resolution_time'] or 0),
                        "total_cost": float(pattern['total_cost'] or 0)
                    },
                    "data_sources": ["historical_incidents", "data_lake"],
                    "confidence_level": 70.0
                })
            
            return risks
            
        except Exception as e:
            logger.error(f"Error analyzing historical failures: {e}")
            return []
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # INVESTMENT OPPORTUNITY DETECTION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def detect_investment_opportunities(
        self,
        tenant_id: str,
        min_roi: float = 15.0,  # Minimum 15% ROI
        max_risk_level: str = "medium"
    ) -> Dict[str, Any]:
        """
        Detect and evaluate investment opportunities based on data analysis.
        
        Identifies opportunities for:
            - Infrastructure expansion
            - Technology upgrades  
            - Service improvements
            - Efficiency gains
            
        Args:
            tenant_id: Tenant identifier
            min_roi: Minimum acceptable ROI percentage
            max_risk_level: Maximum acceptable risk level
            
        Returns:
            Dictionary with identified opportunities and analysis
        """
        logger.info(f"💰 Detecting investment opportunities for tenant {tenant_id}")
        
        opportunities = []
        recommendations_created = []
        
        try:
            async with self.db_pool.acquire() as conn:
                # 1. Underutilized assets (upgrade opportunities)
                underutilized = await self._find_underutilized_assets(tenant_id, conn)
                opportunities.extend(underutilized)
                
                # 2. High-demand service areas (expansion opportunities)
                expansion = await self._find_expansion_opportunities(tenant_id, conn)
                opportunities.extend(expansion)
                
                # 3. Inefficient operations (efficiency opportunities)
                efficiency = await self._find_efficiency_opportunities(tenant_id, conn)
                opportunities.extend(efficiency)
                
                # 4. Technology upgrade opportunities
                tech_upgrades = await self._find_technology_upgrade_opportunities(tenant_id, conn)
                opportunities.extend(tech_upgrades)
                
                # 5. Filter by ROI and risk criteria
                filtered_opportunities = [
                    opp for opp in opportunities
                    if opp.get('roi_percentage', 0) >= min_roi
                    and self._compare_risk_level(opp.get('risk_level', 'high'), max_risk_level) <= 0
                ]
                
                # 6. Create investment opportunity records
                for opp in filtered_opportunities[:20]:  # Top 20
                    opp_id = await self._create_investment_opportunity(tenant_id, opp, conn)
                    
                    # Create strategic recommendation
                    rec_id = await self._create_investment_recommendation(
                        tenant_id, opp, opp_id, conn
                    )
                    recommendations_created.append(rec_id)
                
                logger.info(f"✅ Found {len(filtered_opportunities)} investment opportunities")
                
                return {
                    "success": True,
                    "opportunities_found": len(filtered_opportunities),
                    "recommendations_created": len(recommendations_created),
                    "total_investment": sum(opp.get('investment_amount', 0) for opp in filtered_opportunities),
                    "total_expected_return": sum(opp.get('expected_return', 0) for opp in filtered_opportunities),
                    "average_roi": sum(opp.get('roi_percentage', 0) for opp in filtered_opportunities) / len(filtered_opportunities) if filtered_opportunities else 0,
                    "opportunities": filtered_opportunities[:10],  # Top 10
                    "recommendation_ids": recommendations_created
                }
                
        except Exception as e:
            logger.error(f"❌ Investment opportunity detection failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    
    async def _find_underutilized_assets(
        self,
        tenant_id: str,
        conn: asyncpg.Connection
    ) -> List[Dict[str, Any]]:
        """Find underutilized assets that could be upgraded or repurposed."""
        opportunities = []
        
        try:
            # Query assets with low utilization
            assets = await conn.fetch("""
                SELECT 
                    asset_id,
                    asset_type,
                    asset_name,
                    current_capacity,
                    average_utilization,
                    maintenance_cost_annual,
                    location
                FROM infrastructure_assets
                WHERE tenant_id = $1
                    AND average_utilization < 40  -- Less than 40% utilized
                    AND condition_score > 60  -- Good condition
                ORDER BY current_capacity DESC
                LIMIT 15
            """, tenant_id)
            
            for asset in assets:
                utilization = float(asset['average_utilization'] or 30)
                
                # Calculate opportunity value
                upgrade_cost = Decimal(asset['maintenance_cost_annual'] or 0) * Decimal('2.5')
                efficiency_gain = Decimal('50000') * (Decimal('100') - Decimal(str(utilization))) / Decimal('100')
                roi = (efficiency_gain / upgrade_cost * 100) if upgrade_cost > 0 else 0
                
                opportunities.append({
                    "opportunity_type": "infrastructure_upgrade",
                    "sector": self._map_asset_type_to_sector(asset['asset_type']),
                    "title": f"Upgrade underutilized {asset['asset_type']}: {asset['asset_name']}",
                    "description": f"Asset operating at {utilization:.1f}% capacity. Upgrade could improve efficiency and service quality.",
                    "investment_amount": upgrade_cost,
                    "expected_return": efficiency_gain * Decimal('3'),  # 3-year return
                    "roi_percentage": float(roi),
                    "payback_period_months": int((upgrade_cost / efficiency_gain * 12)) if efficiency_gain > 0 else 36,
                    "projected_impact": {
                        "efficiency_improvement": f"{100 - utilization:.0f}%",
                        "service_quality_improvement": 25.0
                    },
                    "risk_level": "low",
                    "implementation_complexity": "moderate",
                    "timeline_months": 6
                })
            
            return opportunities
            
        except Exception as e:
            logger.error(f"Error finding underutilized assets: {e}")
            return []
    
    
    async def _find_expansion_opportunities(
        self,
        tenant_id: str,
        conn: asyncpg.Connection
    ) -> List[Dict[str, Any]]:
        """Find service areas with high demand requiring expansion."""
        opportunities = []
        
        try:
            # Query service demand data
            demand_areas = await conn.fetch("""
                SELECT 
                    service_type,
                    service_area,
                    current_capacity,
                    current_demand,
                    predicted_demand,
                    capacity_gap,
                    capacity_gap_percentage
                FROM service_demand_predictions
                WHERE tenant_id = $1
                    AND capacity_gap_percentage > 20  -- 20%+ shortfall
                    AND prediction_period = 'next_year'
                ORDER BY capacity_gap_percentage DESC
                LIMIT 10
            """, tenant_id)
            
            for area in demand_areas:
                gap = float(area['capacity_gap'] or 0)
                gap_pct = float(area['capacity_gap_percentage'] or 0)
                
                # Estimate expansion costs and returns
                expansion_cost = Decimal(str(gap * 50000))  # $50k per unit capacity
                annual_revenue = Decimal(str(gap * 30000))  # $30k annual revenue per unit
                roi = (annual_revenue / expansion_cost * 100) if expansion_cost > 0 else 0
                
                opportunities.append({
                    "opportunity_type": "service_expansion",
                    "sector": area['service_type'],
                    "title": f"Expand {area['service_type']} capacity in {area['service_area']}",
                    "description": f"Service demand exceeds capacity by {gap_pct:.0f}%. Expansion needed to meet projected demand.",
                    "investment_amount": expansion_cost,
                    "expected_return": annual_revenue * Decimal('5'),  # 5-year return
                    "roi_percentage": float(roi),
                    "payback_period_months": int((expansion_cost / annual_revenue * 12)) if annual_revenue > 0 else 60,
                    "projected_impact": {
                        "capacity_increase": f"{gap:.0f} units",
                        "service_coverage": "100%",
                        "beneficiary_count": int(gap * 500)  # Estimate beneficiaries
                    },
                    "risk_level": "medium",
                    "implementation_complexity": "complex",
                    "timeline_months": 18
                })
            
            return opportunities
            
        except Exception as e:
            logger.error(f"Error finding expansion opportunities: {e}")
            return []
    
    
    async def _find_efficiency_opportunities(
        self,
        tenant_id: str,
        conn: asyncpg.Connection
    ) -> List[Dict[str, Any]]:
        """Find operational inefficiencies that can be improved."""
        opportunities = []
        
        try:
            # Query operational metrics for inefficiencies
            inefficiencies = await conn.fetch("""
                SELECT 
                    department,
                    operation_type,
                    avg_completion_time,
                    avg_cost_per_operation,
                    operation_count,
                    benchmark_time,
                    benchmark_cost
                FROM operational_metrics
                WHERE tenant_id = $1
                    AND (avg_completion_time > benchmark_time * 1.5 
                         OR avg_cost_per_operation > benchmark_cost * 1.3)
                ORDER BY (avg_cost_per_operation / benchmark_cost) DESC
                LIMIT 10
            """, tenant_id)
            
            for inefficiency in inefficiencies:
                annual_ops = inefficiency['operation_count'] * 12  # Annualize
                current_cost = Decimal(str(inefficiency['avg_cost_per_operation']))
                benchmark_cost = Decimal(str(inefficiency['benchmark_cost']))
                
                # Calculate savings potential
                cost_savings = (current_cost - benchmark_cost) * annual_ops
                investment = cost_savings * Decimal('0.3')  # 30% of annual savings
                roi = (cost_savings / investment * 100) if investment > 0 else 0
                
                opportunities.append({
                    "opportunity_type": "service_improvement",
                    "sector": "operations",
                    "title": f"Improve efficiency in {inefficiency['department']} {inefficiency['operation_type']}",
                    "description": f"Operations running {(current_cost / benchmark_cost * 100 - 100):.0f}% above benchmark. Process optimization recommended.",
                    "investment_amount": investment,
                    "expected_return": cost_savings * Decimal('3'),  # 3-year savings
                    "roi_percentage": float(roi),
                    "payback_period_months": int((investment / cost_savings * 12)) if cost_savings > 0 else 12,
                    "projected_impact": {
                        "cost_savings_annual": float(cost_savings),
                        "efficiency_improvement": f"{(current_cost / benchmark_cost - 1) * 100:.0f}%",
                        "time_savings": "30%"
                    },
                    "risk_level": "low",
                    "implementation_complexity": "simple",
                    "timeline_months": 3
                })
            
            return opportunities
            
        except Exception as e:
            logger.error(f"Error finding efficiency opportunities: {e}")
            return []
    
    
    async def _find_technology_upgrade_opportunities(
        self,
        tenant_id: str,
        conn: asyncpg.Connection
    ) -> List[Dict[str, Any]]:
        """Find technology upgrade opportunities for improved service delivery."""
        opportunities = []
        
        try:
            # Query systems with outdated technology
            systems = await conn.fetch("""
                SELECT 
                    system_id,
                    system_name,
                    technology_stack,
                    deployment_date,
                    maintenance_cost_annual,
                    incident_count,
                    user_satisfaction_score
                FROM technology_systems
                WHERE tenant_id = $1
                    AND (deployment_date < NOW() - INTERVAL '5 years'
                         OR user_satisfaction_score < 60
                         OR incident_count > 20)
                ORDER BY maintenance_cost_annual DESC
                LIMIT 8
            """, tenant_id)
            
            for system in systems:
                maint_cost = Decimal(str(system['maintenance_cost_annual'] or 100000))
                
                # Estimate upgrade benefits
                upgrade_cost = maint_cost * Decimal('1.5')  # 1.5x annual maintenance
                annual_savings = maint_cost * Decimal('0.4')  # 40% reduction
                roi = (annual_savings / upgrade_cost * 100) if upgrade_cost > 0 else 0
                
                opportunities.append({
                    "opportunity_type": "technology_upgrade",
                    "sector": "technology",
                    "title": f"Modernize {system['system_name']}",
                    "description": f"Legacy system with high maintenance costs ({maint_cost}) and {system['incident_count']} incidents. Upgrade to modern platform.",
                    "investment_amount": upgrade_cost,
                    "expected_return": annual_savings * Decimal('5'),  # 5-year savings
                    "roi_percentage": float(roi),
                    "payback_period_months": int((upgrade_cost / annual_savings * 12)) if annual_savings > 0 else 24,
                    "projected_impact": {
                        "cost_reduction": float(annual_savings),
                        "reliability_improvement": "50%",
                        "user_satisfaction_improvement": 30
                    },
                    "risk_level": "medium",
                    "technology_maturity": "proven",
                    "implementation_complexity": "moderate",
                    "timeline_months": 9
                })
            
            return opportunities
            
        except Exception as e:
            logger.error(f"Error finding technology upgrade opportunities: {e}")
            return []
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # FUTURE SERVICE DEMAND PREDICTION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def predict_future_service_demand(
        self,
        tenant_id: str,
        service_type: Optional[str] = None,
        prediction_periods: List[str] = None
    ) -> Dict[str, Any]:
        """
        Predict future service demand for capacity planning.
        
        Uses:
            - Historical demand trends
            - Population growth projections
            - Economic indicators
            - Seasonal patterns
            
        Args:
            tenant_id: Tenant identifier
            service_type: Specific service to analyze (or None for all)
            prediction_periods: Periods to predict (default: next_quarter, next_year, 3_years)
            
        Returns:
            Dictionary with demand predictions and capacity recommendations
        """
        logger.info(f"📊 Predicting future service demand for tenant {tenant_id}")
        
        if prediction_periods is None:
            prediction_periods = ["next_quarter", "next_year", "3_years"]
        
        predictions = []
        recommendations_created = []
        
        try:
            async with self.db_pool.acquire() as conn:
                # Get all services or specific service
                if service_type:
                    services = [service_type]
                else:
                    # Query all active services
                    service_rows = await conn.fetch("""
                        SELECT DISTINCT service_type
                        FROM service_capacity
                        WHERE tenant_id = $1
                    """, tenant_id)
                    services = [row['service_type'] for row in service_rows]
                
                # Predict demand for each service and period
                for service in services:
                    for period in prediction_periods:
                        prediction = await self._predict_service_demand(
                            tenant_id, service, period, conn
                        )
                        
                        if prediction:
                            predictions.append(prediction)
                            
                            # Create prediction record
                            pred_id = await self._create_demand_prediction(tenant_id, prediction, conn)
                            
                            # Create recommendation if capacity gap exists
                            if prediction.get('capacity_gap_percentage', 0) > 10:
                                rec_id = await self._create_capacity_recommendation(
                                    tenant_id, prediction, pred_id, conn
                                )
                                recommendations_created.append(rec_id)
                
                # Calculate aggregate statistics
                total_investment_needed = sum(
                    p.get('investment_needed', 0) for p in predictions
                )
                
                critical_gaps = [
                    p for p in predictions 
                    if p.get('capacity_sufficiency') in ['insufficient', 'critical']
                ]
                
                logger.info(f"✅ Demand prediction complete: {len(predictions)} predictions generated")
                
                return {
                    "success": True,
                    "predictions_generated": len(predictions),
                    "services_analyzed": len(services),
                    "critical_capacity_gaps": len(critical_gaps),
                    "total_investment_needed": float(total_investment_needed),
                    "recommendations_created": len(recommendations_created),
                    "predictions": predictions[:15],  # Top 15
                    "recommendation_ids": recommendations_created
                }
                
        except Exception as e:
            logger.error(f"❌ Demand prediction failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    
    async def _predict_service_demand(
        self,
        tenant_id: str,
        service_type: str,
        period: str,
        conn: asyncpg.Connection
    ) -> Optional[Dict[str, Any]]:
        """Predict demand for a specific service and time period."""
        try:
            # Get current capacity and utilization
            current = await conn.fetchrow("""
                SELECT 
                    current_capacity,
                    current_utilization,
                    current_demand
                FROM service_capacity
                WHERE tenant_id = $1 AND service_type = $2
                LIMIT 1
            """, tenant_id, service_type)
            
            if not current:
                return None
            
            # Get historical growth rate
            growth_rate = await self._calculate_demand_growth_rate(
                tenant_id, service_type, conn
            )
            
            # Project future demand based on period
            months_ahead = {"next_quarter": 3, "next_year": 12, "3_years": 36, "5_years": 60}.get(period, 12)
            
            current_demand = float(current['current_demand'] or 0)
            predicted_demand = current_demand * (1 + growth_rate) ** (months_ahead / 12)
            
            current_capacity = float(current['current_capacity'] or 100)
            predicted_utilization = (predicted_demand / current_capacity * 100) if current_capacity > 0 else 100
            
            # Calculate capacity gap
            capacity_gap = max(0, predicted_demand - current_capacity)
            capacity_gap_pct = (capacity_gap / current_capacity * 100) if current_capacity > 0 else 0
            
            # Determine capacity sufficiency
            if predicted_utilization < 70:
                sufficiency = "sufficient"
            elif predicted_utilization < 90:
                sufficiency = "marginal"
            elif predicted_utilization < 110:
                sufficiency = "insufficient"
            else:
                sufficiency = "critical"
            
            # Calculate investment needed
            investment_needed = Decimal(str(capacity_gap * 50000)) if capacity_gap > 0 else Decimal('0')
            
            return {
                "service_type": service_type,
                "prediction_period": period,
                "current_capacity": Decimal(str(current_capacity)),
                "current_utilization": float(current['current_utilization'] or 0),
                "current_demand": Decimal(str(current_demand)),
                "predicted_demand": Decimal(str(predicted_demand)),
                "predicted_utilization": round(predicted_utilization, 2),
                "demand_growth_rate": round(growth_rate * 100, 2),
                "capacity_gap": Decimal(str(capacity_gap)),
                "capacity_gap_percentage": round(capacity_gap_pct, 2),
                "capacity_sufficiency": sufficiency,
                "recommended_capacity_increase": Decimal(str(capacity_gap * 1.2)) if capacity_gap > 0 else Decimal('0'),  # 20% buffer
                "investment_needed": investment_needed,
                "timeline": f"{months_ahead} months",
                "confidence_level": 70.0
            }
            
        except Exception as e:
            logger.error(f"Error predicting demand for {service_type}: {e}")
            return None
    
    
    async def _calculate_demand_growth_rate(
        self,
        tenant_id: str,
        service_type: str,
        conn: asyncpg.Connection
    ) -> float:
        """Calculate historical demand growth rate."""
        try:
            # Get demand history (simplified - would use time series analysis in production)
            history = await conn.fetch("""
                SELECT demand_value, recorded_at
                FROM service_demand_history
                WHERE tenant_id = $1 AND service_type = $2
                    AND recorded_at > NOW() - INTERVAL '1 year'
                ORDER BY recorded_at ASC
            """, tenant_id, service_type)
            
            if len(history) < 2:
                return 0.05  # Default 5% growth
            
            # Simple growth rate calculation
            first_demand = float(history[0]['demand_value'])
            last_demand = float(history[-1]['demand_value'])
            
            if first_demand > 0:
                growth = (last_demand - first_demand) / first_demand
                return max(0, min(growth, 0.30))  # Cap at 30%
            
            return 0.05
            
        except Exception as e:
            logger.error(f"Error calculating growth rate: {e}")
            return 0.05  # Default
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # STRATEGIC RECOMMENDATION GENERATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def generate_strategic_recommendations(
        self,
        tenant_id: str,
        recommendation_types: Optional[List[str]] = None,
        priority_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive strategic recommendations.
        
        Combines all analysis types:
            - Infrastructure risks
            - Investment opportunities
            - Demand predictions
            - Operational efficiency
            
        Args:
            tenant_id: Tenant identifier
            recommendation_types: Filter by types (or None for all)
            priority_filter: Filter by priority (high, critical)
            
        Returns:
            Dictionary with all recommendations and summary
        """
        logger.info(f"🎯 Generating strategic recommendations for tenant {tenant_id}")
        
        results = {
            "risk_analysis": {},
            "investment_opportunities": {},
            "demand_predictions": {},
            "total_recommendations": 0
        }
        
        try:
            # Run all analyses in parallel
            if not recommendation_types or "risk_mitigation" in recommendation_types:
                results["risk_analysis"] = await self.analyze_infrastructure_risks(tenant_id)
            
            if not recommendation_types or "investment" in recommendation_types:
                results["investment_opportunities"] = await self.detect_investment_opportunities(tenant_id)
            
            if not recommendation_types or "capacity_planning" in recommendation_types:
                results["demand_predictions"] = await self.predict_future_service_demand(tenant_id)
            
            # Get all recommendations
            async with self.db_pool.acquire() as conn:
                query = """
                    SELECT 
                        recommendation_id,
                        recommendation_type,
                        title,
                        priority,
                        impact_score,
                        confidence_score,
                        urgency_level,
                        estimated_cost,
                        expected_benefit,
                        status,
                        created_at
                    FROM strategic_recommendations
                    WHERE tenant_id = $1
                        AND status = 'pending'
                        AND created_at > NOW() - INTERVAL '7 days'
                """
                
                params = [tenant_id]
                
                if priority_filter:
                    query += " AND priority = $2"
                    params.append(priority_filter)
                
                query += " ORDER BY impact_score DESC, created_at DESC LIMIT 50"
                
                recommendations = await conn.fetch(query, *params)
                
                results["total_recommendations"] = len(recommendations)
                results["recommendations"] = [dict(r) for r in recommendations]
                
                # Summary statistics
                results["summary"] = {
                    "high_priority": len([r for r in recommendations if r['priority'] == 'high']),
                    "critical_priority": len([r for r in recommendations if r['priority'] == 'critical']),
                    "total_estimated_cost": sum(float(r['estimated_cost'] or 0) for r in recommendations),
                    "total_expected_benefit": sum(float(r['expected_benefit'] or 0) for r in recommendations),
                    "average_impact_score": sum(float(r['impact_score']) for r in recommendations) / len(recommendations) if recommendations else 0,
                    "actions_required": len([r for r in recommendations if r['urgency_level'] in ['high', 'critical']])
                }
            
            logger.info(f"✅ Strategic recommendations generated: {results['total_recommendations']} total")
            
            return {
                "success": True,
                **results
            }
            
        except Exception as e:
            logger.error(f"❌ Strategic recommendation generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DATABASE OPERATIONS (Helper Methods)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _create_risk_prediction(
        self,
        tenant_id: str,
        risk: Dict[str, Any],
        conn: asyncpg.Connection
    ) -> int:
        """Create risk prediction record."""
        try:
            prediction_id = await conn.fetchval("""
                INSERT INTO infrastructure_risk_predictions (
                    tenant_id, risk_type, risk_category, title, description,
                    likelihood_score, severity_score, risk_score, risk_level,
                    affected_infrastructure, affected_services, potential_cost,
                    mitigation_cost, predicted_occurrence_date, recommended_actions,
                    data_sources, confidence_level
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17)
                RETURNING prediction_id
            """,
                tenant_id,
                risk.get('risk_type'),
                risk.get('risk_category'),
                risk.get('title'),
                risk.get('description'),
                risk.get('likelihood_score'),
                risk.get('severity_score'),
                risk.get('risk_score'),
                risk.get('risk_level'),
                json.dumps(risk.get('affected_infrastructure', [])),
                json.dumps(risk.get('affected_services', [])),
                risk.get('potential_cost'),
                risk.get('mitigation_cost'),
                risk.get('predicted_occurrence_date'),
                json.dumps(risk.get('recommended_actions', [])),
                json.dumps(risk.get('data_sources', [])),
                risk.get('confidence_level')
            )
            return prediction_id
        except Exception as e:
            logger.error(f"Error creating risk prediction: {e}")
            return 0
    
    
    async def _create_risk_mitigation_recommendation(
        self,
        tenant_id: str,
        risk: Dict[str, Any],
        prediction_id: int,
        conn: asyncpg.Connection
    ) -> int:
        """Create strategic recommendation for risk mitigation."""
        try:
            rec_id = await conn.fetchval("""
                INSERT INTO strategic_recommendations (
                    tenant_id, recommendation_type, category, title, description,
                    recommended_action, priority, impact_score, confidence_score,
                    urgency_level, affected_entities, estimated_cost, expected_benefit,
                    roi_score, data_sources, supporting_evidence, implementation_timeline,
                    required_resources, success_metrics
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19)
                RETURNING recommendation_id
            """,
                tenant_id,
                'risk_mitigation',
                risk.get('risk_category'),
                f"Mitigate risk: {risk.get('title')}",
                risk.get('description'),
                "\n".join(risk.get('recommended_actions', [])),
                risk.get('risk_level'),
                float(risk.get('risk_score', 50)),
                float(risk.get('confidence_level', 70)),
                risk.get('risk_level'),
                json.dumps(risk.get('affected_infrastructure', [])),
                risk.get('mitigation_cost'),
                risk.get('potential_cost'),  # Benefit = avoided cost
                float((risk.get('potential_cost', 0) / risk.get('mitigation_cost', 1) * 100) if risk.get('mitigation_cost', 0) > 0 else 0),
                json.dumps(risk.get('data_sources', [])),
                json.dumps(risk.get('supporting_evidence', {})),
                self._map_risk_level_to_timeline(risk.get('risk_level')),
                json.dumps(["Risk assessment team", "Maintenance crew", "Budget allocation"]),
                json.dumps(["Risk eliminated", "Incidents reduced", "Safety improved"])
            )
            return rec_id
        except Exception as e:
            logger.error(f"Error creating risk mitigation recommendation: {e}")
            return 0
    
    
    async def _create_investment_opportunity(
        self,
        tenant_id: str,
        opportunity: Dict[str, Any],
        conn: asyncpg.Connection
    ) -> int:
        """Create investment opportunity record."""
        try:
            opp_id = await conn.fetchval("""
                INSERT INTO investment_opportunities (
                    tenant_id, opportunity_type, sector, title, description,
                    investment_amount, expected_return, roi_percentage, payback_period_months,
                    projected_impact, risk_level, implementation_complexity, timeline_months
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
                RETURNING opportunity_id
            """,
                tenant_id,
                opportunity.get('opportunity_type'),
                opportunity.get('sector'),
                opportunity.get('title'),
                opportunity.get('description'),
                opportunity.get('investment_amount'),
                opportunity.get('expected_return'),
                opportunity.get('roi_percentage'),
                opportunity.get('payback_period_months'),
                json.dumps(opportunity.get('projected_impact', {})),
                opportunity.get('risk_level'),
                opportunity.get('implementation_complexity'),
                opportunity.get('timeline_months')
            )
            return opp_id
        except Exception as e:
            logger.error(f"Error creating investment opportunity: {e}")
            return 0
    
    
    async def _create_investment_recommendation(
        self,
        tenant_id: str,
        opportunity: Dict[str, Any],
        opportunity_id: int,
        conn: asyncpg.Connection
    ) -> int:
        """Create strategic recommendation for investment opportunity."""
        try:
            rec_id = await conn.fetchval("""
                INSERT INTO strategic_recommendations (
                    tenant_id, recommendation_type, category, title, description,
                    recommended_action, priority, impact_score, confidence_score,
                    urgency_level, estimated_cost, expected_benefit, roi_score,
                    implementation_timeline, success_metrics
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                RETURNING recommendation_id
            """,
                tenant_id,
                opportunity.get('opportunity_type'),
                opportunity.get('sector'),
                opportunity.get('title'),
                opportunity.get('description'),
                f"Invest {opportunity.get('investment_amount')} in {opportunity.get('title')}",
                self._map_roi_to_priority(opportunity.get('roi_percentage', 0)),
                min(100, opportunity.get('roi_percentage', 0)),
                75.0,
                self._map_roi_to_urgency(opportunity.get('roi_percentage', 0)),
                opportunity.get('investment_amount'),
                opportunity.get('expected_return'),
                float(opportunity.get('roi_percentage', 0)),
                f"{opportunity.get('timeline_months')} months",
                json.dumps(["ROI achieved", "Service quality improved", "Efficiency gained"])
            )
            return rec_id
        except Exception as e:
            logger.error(f"Error creating investment recommendation: {e}")
            return 0
    
    
    async def _create_demand_prediction(
        self,
        tenant_id: str,
        prediction: Dict[str, Any],
        conn: asyncpg.Connection
    ) -> int:
        """Create service demand prediction record."""
        try:
            pred_id = await conn.fetchval("""
                INSERT INTO service_demand_predictions (
                    tenant_id, service_type, current_capacity, current_utilization,
                    current_demand, prediction_period, predicted_demand, predicted_utilization,
                    demand_growth_rate, capacity_gap, capacity_gap_percentage,
                    capacity_sufficiency, recommended_capacity_increase, investment_needed,
                    timeline, confidence_level, prediction_date
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17)
                RETURNING prediction_id
            """,
                tenant_id,
                prediction.get('service_type'),
                prediction.get('current_capacity'),
                prediction.get('current_utilization'),
                prediction.get('current_demand'),
                prediction.get('prediction_period'),
                prediction.get('predicted_demand'),
                prediction.get('predicted_utilization'),
                prediction.get('demand_growth_rate'),
                prediction.get('capacity_gap'),
                prediction.get('capacity_gap_percentage'),
                prediction.get('capacity_sufficiency'),
                prediction.get('recommended_capacity_increase'),
                prediction.get('investment_needed'),
                prediction.get('timeline'),
                prediction.get('confidence_level'),
                datetime.now().date()
            )
            return pred_id
        except Exception as e:
            logger.error(f"Error creating demand prediction: {e}")
            return 0
    
    
    async def _create_capacity_recommendation(
        self,
        tenant_id: str,
        prediction: Dict[str, Any],
        prediction_id: int,
        conn: asyncpg.Connection
    ) -> int:
        """Create strategic recommendation for capacity expansion."""
        try:
            rec_id = await conn.fetchval("""
                INSERT INTO strategic_recommendations (
                    tenant_id, recommendation_type, category, title, description,
                    recommended_action, priority, impact_score, confidence_score,
                    urgency_level, estimated_cost, expected_benefit, implementation_timeline
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
                RETURNING recommendation_id
            """,
                tenant_id,
                'service_expansion',
                prediction.get('service_type'),
                f"Expand capacity for {prediction.get('service_type')}",
                f"Projected demand will exceed capacity by {prediction.get('capacity_gap_percentage')}% in {prediction.get('prediction_period')}",
                f"Increase capacity by {prediction.get('recommended_capacity_increase')} units",
                self._map_capacity_gap_to_priority(prediction.get('capacity_gap_percentage', 0)),
                min(100, float(prediction.get('capacity_gap_percentage', 0))),
                float(prediction.get('confidence_level', 70)),
                self._map_capacity_gap_to_urgency(prediction.get('capacity_gap_percentage', 0)),
                prediction.get('investment_needed'),
                prediction.get('investment_needed', Decimal('0')) * Decimal('2'),  # 2x return estimate
                prediction.get('timeline')
            )
            return rec_id
        except Exception as e:
            logger.error(f"Error creating capacity recommendation: {e}")
            return 0
    
    
    async def _create_strategic_alert(
        self,
        tenant_id: str,
        context: Dict[str, Any],
        alert_type: str,
        conn: asyncpg.Connection
    ) -> int:
        """Create strategic alert for executives."""
        try:
            alert_id = await conn.fetchval("""
                INSERT INTO strategic_advisor_alerts (
                    tenant_id, alert_type, severity, title, message,
                    target_roles, expires_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING alert_id
            """,
                tenant_id,
                alert_type,
                'critical',
                context.get('title', 'Critical Issue Detected'),
                context.get('description', 'Immediate attention required'),
                json.dumps(["Executive", "Director", "Department Head"]),
                datetime.now() + timedelta(days=7)
            )
            return alert_id
        except Exception as e:
            logger.error(f"Error creating strategic alert: {e}")
            return 0
    
    
    async def _log_analysis_execution(
        self,
        tenant_id: str,
        analysis_type: str,
        scope: str,
        time_period: str,
        recommendations_generated: int,
        high_priority_count: int,
        critical_priority_count: int,
        execution_time_ms: int,
        data_points_analyzed: int,
        conn: asyncpg.Connection
    ) -> int:
        """Log strategic analysis execution."""
        try:
            analysis_id = await conn.fetchval("""
                INSERT INTO strategic_analysis_history (
                    tenant_id, analysis_type, scope, time_period,
                    recommendations_generated, high_priority_count, critical_priority_count,
                    execution_time_ms, data_points_analyzed, completed_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                RETURNING analysis_id
            """,
                tenant_id, analysis_type, scope, time_period,
                recommendations_generated, high_priority_count, critical_priority_count,
                execution_time_ms, data_points_analyzed, datetime.now()
            )
            return analysis_id
        except Exception as e:
            logger.error(f"Error logging analysis execution: {e}")
            return 0
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UTILITY METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def _calculate_asset_severity(self, asset_type: str) -> float:
        """Calculate severity score based on asset type criticality."""
        severity_map = {
            "water_main": 90.0,
            "power_line": 85.0,
            "bridge": 80.0,
            "road": 70.0,
            "building": 65.0,
            "park": 40.0
        }
        return severity_map.get(asset_type.lower(), 60.0)
    
    
    def _determine_risk_level(self, risk_score: float) -> str:
        """Determine risk level from risk score."""
        if risk_score >= 75:
            return "critical"
        elif risk_score >= 50:
            return "high"
        elif risk_score >= 25:
            return "medium"
        else:
            return "low"
    
    
    def _estimate_failure_cost(self, asset_type: str) -> Decimal:
        """Estimate cost if asset fails."""
        cost_map = {
            "water_main": Decimal('500000'),
            "power_line": Decimal('300000'),
            "bridge": Decimal('1000000'),
            "road": Decimal('200000'),
            "building": Decimal('400000')
        }
        return cost_map.get(asset_type.lower(), Decimal('100000'))
    
    
    def _estimate_maintenance_cost(self, asset_type: str) -> Decimal:
        """Estimate preventive maintenance cost."""
        cost_map = {
            "water_main": Decimal('50000'),
            "power_line": Decimal('30000'),
            "bridge": Decimal('100000'),
            "road": Decimal('20000'),
            "building": Decimal('40000')
        }
        return cost_map.get(asset_type.lower(), Decimal('10000'))
    
    
    def _map_anomaly_to_risk_type(self, anomaly_type: str) -> str:
        """Map sensor anomaly to risk type."""
        mapping = {
            "spike": "infrastructure_failure",
            "drift": "service_degradation",
            "flatline": "sensor_failure",
            "oscillation": "operational_instability"
        }
        return mapping.get(anomaly_type, "infrastructure_failure")
    
    
    def _map_asset_type_to_sector(self, asset_type: str) -> str:
        """Map asset type to sector."""
        mapping = {
            "water_main": "utilities",
            "power_line": "utilities",
            "bridge": "transportation",
            "road": "transportation",
            "building": "infrastructure"
        }
        return mapping.get(asset_type.lower(), "general")
    
    
    def _compare_risk_level(self, level1: str, level2: str) -> int:
        """Compare two risk levels. Returns -1, 0, or 1."""
        levels = ["low", "medium", "high", "critical"]
        idx1 = levels.index(level1) if level1 in levels else 1
        idx2 = levels.index(level2) if level2 in levels else 1
        return idx1 - idx2
    
    
    def _map_risk_level_to_timeline(self, risk_level: str) -> str:
        """Map risk level to implementation timeline."""
        mapping = {
            "critical": "immediate",
            "high": "short-term (1-3 months)",
            "medium": "medium-term (3-6 months)",
            "low": "long-term (6-12 months)"
        }
        return mapping.get(risk_level, "medium-term (3-6 months)")
    
    
    def _map_roi_to_priority(self, roi: float) -> str:
        """Map ROI to priority level."""
        if roi >= 50:
            return "critical"
        elif roi >= 30:
            return "high"
        elif roi >= 15:
            return "medium"
        else:
            return "low"
    
    
    def _map_roi_to_urgency(self, roi: float) -> str:
        """Map ROI to urgency level."""
        if roi >= 50:
            return "critical"
        elif roi >= 30:
            return "high"
        elif roi >= 15:
            return "medium"
        else:
            return "low"
    
    
    def _map_capacity_gap_to_priority(self, gap_pct: float) -> str:
        """Map capacity gap percentage to priority."""
        if gap_pct >= 50:
            return "critical"
        elif gap_pct >= 30:
            return "high"
        elif gap_pct >= 15:
            return "medium"
        else:
            return "low"
    
    
    def _map_capacity_gap_to_urgency(self, gap_pct: float) -> str:
        """Map capacity gap percentage to urgency."""
        if gap_pct >= 50:
            return "critical"
        elif gap_pct >= 30:
            return "high"
        elif gap_pct >= 15:
            return "medium"
        else:
            return "low"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENGINE INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_strategic_advisor_instance = None


def initialize_strategic_advisor(
    db_pool: asyncpg.Pool,
    digital_twin_engine=None,
    data_lake_engine=None,
    iot_sensor_engine=None,
    executive_center=None,
    workflow_engine=None
) -> StrategicAdvisorEngine:
    """
    Initialize the Strategic Advisor Engine.
    
    Args:
        db_pool: Database connection pool
        digital_twin_engine: Digital Twin Engine instance (optional)
        data_lake_engine: Data Lake Engine instance (optional)
        iot_sensor_engine: IoT Sensor Engine instance (optional)
        executive_center: Executive Command Center instance (optional)
        workflow_engine: Workflow Engine instance (optional)
        
    Returns:
        Initialized StrategicAdvisorEngine instance
    """
    global _strategic_advisor_instance
    
    if _strategic_advisor_instance is None:
        _strategic_advisor_instance = StrategicAdvisorEngine(
            db_pool=db_pool,
            digital_twin_engine=digital_twin_engine,
            data_lake_engine=data_lake_engine,
            iot_sensor_engine=iot_sensor_engine,
            executive_center=executive_center,
            workflow_engine=workflow_engine
        )
        
        logger.info("🚀 Strategic Advisor Engine initialized successfully")
    
    return _strategic_advisor_instance


def get_strategic_advisor() -> Optional[StrategicAdvisorEngine]:
    """Get the Strategic Advisor Engine instance."""
    return _strategic_advisor_instance
