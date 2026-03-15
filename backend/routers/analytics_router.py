"""
Analytics Router - Advanced City Analytics API
===============================================

Provides REST API access to data lake analytics capabilities:
- City performance metrics
- Infrastructure usage analysis
- Service gap detection
- Operational insights
- Environmental compliance
- Historical trends and aggregations

Analytics Categories:
- City Performance: Comprehensive city scoring across 5 dimensions
- Infrastructure: Asset utilization, health, and optimization
- Operations: Workflow efficiency, SLA compliance, quality metrics
- Environment: Sensor data, compliance, alerts
- Historical: Daily, monthly, yearly aggregations

Author: Digital Employees Platform
Version: 1.0.0
"""

from fastapi import APIRouter, HTTPException, Query, Path, Depends
from fastapi.responses import JSONResponse
from typing import Dict, List, Optional, Any
from datetime import datetime, date, timedelta
from decimal import Decimal
import logging

from data_lake_engine import get_data_lake_engine, DataLakeEngine

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


# =====================================================
# DEPENDENCY INJECTION
# =====================================================

async def get_engine() -> DataLakeEngine:
    """Dependency to get data lake engine instance"""
    try:
        return get_data_lake_engine()
    except RuntimeError:
        raise HTTPException(status_code=500, detail="Data lake engine not initialized")


# =====================================================
# CITY PERFORMANCE ENDPOINTS
# =====================================================

@router.get("/city-performance")
async def get_city_performance(
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get comprehensive city performance score
    
    Calculates performance across 5 dimensions:
    - Infrastructure Health (25%)
    - Operational Efficiency (25%)
    - Service Quality (20%)
    - Environmental Compliance (15%)
    - Citizen Satisfaction (15%)
    
    **Example:**
    ```
    GET /api/v1/analytics/city-performance?tenant_id=riyadh_municipality
        &start_date=2025-01-01&end_date=2025-01-31
    ```
    
    **Returns:**
    ```json
    {
      "performance_score": 85.5,
      "infrastructure_health": 90.0,
      "operational_efficiency": 82.5,
      "service_quality": 88.0,
      "environmental_compliance": 75.0,
      "citizen_satisfaction": 92.0,
      "details": {...}
    }
    ```
    """
    try:
        # Default to last 30 days if not specified
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        # Parse dates
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        # Calculate performance
        performance = await engine.calculate_city_performance(
            tenant_id=tenant_id,
            start_date=start_dt,
            end_date=end_dt
        )
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "period": {
                "start_date": start_date,
                "end_date": end_date
            },
            "performance": performance
        }
        
    except Exception as e:
        logger.error(f"Failed to calculate city performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/city-performance/historical")
async def get_city_performance_historical(
    tenant_id: str = Query(..., description="Tenant identifier"),
    months: int = Query(6, description="Number of months to retrieve", ge=1, le=24),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get historical city performance trends
    
    Retrieves monthly performance scores over time to identify trends.
    
    **Example:**
    ```
    GET /api/v1/analytics/city-performance/historical
        ?tenant_id=riyadh_municipality&months=12
    ```
    
    **Returns:**
    ```json
    {
      "success": true,
      "monthly_performance": [
        {
          "month": "2025-01",
          "performance_score": 85.5,
          "infrastructure_health": 90.0,
          ...
        },
        ...
      ]
    }
    ```
    """
    try:
        historical_data = []
        
        # Calculate performance for each month
        for i in range(months):
            # Calculate month offset
            end_date = datetime.now() - timedelta(days=30 * i)
            start_date = end_date - timedelta(days=30)
            
            performance = await engine.calculate_city_performance(
                tenant_id=tenant_id,
                start_date=start_date,
                end_date=end_date
            )
            
            historical_data.append({
                "month": end_date.strftime('%Y-%m'),
                "start_date": start_date.strftime('%Y-%m-%d'),
                "end_date": end_date.strftime('%Y-%m-%d'),
                **performance
            })
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "months_count": len(historical_data),
            "monthly_performance": historical_data
        }
        
    except Exception as e:
        logger.error(f"Failed to retrieve historical performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/city-performance/components")
async def get_city_performance_components(
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get detailed breakdown of city performance components
    
    Returns detailed breakdown of each performance dimension
    with underlying metrics and calculations.
    
    **Example:**
    ```
    GET /api/v1/analytics/city-performance/components
        ?tenant_id=riyadh_municipality
    ```
    """
    try:
        # Default to last 30 days
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        performance = await engine.calculate_city_performance(
            tenant_id=tenant_id,
            start_date=start_dt,
            end_date=end_dt
        )
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "period": {
                "start_date": start_date,
                "end_date": end_date
            },
            "overall_score": performance['performance_score'],
            "components": [
                {
                    "name": "Infrastructure Health",
                    "score": performance['infrastructure_health'],
                    "weight": 25,
                    "weighted_score": performance['infrastructure_health'] * 0.25,
                    "description": "Average condition score of active infrastructure assets"
                },
                {
                    "name": "Operational Efficiency",
                    "score": performance['operational_efficiency'],
                    "weight": 25,
                    "weighted_score": performance['operational_efficiency'] * 0.25,
                    "description": "Percentage of operations completed on time (SLA compliance)"
                },
                {
                    "name": "Service Quality",
                    "score": performance['service_quality'],
                    "weight": 20,
                    "weighted_score": performance['service_quality'] * 0.20,
                    "description": "Average quality score of completed operations"
                },
                {
                    "name": "Environmental Compliance",
                    "score": performance['environmental_compliance'],
                    "weight": 15,
                    "weighted_score": performance['environmental_compliance'] * 0.15,
                    "description": "Percentage of environmental readings in compliance"
                },
                {
                    "name": "Citizen Satisfaction",
                    "score": performance['citizen_satisfaction'],
                    "weight": 15,
                    "weighted_score": performance['citizen_satisfaction'] * 0.15,
                    "description": "Average citizen satisfaction rating (scaled to 100)"
                }
            ],
            "details": performance['details']
        }
        
    except Exception as e:
        logger.error(f"Failed to get performance components: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# INFRASTRUCTURE ANALYTICS ENDPOINTS
# =====================================================

@router.get("/infrastructure-usage")
async def get_infrastructure_usage(
    tenant_id: str = Query(..., description="Tenant identifier"),
    asset_type: Optional[str] = Query(None, description="Filter by asset type"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Analyze infrastructure utilization and capacity
    
    Provides analysis of:
    - Utilization rates (underutilized, optimal, overutilized)
    - Condition scores
    - Maintenance requirements
    - Capacity gaps
    - Optimization recommendations
    
    **Example:**
    ```
    GET /api/v1/analytics/infrastructure-usage
        ?tenant_id=riyadh_municipality&asset_type=road
    ```
    
    **Returns:**
    ```json
    {
      "success": true,
      "infrastructure_analysis": [
        {
          "asset_type": "road",
          "total_assets": 1500,
          "avg_utilization": 75.5,
          "underutilized_count": 150,
          "overutilized_count": 200,
          "optimal_count": 1150,
          "recommendations": {...}
        }
      ]
    }
    ```
    """
    try:
        analysis = await engine.analyze_infrastructure_usage(
            tenant_id=tenant_id,
            asset_type=asset_type
        )
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "asset_type_filter": asset_type,
            "infrastructure_analysis": analysis
        }
        
    except Exception as e:
        logger.error(f"Failed to analyze infrastructure usage: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/infrastructure-health")
async def get_infrastructure_health(
    tenant_id: str = Query(..., description="Tenant identifier"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get current infrastructure health status
    
    Uses v_infrastructure_health view to get real-time health metrics
    for all infrastructure assets.
    
    **Example:**
    ```
    GET /api/v1/analytics/infrastructure-health?tenant_id=riyadh_municipality
    ```
    """
    try:
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT * FROM v_infrastructure_health
                WHERE tenant_id = $1
                ORDER BY avg_condition_score ASC
            """, tenant_id)
            
            health_data = []
            for row in rows:
                health_data.append({
                    'asset_type': row['asset_type'],
                    'asset_category': row['asset_category'],
                    'total_assets': row['total_assets'],
                    'avg_condition_score': float(row['avg_condition_score'] or 0),
                    'critical_assets': row['critical_assets'],
                    'poor_assets': row['poor_assets'],
                    'maintenance_required': row['maintenance_required'],
                    'avg_utilization_rate': float(row['avg_utilization_rate'] or 0),
                    'maintenance_due_soon': row['maintenance_due_soon']
                })
            
            return {
                "success": True,
                "tenant_id": tenant_id,
                "infrastructure_health": health_data
            }
        
    except Exception as e:
        logger.error(f"Failed to get infrastructure health: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/infrastructure-maintenance")
async def get_infrastructure_maintenance_forecast(
    tenant_id: str = Query(..., description="Tenant identifier"),
    days_ahead: int = Query(90, description="Days to forecast ahead", ge=1, le=365),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get infrastructure maintenance forecast
    
    Identifies assets requiring maintenance in the specified timeframe.
    
    **Example:**
    ```
    GET /api/v1/analytics/infrastructure-maintenance
        ?tenant_id=riyadh_municipality&days_ahead=90
    ```
    """
    try:
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    asset_type,
                    asset_category,
                    COUNT(*) as assets_due,
                    AVG(condition_score) as avg_condition,
                    MIN(next_maintenance_date) as earliest_maintenance,
                    MAX(next_maintenance_date) as latest_maintenance
                FROM data_lake_infrastructure
                WHERE tenant_id = $1
                  AND state = 'active'
                  AND next_maintenance_date IS NOT NULL
                  AND next_maintenance_date <= NOW() + INTERVAL '%s days'
                GROUP BY asset_type, asset_category
                ORDER BY COUNT(*) DESC
            """ % days_ahead, tenant_id)
            
            maintenance_forecast = []
            for row in rows:
                maintenance_forecast.append({
                    'asset_type': row['asset_type'],
                    'asset_category': row['asset_category'],
                    'assets_due': row['assets_due'],
                    'avg_condition': float(row['avg_condition'] or 0),
                    'earliest_maintenance': row['earliest_maintenance'].isoformat() if row['earliest_maintenance'] else None,
                    'latest_maintenance': row['latest_maintenance'].isoformat() if row['latest_maintenance'] else None
                })
            
            return {
                "success": True,
                "tenant_id": tenant_id,
                "forecast_days": days_ahead,
                "maintenance_forecast": maintenance_forecast
            }
        
    except Exception as e:
        logger.error(f"Failed to get maintenance forecast: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# SERVICE QUALITY ENDPOINTS
# =====================================================

@router.get("/service-gaps")
async def get_service_gaps(
    tenant_id: str = Query(..., description="Tenant identifier"),
    lookback_days: int = Query(30, description="Days to look back", ge=1, le=365),
    severity: Optional[str] = Query(None, description="Filter by severity (critical, high, medium, low)"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Detect service gaps and improvement opportunities
    
    Identifies:
    - SLA breaches by category
    - Infrastructure degradation
    - Environmental non-compliance
    - Operational bottlenecks
    
    **Example:**
    ```
    GET /api/v1/analytics/service-gaps
        ?tenant_id=riyadh_municipality&lookback_days=30&severity=high
    ```
    
    **Returns:**
    ```json
    {
      "success": true,
      "service_gaps": [
        {
          "gap_type": "sla_breach",
          "gap_category": "maintenance",
          "severity": "high",
          "affected_count": 45,
          "avg_delay_hours": 12.5,
          "gap_description": "High SLA breach rate in maintenance category",
          "recommendations": {...}
        }
      ]
    }
    ```
    """
    try:
        gaps = await engine.detect_service_gaps(
            tenant_id=tenant_id,
            lookback_days=lookback_days
        )
        
        # Filter by severity if specified
        if severity:
            gaps = [g for g in gaps if g['severity'] == severity]
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "lookback_days": lookback_days,
            "severity_filter": severity,
            "gaps_count": len(gaps),
            "service_gaps": gaps
        }
        
    except Exception as e:
        logger.error(f"Failed to detect service gaps: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/service-quality")
async def get_service_quality_trends(
    tenant_id: str = Query(..., description="Tenant identifier"),
    weeks: int = Query(12, description="Number of weeks to retrieve", ge=1, le=52),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get service quality trends
    
    Uses v_service_quality_trends view to get weekly quality metrics.
    
    **Example:**
    ```
    GET /api/v1/analytics/service-quality
        ?tenant_id=riyadh_municipality&weeks=12
    ```
    """
    try:
        async with engine.db_pool.acquire() as conn:
            cutoff_date = datetime.now() - timedelta(weeks=weeks)
            
            rows = await conn.fetch("""
                SELECT * FROM v_service_quality_trends
                WHERE tenant_id = $1
                  AND week_start >= $2
                ORDER BY week_start DESC
            """, tenant_id, cutoff_date)
            
            quality_trends = []
            for row in rows:
                quality_trends.append({
                    'week_start': row['week_start'].isoformat(),
                    'operation_type': row['operation_type'],
                    'total_operations': row['total_operations'],
                    'avg_quality_score': float(row['avg_quality_score'] or 0),
                    'avg_satisfaction': float(row['avg_satisfaction'] or 0),
                    'avg_duration': float(row['avg_duration'] or 0),
                    'sla_compliance_rate': float(row['sla_compliance_rate'] or 0),
                    'escalation_count': row['escalation_count']
                })
            
            return {
                "success": True,
                "tenant_id": tenant_id,
                "weeks_count": len(quality_trends),
                "quality_trends": quality_trends
            }
        
    except Exception as e:
        logger.error(f"Failed to get service quality trends: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sla-compliance")
async def get_sla_compliance(
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    operation_category: Optional[str] = Query(None, description="Filter by operation category"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get SLA compliance metrics
    
    Provides detailed SLA compliance analysis by category and priority.
    
    **Example:**
    ```
    GET /api/v1/analytics/sla-compliance
        ?tenant_id=riyadh_municipality&operation_category=maintenance
    ```
    """
    try:
        # Default to last 30 days
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        async with engine.db_pool.acquire() as conn:
            query = """
                SELECT 
                    operation_category,
                    priority,
                    COUNT(*) as total_operations,
                    COUNT(*) FILTER (WHERE status = 'completed') as completed_operations,
                    COUNT(*) FILTER (WHERE sla_breached = true) as sla_breaches,
                    ROUND(100.0 * COUNT(*) FILTER (WHERE sla_breached = false AND status = 'completed') 
                          / NULLIF(COUNT(*) FILTER (WHERE status = 'completed'), 0), 2) as compliance_rate,
                    AVG(duration_minutes) FILTER (WHERE status = 'completed') as avg_duration,
                    AVG(sla_target_hours) as avg_sla_target
                FROM data_lake_operations
                WHERE tenant_id = $1
                  AND created_at_timestamp >= $2::date
                  AND created_at_timestamp <= $3::date
            """
            
            params = [tenant_id, start_date, end_date]
            
            if operation_category:
                query += " AND operation_category = $4"
                params.append(operation_category)
            
            query += " GROUP BY operation_category, priority ORDER BY total_operations DESC"
            
            rows = await conn.fetch(query, *params)
            
            sla_compliance = []
            for row in rows:
                sla_compliance.append({
                    'operation_category': row['operation_category'],
                    'priority': row['priority'],
                    'total_operations': row['total_operations'],
                    'completed_operations': row['completed_operations'],
                    'sla_breaches': row['sla_breaches'],
                    'compliance_rate': float(row['compliance_rate'] or 0),
                    'avg_duration_minutes': float(row['avg_duration'] or 0),
                    'avg_sla_target_hours': float(row['avg_sla_target'] or 0)
                })
            
            return {
                "success": True,
                "tenant_id": tenant_id,
                "period": {
                    "start_date": start_date,
                    "end_date": end_date
                },
                "category_filter": operation_category,
                "sla_compliance": sla_compliance
            }
        
    except Exception as e:
        logger.error(f"Failed to get SLA compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# OPERATIONAL EFFICIENCY ENDPOINTS
# =====================================================

@router.get("/operational-efficiency")
async def get_operational_efficiency(
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get operational efficiency metrics
    
    Provides comprehensive operational efficiency analysis including:
    - Average completion times
    - Resource utilization
    - Quality metrics
    - Cost efficiency
    
    **Example:**
    ```
    GET /api/v1/analytics/operational-efficiency
        ?tenant_id=riyadh_municipality
    ```
    """
    try:
        # Default to last 30 days
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        async with engine.db_pool.acquire() as conn:
            result = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_operations,
                    COUNT(*) FILTER (WHERE status = 'completed') as completed,
                    COUNT(*) FILTER (WHERE status = 'in_progress') as in_progress,
                    COUNT(*) FILTER (WHERE status = 'pending') as pending,
                    ROUND(100.0 * COUNT(*) FILTER (WHERE status = 'completed') 
                          / NULLIF(COUNT(*), 0), 2) as completion_rate,
                    AVG(duration_minutes) FILTER (WHERE status = 'completed') as avg_duration,
                    AVG(quality_score) as avg_quality,
                    AVG(customer_satisfaction) as avg_satisfaction,
                    COUNT(*) FILTER (WHERE sla_breached = true) as sla_breaches
                FROM data_lake_operations
                WHERE tenant_id = $1
                  AND created_at_timestamp >= $2::date
                  AND created_at_timestamp <= $3::date
            """, tenant_id, start_date, end_date)
            
            return {
                "success": True,
                "tenant_id": tenant_id,
                "period": {
                    "start_date": start_date,
                    "end_date": end_date
                },
                "efficiency_metrics": {
                    'total_operations': result['total_operations'],
                    'completed': result['completed'],
                    'in_progress': result['in_progress'],
                    'pending': result['pending'],
                    'completion_rate': float(result['completion_rate'] or 0),
                    'avg_duration_minutes': float(result['avg_duration'] or 0),
                    'avg_quality_score': float(result['avg_quality'] or 0),
                    'avg_satisfaction': float(result['avg_satisfaction'] or 0),
                    'sla_breaches': result['sla_breaches']
                }
            }
        
    except Exception as e:
        logger.error(f"Failed to get operational efficiency: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/operational-insights")
async def get_operational_insights(
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Generate operational insights with trend analysis
    
    Provides insights on:
    - Average resolution time trends
    - SLA performance trends
    - Quality metric changes
    - Efficiency improvements/declines
    
    **Example:**
    ```
    GET /api/v1/analytics/operational-insights
        ?tenant_id=riyadh_municipality
    ```
    
    **Returns:**
    ```json
    {
      "success": true,
      "insights": [
        {
          "insight_category": "workflow_efficiency",
          "insight_type": "trend",
          "metric_name": "average_resolution_time",
          "metric_value": 125.5,
          "trend": "improving",
          "change_percentage": -15.2,
          "insight_text": "Resolution time improved by 15.2%",
          "recommendations": {...}
        }
      ]
    }
    ```
    """
    try:
        # Default to last 30 days
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        insights = await engine.generate_operational_insights(
            tenant_id=tenant_id,
            start_date=start_dt,
            end_date=end_dt
        )
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "period": {
                "start_date": start_date,
                "end_date": end_date
            },
            "insights_count": len(insights),
            "operational_insights": insights
        }
        
    except Exception as e:
        logger.error(f"Failed to generate operational insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/workflow-performance")
async def get_workflow_performance(
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get workflow performance analytics
    
    Provides detailed workflow performance metrics by workflow type.
    
    **Example:**
    ```
    GET /api/v1/analytics/workflow-performance
        ?tenant_id=riyadh_municipality
    ```
    """
    try:
        # Default to last 30 days
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    workflow_id,
                    operation_name,
                    COUNT(*) as executions,
                    COUNT(*) FILTER (WHERE status = 'completed') as completed,
                    COUNT(*) FILTER (WHERE status = 'failed') as failed,
                    AVG(duration_minutes) FILTER (WHERE status = 'completed') as avg_duration,
                    MIN(duration_minutes) FILTER (WHERE status = 'completed') as min_duration,
                    MAX(duration_minutes) FILTER (WHERE status = 'completed') as max_duration,
                    AVG(quality_score) as avg_quality
                FROM data_lake_operations
                WHERE tenant_id = $1
                  AND operation_type = 'workflow'
                  AND created_at_timestamp >= $2::date
                  AND created_at_timestamp <= $3::date
                GROUP BY workflow_id, operation_name
                ORDER BY executions DESC
            """, tenant_id, start_date, end_date)
            
            workflow_performance = []
            for row in rows:
                workflow_performance.append({
                    'workflow_id': row['workflow_id'],
                    'workflow_name': row['operation_name'],
                    'total_executions': row['executions'],
                    'completed': row['completed'],
                    'failed': row['failed'],
                    'success_rate': round(100.0 * row['completed'] / row['executions'], 2) if row['executions'] > 0 else 0,
                    'avg_duration_minutes': float(row['avg_duration'] or 0),
                    'min_duration_minutes': float(row['min_duration'] or 0),
                    'max_duration_minutes': float(row['max_duration'] or 0),
                    'avg_quality_score': float(row['avg_quality'] or 0)
                })
            
            return {
                "success": True,
                "tenant_id": tenant_id,
                "period": {
                    "start_date": start_date,
                    "end_date": end_date
                },
                "workflow_performance": workflow_performance
            }
        
    except Exception as e:
        logger.error(f"Failed to get workflow performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# ENVIRONMENTAL ANALYTICS ENDPOINTS
# =====================================================

@router.get("/environmental-compliance")
async def get_environmental_compliance(
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    measurement_category: Optional[str] = Query(None, description="Filter by category"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get environmental compliance status
    
    Provides compliance analysis for environmental measurements
    against WHO/EPA standards.
    
    **Example:**
    ```
    GET /api/v1/analytics/environmental-compliance
        ?tenant_id=riyadh_municipality&measurement_category=pollution
    ```
    """
    try:
        # Default to last 30 days
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        async with engine.db_pool.acquire() as conn:
            query = """
                SELECT 
                    measurement_category,
                    measurement_name,
                    COUNT(*) as total_readings,
                    COUNT(*) FILTER (WHERE compliance_status = 'compliant') as compliant,
                    COUNT(*) FILTER (WHERE threshold_breached = true) as threshold_breaches,
                    COUNT(*) FILTER (WHERE alert_level = 'critical') as critical_alerts,
                    AVG(measurement_value) as avg_value,
                    MIN(measurement_value) as min_value,
                    MAX(measurement_value) as max_value
                FROM data_lake_environment
                WHERE tenant_id = $1
                  AND measured_at >= $2::date
                  AND measured_at <= $3::date
            """
            
            params = [tenant_id, start_date, end_date]
            
            if measurement_category:
                query += " AND measurement_category = $4"
                params.append(measurement_category)
            
            query += " GROUP BY measurement_category, measurement_name ORDER BY total_readings DESC"
            
            rows = await conn.fetch(query, *params)
            
            compliance_data = []
            for row in rows:
                compliance_rate = round(100.0 * row['compliant'] / row['total_readings'], 2) if row['total_readings'] > 0 else 0
                
                compliance_data.append({
                    'measurement_category': row['measurement_category'],
                    'measurement_name': row['measurement_name'],
                    'total_readings': row['total_readings'],
                    'compliant_readings': row['compliant'],
                    'threshold_breaches': row['threshold_breaches'],
                    'critical_alerts': row['critical_alerts'],
                    'compliance_rate': compliance_rate,
                    'avg_value': float(row['avg_value'] or 0),
                    'min_value': float(row['min_value'] or 0),
                    'max_value': float(row['max_value'] or 0)
                })
            
            return {
                "success": True,
                "tenant_id": tenant_id,
                "period": {
                    "start_date": start_date,
                    "end_date": end_date
                },
                "category_filter": measurement_category,
                "environmental_compliance": compliance_data
            }
        
    except Exception as e:
        logger.error(f"Failed to get environmental compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/environmental-trends")
async def get_environmental_trends(
    tenant_id: str = Query(..., description="Tenant identifier"),
    measurement_name: str = Query(..., description="Measurement name (e.g., 'pm2.5', 'temperature')"),
    days: int = Query(30, description="Number of days to retrieve", ge=1, le=365),
    aggregation: str = Query("daily", description="Aggregation period (hourly, daily, weekly)"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get environmental measurement trends
    
    Provides time-series trends for specific environmental measurements.
    
    **Example:**
    ```
    GET /api/v1/analytics/environmental-trends
        ?tenant_id=riyadh_municipality&measurement_name=pm2.5&days=30&aggregation=daily
    ```
    """
    try:
        async with engine.db_pool.acquire() as conn:
            start_date = datetime.now() - timedelta(days=days)
            
            # Determine aggregation interval
            if aggregation == 'hourly':
                trunc_func = "date_trunc('hour', measured_at)"
            elif aggregation == 'weekly':
                trunc_func = "date_trunc('week', measured_at)"
            else:  # daily
                trunc_func = "date_trunc('day', measured_at)"
            
            query = f"""
                SELECT 
                    {trunc_func} as period,
                    COUNT(*) as readings_count,
                    AVG(measurement_value) as avg_value,
                    MIN(measurement_value) as min_value,
                    MAX(measurement_value) as max_value,
                    COUNT(*) FILTER (WHERE threshold_breached = true) as breached_count,
                    MAX(alert_level) as max_alert_level
                FROM data_lake_environment
                WHERE tenant_id = $1
                  AND measurement_name = $2
                  AND measured_at >= $3
                GROUP BY period
                ORDER BY period DESC
            """
            
            rows = await conn.fetch(query, tenant_id, measurement_name, start_date)
            
            trends = []
            for row in rows:
                trends.append({
                    'period': row['period'].isoformat(),
                    'readings_count': row['readings_count'],
                    'avg_value': float(row['avg_value'] or 0),
                    'min_value': float(row['min_value'] or 0),
                    'max_value': float(row['max_value'] or 0),
                    'threshold_breaches': row['breached_count'],
                    'max_alert_level': row['max_alert_level']
                })
            
            return {
                "success": True,
                "tenant_id": tenant_id,
                "measurement_name": measurement_name,
                "aggregation": aggregation,
                "days": days,
                "environmental_trends": trends
            }
        
    except Exception as e:
        logger.error(f"Failed to get environmental trends: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# HISTORICAL AGGREGATION ENDPOINTS
# =====================================================

@router.get("/daily-summary/{date}")
async def get_daily_summary(
    date: str = Path(..., description="Date in YYYY-MM-DD format"),
    tenant_id: str = Query(..., description="Tenant identifier"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get daily summary metrics
    
    Provides aggregated metrics for a specific day across all data sources.
    
    **Example:**
    ```
    GET /api/v1/analytics/daily-summary/2025-01-15
        ?tenant_id=riyadh_municipality
    ```
    """
    try:
        analysis_date = datetime.fromisoformat(date).date()
        
        summary = await engine.aggregate_daily_metrics(
            tenant_id=tenant_id,
            analysis_date=analysis_date
        )
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "daily_summary": summary
        }
        
    except Exception as e:
        logger.error(f"Failed to get daily summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/monthly-summary/{year}/{month}")
async def get_monthly_summary(
    year: int = Path(..., description="Year (e.g., 2025)", ge=2020, le=2100),
    month: int = Path(..., description="Month (1-12)", ge=1, le=12),
    tenant_id: str = Query(..., description="Tenant identifier"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get monthly summary metrics
    
    Provides aggregated metrics for a specific month for strategic analysis.
    
    **Example:**
    ```
    GET /api/v1/analytics/monthly-summary/2025/1
        ?tenant_id=riyadh_municipality
    ```
    """
    try:
        summary = await engine.aggregate_monthly_metrics(
            tenant_id=tenant_id,
            year=year,
            month=month
        )
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "monthly_summary": summary
        }
        
    except Exception as e:
        logger.error(f"Failed to get monthly summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/yearly-trends/{year}")
async def get_yearly_trends(
    year: int = Path(..., description="Year (e.g., 2025)", ge=2020, le=2100),
    tenant_id: str = Query(..., description="Tenant identifier"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get yearly trends and strategic analysis
    
    Aggregates all 12 months for comprehensive yearly analysis.
    
    **Example:**
    ```
    GET /api/v1/analytics/yearly-trends/2025
        ?tenant_id=riyadh_municipality
    ```
    """
    try:
        yearly_trends = await engine.get_yearly_trends(
            tenant_id=tenant_id,
            year=year
        )
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "yearly_trends": yearly_trends
        }
        
    except Exception as e:
        logger.error(f"Failed to get yearly trends: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# DASHBOARD & EXPORT ENDPOINTS
# =====================================================

@router.get("/dashboard-overview")
async def get_dashboard_overview(
    tenant_id: str = Query(..., description="Tenant identifier"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Get comprehensive dashboard overview
    
    Provides all key metrics for executive dashboard in single call.
    
    **Example:**
    ```
    GET /api/v1/analytics/dashboard-overview?tenant_id=riyadh_municipality
    ```
    """
    try:
        # Get current period (last 30 days)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        # Get city performance
        performance = await engine.calculate_city_performance(
            tenant_id=tenant_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # Get service gaps
        gaps = await engine.detect_service_gaps(
            tenant_id=tenant_id,
            lookback_days=30
        )
        
        # Get infrastructure usage
        infrastructure = await engine.analyze_infrastructure_usage(
            tenant_id=tenant_id,
            asset_type=None
        )
        
        # Get operational insights
        insights = await engine.generate_operational_insights(
            tenant_id=tenant_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # Get yesterday's daily summary
        yesterday = date.today() - timedelta(days=1)
        daily_summary = await engine.aggregate_daily_metrics(
            tenant_id=tenant_id,
            analysis_date=yesterday
        )
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "period": {
                "start_date": start_date.strftime('%Y-%m-%d'),
                "end_date": end_date.strftime('%Y-%m-%d')
            },
            "dashboard": {
                "city_performance": performance,
                "critical_gaps": [g for g in gaps if g['severity'] in ['critical', 'high']],
                "infrastructure_summary": {
                    'total_asset_types': len(infrastructure),
                    'avg_utilization': sum(i['avg_utilization'] for i in infrastructure) / len(infrastructure) if infrastructure else 0,
                    'total_maintenance_required': sum(i['maintenance_required_count'] for i in infrastructure)
                },
                "key_insights": insights[:5],  # Top 5 insights
                "yesterday_summary": daily_summary
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get dashboard overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export-report")
async def export_analytics_report(
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    report_type: str = Query("comprehensive", description="Report type (comprehensive, performance, operations, infrastructure)"),
    engine: DataLakeEngine = Depends(get_engine)
) -> Dict:
    """
    Export comprehensive analytics report
    
    Generates exportable report with all analytics data.
    
    **Example:**
    ```
    GET /api/v1/analytics/export-report
        ?tenant_id=riyadh_municipality&report_type=comprehensive
    ```
    """
    try:
        # Default to last 30 days
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        report = {
            "report_metadata": {
                "tenant_id": tenant_id,
                "report_type": report_type,
                "period": {
                    "start_date": start_date,
                    "end_date": end_date
                },
                "generated_at": datetime.now().isoformat()
            }
        }
        
        if report_type in ['comprehensive', 'performance']:
            report['city_performance'] = await engine.calculate_city_performance(
                tenant_id, start_dt, end_dt
            )
        
        if report_type in ['comprehensive', 'operations']:
            report['service_gaps'] = await engine.detect_service_gaps(tenant_id, 30)
            report['operational_insights'] = await engine.generate_operational_insights(
                tenant_id, start_dt, end_dt
            )
        
        if report_type in ['comprehensive', 'infrastructure']:
            report['infrastructure_usage'] = await engine.analyze_infrastructure_usage(
                tenant_id, None
            )
        
        return {
            "success": True,
            "analytics_report": report
        }
        
    except Exception as e:
        logger.error(f"Failed to export analytics report: {e}")
        raise HTTPException(status_code=500, detail=str(e))
