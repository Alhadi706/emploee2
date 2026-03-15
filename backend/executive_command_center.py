"""
=====================================================
EXECUTIVE COMMAND CENTER ENGINE
=====================================================
Purpose: Real-time operational intelligence dashboards
         for leadership and decision makers

Features:
- Aggregate intelligence from multiple engines
- Generate executive-level metrics and indicators
- Create periodic snapshots
- Identify top risks and priorities
- Provide decision support insights

Created: March 6, 2026
=====================================================
"""

import asyncio
import asyncpg
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json
from decimal import Decimal


class ExecutiveCommandCenter:
    """
    Executive Command Center - Aggregate operational intelligence
    from multiple engines and provide executive dashboards.
    """
    
    def __init__(self, db_pool):
        """
        Initialize Executive Command Center.
        
        Args:
            db_pool: AsyncPG database connection pool
        """
        self.db_pool = db_pool
        
        # Integration references (engines to aggregate from)
        self.digital_twin_engine = None
        self.forecasting_engine = None
        self.early_warning_engine = None
        self.workflow_engine = None
        self.government_operations_engine = None
        self.national_infrastructure_engine = None
        self.knowledge_memory_engine = None
        
        # Configuration
        self.snapshot_interval_minutes = 60  # Generate snapshot every hour
        self.alert_threshold_critical = 80  # Risk score threshold for critical alerts
        self.health_threshold_warning = 60  # Health score threshold for warnings
        
        # Cache for performance
        self.cache = {}
        self.cache_ttl = 300  # 5 minutes cache TTL
    
    # ===========================
    # INTEGRATION METHODS
    # ===========================
    
    def integrate_with_digital_twin_engine(self, engine):
        """Integrate with Digital Twin Engine for infrastructure data."""
        self.digital_twin_engine = engine
        print("  ✓ Executive Command Center integrated with Digital Twin Engine")
    
    def integrate_with_forecasting_engine(self, engine):
        """Integrate with Forecasting Engine for predictive insights."""
        self.forecasting_engine = engine
        print("  ✓ Executive Command Center integrated with Forecasting Engine")
    
    def integrate_with_early_warning_engine(self, engine):
        """Integrate with Early Warning Engine for alerts."""
        self.early_warning_engine = engine
        print("  ✓ Executive Command Center integrated with Early Warning Engine")
    
    def integrate_with_workflow_engine(self, engine):
        """Integrate with Workflow Engine for operational metrics."""
        self.workflow_engine = engine
        print("  ✓ Executive Command Center integrated with Workflow Engine")
    
    def integrate_with_government_operations_engine(self, engine):
        """Integrate with Government Operations Engine."""
        self.government_operations_engine = engine
        print("  ✓ Executive Command Center integrated with Government Operations Engine")
    
    def integrate_with_national_infrastructure_engine(self, engine):
        """Integrate with National Infrastructure Engine."""
        self.national_infrastructure_engine = engine
        print("  ✓ Executive Command Center integrated with National Infrastructure Engine")
    
    def integrate_with_knowledge_memory_engine(self, engine):
        """Integrate with Knowledge Memory Engine."""
        self.knowledge_memory_engine = engine
        print("  ✓ Executive Command Center integrated with Knowledge Memory Engine")
    
    # ===========================
    # EXECUTIVE SNAPSHOT GENERATION
    # ===========================
    
    async def generate_snapshot(
        self,
        tenant_id: str,
        snapshot_period: str = 'hourly',
        generated_by: str = 'system'
    ) -> Dict[str, Any]:
        """
        Generate comprehensive executive snapshot aggregating data from all engines.
        
        Args:
            tenant_id: Tenant identifier
            snapshot_period: 'hourly', 'daily', 'weekly', 'monthly'
            generated_by: User or system generating snapshot
        
        Returns:
            Dict with snapshot_id and all executive metrics
        """
        async with self.db_pool.acquire() as conn:
            # Generate snapshot ID
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            snapshot_id = f"snap_{timestamp}_{tenant_id[:4]}"
            
            print(f"📊 Generating executive snapshot {snapshot_id}...")
            
            # Aggregate data from all available engines
            data_sources = []
            
            # 1. Infrastructure metrics from Digital Twin Engine
            infra_metrics = await self._get_infrastructure_metrics(conn, tenant_id)
            if infra_metrics:
                data_sources.append('digital_twin_engine')
            
            # 2. Workflow metrics from Workflow Engine
            workflow_metrics = await self._get_workflow_metrics(conn, tenant_id)
            if workflow_metrics:
                data_sources.append('workflow_engine')
            
            # 3. Alert metrics from various engines
            alert_metrics = await self._get_alert_metrics(conn, tenant_id)
            if alert_metrics:
                data_sources.append('alerts')
            
            # 4. Financial projections
            financial_metrics = await self._calculate_financial_projections(conn, tenant_id)
            
            # 5. Risk zones
            risk_zone_metrics = await self._get_risk_zone_metrics(conn, tenant_id)
            
            # 6. Simulation metrics
            simulation_metrics = await self._get_simulation_metrics(conn, tenant_id)
            
            # Calculate period boundaries
            now = datetime.now()
            period_map = {
                'hourly': timedelta(hours=1),
                'daily': timedelta(days=1),
                'weekly': timedelta(weeks=1),
                'monthly': timedelta(days=30)
            }
            period_delta = period_map.get(snapshot_period, timedelta(hours=1))
            period_start = now - period_delta
            
            # Insert comprehensive snapshot
            insert_query = """
                INSERT INTO executive_snapshots (
                    snapshot_id, tenant_id,
                    infrastructure_health_score, operational_efficiency_score,
                    risk_index, service_quality_score,
                    active_incidents, critical_alerts, high_priority_alerts, medium_priority_alerts,
                    total_infrastructure_entities, operational_entities, degraded_entities,
                    failed_entities, critical_risk_entities,
                    workflow_backlog, active_workflows, overdue_workflows, completed_today,
                    maintenance_backlog, overdue_maintenance, scheduled_maintenance, emergency_repairs,
                    budget_risk_projection, estimated_maintenance_cost, estimated_emergency_cost,
                    critical_risk_zones, affected_population,
                    simulations_run_today, forecasts_generated_today,
                    snapshot_period, snapshot_type, generated_by, data_sources,
                    generated_at, period_start, period_end
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
                    $11, $12, $13, $14, $15, $16, $17, $18, $19,
                    $20, $21, $22, $23, $24, $25, $26, $27, $28,
                    $29, $30, $31, $32, $33, $34, $35, $36, $37
                )
                RETURNING snapshot_id, generated_at
            """
            
            result = await conn.fetchrow(
                insert_query,
                snapshot_id, tenant_id,
                infra_metrics.get('health_score'), workflow_metrics.get('efficiency_score'),
                infra_metrics.get('risk_index'), infra_metrics.get('service_quality_score'),
                alert_metrics.get('active_incidents', 0),
                alert_metrics.get('critical_alerts', 0),
                alert_metrics.get('high_priority_alerts', 0),
                alert_metrics.get('medium_priority_alerts', 0),
                infra_metrics.get('total_entities', 0),
                infra_metrics.get('operational_entities', 0),
                infra_metrics.get('degraded_entities', 0),
                infra_metrics.get('failed_entities', 0),
                infra_metrics.get('critical_risk_entities', 0),
                workflow_metrics.get('backlog', 0),
                workflow_metrics.get('active', 0),
                workflow_metrics.get('overdue', 0),
                workflow_metrics.get('completed_today', 0),
                infra_metrics.get('maintenance_backlog', 0),
                infra_metrics.get('overdue_maintenance', 0),
                infra_metrics.get('scheduled_maintenance', 0),
                infra_metrics.get('emergency_repairs', 0),
                financial_metrics.get('budget_risk', 0),
                financial_metrics.get('maintenance_cost', 0),
                financial_metrics.get('emergency_cost', 0),
                risk_zone_metrics.get('critical_zones', 0),
                risk_zone_metrics.get('affected_population', 0),
                simulation_metrics.get('simulations_today', 0),
                simulation_metrics.get('forecasts_today', 0),
                snapshot_period, 'automated', generated_by,
                json.dumps(data_sources),
                now, period_start, now
            )
            
            print(f"  ✓ Snapshot {snapshot_id} generated successfully")
            
            # Return complete snapshot
            return await self.get_snapshot(snapshot_id)
    
    async def _get_infrastructure_metrics(self, conn, tenant_id: str) -> Dict[str, Any]:
        """Get infrastructure metrics from Digital Twin Engine."""
        metrics = {}
        
        try:
            # Use SQL functions to calculate scores
            health_score = await conn.fetchval(
                "SELECT calculate_infrastructure_health_score($1)",
                tenant_id
            )
            metrics['health_score'] = float(health_score) if health_score else 0.0
            
            risk_index = await conn.fetchval(
                "SELECT calculate_risk_index($1)",
                tenant_id
            )
            metrics['risk_index'] = float(risk_index) if risk_index else 0.0
            
            # Get entity counts
            entity_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_entities,
                    COUNT(*) FILTER (WHERE current_condition = 'operational') as operational,
                    COUNT(*) FILTER (WHERE current_condition = 'degraded') as degraded,
                    COUNT(*) FILTER (WHERE current_condition IN ('failed', 'offline')) as failed,
                    COUNT(*) FILTER (WHERE risk_level = 'critical') as critical_risk,
                    COUNT(*) FILTER (WHERE maintenance_overdue = TRUE) as overdue_maintenance,
                    AVG(service_capacity_percentage) as avg_service_capacity
                FROM digital_twin_states
                WHERE tenant_id = $1
            """, tenant_id)
            
            if entity_stats:
                metrics['total_entities'] = entity_stats['total_entities']
                metrics['operational_entities'] = entity_stats['operational']
                metrics['degraded_entities'] = entity_stats['degraded']
                metrics['failed_entities'] = entity_stats['failed']
                metrics['critical_risk_entities'] = entity_stats['critical_risk']
                metrics['overdue_maintenance'] = entity_stats['overdue_maintenance']
                metrics['service_quality_score'] = float(entity_stats['avg_service_capacity'] or 0)
            
            # Maintenance metrics
            metrics['maintenance_backlog'] = metrics.get('overdue_maintenance', 0)
            metrics['scheduled_maintenance'] = 0  # Placeholder
            metrics['emergency_repairs'] = metrics.get('failed_entities', 0)
            
        except Exception as e:
            print(f"  ⚠️ Error fetching infrastructure metrics: {e}")
        
        return metrics
    
    async def _get_workflow_metrics(self, conn, tenant_id: str) -> Dict[str, Any]:
        """Get workflow metrics from Workflow Engine."""
        metrics = {}
        
        try:
            # Check if workflow_executions table exists
            table_exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'workflow_executions'
                )
            """)
            
            if not table_exists:
                return {'efficiency_score': 75.0, 'backlog': 0, 'active': 0, 'overdue': 0, 'completed_today': 0}
            
            workflow_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) FILTER (WHERE status IN ('pending', 'paused')) as backlog,
                    COUNT(*) FILTER (WHERE status = 'running') as active,
                    COUNT(*) FILTER (WHERE status = 'pending' AND created_at < NOW() - INTERVAL '7 days') as overdue,
                    COUNT(*) FILTER (WHERE status = 'completed' AND completed_at > NOW() - INTERVAL '1 day') as completed_today
                FROM workflow_executions
                WHERE tenant_id = $1
            """, tenant_id)
            
            if workflow_stats:
                metrics['backlog'] = workflow_stats['backlog']
                metrics['active'] = workflow_stats['active']
                metrics['overdue'] = workflow_stats['overdue']
                metrics['completed_today'] = workflow_stats['completed_today']
                
                # Calculate efficiency score
                total = metrics['backlog'] + metrics['active']
                if total > 0:
                    efficiency = 100 - (metrics['overdue'] / total * 100)
                    metrics['efficiency_score'] = max(0, min(100, efficiency))
                else:
                    metrics['efficiency_score'] = 100.0
        
        except Exception as e:
            print(f"  ⚠️ Error fetching workflow metrics: {e}")
            metrics = {'efficiency_score': 75.0, 'backlog': 0, 'active': 0, 'overdue': 0, 'completed_today': 0}
        
        return metrics
    
    async def _get_alert_metrics(self, conn, tenant_id: str) -> Dict[str, Any]:
        """Get alert metrics from executive_alerts table."""
        metrics = {}
        
        try:
            alert_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) FILTER (WHERE status = 'active') as active_incidents,
                    COUNT(*) FILTER (WHERE severity = 'critical' AND status = 'active') as critical,
                    COUNT(*) FILTER (WHERE severity = 'high' AND status = 'active') as high,
                    COUNT(*) FILTER (WHERE severity = 'medium' AND status = 'active') as medium
                FROM executive_alerts
                WHERE tenant_id = $1
            """, tenant_id)
            
            if alert_stats:
                metrics['active_incidents'] = alert_stats['active_incidents']
                metrics['critical_alerts'] = alert_stats['critical']
                metrics['high_priority_alerts'] = alert_stats['high']
                metrics['medium_priority_alerts'] = alert_stats['medium']
        
        except Exception as e:
            print(f"  ⚠️ Error fetching alert metrics: {e}")
            metrics = {'active_incidents': 0, 'critical_alerts': 0, 'high_priority_alerts': 0}
        
        return metrics
    
    async def _calculate_financial_projections(self, conn, tenant_id: str) -> Dict[str, Any]:
        """Calculate financial projections based on infrastructure priorities."""
        metrics = {}
        
        try:
            financial_stats = await conn.fetchrow("""
                SELECT 
                    SUM(estimated_cost - COALESCE(budget_allocated, 0)) as budget_risk,
                    SUM(CASE WHEN priority_category = 'maintenance' THEN estimated_cost ELSE 0 END) as maintenance_cost,
                    SUM(CASE WHEN priority_type = 'critical_repair' THEN estimated_cost ELSE 0 END) as emergency_cost
                FROM infrastructure_priorities
                WHERE tenant_id = $1
                    AND status IN ('identified', 'approved')
            """, tenant_id)
            
            if financial_stats:
                metrics['budget_risk'] = float(financial_stats['budget_risk'] or 0)
                metrics['maintenance_cost'] = float(financial_stats['maintenance_cost'] or 0)
                metrics['emergency_cost'] = float(financial_stats['emergency_cost'] or 0)
        
        except Exception as e:
            print(f"  ⚠️ Error calculating financial projections: {e}")
            metrics = {'budget_risk': 0, 'maintenance_cost': 0, 'emergency_cost': 0}
        
        return metrics
    
    async def _get_risk_zone_metrics(self, conn, tenant_id: str) -> Dict[str, Any]:
        """Get risk zone metrics."""
        metrics = {}
        
        try:
            risk_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) FILTER (WHERE risk_level = 'critical') as critical_zones,
                    SUM(population_at_risk) as affected_population
                FROM risk_zones
                WHERE tenant_id = $1
                    AND status = 'active'
            """, tenant_id)
            
            if risk_stats:
                metrics['critical_zones'] = risk_stats['critical_zones']
                metrics['affected_population'] = risk_stats['affected_population'] or 0
        
        except Exception as e:
            print(f"  ⚠️ Error fetching risk zone metrics: {e}")
            metrics = {'critical_zones': 0, 'affected_population': 0}
        
        return metrics
    
    async def _get_simulation_metrics(self, conn, tenant_id: str) -> Dict[str, Any]:
        """Get simulation metrics from Digital Twin Engine."""
        metrics = {}
        
        try:
            # Check if digital_twin_simulations table exists
            table_exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'digital_twin_simulations'
                )
            """)
            
            if not table_exists:
                return {'simulations_today': 0, 'forecasts_today': 0}
            
            sim_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as simulations_today
                FROM digital_twin_simulations
                WHERE tenant_id = $1
                    AND start_time > NOW() - INTERVAL '1 day'
            """, tenant_id)
            
            if sim_stats:
                metrics['simulations_today'] = sim_stats['simulations_today']
            
            # Forecasts placeholder (add when forecasting engine exists)
            metrics['forecasts_today'] = 0
        
        except Exception as e:
            print(f"  ⚠️ Error fetching simulation metrics: {e}")
            metrics = {'simulations_today': 0, 'forecasts_today': 0}
        
        return metrics
    
    # ===========================
    # EXECUTIVE DASHBOARD QUERIES
    # ===========================
    
    async def get_executive_overview(self, tenant_id: str) -> Dict[str, Any]:
        """
        Get comprehensive executive overview dashboard.
        
        Returns:
            - Latest snapshot metrics
            - Active alerts count
            - Critical priorities
            - Trend indicators
        """
        async with self.db_pool.acquire() as conn:
            # Get latest snapshot
            latest_snapshot = await conn.fetchrow("""
                SELECT * FROM v_executive_dashboard
                WHERE tenant_id = $1
                ORDER BY generated_at DESC
                LIMIT 1
            """, tenant_id)
            
            if not latest_snapshot:
                # Generate new snapshot if none exists
                print("  ℹ️ No snapshot found, generating new one...")
                return await self.generate_snapshot(tenant_id)
            
            # Convert to dict
            snapshot = dict(latest_snapshot)
            
            # Calculate trends
            trends = await self._calculate_trends(conn, tenant_id)
            snapshot['trends'] = trends
            
            # Get top 5 critical alerts
            top_alerts = await self.get_critical_alerts(tenant_id, limit=5)
            snapshot['top_alerts'] = top_alerts
            
            # Get top 5 priorities
            top_priorities = await self.get_top_priorities(tenant_id, limit=5)
            snapshot['top_priorities'] = top_priorities
            
            # Get top 5 failing assets
            failing_assets = await self.get_failing_assets(tenant_id, limit=5)
            snapshot['failing_assets'] = failing_assets
            
            return snapshot
    
    async def _calculate_trends(self, conn, tenant_id: str) -> Dict[str, Any]:
        """Calculate trend indicators comparing current to previous period."""
        trends = {}
        
        try:
            # Get last 2 snapshots for comparison
            snapshots = await conn.fetch("""
                SELECT 
                    infrastructure_health_score,
                    risk_index,
                    operational_efficiency_score,
                    active_incidents,
                    generated_at
                FROM executive_snapshots
                WHERE tenant_id = $1
                ORDER BY generated_at DESC
                LIMIT 2
            """, tenant_id)
            
            if len(snapshots) >= 2:
                current = snapshots[0]
                previous = snapshots[1]
                
                # Calculate percentage changes
                if previous['infrastructure_health_score']:
                    health_change = (
                        (current['infrastructure_health_score'] - previous['infrastructure_health_score'])
                        / previous['infrastructure_health_score'] * 100
                    )
                    trends['health_score_change'] = round(health_change, 2)
                    trends['health_trend'] = 'improving' if health_change > 0 else 'declining'
                
                if previous['risk_index']:
                    risk_change = (
                        (current['risk_index'] - previous['risk_index'])
                        / previous['risk_index'] * 100
                    )
                    trends['risk_index_change'] = round(risk_change, 2)
                    trends['risk_trend'] = 'declining' if risk_change < 0 else 'increasing'
                
                incidents_change = current['active_incidents'] - previous['active_incidents']
                trends['incidents_change'] = incidents_change
                trends['incidents_trend'] = 'improving' if incidents_change < 0 else 'worsening'
        
        except Exception as e:
            print(f"  ⚠️ Error calculating trends: {e}")
        
        return trends
    
    async def get_critical_alerts(self, tenant_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top critical alerts requiring executive attention."""
        async with self.db_pool.acquire() as conn:
            alerts = await conn.fetch("""
                SELECT * FROM v_critical_alerts_dashboard
                WHERE tenant_id = $1
                ORDER BY priority DESC, created_at DESC
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(alert) for alert in alerts]
    
    async def get_top_priorities(self, tenant_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top infrastructure priorities."""
        async with self.db_pool.acquire() as conn:
            priorities = await conn.fetch("""
                SELECT * FROM v_infrastructure_priority_dashboard
                WHERE tenant_id = $1
                ORDER BY priority_rank
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(priority) for priority in priorities]
    
    async def get_failing_assets(self, tenant_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top failing infrastructure assets."""
        async with self.db_pool.acquire() as conn:
            assets = await conn.fetch("""
                SELECT 
                    entity_id,
                    entity_name,
                    entity_type,
                    current_condition,
                    condition_score,
                    risk_level,
                    risk_score,
                    failure_probability,
                    service_status,
                    predicted_failure_date,
                    age_years,
                    maintenance_overdue
                FROM digital_twin_states
                WHERE tenant_id = $1
                    AND (
                        current_condition IN ('failed', 'offline')
                        OR (current_condition = 'degraded' AND risk_level = 'critical')
                        OR failure_probability >= 70
                    )
                ORDER BY 
                    CASE current_condition 
                        WHEN 'failed' THEN 1
                        WHEN 'offline' THEN 2
                        WHEN 'degraded' THEN 3
                        ELSE 4
                    END,
                    risk_score DESC,
                    failure_probability DESC
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(asset) for asset in assets]
    
    async def get_risk_map(self, tenant_id: str) -> List[Dict[str, Any]]:
        """Get risk map data for geographic visualization."""
        async with self.db_pool.acquire() as conn:
            risk_zones = await conn.fetch("""
                SELECT * FROM v_risk_map_dashboard
                WHERE tenant_id = $1
                ORDER BY overall_risk_score DESC
            """, tenant_id)
            
            return [dict(zone) for zone in risk_zones]
    
    async def get_infrastructure_health_breakdown(self, tenant_id: str) -> Dict[str, Any]:
        """Get infrastructure health breakdown by entity type."""
        async with self.db_pool.acquire() as conn:
            breakdown = await conn.fetch("""
                SELECT 
                    entity_type,
                    COUNT(*) as total_count,
                    COUNT(*) FILTER (WHERE current_condition = 'operational') as operational,
                    COUNT(*) FILTER (WHERE current_condition = 'degraded') as degraded,
                    COUNT(*) FILTER (WHERE current_condition IN ('failed', 'offline')) as failed,
                    AVG(condition_score) as avg_condition,
                    AVG(service_capacity_percentage) as avg_service_capacity,
                    COUNT(*) FILTER (WHERE risk_level = 'critical') as critical_risk_count
                FROM digital_twin_states
                WHERE tenant_id = $1
                GROUP BY entity_type
                ORDER BY critical_risk_count DESC, avg_condition ASC
            """, tenant_id)
            
            return {
                'by_type': [dict(row) for row in breakdown],
                'total_entities': sum(row['total_count'] for row in breakdown)
            }
    
    # ===========================
    # EXECUTIVE ALERTS & INSIGHTS
    # ===========================
    
    async def create_executive_alert(
        self,
        tenant_id: str,
        alert_type: str,
        alert_category: str,
        severity: str,
        alert_title: str,
        alert_description: str,
        **kwargs
    ) -> str:
        """
        Create new executive alert.
        
        Args:
            tenant_id: Tenant ID
            alert_type: Type of alert
            alert_category: Category (operational, financial, safety, compliance)
            severity: critical, high, medium, low
            alert_title: Brief alert title
            alert_description: Detailed description
            **kwargs: Additional alert fields
        
        Returns:
            alert_id
        """
        async with self.db_pool.acquire() as conn:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            alert_id = f"alert_{alert_type}_{timestamp}"
            
            # Determine priority based on severity
            priority_map = {'critical': 10, 'high': 8, 'medium': 5, 'low': 3}
            priority = kwargs.get('priority', priority_map.get(severity, 5))
            
            await conn.execute("""
                INSERT INTO executive_alerts (
                    alert_id, tenant_id, alert_type, alert_category,
                    severity, priority, alert_title, alert_description,
                    affected_systems, affected_population,
                    operational_impact, financial_impact, reputational_risk,
                    status, requires_executive_action,
                    source_engine, source_entity_id, metadata
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
                    $11, $12, $13, $14, $15, $16, $17, $18
                )
            """, alert_id, tenant_id, alert_type, alert_category,
                severity, priority, alert_title, alert_description,
                kwargs.get('affected_systems', []),
                kwargs.get('affected_population', 0),
                kwargs.get('operational_impact', 'moderate'),
                kwargs.get('financial_impact', 0),
                kwargs.get('reputational_risk', 'medium'),
                'active',
                severity in ('critical', 'high'),
                kwargs.get('source_engine', 'executive_command_center'),
                kwargs.get('source_entity_id'),
                json.dumps(kwargs.get('metadata', {}))
            )
            
            return alert_id
    
    async def get_snapshot(self, snapshot_id: str) -> Dict[str, Any]:
        """Get specific snapshot by ID."""
        async with self.db_pool.acquire() as conn:
            snapshot = await conn.fetchrow("""
                SELECT * FROM executive_snapshots
                WHERE snapshot_id = $1
            """, snapshot_id)
            
            return dict(snapshot) if snapshot else None
    
    async def get_recent_snapshots(self, tenant_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent snapshots for trend analysis."""
        async with self.db_pool.acquire() as conn:
            snapshots = await conn.fetch("""
                SELECT * FROM executive_snapshots
                WHERE tenant_id = $1
                ORDER BY generated_at DESC
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(snapshot) for snapshot in snapshots]


# ===========================
# GLOBAL INSTANCE MANAGEMENT
# ===========================

_executive_command_center_instance = None


def initialize_executive_command_center(db_pool) -> ExecutiveCommandCenter:
    """
    Initialize Executive Command Center with database pool.
    
    Args:
        db_pool: AsyncPG connection pool
    
    Returns:
        ExecutiveCommandCenter instance
    """
    global _executive_command_center_instance
    _executive_command_center_instance = ExecutiveCommandCenter(db_pool)
    return _executive_command_center_instance


def get_executive_command_center() -> ExecutiveCommandCenter:
    """
    Get Executive Command Center instance.
    
    Returns:
        ExecutiveCommandCenter instance
    
    Raises:
        RuntimeError: If not initialized
    """
    if _executive_command_center_instance is None:
        raise RuntimeError("Executive Command Center not initialized. Call initialize_executive_command_center() first.")
    return _executive_command_center_instance
