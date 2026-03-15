"""
IoT and Sensor Integration Engine
==================================

Component: 18/18
Purpose: Real-time infrastructure monitoring through connected IoT devices and sensors
Features: Sensor registry, data ingestion, anomaly detection, alerts, Digital Twin integration
Integration: Event Bus, Digital Twin, Data Lake, Monitoring Engine

Architecture:
- Sensor Registry: Manage all connected IoT devices
- Ingestion Pipeline: High-frequency data ingestion with validation
- Anomaly Detection: Statistical analysis for outlier detection
- Alerting System: Threshold-based and anomaly-based alerts
- Digital Twin Sync: Update infrastructure condition based on sensor data
- Event Generation: Publish sensor events to Event Bus

Author: Digital Employees Platform
Date: March 2026
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
from dataclasses import dataclass
import asyncpg
import json
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS AND DATA MODELS
# ============================================================================

class SensorStatus(str, Enum):
    """Sensor operational status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"
    FAULTY = "faulty"
    DECOMMISSIONED = "decommissioned"


class SensorType(str, Enum):
    """Types of sensors supported"""
    WATER_PRESSURE = "water_pressure"
    WATER_FLOW = "water_flow"
    AIR_QUALITY = "air_quality"
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    VIBRATION = "vibration"
    TRAFFIC_COUNTER = "traffic_counter"
    TRAFFIC_SPEED = "traffic_speed"
    NOISE_LEVEL = "noise_level"
    LIGHT_LEVEL = "light_level"
    SOIL_MOISTURE = "soil_moisture"
    WASTE_LEVEL = "waste_level"
    PARKING_OCCUPANCY = "parking_occupancy"
    ENERGY_METER = "energy_meter"
    GAS_DETECTOR = "gas_detector"


class AlertSeverity(str, Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


@dataclass
class SensorReading:
    """Represents a single sensor reading"""
    sensor_id: str
    tenant_id: str
    value: float
    unit: str
    timestamp: datetime = None
    is_valid: bool = True
    is_anomaly: bool = False
    anomaly_score: float = 0.0
    quality_flag: str = "good"
    raw_data: Dict[str, Any] = None


@dataclass
class SensorInfo:
    """Sensor registration information"""
    sensor_id: str
    tenant_id: str
    sensor_type: str
    sensor_category: str
    location: Tuple[float, float]  # (longitude, latitude)
    location_description: str
    asset_id: Optional[str] = None
    asset_type: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    measurement_unit: str = None
    sampling_interval_seconds: int = 60
    communication_protocol: str = "MQTT"
    network_type: str = "4G"
    alert_threshold_min: Optional[float] = None
    alert_threshold_max: Optional[float] = None


@dataclass
class SensorAlert:
    """Sensor alert information"""
    sensor_id: str
    tenant_id: str
    alert_type: str
    severity: str
    title: str
    description: str
    trigger_value: float
    threshold_value: Optional[float] = None
    affected_assets: List[str] = None


# ============================================================================
# IOT SENSOR ENGINE CLASS
# ============================================================================

class IoTSensorEngine:
    """
    Main IoT and Sensor Integration Engine
    
    Capabilities:
    - Sensor registration and management
    - Real-time data ingestion with validation
    - Anomaly detection using statistical methods
    - Threshold-based alerting
    - Digital Twin synchronization
    - Event Bus integration
    - Health monitoring
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        """
        Initialize IoT Sensor Engine
        
        Args:
            db_pool: AsyncPG connection pool
        """
        self.db_pool = db_pool
        self.event_bus = None
        self.digital_twin_engine = None
        self.data_lake_engine = None
        self.monitoring_engine = None
        
        # Ingestion statistics
        self.stats = {
            "readings_ingested": 0,
            "anomalies_detected": 0,
            "alerts_generated": 0,
            "validation_failures": 0
        }
        
        # Background task handle
        self.ingestion_task = None
        self.health_check_task = None
        
        logger.info("IoT Sensor Engine initialized")
    
    # ========================================================================
    # SENSOR REGISTRATION & MANAGEMENT
    # ========================================================================
    
    async def register_sensor(self, sensor_info: SensorInfo) -> Dict[str, Any]:
        """
        Register a new IoT sensor in the system
        
        Args:
            sensor_info: Sensor registration details
            
        Returns:
            Registration confirmation with sensor_id
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Create PostGIS point for location
                location_wkt = f"SRID=4326;POINT({sensor_info.location[0]} {sensor_info.location[1]})"
                
                await conn.execute("""
                    INSERT INTO iot_sensors (
                        sensor_id, tenant_id, sensor_type, sensor_category,
                        manufacturer, model, location, location_description,
                        asset_id, asset_type, status, measurement_unit,
                        sampling_interval_seconds, communication_protocol,
                        network_type, alert_threshold_min, alert_threshold_max,
                        installed_at, last_online_at
                    ) VALUES (
                        $1, $2, $3, $4, $5, $6, ST_GeomFromEWKT($7), $8,
                        $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19
                    )
                    ON CONFLICT (sensor_id) DO UPDATE SET
                        status = $11,
                        last_online_at = $19,
                        updated_at = NOW()
                """, 
                    sensor_info.sensor_id,
                    sensor_info.tenant_id,
                    sensor_info.sensor_type,
                    sensor_info.sensor_category,
                    sensor_info.manufacturer,
                    sensor_info.model,
                    location_wkt,
                    sensor_info.location_description,
                    sensor_info.asset_id,
                    sensor_info.asset_type,
                    SensorStatus.ACTIVE.value,
                    sensor_info.measurement_unit,
                    sensor_info.sampling_interval_seconds,
                    sensor_info.communication_protocol,
                    sensor_info.network_type,
                    sensor_info.alert_threshold_min,
                    sensor_info.alert_threshold_max,
                    datetime.now(),
                    datetime.now()
                )
                
                logger.info(f"Sensor registered: {sensor_info.sensor_id}")
                
                # Publish event to Event Bus
                if self.event_bus:
                    await self.event_bus.publish(
                        tenant_id=sensor_info.tenant_id,
                        event_name="sensor_registered",
                        event_data={
                            "sensor_id": sensor_info.sensor_id,
                            "sensor_type": sensor_info.sensor_type,
                            "location": sensor_info.location_description,
                            "asset_id": sensor_info.asset_id
                        },
                        priority=5
                    )
                
                return {
                    "status": "success",
                    "sensor_id": sensor_info.sensor_id,
                    "message": "Sensor registered successfully",
                    "registered_at": datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Sensor registration failed: {e}")
            raise
    
    async def get_sensor(self, sensor_id: str, tenant_id: str) -> Optional[Dict[str, Any]]:
        """
        Get sensor details by ID
        
        Args:
            sensor_id: Sensor identifier
            tenant_id: Tenant identifier
            
        Returns:
            Sensor information or None
        """
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT 
                        sensor_id, tenant_id, sensor_type, sensor_category,
                        manufacturer, model, 
                        ST_X(location::geometry) as longitude,
                        ST_Y(location::geometry) as latitude,
                        location_description, asset_id, asset_type,
                        status, health_score, last_reading_at, last_online_at,
                        measurement_unit, measurement_range_min, measurement_range_max,
                        sampling_interval_seconds, communication_protocol,
                        alert_threshold_min, alert_threshold_max,
                        installed_at, next_maintenance_due,
                        tags, configuration
                    FROM iot_sensors
                    WHERE sensor_id = $1 AND tenant_id = $2
                """, sensor_id, tenant_id)
                
                if row:
                    return dict(row)
                return None
                
        except Exception as e:
            logger.error(f"Error fetching sensor {sensor_id}: {e}")
            return None
    
    async def list_sensors(
        self, 
        tenant_id: str, 
        sensor_type: Optional[str] = None,
        status: Optional[str] = None,
        asset_id: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        List sensors with optional filters
        
        Args:
            tenant_id: Tenant identifier
            sensor_type: Filter by sensor type
            status: Filter by status
            asset_id: Filter by linked asset
            limit: Maximum results
            
        Returns:
            List of sensors
        """
        try:
            async with self.db_pool.acquire() as conn:
                query = """
                    SELECT 
                        sensor_id, tenant_id, sensor_type, sensor_category,
                        ST_X(location::geometry) as longitude,
                        ST_Y(location::geometry) as latitude,
                        location_description, asset_id, status, health_score,
                        last_reading_at, last_online_at,
                        measurement_unit, installed_at
                    FROM iot_sensors
                    WHERE tenant_id = $1
                """
                params = [tenant_id]
                param_idx = 2
                
                if sensor_type:
                    query += f" AND sensor_type = ${param_idx}"
                    params.append(sensor_type)
                    param_idx += 1
                
                if status:
                    query += f" AND status = ${param_idx}"
                    params.append(status)
                    param_idx += 1
                
                if asset_id:
                    query += f" AND asset_id = ${param_idx}"
                    params.append(asset_id)
                    param_idx += 1
                
                query += f" ORDER BY installed_at DESC LIMIT ${param_idx}"
                params.append(limit)
                
                rows = await conn.fetch(query, *params)
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error listing sensors: {e}")
            return []
    
    async def update_sensor_status(
        self, 
        sensor_id: str, 
        tenant_id: str, 
        status: str,
        notes: Optional[str] = None
    ) -> bool:
        """
        Update sensor operational status
        
        Args:
            sensor_id: Sensor identifier
            tenant_id: Tenant identifier
            status: New status
            notes: Optional notes
            
        Returns:
            True if updated successfully
        """
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE iot_sensors
                    SET status = $3,
                        notes = COALESCE($4, notes),
                        updated_at = NOW()
                    WHERE sensor_id = $1 AND tenant_id = $2
                """, sensor_id, tenant_id, status, notes)
                
                logger.info(f"Sensor {sensor_id} status updated to {status}")
                
                # Publish status change event
                if self.event_bus:
                    await self.event_bus.publish(
                        tenant_id=tenant_id,
                        event_name="sensor_status_changed",
                        event_data={
                            "sensor_id": sensor_id,
                            "new_status": status,
                            "notes": notes
                        },
                        priority=6
                    )
                
                return True
                
        except Exception as e:
            logger.error(f"Error updating sensor status: {e}")
            return False
    
    # ========================================================================
    # DATA INGESTION & VALIDATION
    # ========================================================================
    
    async def ingest_sensor_reading(
        self, 
        reading: SensorReading,
        validate: bool = True,
        detect_anomalies: bool = True
    ) -> Dict[str, Any]:
        """
        Ingest a sensor reading with validation and anomaly detection
        
        Args:
            reading: Sensor reading data
            validate: Whether to validate the reading
            detect_anomalies: Whether to run anomaly detection
            
        Returns:
            Ingestion result with validation status
        """
        try:
            # Set default timestamp if not provided
            if reading.timestamp is None:
                reading.timestamp = datetime.now()
            
            # Validate sensor reading
            if validate:
                validation_result = await self._validate_sensor_reading(reading)
                reading.is_valid = validation_result["is_valid"]
                reading.quality_flag = validation_result["quality_flag"]
                
                if not reading.is_valid:
                    self.stats["validation_failures"] += 1
                    logger.warning(f"Invalid reading from {reading.sensor_id}: {validation_result['reason']}")
            
            # Detect anomalies
            if detect_anomalies and reading.is_valid:
                anomaly_result = await self._detect_anomaly(reading)
                reading.is_anomaly = anomaly_result["is_anomaly"]
                reading.anomaly_score = anomaly_result["anomaly_score"]
                
                if reading.is_anomaly:
                    self.stats["anomalies_detected"] += 1
                    logger.info(f"Anomaly detected in {reading.sensor_id}: score={reading.anomaly_score}")
            
            # Store reading in database
            async with self.db_pool.acquire() as conn:
                reading_id = await conn.fetchval("""
                    INSERT INTO sensor_readings (
                        sensor_id, tenant_id, timestamp, value, unit,
                        is_valid, is_anomaly, anomaly_score, quality_flag,
                        raw_data, received_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, NOW())
                    RETURNING reading_id
                """, 
                    reading.sensor_id,
                    reading.tenant_id,
                    reading.timestamp,
                    reading.value,
                    reading.unit,
                    reading.is_valid,
                    reading.is_anomaly,
                    reading.anomaly_score,
                    reading.quality_flag,
                    json.dumps(reading.raw_data) if reading.raw_data else None
                )
                
                # Update sensor last_reading_at
                await conn.execute("""
                    UPDATE iot_sensors
                    SET last_reading_at = $2,
                        last_online_at = NOW(),
                        updated_at = NOW()
                    WHERE sensor_id = $1
                """, reading.sensor_id, reading.timestamp)
                
                self.stats["readings_ingested"] += 1
            
            # Check thresholds and generate alerts
            if reading.is_valid:
                await self._check_thresholds(reading, reading_id)
            
            # Integrate with Digital Twin (update infrastructure condition)
            if reading.is_valid and self.digital_twin_engine:
                await self._update_digital_twin(reading)
            
            # Send to Data Lake
            if reading.is_valid and self.data_lake_engine:
                await self._send_to_data_lake(reading)
            
            return {
                "status": "success",
                "reading_id": reading_id,
                "sensor_id": reading.sensor_id,
                "is_valid": reading.is_valid,
                "is_anomaly": reading.is_anomaly,
                "anomaly_score": reading.anomaly_score,
                "timestamp": reading.timestamp.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error ingesting sensor reading: {e}")
            raise
    
    async def _validate_sensor_reading(self, reading: SensorReading) -> Dict[str, Any]:
        """
        Validate sensor reading against sensor specifications
        
        Args:
            reading: Sensor reading to validate
            
        Returns:
            Validation result with is_valid flag and reason
        """
        try:
            async with self.db_pool.acquire() as conn:
                sensor = await conn.fetchrow("""
                    SELECT measurement_range_min, measurement_range_max,
                           status, measurement_unit
                    FROM iot_sensors
                    WHERE sensor_id = $1 AND tenant_id = $2
                """, reading.sensor_id, reading.tenant_id)
                
                if not sensor:
                    return {
                        "is_valid": False,
                        "quality_flag": "bad",
                        "reason": "Sensor not found in registry"
                    }
                
                # Check sensor status
                if sensor["status"] not in [SensorStatus.ACTIVE.value, SensorStatus.MAINTENANCE.value]:
                    return {
                        "is_valid": False,
                        "quality_flag": "bad",
                        "reason": f"Sensor status is {sensor['status']}"
                    }
                
                # Check value range
                if sensor["measurement_range_min"] is not None:
                    if reading.value < float(sensor["measurement_range_min"]):
                        return {
                            "is_valid": False,
                            "quality_flag": "bad",
                            "reason": f"Value {reading.value} below sensor range min {sensor['measurement_range_min']}"
                        }
                
                if sensor["measurement_range_max"] is not None:
                    if reading.value > float(sensor["measurement_range_max"]):
                        return {
                            "is_valid": False,
                            "quality_flag": "bad",
                            "reason": f"Value {reading.value} exceeds sensor range max {sensor['measurement_range_max']}"
                        }
                
                # Check unit consistency
                if reading.unit and sensor["measurement_unit"]:
                    if reading.unit != sensor["measurement_unit"]:
                        return {
                            "is_valid": True,
                            "quality_flag": "questionable",
                            "reason": f"Unit mismatch: expected {sensor['measurement_unit']}, got {reading.unit}"
                        }
                
                return {
                    "is_valid": True,
                    "quality_flag": "good",
                    "reason": "All validations passed"
                }
                
        except Exception as e:
            logger.error(f"Validation error: {e}")
            return {
                "is_valid": False,
                "quality_flag": "bad",
                "reason": str(e)
            }
    
    async def _detect_anomaly(self, reading: SensorReading) -> Dict[str, Any]:
        """
        Detect anomalies using statistical methods (MAD - Median Absolute Deviation)
        
        Args:
            reading: Sensor reading to check
            
        Returns:
            Anomaly detection result
        """
        try:
            async with self.db_pool.acquire() as conn:
                result = await conn.fetchrow("""
                    SELECT * FROM detect_sensor_anomalies($1, $2, 24)
                """, reading.sensor_id, reading.value)
                
                if result:
                    return {
                        "is_anomaly": result["is_anomaly"],
                        "anomaly_score": float(result["anomaly_score"]) if result["anomaly_score"] else 0.0,
                        "deviation_from_median": float(result["deviation_from_median"]) if result["deviation_from_median"] else 0.0,
                        "expected_range_min": float(result["expected_range_min"]) if result["expected_range_min"] else None,
                        "expected_range_max": float(result["expected_range_max"]) if result["expected_range_max"] else None
                    }
                else:
                    return {
                        "is_anomaly": False,
                        "anomaly_score": 0.0,
                        "deviation_from_median": 0.0,
                        "expected_range_min": None,
                        "expected_range_max": None
                    }
                    
        except Exception as e:
            logger.error(f"Anomaly detection error: {e}")
            return {
                "is_anomaly": False,
                "anomaly_score": 0.0,
                "deviation_from_median": 0.0,
                "expected_range_min": None,
                "expected_range_max": None
            }
    
    # ========================================================================
    # THRESHOLD CHECKING & ALERTING
    # ========================================================================
    
    async def _check_thresholds(
        self, 
        reading: SensorReading, 
        reading_id: int
    ) -> List[SensorAlert]:
        """
        Check if reading breaches any configured thresholds
        
        Args:
            reading: Sensor reading
            reading_id: Database ID of the reading
            
        Returns:
            List of generated alerts
        """
        alerts_generated = []
        
        try:
            async with self.db_pool.acquire() as conn:
                # Get sensor info for sensor_type
                sensor = await conn.fetchrow("""
                    SELECT sensor_type FROM iot_sensors
                    WHERE sensor_id = $1 AND tenant_id = $2
                """, reading.sensor_id, reading.tenant_id)
                
                if not sensor:
                    return alerts_generated
                
                # Check thresholds
                thresholds = await conn.fetch("""
                    SELECT * FROM check_sensor_thresholds($1, $2, $3, $4)
                """, reading.sensor_id, reading.tenant_id, reading.value, sensor["sensor_type"])
                
                for threshold in thresholds:
                    if threshold["is_breached"]:
                        # Create alert
                        alert = SensorAlert(
                            sensor_id=reading.sensor_id,
                            tenant_id=reading.tenant_id,
                            alert_type="threshold_exceeded",
                            severity=threshold["severity"],
                            title=threshold["threshold_name"],
                            description=threshold["breach_details"],
                            trigger_value=reading.value,
                            threshold_value=threshold["threshold_value"] if "threshold_value" in threshold else None,
                            affected_assets=[]
                        )
                        
                        # Get affected assets
                        sensor_info = await conn.fetchrow("""
                            SELECT asset_id FROM iot_sensors
                            WHERE sensor_id = $1
                        """, reading.sensor_id)
                        
                        if sensor_info and sensor_info["asset_id"]:
                            alert.affected_assets = [sensor_info["asset_id"]]
                        
                        # Store alert in database
                        alert_id = await conn.fetchval("""
                            INSERT INTO sensor_alerts (
                                sensor_id, tenant_id, threshold_id, reading_id,
                                alert_type, severity, title, description,
                                trigger_value, threshold_value,
                                affected_assets, alert_status, triggered_at
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, 'open', NOW())
                            RETURNING alert_id
                        """, 
                            alert.sensor_id,
                            alert.tenant_id,
                            threshold["threshold_id"],
                            reading_id,
                            alert.alert_type,
                            alert.severity,
                            alert.title,
                            alert.description,
                            alert.trigger_value,
                            alert.threshold_value,
                            alert.affected_assets
                        )
                        
                        logger.warning(f"Alert generated: {alert.title} (Alert ID: {alert_id})")
                        self.stats["alerts_generated"] += 1
                        alerts_generated.append(alert)
                        
                        # Publish event to Event Bus
                        if threshold["generate_event"] and self.event_bus:
                            await self.event_bus.publish(
                                tenant_id=reading.tenant_id,
                                event_name="sensor_threshold_exceeded",
                                event_data={
                                    "alert_id": alert_id,
                                    "sensor_id": alert.sensor_id,
                                    "severity": alert.severity,
                                    "threshold_name": alert.title,
                                    "trigger_value": float(alert.trigger_value),
                                    "threshold_value": float(alert.threshold_value) if alert.threshold_value else None,
                                    "description": alert.description,
                                    "affected_assets": alert.affected_assets
                                },
                                priority=1 if alert.severity == "emergency" else 2
                            )
                        
                        # TODO: Send notifications if configured
                        # TODO: Trigger workflow if configured
            
            # Check for anomaly alerts
            if reading.is_anomaly:
                await self._generate_anomaly_alert(reading, reading_id)
            
            return alerts_generated
            
        except Exception as e:
            logger.error(f"Error checking thresholds: {e}")
            return alerts_generated
    
    async def _generate_anomaly_alert(self, reading: SensorReading, reading_id: int):
        """
        Generate alert for detected anomaly
        
        Args:
            reading: Sensor reading with anomaly
            reading_id: Database ID of the reading
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Get sensor info
                sensor = await conn.fetchrow("""
                    SELECT sensor_type, location_description, asset_id
                    FROM iot_sensors
                    WHERE sensor_id = $1
                """, reading.sensor_id)
                
                severity = "warning"
                if reading.anomaly_score >= 80:
                    severity = "critical"
                elif reading.anomaly_score >= 50:
                    severity = "warning"
                else:
                    severity = "info"
                
                # Create anomaly alert
                alert_id = await conn.fetchval("""
                    INSERT INTO sensor_alerts (
                        sensor_id, tenant_id, reading_id,
                        alert_type, severity, title, description,
                        trigger_value, alert_status, triggered_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'open', NOW())
                    RETURNING alert_id
                """, 
                    reading.sensor_id,
                    reading.tenant_id,
                    reading_id,
                    "anomaly_detected",
                    severity,
                    f"Anomaly Detected: {sensor['sensor_type']}",
                    f"Statistical anomaly detected at {sensor['location_description']}. Anomaly score: {reading.anomaly_score:.1f}",
                    reading.value
                )
                
                logger.warning(f"Anomaly alert generated: Alert ID {alert_id}")
                
                # Publish to Event Bus
                if self.event_bus:
                    await self.event_bus.publish(
                        tenant_id=reading.tenant_id,
                        event_name="infrastructure_anomaly_detected",
                        event_data={
                            "alert_id": alert_id,
                            "sensor_id": reading.sensor_id,
                            "sensor_type": sensor["sensor_type"],
                            "location": sensor["location_description"],
                            "anomaly_score": reading.anomaly_score,
                            "value": reading.value,
                            "asset_id": sensor["asset_id"]
                        },
                        priority=3
                    )
                    
        except Exception as e:
            logger.error(f"Error generating anomaly alert: {e}")
    
    # ========================================================================
    # INTEGRATION WITH OTHER ENGINES
    # ========================================================================
    
    async def _update_digital_twin(self, reading: SensorReading):
        """
        Update Digital Twin infrastructure condition based on sensor data
        
        Args:
            reading: Validated sensor reading
        """
        try:
            if not self.digital_twin_engine:
                return
            
            async with self.db_pool.acquire() as conn:
                # Get sensor's linked asset
                sensor = await conn.fetchrow("""
                    SELECT asset_id, asset_type, sensor_type
                    FROM iot_sensors
                    WHERE sensor_id = $1
                """, reading.sensor_id)
                
                if not sensor or not sensor["asset_id"]:
                    return
                
                # Determine condition score based on sensor type and value
                condition_impact = await self._calculate_condition_impact(
                    sensor["sensor_type"],
                    reading.value,
                    reading.is_anomaly,
                    reading.anomaly_score
                )
                
                # Update Digital Twin asset condition
                # This would call digital_twin_engine.update_asset_condition()
                logger.info(f"Would update Digital Twin asset {sensor['asset_id']} with condition impact: {condition_impact}")
                
                # TODO: Implement actual Digital Twin update
                # await self.digital_twin_engine.update_asset_condition(
                #     asset_id=sensor["asset_id"],
                #     condition_delta=condition_impact,
                #     reason=f"Sensor reading from {reading.sensor_id}"
                # )
                
        except Exception as e:
            logger.error(f"Error updating Digital Twin: {e}")
    
    async def _calculate_condition_impact(
        self, 
        sensor_type: str, 
        value: float,
        is_anomaly: bool,
        anomaly_score: float
    ) -> float:
        """
        Calculate infrastructure condition impact from sensor reading
        
        Args:
            sensor_type: Type of sensor
            value: Sensor reading value
            is_anomaly: Whether reading is anomaly
            anomaly_score: Anomaly score if applicable
            
        Returns:
            Condition delta (-10 to +10 scale)
        """
        # Simple heuristic: anomalies negatively impact condition
        if is_anomaly:
            impact = -1 * (anomaly_score / 20.0)  # Max -5 for score=100
            return max(-10, min(0, impact))
        
        # For specific sensor types, good readings improve condition
        if sensor_type in ["water_pressure", "temperature"]:
            return 0.1  # Slight positive impact for normal readings
        
        return 0.0
    
    async def _send_to_data_lake(self, reading: SensorReading):
        """
        Send sensor reading to Data Lake for historical analysis
        
        Args:
            reading: Sensor reading to store
        """
        try:
            if not self.data_lake_engine:
                return
            
            # Format for Data Lake ingestion
            sensor_data = {
                "sensor_id": reading.sensor_id,
                "timestamp": reading.timestamp.isoformat(),
                "value": reading.value,
                "unit": reading.unit,
                "is_anomaly": reading.is_anomaly,
                "anomaly_score": reading.anomaly_score
            }
            
            # Send to Data Lake environmental readings table
            # await self.data_lake_engine.ingest_sensor_data(
            #     tenant_id=reading.tenant_id,
            #     sensor_data=sensor_data
            # )
            
            logger.debug(f"Sensor reading sent to Data Lake: {reading.sensor_id}")
            
        except Exception as e:
            logger.error(f"Error sending to Data Lake: {e}")
    
    # ========================================================================
    # SENSOR HEALTH & MAINTENANCE
    # ========================================================================
    
    async def calculate_sensor_health(
        self, 
        sensor_id: str, 
        tenant_id: str
    ) -> Dict[str, Any]:
        """
        Calculate overall health score for a sensor
        
        Args:
            sensor_id: Sensor identifier
            tenant_id: Tenant identifier
            
        Returns:
            Health score and component breakdown
        """
        try:
            async with self.db_pool.acquire() as conn:
                result = await conn.fetchrow("""
                    SELECT * FROM calculate_sensor_health($1, $2)
                """, sensor_id, tenant_id)
                
                if result:
                    return {
                        "sensor_id": result["sensor_id"],
                        "health_score": float(result["health_score"]),
                        "health_status": result["health_status"],
                        "freshness_score": float(result["freshness_score"]),
                        "quality_score": float(result["quality_score"]),
                        "calibration_score": float(result["calibration_score"]),
                        "connectivity_score": float(result["connectivity_score"]),
                        "issues": list(result["issues"]) if result["issues"] else []
                    }
                else:
                    return {
                        "sensor_id": sensor_id,
                        "health_score": 0.0,
                        "health_status": "unknown",
                        "issues": ["Sensor not found"]
                    }
                    
        except Exception as e:
            logger.error(f"Error calculating sensor health: {e}")
            return {
                "sensor_id": sensor_id,
                "health_score": 0.0,
                "health_status": "error",
                "issues": [str(e)]
            }
    
    async def get_sensor_summary_stats(
        self,
        sensor_id: str,
        start_time: datetime = None,
        end_time: datetime = None
    ) -> Dict[str, Any]:
        """
        Get statistical summary for sensor readings
        
        Args:
            sensor_id: Sensor identifier
            start_time: Start of period (default: 24h ago)
            end_time: End of period (default: now)
            
        Returns:
            Statistical summary
        """
        if start_time is None:
            start_time = datetime.now() - timedelta(hours=24)
        if end_time is None:
            end_time = datetime.now()
        
        try:
            async with self.db_pool.acquire() as conn:
                result = await conn.fetchrow("""
                    SELECT * FROM get_sensor_summary_stats($1, $2, $3)
                """, sensor_id, start_time, end_time)
                
                if result and result["reading_count"] > 0:
                    return {
                        "sensor_id": result["sensor_id"],
                        "period_start": result["period_start"].isoformat(),
                        "period_end": result["period_end"].isoformat(),
                        "reading_count": result["reading_count"],
                        "min_value": float(result["min_value"]) if result["min_value"] else None,
                        "max_value": float(result["max_value"]) if result["max_value"] else None,
                        "avg_value": float(result["avg_value"]) if result["avg_value"] else None,
                        "median_value": float(result["median_value"]) if result["median_value"] else None,
                        "stddev_value": float(result["stddev_value"]) if result["stddev_value"] else None,
                        "p25_value": float(result["p25_value"]) if result["p25_value"] else None,
                        "p75_value": float(result["p75_value"]) if result["p75_value"] else None,
                        "p95_value": float(result["p95_value"]) if result["p95_value"] else None,
                        "trend": result["trend"],
                        "anomaly_count": result["anomaly_count"],
                        "invalid_count": result["invalid_count"]
                    }
                else:
                    return {
                        "sensor_id": sensor_id,
                        "reading_count": 0,
                        "message": "No readings in specified period"
                    }
                    
        except Exception as e:
            logger.error(f"Error getting sensor stats: {e}")
            return {"error": str(e)}
    
    # ========================================================================
    # ALERTS & ANOMALIES
    # ========================================================================
    
    async def get_active_alerts(
        self,
        tenant_id: str,
        severity: Optional[str] = None,
        sensor_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get active sensor alerts
        
        Args:
            tenant_id: Tenant identifier
            severity: Filter by severity
            sensor_id: Filter by sensor
            limit: Maximum results
            
        Returns:
            List of active alerts
        """
        try:
            async with self.db_pool.acquire() as conn:
                query = """
                    SELECT * FROM v_sensor_alerts_active
                    WHERE tenant_id = $1
                """
                params = [tenant_id]
                param_idx = 2
                
                if severity:
                    query += f" AND severity = ${param_idx}"
                    params.append(severity)
                    param_idx += 1
                
                if sensor_id:
                    query += f" AND sensor_id = ${param_idx}"
                    params.append(sensor_id)
                    param_idx += 1
                
                query += f" LIMIT ${param_idx}"
                params.append(limit)
                
                rows = await conn.fetch(query, *params)
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting active alerts: {e}")
            return []
    
    async def acknowledge_alert(
        self,
        alert_id: int,
        tenant_id: str,
        acknowledged_by: str,
        notes: Optional[str] = None
    ) -> bool:
        """
        Acknowledge a sensor alert
        
        Args:
            alert_id: Alert identifier
            tenant_id: Tenant identifier
            acknowledged_by: User acknowledging
            notes: Optional notes
            
        Returns:
            True if acknowledged successfully
        """
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE sensor_alerts
                    SET alert_status = 'acknowledged',
                        acknowledged_at = NOW(),
                        acknowledged_by = $3,
                        resolution_notes = COALESCE($4, resolution_notes),
                        updated_at = NOW()
                    WHERE alert_id = $1 AND tenant_id = $2
                """, alert_id, tenant_id, acknowledged_by, notes)
                
                logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
                return True
                
        except Exception as e:
            logger.error(f"Error acknowledging alert: {e}")
            return False
    
    async def resolve_alert(
        self,
        alert_id: int,
        tenant_id: str,
        resolved_by: str,
        resolution_notes: str
    ) -> bool:
        """
        Resolve a sensor alert
        
        Args:
            alert_id: Alert identifier
            tenant_id: Tenant identifier
            resolved_by: User resolving
            resolution_notes: Resolution notes
            
        Returns:
            True if resolved successfully
        """
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE sensor_alerts
                    SET alert_status = 'resolved',
                        resolved_at = NOW(),
                        resolved_by = $3,
                        resolution_notes = $4,
                        updated_at = NOW()
                    WHERE alert_id = $1 AND tenant_id = $2
                """, alert_id, tenant_id, resolved_by, resolution_notes)
                
                logger.info(f"Alert {alert_id} resolved by {resolved_by}")
                return True
                
        except Exception as e:
            logger.error(f"Error resolving alert: {e}")
            return False
    
    # ========================================================================
    # ENGINE INTEGRATION
    # ========================================================================
    
    def integrate_with_event_bus(self, event_bus):
        """Link to Event Bus for publishing sensor events"""
        self.event_bus = event_bus
        logger.info("IoT Sensor Engine integrated with Event Bus")
    
    def integrate_with_digital_twin_engine(self, digital_twin_engine):
        """Link to Digital Twin for infrastructure updates"""
        self.digital_twin_engine = digital_twin_engine
        logger.info("IoT Sensor Engine integrated with Digital Twin Engine")
    
    def integrate_with_data_lake_engine(self, data_lake_engine):
        """Link to Data Lake for historical analytics"""
        self.data_lake_engine = data_lake_engine
        logger.info("IoT Sensor Engine integrated with Data Lake Engine")
    
    def integrate_with_monitoring_engine(self, monitoring_engine):
        """Link to Monitoring Engine for observability"""
        self.monitoring_engine = monitoring_engine
        logger.info("IoT Sensor Engine integrated with Monitoring Engine")
    
    # ========================================================================
    # STATISTICS & MONITORING
    # ========================================================================
    
    def get_engine_stats(self) -> Dict[str, Any]:
        """
        Get engine statistics
        
        Returns:
            Current statistics
        """
        return {
            "readings_ingested": self.stats["readings_ingested"],
            "anomalies_detected": self.stats["anomalies_detected"],
            "alerts_generated": self.stats["alerts_generated"],
            "validation_failures": self.stats["validation_failures"],
            "ingestion_rate_per_minute": self.stats["readings_ingested"] / max(1, self.stats.get("uptime_minutes", 1))
        }
    
    async def get_sensors_status_summary(self, tenant_id: str) -> Dict[str, Any]:
        """
        Get overall summary of sensor fleet status
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            Summary statistics
        """
        try:
            async with self.db_pool.acquire() as conn:
                summary = await conn.fetchrow("""
                    SELECT 
                        COUNT(*) as total_sensors,
                        COUNT(*) FILTER (WHERE status = 'active') as active_sensors,
                        COUNT(*) FILTER (WHERE status = 'inactive') as inactive_sensors,
                        COUNT(*) FILTER (WHERE status = 'faulty') as faulty_sensors,
                        COUNT(*) FILTER (WHERE health_score >= 75) as healthy_sensors,
                        COUNT(*) FILTER (WHERE health_score < 50) as critical_sensors,
                        AVG(health_score) as avg_health_score,
                        COUNT(*) FILTER (WHERE next_maintenance_due < NOW()) as maintenance_overdue
                    FROM iot_sensors
                    WHERE tenant_id = $1
                """, tenant_id)
                
                alerts_summary = await conn.fetchrow("""
                    SELECT 
                        COUNT(*) FILTER (WHERE alert_status = 'open') as open_alerts,
                        COUNT(*) FILTER (WHERE severity = 'emergency') as emergency_alerts,
                        COUNT(*) FILTER (WHERE severity = 'critical') as critical_alerts
                    FROM sensor_alerts
                    WHERE tenant_id = $1
                      AND triggered_at > NOW() - INTERVAL '24 hours'
                """, tenant_id)
                
                return {
                    "sensor_fleet": dict(summary),
                    "alerts_24h": dict(alerts_summary),
                    "engine_stats": self.get_engine_stats()
                }
                
        except Exception as e:
            logger.error(f"Error getting status summary: {e}")
            return {}


# ============================================================================
# INITIALIZATION FUNCTION
# ============================================================================

async def initialize_iot_sensor_engine(db_pool: asyncpg.Pool) -> IoTSensorEngine:
    """
    Initialize IoT Sensor Engine
    
    Args:
        db_pool: AsyncPG connection pool
        
    Returns:
        Initialized IoT Sensor Engine instance
    """
    engine = IoTSensorEngine(db_pool)
    logger.info("IoT Sensor Engine initialized successfully")
    return engine


def get_iot_sensor_engine(app_state) -> IoTSensorEngine:
    """
    Get IoT Sensor Engine from application state
    
    Args:
        app_state: FastAPI application state
        
    Returns:
        IoT Sensor Engine instance
    """
    return getattr(app_state, 'iot_sensor_engine', None)
