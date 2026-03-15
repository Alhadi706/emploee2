"""
Data Lake and Advanced Analytics Engine
========================================

Purpose: Centralized data collection, storage, and analytics for
         large-scale operational and infrastructure data

Features:
- Multi-source data ingestion pipeline
- Real-time and batch data processing
- Advanced analytics and insights generation
- Historical trend analysis
- City performance scoring
- Service gap detection
- Infrastructure usage optimization

Data Sources:
- Event Bus (all system events)
- Digital Twin Engine (infrastructure state)
- Workflow Engine (operational workflows)
- Monitoring Engine (performance metrics)
- Government Operations Engine (citizen services)
- Knowledge Engine (AI insights)
- Environmental Router (NASA data, sensors)

Analytics Capabilities:
- City performance calculation
- Service gap detection
- Infrastructure usage analysis
- Operational insights generation
- Daily/monthly/yearly aggregations

Author: Digital Employees Platform
Version: 1.0.0
"""

import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from decimal import Decimal
import uuid

logger = logging.getLogger(__name__)


# =====================================================
# DATA MODELS
# =====================================================

@dataclass
class EventRecord:
    """Event data from event_bus"""
    event_id: str
    tenant_id: str
    source_engine: str
    event_type: str
    event_category: str
    severity_level: str
    data_payload: Dict
    event_timestamp: datetime
    
    def to_dict(self) -> Dict:
        return {
            'event_id': self.event_id,
            'tenant_id': self.tenant_id,
            'source_engine': self.source_engine,
            'event_type': self.event_type,
            'event_category': self.event_category,
            'severity_level': self.severity_level,
            'data_payload': self.data_payload,
            'event_timestamp': self.event_timestamp.isoformat()
        }


@dataclass
class MetricRecord:
    """Metric data from monitoring systems"""
    tenant_id: str
    source_engine: str
    metric_name: str
    metric_category: str
    metric_type: str
    metric_value: Optional[Decimal]
    data_payload: Dict
    measured_at: datetime
    
    def to_dict(self) -> Dict:
        return {
            'tenant_id': self.tenant_id,
            'source_engine': self.source_engine,
            'metric_name': self.metric_name,
            'metric_category': self.metric_category,
            'metric_type': self.metric_type,
            'metric_value': float(self.metric_value) if self.metric_value else None,
            'data_payload': self.data_payload,
            'measured_at': self.measured_at.isoformat()
        }


@dataclass
class InfrastructureSnapshot:
    """Infrastructure state snapshot"""
    asset_id: str
    tenant_id: str
    source_engine: str
    asset_type: str
    asset_category: str
    asset_name: str
    state: str
    condition_score: Decimal
    health_status: str
    utilization_rate: Optional[Decimal]
    data_payload: Dict
    snapshot_timestamp: datetime
    
    def to_dict(self) -> Dict:
        return {
            'asset_id': self.asset_id,
            'tenant_id': self.tenant_id,
            'source_engine': self.source_engine,
            'asset_type': self.asset_type,
            'asset_category': self.asset_category,
            'asset_name': self.asset_name,
            'state': self.state,
            'condition_score': float(self.condition_score),
            'health_status': self.health_status,
            'utilization_rate': float(self.utilization_rate) if self.utilization_rate else None,
            'data_payload': self.data_payload,
            'snapshot_timestamp': self.snapshot_timestamp.isoformat()
        }


@dataclass
class OperationRecord:
    """Operational activity record"""
    operation_id: str
    tenant_id: str
    source_engine: str
    operation_type: str
    operation_category: str
    operation_name: str
    workflow_status: Optional[str]
    priority: str
    status: str
    duration_minutes: Optional[int]
    quality_score: Optional[Decimal]
    customer_satisfaction: Optional[Decimal]
    data_payload: Dict
    created_at_timestamp: datetime
    
    def to_dict(self) -> Dict:
        return {
            'operation_id': self.operation_id,
            'tenant_id': self.tenant_id,
            'source_engine': self.source_engine,
            'operation_type': self.operation_type,
            'operation_category': self.operation_category,
            'operation_name': self.operation_name,
            'workflow_status': self.workflow_status,
            'priority': self.priority,
            'status': self.status,
            'duration_minutes': self.duration_minutes,
            'quality_score': float(self.quality_score) if self.quality_score else None,
            'customer_satisfaction': float(self.customer_satisfaction) if self.customer_satisfaction else None,
            'data_payload': self.data_payload,
            'created_at_timestamp': self.created_at_timestamp.isoformat()
        }


@dataclass
class EnvironmentalReading:
    """Environmental sensor reading"""
    sensor_id: str
    tenant_id: str
    source_engine: str
    data_type: str
    sensor_type: str
    measurement_category: str
    location_name: str
    latitude: Decimal
    longitude: Decimal
    measurement_name: str
    measurement_value: Decimal
    measurement_unit: str
    alert_level: str
    data_payload: Dict
    measured_at: datetime
    
    def to_dict(self) -> Dict:
        return {
            'sensor_id': self.sensor_id,
            'tenant_id': self.tenant_id,
            'source_engine': self.source_engine,
            'data_type': self.data_type,
            'sensor_type': self.sensor_type,
            'measurement_category': self.measurement_category,
            'location_name': self.location_name,
            'latitude': float(self.latitude),
            'longitude': float(self.longitude),
            'measurement_name': self.measurement_name,
            'measurement_value': float(self.measurement_value),
            'measurement_unit': self.measurement_unit,
            'alert_level': self.alert_level,
            'data_payload': self.data_payload,
            'measured_at': self.measured_at.isoformat()
        }


# =====================================================
# DATA LAKE ENGINE
# =====================================================

class DataLakeEngine:
    """
    Data Lake and Advanced Analytics Engine
    
    Manages:
    - Data ingestion from multiple sources
    - Centralized data storage
    - Advanced analytics and insights
    - Historical trend analysis
    - Performance scoring and optimization
    """
    
    def __init__(self, db_pool):
        """Initialize data lake engine"""
        self.db_pool = db_pool
        
        # Integration references
        self.event_bus = None
        self.digital_twin_engine = None
        self.workflow_engine = None
        self.monitoring_engine = None
        self.knowledge_engine = None
        
        # Background workers
        self._ingestion_running = False
        self._analytics_running = False
        
        logger.info("Data Lake Engine initialized")
    
    
    # =====================================================
    # INTEGRATION METHODS
    # =====================================================
    
    def integrate_with_event_bus(self, event_bus):
        """Integrate with Event Bus for real-time event ingestion"""
        self.event_bus = event_bus
        
        # Subscribe to all events for ingestion
        @event_bus.subscribe('*')
        async def ingest_all_events(event_data):
            """Ingest all events into data lake"""
            try:
                await self.ingest_event_data(
                    tenant_id=event_data.get('tenant_id', 'system'),
                    event_id=event_data.get('event_id', str(uuid.uuid4())),
                    event_type=event_data.get('event_type', 'unknown'),
                    event_category=self._categorize_event(event_data.get('event_type')),
                    severity_level=event_data.get('severity', 'info'),
                    source_engine=event_data.get('source_system', 'unknown'),
                    data_payload=event_data
                )
            except Exception as e:
                logger.error(f"Failed to ingest event into data lake: {e}")
        
        logger.info("✓ Integrated with Event Bus (real-time event ingestion)")
    
    def integrate_with_digital_twin_engine(self, digital_twin_engine):
        """Integrate with Digital Twin Engine"""
        self.digital_twin_engine = digital_twin_engine
        logger.info("✓ Integrated with Digital Twin Engine")
    
    def integrate_with_workflow_engine(self, workflow_engine):
        """Integrate with Workflow Engine"""
        self.workflow_engine = workflow_engine
        logger.info("✓ Integrated with Workflow Engine")
    
    def integrate_with_monitoring_engine(self, monitoring_engine):
        """Integrate with Monitoring Engine"""
        self.monitoring_engine = monitoring_engine
        logger.info("✓ Integrated with Monitoring Engine")
    
    def integrate_with_knowledge_engine(self, knowledge_engine):
        """Integrate with Knowledge Engine"""
        self.knowledge_engine = knowledge_engine
        logger.info("✓ Integrated with Knowledge Engine")
    
    
    # =====================================================
    # HELPER METHODS
    # =====================================================
    
    def _categorize_event(self, event_type: str) -> str:
        """Categorize event based on type"""
        if 'workflow' in event_type.lower():
            return 'workflow'
        elif 'incident' in event_type.lower() or 'alert' in event_type.lower():
            return 'incident'
        elif 'infrastructure' in event_type.lower() or 'asset' in event_type.lower():
            return 'infrastructure'
        elif 'user' in event_type.lower() or 'login' in event_type.lower():
            return 'user'
        else:
            return 'system'
    
    
    # =====================================================
    # DATA INGESTION PIPELINE
    # =====================================================
    
    async def ingest_event_data(self,
                                  tenant_id: str,
                                  event_id: str,
                                  event_type: str,
                                  event_category: str,
                                  severity_level: str,
                                  source_engine: str,
                                  data_payload: Dict,
                                  user_id: Optional[str] = None,
                                  location_name: Optional[str] = None,
                                  latitude: Optional[Decimal] = None,
                                  longitude: Optional[Decimal] = None,
                                  correlation_id: Optional[str] = None) -> int:
        """
        Ingest event data into data lake
        
        Args:
            tenant_id: Tenant identifier
            event_id: Event ID from event_bus
            event_type: Type of event
            event_category: system, user, workflow, infrastructure, incident
            severity_level: info, warning, error, critical
            source_engine: Source system
            data_payload: Full event payload
            user_id: User ID if applicable
            location_name: Location name if applicable
            latitude: Latitude if applicable
            longitude: Longitude if applicable
            correlation_id: Correlation ID for related events
        
        Returns:
            record_id of inserted record
        """
        async with self.db_pool.acquire() as conn:
            record_id = await conn.fetchval("""
                INSERT INTO data_lake_events (
                    event_id, tenant_id, source_engine, event_type, event_category,
                    severity_level, data_type, data_payload, user_id, location_name,
                    latitude, longitude, correlation_id, event_timestamp
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, NOW())
                RETURNING record_id
            """, event_id, tenant_id, source_engine, event_type, event_category,
            severity_level, f"event_{event_type}", data_payload, user_id, location_name,
            latitude, longitude, correlation_id)
            
            return record_id
    
    
    async def ingest_operation_data(self,
                                     tenant_id: str,
                                     operation_id: str,
                                     operation_type: str,
                                     operation_category: str,
                                     operation_name: str,
                                     source_engine: str,
                                     data_payload: Dict,
                                     status: str = 'pending',
                                     priority: str = 'medium',
                                     workflow_id: Optional[str] = None,
                                     workflow_status: Optional[str] = None,
                                     duration_minutes: Optional[int] = None,
                                     quality_score: Optional[Decimal] = None,
                                     customer_satisfaction: Optional[Decimal] = None) -> int:
        """
        Ingest operational workflow data
        
        Args:
            tenant_id: Tenant identifier
            operation_id: Operation identifier
            operation_type: workflow, task, ticket, inspection, permit
            operation_category: maintenance, service, admin, emergency
            operation_name: Operation name
            source_engine: Source system
            data_payload: Full operation payload
            status: Operation status
            priority: Priority level
            workflow_id: Workflow ID if applicable
            workflow_status: Workflow status
            duration_minutes: Duration in minutes
            quality_score: Quality assessment (0-100)
            customer_satisfaction: Satisfaction score (1-5)
        
        Returns:
            record_id of inserted record
        """
        async with self.db_pool.acquire() as conn:
            record_id = await conn.fetchval("""
                INSERT INTO data_lake_operations (
                    operation_id, tenant_id, source_engine, operation_type, operation_category,
                    data_type, operation_name, data_payload, workflow_id, workflow_status,
                    status, priority, duration_minutes, quality_score, customer_satisfaction,
                    created_at_timestamp
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, NOW())
                RETURNING record_id
            """, operation_id, tenant_id, source_engine, operation_type, operation_category,
            f"operation_{operation_type}", operation_name, data_payload, workflow_id, workflow_status,
            status, priority, duration_minutes, quality_score, customer_satisfaction)
            
            return record_id
    
    
    async def ingest_sensor_data(self,
                                  tenant_id: str,
                                  sensor_id: str,
                                  sensor_type: str,
                                  measurement_name: str,
                                  measurement_value: Decimal,
                                  measurement_unit: str,
                                  source_engine: str,
                                  data_payload: Dict,
                                  location_name: str,
                                  latitude: Decimal,
                                  longitude: Decimal,
                                  alert_level: str = 'normal',
                                  data_quality: str = 'good',
                                  threshold_breached: bool = False) -> int:
        """
        Ingest sensor and IoT device data
        
        Args:
            tenant_id: Tenant identifier
            sensor_id: Sensor identifier
            sensor_type: ground_station, satellite, iot_device, manual_reading
            measurement_name: Name of measurement
            measurement_value: Measurement value
            measurement_unit: Unit of measurement
            source_engine: Source system
            data_payload: Full sensor payload
            location_name: Location name
            latitude: Latitude
            longitude: Longitude
            alert_level: normal, warning, danger, critical
            data_quality: excellent, good, acceptable, questionable, poor
            threshold_breached: Whether threshold was breached
        
        Returns:
            record_id of inserted record
        """
        async with self.db_pool.acquire() as conn:
            # Categorize measurement
            measurement_category = self._categorize_measurement(measurement_name)
            
            record_id = await conn.fetchval("""
                INSERT INTO data_lake_environment (
                    sensor_id, tenant_id, source_engine, data_type, sensor_type,
                    measurement_category, data_payload, location_name, latitude, longitude,
                    measurement_name, measurement_value, measurement_unit, data_quality,
                    alert_level, threshold_breached, measured_at,
                    geom
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, NOW(),
                          ST_SetSRID(ST_MakePoint($10, $9), 4326))
                RETURNING record_id
            """, sensor_id, tenant_id, source_engine, f"sensor_{measurement_name}", sensor_type,
            measurement_category, data_payload, location_name, latitude, longitude,
            measurement_name, measurement_value, measurement_unit, data_quality,
            alert_level, threshold_breached)
            
            return record_id
    
    def _categorize_measurement(self, measurement_name: str) -> str:
        """Categorize environmental measurement"""
        measurement_lower = measurement_name.lower()
        
        if any(x in measurement_lower for x in ['temp', 'humidity', 'rain', 'wind', 'pressure']):
            return 'meteorological'
        elif any(x in measurement_lower for x in ['pm2.5', 'pm10', 'aqi', 'co2', 'o3', 'no2']):
            return 'pollution'
        elif any(x in measurement_lower for x in ['water', 'flow', 'quality', 'level']):
            return 'resource'
        elif any(x in measurement_lower for x in ['noise', 'vibration', 'radiation']):
            return 'safety'
        else:
            return 'other'
    
    
    async def ingest_environmental_data(self,
                                         tenant_id: str,
                                         sensor_id: str,
                                         data_type: str,
                                         sensor_type: str,
                                         source_engine: str,
                                         measurements: Dict[str, float],
                                         location_name: str,
                                         latitude: Decimal,
                                         longitude: Decimal,
                                         data_quality: str = 'good',
                                         metadata: Optional[Dict] = None) -> List[int]:
        """
        Ingest environmental data from NASA or sensor networks
        
        Args:
            tenant_id: Tenant identifier
            sensor_id: Sensor identifier
            data_type: Type of environmental data
            sensor_type: ground_station, satellite, iot_device
            source_engine: Source system (e.g., 'environmental_router')
            measurements: Dict of measurement_name -> value
            location_name: Location name
            latitude: Latitude
            longitude: Longitude
            data_quality: Data quality level
            metadata: Additional metadata
        
        Returns:
            List of record_ids inserted
        """
        record_ids = []
        
        # Insert each measurement as separate record
        for measurement_name, measurement_value in measurements.items():
            # Determine unit based on measurement type
            unit = self._get_measurement_unit(measurement_name)
            
            # Determine alert level based on thresholds
            alert_level = self._check_environmental_threshold(measurement_name, measurement_value)
            
            # Combine measurements into data_payload
            data_payload = {
                'measurements': measurements,
                'metadata': metadata or {},
                'sensor_id': sensor_id
            }
            
            record_id = await self.ingest_sensor_data(
                tenant_id=tenant_id,
                sensor_id=sensor_id,
                sensor_type=sensor_type,
                measurement_name=measurement_name,
                measurement_value=Decimal(str(measurement_value)),
                measurement_unit=unit,
                source_engine=source_engine,
                data_payload=data_payload,
                location_name=location_name,
                latitude=latitude,
                longitude=longitude,
                alert_level=alert_level,
                data_quality=data_quality,
                threshold_breached=(alert_level in ['danger', 'critical'])
            )
            
            record_ids.append(record_id)
        
        return record_ids
    
    def _get_measurement_unit(self, measurement_name: str) -> str:
        """Get appropriate unit for measurement"""
        units_map = {
            'temperature': '°C',
            'temp': '°C',
            'humidity': '%',
            'pressure': 'hPa',
            'rainfall': 'mm',
            'rain': 'mm',
            'wind_speed': 'm/s',
            'pm2.5': 'µg/m³',
            'pm10': 'µg/m³',
            'aqi': 'index',
            'co2': 'ppm',
            'o3': 'ppb',
            'no2': 'ppb',
            'noise': 'dB',
            'water_quality': 'index'
        }
        
        measurement_lower = measurement_name.lower()
        for key, unit in units_map.items():
            if key in measurement_lower:
                return unit
        
        return 'unit'
    
    def _check_environmental_threshold(self, measurement_name: str, value: float) -> str:
        """Check if environmental measurement exceeds thresholds"""
        # WHO/EPA thresholds (simplified)
        thresholds = {
            'pm2.5': {'warning': 25, 'danger': 50, 'critical': 100},  # µg/m³
            'pm10': {'warning': 50, 'danger': 100, 'critical': 200},  # µg/m³
            'aqi': {'warning': 100, 'danger': 150, 'critical': 200},
            'temperature': {'warning': 35, 'danger': 40, 'critical': 45},  # °C
            'noise': {'warning': 70, 'danger': 85, 'critical': 100}  # dB
        }
        
        measurement_lower = measurement_name.lower()
        for threshold_key, levels in thresholds.items():
            if threshold_key in measurement_lower:
                if value >= levels['critical']:
                    return 'critical'
                elif value >= levels['danger']:
                    return 'danger'
                elif value >= levels['warning']:
                    return 'warning'
                else:
                    return 'normal'
        
        return 'normal'
    
    
    async def ingest_workflow_data(self,
                                    tenant_id: str,
                                    workflow_id: str,
                                    workflow_name: str,
                                    workflow_status: str,
                                    source_engine: str,
                                    data_payload: Dict,
                                    priority: str = 'medium',
                                    assigned_to: Optional[str] = None,
                                    duration_minutes: Optional[int] = None) -> int:
        """
        Ingest workflow execution data
        
        Args:
            tenant_id: Tenant identifier
            workflow_id: Workflow identifier
            workflow_name: Workflow name
            workflow_status: pending, in_progress, completed, failed
            source_engine: Source system
            data_payload: Full workflow payload
            priority: Priority level
            assigned_to: Assigned user
            duration_minutes: Duration in minutes
        
        Returns:
            record_id of inserted record
        """
        return await self.ingest_operation_data(
            tenant_id=tenant_id,
            operation_id=workflow_id,
            operation_type='workflow',
            operation_category='workflow_execution',
            operation_name=workflow_name,
            source_engine=source_engine,
            data_payload=data_payload,
            status=workflow_status,
            priority=priority,
            workflow_id=workflow_id,
            workflow_status=workflow_status,
            duration_minutes=duration_minutes
        )
    
    
    async def ingest_infrastructure_snapshot(self,
                                              tenant_id: str,
                                              asset_id: str,
                                              asset_type: str,
                                              asset_category: str,
                                              asset_name: str,
                                              source_engine: str,
                                              data_payload: Dict,
                                              state: str = 'active',
                                              condition_score: Optional[Decimal] = None,
                                              health_status: Optional[str] = None,
                                              utilization_rate: Optional[Decimal] = None,
                                              location_name: Optional[str] = None,
                                              latitude: Optional[Decimal] = None,
                                              longitude: Optional[Decimal] = None) -> int:
        """
        Ingest infrastructure asset snapshot
        
        Args:
            tenant_id: Tenant identifier
            asset_id: Asset identifier
            asset_type: road, building, water_network, power_grid, park
            asset_category: transportation, utilities, facilities, public_spaces
            asset_name: Asset name
            source_engine: Source system
            data_payload: Full asset payload
            state: active, maintenance, degraded, failed, planned
            condition_score: Condition score (0-100)
            health_status: excellent, good, fair, poor, critical
            utilization_rate: Utilization percentage
            location_name: Location name
            latitude: Latitude
            longitude: Longitude
        
        Returns:
            record_id of inserted record
        """
        async with self.db_pool.acquire() as conn:
            record_id = await conn.fetchval("""
                INSERT INTO data_lake_infrastructure (
                    asset_id, tenant_id, source_engine, asset_type, asset_category,
                    data_type, asset_name, data_payload, state, condition_score,
                    health_status, utilization_rate, location_name, latitude, longitude,
                    snapshot_timestamp,
                    geom
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, NOW(),
                          CASE WHEN $14 IS NOT NULL AND $15 IS NOT NULL 
                               THEN ST_SetSRID(ST_MakePoint($15, $14), 4326) 
                               ELSE NULL END)
                RETURNING record_id
            """, asset_id, tenant_id, source_engine, asset_type, asset_category,
            f"infra_{asset_type}", asset_name, data_payload, state, condition_score,
            health_status, utilization_rate, location_name, latitude, longitude)
            
            return record_id
    
    
    # =====================================================
    # ANALYTICS CAPABILITIES
    # =====================================================
    
    async def calculate_city_performance(self,
                                          tenant_id: str,
                                          start_date: datetime,
                                          end_date: datetime) -> Dict:
        """
        Calculate comprehensive city performance score
        
        Returns performance across multiple dimensions:
        - Infrastructure health
        - Operational efficiency
        - Service quality
        - Environmental compliance
        - Citizen satisfaction
        
        Args:
            tenant_id: Tenant identifier
            start_date: Start date for analysis
            end_date: End date for analysis
        
        Returns:
            Dict with performance scores and breakdown
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.fetchrow(
                "SELECT * FROM calculate_city_performance($1, $2, $3)",
                tenant_id, start_date, end_date
            )
            
            return {
                'performance_score': float(result['performance_score'] or 0),
                'infrastructure_health': float(result['infrastructure_health'] or 0),
                'operational_efficiency': float(result['operational_efficiency'] or 0),
                'service_quality': float(result['service_quality'] or 0),
                'environmental_compliance': float(result['environmental_compliance'] or 0),
                'citizen_satisfaction': float(result['citizen_satisfaction'] or 0),
                'details': result['details']
            }
    
    
    async def detect_service_gaps(self,
                                   tenant_id: str,
                                   lookback_days: int = 30) -> List[Dict]:
        """
        Detect service gaps and improvement opportunities
        
        Identifies:
        - SLA breaches
        - Infrastructure degradation
        - Environmental non-compliance
        - Operational bottlenecks
        
        Args:
            tenant_id: Tenant identifier
            lookback_days: Days to look back for analysis
        
        Returns:
            List of service gaps with recommendations
        """
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM detect_service_gaps($1, $2)",
                tenant_id, lookback_days
            )
            
            gaps = []
            for row in rows:
                gaps.append({
                    'gap_type': row['gap_type'],
                    'gap_category': row['gap_category'],
                    'severity': row['severity'],
                    'affected_count': row['affected_count'],
                    'avg_delay_hours': float(row['avg_delay_hours']) if row['avg_delay_hours'] else None,
                    'gap_description': row['gap_description'],
                    'recommendations': row['recommendations']
                })
            
            return gaps
    
    
    async def analyze_infrastructure_usage(self,
                                            tenant_id: str,
                                            asset_type: Optional[str] = None) -> List[Dict]:
        """
        Analyze infrastructure utilization, capacity, and optimization opportunities
        
        Args:
            tenant_id: Tenant identifier
            asset_type: Filter by asset type (optional)
        
        Returns:
            List of infrastructure usage analysis by asset type
        """
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM analyze_infrastructure_usage($1, $2)",
                tenant_id, asset_type
            )
            
            analysis = []
            for row in rows:
                analysis.append({
                    'asset_type': row['asset_type'],
                    'total_assets': row['total_assets'],
                    'avg_utilization': float(row['avg_utilization'] or 0),
                    'underutilized_count': row['underutilized_count'],
                    'overutilized_count': row['overutilized_count'],
                    'optimal_count': row['optimal_count'],
                    'avg_condition_score': float(row['avg_condition_score'] or 0),
                    'maintenance_required_count': row['maintenance_required_count'],
                    'total_capacity': float(row['total_capacity'] or 0),
                    'used_capacity': float(row['used_capacity'] or 0),
                    'capacity_gap': float(row['capacity_gap'] or 0),
                    'recommendations': row['recommendations']
                })
            
            return analysis
    
    
    async def generate_operational_insights(self,
                                             tenant_id: str,
                                             start_date: datetime,
                                             end_date: datetime) -> List[Dict]:
        """
        Generate operational insights with trend analysis
        
        Provides insights on:
        - Average resolution time trends
        - SLA performance
        - Quality metrics
        - Efficiency improvements
        
        Args:
            tenant_id: Tenant identifier
            start_date: Start date for analysis
            end_date: End date for analysis
        
        Returns:
            List of operational insights with trends
        """
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM generate_operational_insights($1, $2, $3)",
                tenant_id, start_date, end_date
            )
            
            insights = []
            for row in rows:
                insights.append({
                    'insight_category': row['insight_category'],
                    'insight_type': row['insight_type'],
                    'metric_name': row['metric_name'],
                    'metric_value': float(row['metric_value'] or 0),
                    'trend': row['trend'],
                    'comparison_period_value': float(row['comparison_period_value'] or 0),
                    'change_percentage': float(row['change_percentage'] or 0),
                    'insight_text': row['insight_text'],
                    'recommendations': row['recommendations']
                })
            
            return insights
    
    
    # =====================================================
    # HISTORICAL AGGREGATIONS
    # =====================================================
    
    async def aggregate_daily_metrics(self,
                                       tenant_id: str,
                                       analysis_date: date) -> Dict:
        """
        Aggregate daily metrics across all data sources
        
        Args:
            tenant_id: Tenant identifier
            analysis_date: Date to aggregate
        
        Returns:
            Dict with daily aggregated metrics
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.fetchrow(
                "SELECT * FROM aggregate_daily_metrics($1, $2)",
                tenant_id, analysis_date
            )
            
            if not result:
                return {
                    'date': analysis_date.isoformat(),
                    'no_data': True
                }
            
            return {
                'aggregation_date': result['aggregation_date'].isoformat(),
                'total_events': result['total_events'],
                'total_operations': result['total_operations'],
                'completed_operations': result['completed_operations'],
                'avg_operation_duration': float(result['avg_operation_duration'] or 0),
                'sla_compliance_rate': float(result['sla_compliance_rate'] or 0),
                'avg_infrastructure_condition': float(result['avg_infrastructure_condition'] or 0),
                'environmental_compliance_rate': float(result['environmental_compliance_rate'] or 0),
                'critical_alerts': result['critical_alerts'],
                'details': result['details']
            }
    
    
    async def aggregate_monthly_metrics(self,
                                         tenant_id: str,
                                         year: int,
                                         month: int) -> Dict:
        """
        Aggregate monthly metrics for strategic analysis
        
        Args:
            tenant_id: Tenant identifier
            year: Year
            month: Month (1-12)
        
        Returns:
            Dict with monthly aggregated metrics
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.fetchrow(
                "SELECT * FROM aggregate_monthly_metrics($1, $2, $3)",
                tenant_id, year, month
            )
            
            if not result:
                return {
                    'year': year,
                    'month': month,
                    'no_data': True
                }
            
            return {
                'aggregation_year': result['aggregation_year'],
                'aggregation_month': result['aggregation_month'],
                'total_events': result['total_events'],
                'total_operations': result['total_operations'],
                'avg_operation_duration': float(result['avg_operation_duration'] or 0),
                'sla_compliance_rate': float(result['sla_compliance_rate'] or 0),
                'avg_infrastructure_condition': float(result['avg_infrastructure_condition'] or 0),
                'environmental_compliance_rate': float(result['environmental_compliance_rate'] or 0),
                'total_maintenance_operations': result['total_maintenance_operations'],
                'avg_citizen_satisfaction': float(result['avg_citizen_satisfaction'] or 0),
                'details': result['details']
            }
    
    
    async def get_yearly_trends(self,
                                 tenant_id: str,
                                 year: int) -> Dict:
        """
        Get yearly trends and strategic analysis
        
        Args:
            tenant_id: Tenant identifier
            year: Year to analyze
        
        Returns:
            Dict with yearly trends
        """
        # Aggregate all 12 months
        monthly_data = []
        for month in range(1, 13):
            month_metrics = await self.aggregate_monthly_metrics(tenant_id, year, month)
            if not month_metrics.get('no_data'):
                monthly_data.append(month_metrics)
        
        # Calculate yearly aggregates
        if not monthly_data:
            return {
                'year': year,
                'no_data': True
            }
        
        return {
            'year': year,
            'months_with_data': len(monthly_data),
            'total_events': sum(m['total_events'] for m in monthly_data),
            'total_operations': sum(m['total_operations'] for m in monthly_data),
            'avg_operation_duration': sum(m['avg_operation_duration'] for m in monthly_data) / len(monthly_data),
            'avg_sla_compliance_rate': sum(m['sla_compliance_rate'] for m in monthly_data) / len(monthly_data),
            'avg_infrastructure_condition': sum(m['avg_infrastructure_condition'] for m in monthly_data) / len(monthly_data),
            'avg_environmental_compliance': sum(m['environmental_compliance_rate'] for m in monthly_data) / len(monthly_data),
            'total_maintenance_operations': sum(m['total_maintenance_operations'] for m in monthly_data),
            'avg_citizen_satisfaction': sum(m['avg_citizen_satisfaction'] for m in monthly_data) / len(monthly_data),
            'monthly_breakdown': monthly_data
        }
    
    
    # =====================================================
    # BACKGROUND WORKERS
    # =====================================================
    
    async def start_ingestion_workers(self):
        """Start background workers for data ingestion"""
        if self._ingestion_running:
            logger.warning("Ingestion workers already running")
            return
        
        self._ingestion_running = True
        
        # Start periodic infrastructure snapshot worker
        asyncio.create_task(self._infrastructure_snapshot_worker())
        
        # Start periodic metrics collection worker
        asyncio.create_task(self._metrics_collection_worker())
        
        logger.info("✓ Data ingestion workers started")
    
    
    async def _infrastructure_snapshot_worker(self):
        """Background worker to snapshot infrastructure state"""
        while self._ingestion_running:
            try:
                # Run every hour
                await asyncio.sleep(3600)
                
                if self.digital_twin_engine:
                    logger.info("Taking infrastructure snapshots...")
                    # TODO: Implement integration with digital_twin_engine
                    # for asset in digital_twin_engine.get_all_assets():
                    #     await self.ingest_infrastructure_snapshot(...)
                
            except Exception as e:
                logger.error(f"Infrastructure snapshot worker error: {e}")
                await asyncio.sleep(60)
    
    
    async def _metrics_collection_worker(self):
        """Background worker to collect metrics"""
        while self._ingestion_running:
            try:
                # Run every 5 minutes
                await asyncio.sleep(300)
                
                if self.monitoring_engine:
                    logger.info("Collecting system metrics...")
                    # TODO: Implement integration with monitoring_engine
                    # metrics = monitoring_engine.get_current_metrics()
                    # for metric in metrics:
                    #     await self.ingest_metric_data(...)
                
            except Exception as e:
                logger.error(f"Metrics collection worker error: {e}")
                await asyncio.sleep(60)
    
    
    async def start_analytics_workers(self):
        """Start background workers for analytics"""
        if self._analytics_running:
            logger.warning("Analytics workers already running")
            return
        
        self._analytics_running = True
        
        # Start daily aggregation worker
        asyncio.create_task(self._daily_aggregation_worker())
        
        logger.info("✓ Analytics workers started")
    
    
    async def _daily_aggregation_worker(self):
        """Background worker to aggregate daily metrics"""
        while self._analytics_running:
            try:
                # Run daily at midnight
                await asyncio.sleep(86400)
                
                # Get yesterday's date
                yesterday = date.today() - timedelta(days=1)
                
                logger.info(f"Aggregating daily metrics for {yesterday}...")
                
                # Get all active tenants
                # TODO: Implement get_all_tenants
                # for tenant in get_all_tenants():
                #     await self.aggregate_daily_metrics(tenant['tenant_id'], yesterday)
                
            except Exception as e:
                logger.error(f"Daily aggregation worker error: {e}")
                await asyncio.sleep(3600)
    
    
    def stop_workers(self):
        """Stop all background workers"""
        self._ingestion_running = False
        self._analytics_running = False
        logger.info("✓ Data lake workers stopped")


# =====================================================
# GLOBAL ACCESSORS
# =====================================================

_data_lake_engine: Optional[DataLakeEngine] = None

def initialize_data_lake_engine(db_pool) -> DataLakeEngine:
    """Initialize global data lake engine instance"""
    global _data_lake_engine
    _data_lake_engine = DataLakeEngine(db_pool)
    return _data_lake_engine

def get_data_lake_engine() -> DataLakeEngine:
    """Get global data lake engine instance"""
    if _data_lake_engine is None:
        raise RuntimeError("Data lake engine not initialized")
    return _data_lake_engine
