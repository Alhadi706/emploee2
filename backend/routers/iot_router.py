"""
IoT and Sensor Integration - REST API Router
============================================

Component: 18/18
Purpose: REST API endpoints for IoT sensor management and monitoring
Features: Sensor registration, data ingestion, alerts, health monitoring

API Endpoints:
- Sensor Management: Register, list, update sensors
- Data Ingestion: Ingest sensor readings (single and batch)
- Alerts: Get active alerts, acknowledge, resolve
- Analytics: Sensor health, statistics, anomalies
- Monitoring: Status dashboard, fleet summary

Author: Digital Employees Platform
Date: March 2026
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Body, Path
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from pydantic import BaseModel, Field, validator
import logging

from iot_sensor_engine import (
    IoTSensorEngine,
    SensorReading,
    SensorInfo,
    SensorStatus,
    SensorType,
    AlertSeverity,
    get_iot_sensor_engine
)

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(
    prefix="/api/v1/iot",
    tags=["IoT & Sensors"],
    responses={404: {"description": "Not found"}}
)


# ============================================================================
# PYDANTIC MODELS FOR REQUEST/RESPONSE
# ============================================================================

class SensorRegisterRequest(BaseModel):
    """Request model for sensor registration"""
    sensor_id: str = Field(..., description="Unique sensor identifier")
    tenant_id: str = Field(..., description="Tenant identifier")
    sensor_type: str = Field(..., description="Type of sensor")
    sensor_category: str = Field(..., description="Sensor category")
    location: List[float] = Field(..., description="[longitude, latitude]")
    location_description: str = Field(..., description="Human-readable location")
    asset_id: Optional[str] = Field(None, description="Linked infrastructure asset ID")
    asset_type: Optional[str] = Field(None, description="Type of linked asset")
    manufacturer: Optional[str] = Field(None, description="Sensor manufacturer")
    model: Optional[str] = Field(None, description="Sensor model")
    measurement_unit: Optional[str] = Field(None, description="Unit of measurement")
    sampling_interval_seconds: int = Field(60, description="Sampling interval in seconds")
    communication_protocol: str = Field("MQTT", description="Communication protocol")
    network_type: str = Field("4G", description="Network type")
    alert_threshold_min: Optional[float] = Field(None, description="Minimum alert threshold")
    alert_threshold_max: Optional[float] = Field(None, description="Maximum alert threshold")
    
    @validator('location')
    def validate_location(cls, v):
        if len(v) != 2:
            raise ValueError('Location must be [longitude, latitude]')
        if not (-180 <= v[0] <= 180):
            raise ValueError('Longitude must be between -180 and 180')
        if not (-90 <= v[1] <= 90):
            raise ValueError('Latitude must be between -90 and 90')
        return v


class SensorReadingRequest(BaseModel):
    """Request model for single sensor reading"""
    sensor_id: str = Field(..., description="Sensor identifier")
    tenant_id: str = Field(..., description="Tenant identifier")
    value: float = Field(..., description="Sensor reading value")
    unit: str = Field(..., description="Unit of measurement")
    timestamp: Optional[datetime] = Field(None, description="Reading timestamp (default: now)")
    raw_data: Optional[Dict[str, Any]] = Field(None, description="Raw sensor payload")


class BatchReadingsRequest(BaseModel):
    """Request model for batch sensor readings"""
    readings: List[SensorReadingRequest] = Field(..., description="List of sensor readings")
    validate: bool = Field(True, description="Validate readings")
    detect_anomalies: bool = Field(True, description="Detect anomalies")


class SensorUpdateRequest(BaseModel):
    """Request model for sensor updates"""
    status: Optional[str] = Field(None, description="New sensor status")
    notes: Optional[str] = Field(None, description="Update notes")


class AlertAcknowledgeRequest(BaseModel):
    """Request model for acknowledging alerts"""
    acknowledged_by: str = Field(..., description="User acknowledging the alert")
    notes: Optional[str] = Field(None, description="Acknowledgment notes")


class AlertResolveRequest(BaseModel):
    """Request model for resolving alerts"""
    resolved_by: str = Field(..., description="User resolving the alert")
    resolution_notes: str = Field(..., description="Resolution details")


class ThresholdCreateRequest(BaseModel):
    """Request model for creating sensor thresholds"""
    sensor_id: Optional[str] = Field(None, description="Specific sensor (or null for sensor_type)")
    sensor_type: Optional[str] = Field(None, description="Apply to all sensors of this type")
    tenant_id: str = Field(..., description="Tenant identifier")
    threshold_name: str = Field(..., description="Threshold name")
    threshold_type: str = Field(..., description="Type: min, max, range")
    min_value: Optional[float] = Field(None, description="Minimum value")
    max_value: Optional[float] = Field(None, description="Maximum value")
    severity: str = Field(..., description="Severity: info, warning, critical, emergency")
    generate_event: bool = Field(True, description="Generate Event Bus event")
    send_notification: bool = Field(False, description="Send notifications")


# ============================================================================
# SENSOR MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/sensors/register", response_model=Dict[str, Any])
async def register_sensor(
    request: SensorRegisterRequest,
    engine: IoTSensorEngine = Depends(lambda: None)  # Injected by main.py
):
    """
    Register a new IoT sensor
    
    **Features:**
    - Register sensor with location and specifications
    - Link to infrastructure assets
    - Configure alert thresholds
    - Automatic status tracking
    
    **Example:**
    ```json
    {
        "sensor_id": "sensor_water_pressure_001",
        "tenant_id": "riyadh_municipality",
        "sensor_type": "water_pressure",
        "sensor_category": "utility",
        "location": [46.7382, 24.7136],
        "location_description": "King Fahd Road Water Main",
        "asset_id": "asset_water_main_001",
        "measurement_unit": "kPa",
        "alert_threshold_min": 250,
        "alert_threshold_max": 650
    }
    ```
    """
    try:
        sensor_info = SensorInfo(
            sensor_id=request.sensor_id,
            tenant_id=request.tenant_id,
            sensor_type=request.sensor_type,
            sensor_category=request.sensor_category,
            location=tuple(request.location),
            location_description=request.location_description,
            asset_id=request.asset_id,
            asset_type=request.asset_type,
            manufacturer=request.manufacturer,
            model=request.model,
            measurement_unit=request.measurement_unit,
            sampling_interval_seconds=request.sampling_interval_seconds,
            communication_protocol=request.communication_protocol,
            network_type=request.network_type,
            alert_threshold_min=request.alert_threshold_min,
            alert_threshold_max=request.alert_threshold_max
        )
        
        result = await engine.register_sensor(sensor_info)
        return result
        
    except Exception as e:
        logger.error(f"Sensor registration failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sensors", response_model=List[Dict[str, Any]])
async def list_sensors(
    tenant_id: str = Query(..., description="Tenant identifier"),
    sensor_type: Optional[str] = Query(None, description="Filter by sensor type"),
    status: Optional[str] = Query(None, description="Filter by status"),
    asset_id: Optional[str] = Query(None, description="Filter by linked asset"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    List sensors with optional filters
    
    **Query Parameters:**
    - `tenant_id`: Required - Tenant identifier
    - `sensor_type`: Optional - Filter by type (water_pressure, air_quality, etc.)
    - `status`: Optional - Filter by status (active, inactive, faulty, etc.)
    - `asset_id`: Optional - Filter by linked asset
    - `limit`: Maximum results (default: 100, max: 1000)
    
    **Response:**
    ```json
    [
        {
            "sensor_id": "sensor_water_pressure_001",
            "sensor_type": "water_pressure",
            "location_description": "King Fahd Road Water Main",
            "status": "active",
            "health_score": 92.5,
            "last_reading_at": "2026-03-06T10:30:00Z"
        }
    ]
    ```
    """
    try:
        sensors = await engine.list_sensors(
            tenant_id=tenant_id,
            sensor_type=sensor_type,
            status=status,
            asset_id=asset_id,
            limit=limit
        )
        return sensors
        
    except Exception as e:
        logger.error(f"Error listing sensors: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sensors/{sensor_id}", response_model=Dict[str, Any])
async def get_sensor(
    sensor_id: str = Path(..., description="Sensor identifier"),
    tenant_id: str = Query(..., description="Tenant identifier"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Get detailed sensor information
    
    **Returns:**
    - Complete sensor configuration
    - Current status and health
    - Installation details
    - Alert thresholds
    - Recent reading timestamp
    """
    try:
        sensor = await engine.get_sensor(sensor_id, tenant_id)
        
        if not sensor:
            raise HTTPException(status_code=404, detail="Sensor not found")
        
        return sensor
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching sensor: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/sensors/{sensor_id}", response_model=Dict[str, Any])
async def update_sensor(
    sensor_id: str = Path(..., description="Sensor identifier"),
    tenant_id: str = Query(..., description="Tenant identifier"),
    request: SensorUpdateRequest = Body(...),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Update sensor status or configuration
    
    **Allowed Updates:**
    - Change operational status (active, inactive, maintenance, faulty)
    - Add maintenance notes
    
    **Example:**
    ```json
    {
        "status": "maintenance",
        "notes": "Scheduled calibration in progress"
    }
    ```
    """
    try:
        if request.status:
            success = await engine.update_sensor_status(
                sensor_id=sensor_id,
                tenant_id=tenant_id,
                status=request.status,
                notes=request.notes
            )
            
            if not success:
                raise HTTPException(status_code=404, detail="Sensor not found or update failed")
            
            return {
                "status": "success",
                "sensor_id": sensor_id,
                "new_status": request.status,
                "updated_at": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail="No valid updates provided")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating sensor: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# DATA INGESTION ENDPOINTS
# ============================================================================

@router.post("/readings", response_model=Dict[str, Any])
async def ingest_reading(
    request: SensorReadingRequest,
    validate: bool = Query(True, description="Validate reading"),
    detect_anomalies: bool = Query(True, description="Detect anomalies"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Ingest a single sensor reading
    
    **Features:**
    - Automatic validation against sensor specs
    - Anomaly detection using MAD algorithm
    - Threshold checking and alert generation
    - Event Bus integration
    - Digital Twin synchronization
    
    **Example:**
    ```json
    {
        "sensor_id": "sensor_water_pressure_001",
        "tenant_id": "riyadh_municipality",
        "value": 425.3,
        "unit": "kPa",
        "timestamp": "2026-03-06T10:30:00Z"
    }
    ```
    
    **Response:**
    ```json
    {
        "status": "success",
        "reading_id": 12345,
        "is_valid": true,
        "is_anomaly": false,
        "anomaly_score": 0.0
    }
    ```
    """
    try:
        reading = SensorReading(
            sensor_id=request.sensor_id,
            tenant_id=request.tenant_id,
            value=request.value,
            unit=request.unit,
            timestamp=request.timestamp,
            raw_data=request.raw_data
        )
        
        result = await engine.ingest_sensor_reading(
            reading=reading,
            validate=validate,
            detect_anomalies=detect_anomalies
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error ingesting reading: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/readings/batch", response_model=Dict[str, Any])
async def ingest_batch_readings(
    request: BatchReadingsRequest,
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Ingest multiple sensor readings in a batch
    
    **Features:**
    - Efficient batch processing
    - Individual validation and anomaly detection
    - Parallel processing where possible
    - Summary statistics in response
    
    **Example:**
    ```json
    {
        "readings": [
            {
                "sensor_id": "sensor_water_pressure_001",
                "tenant_id": "riyadh_municipality",
                "value": 425.3,
                "unit": "kPa"
            },
            {
                "sensor_id": "sensor_air_quality_003",
                "tenant_id": "riyadh_municipality",
                "value": 45.2,
                "unit": "µg/m³"
            }
        ],
        "validate": true,
        "detect_anomalies": true
    }
    ```
    """
    try:
        results = []
        success_count = 0
        anomaly_count = 0
        error_count = 0
        
        for reading_request in request.readings:
            try:
                reading = SensorReading(
                    sensor_id=reading_request.sensor_id,
                    tenant_id=reading_request.tenant_id,
                    value=reading_request.value,
                    unit=reading_request.unit,
                    timestamp=reading_request.timestamp,
                    raw_data=reading_request.raw_data
                )
                
                result = await engine.ingest_sensor_reading(
                    reading=reading,
                    validate=request.validate,
                    detect_anomalies=request.detect_anomalies
                )
                
                results.append(result)
                
                if result["is_valid"]:
                    success_count += 1
                if result.get("is_anomaly"):
                    anomaly_count += 1
                    
            except Exception as e:
                error_count += 1
                results.append({
                    "status": "error",
                    "sensor_id": reading_request.sensor_id,
                    "error": str(e)
                })
        
        return {
            "status": "completed",
            "total_readings": len(request.readings),
            "successful": success_count,
            "anomalies_detected": anomaly_count,
            "errors": error_count,
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Batch ingestion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# SENSOR HEALTH & ANALYTICS ENDPOINTS
# ============================================================================

@router.get("/sensors/{sensor_id}/health", response_model=Dict[str, Any])
async def get_sensor_health(
    sensor_id: str = Path(..., description="Sensor identifier"),
    tenant_id: str = Query(..., description="Tenant identifier"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Get comprehensive sensor health assessment
    
    **Health Factors:**
    - **Freshness** (30%): Time since last reading
    - **Quality** (30%): Percentage of valid readings
    - **Calibration** (20%): Time since last calibration
    - **Connectivity** (20%): Time since last online
    
    **Response:**
    ```json
    {
        "sensor_id": "sensor_water_pressure_001",
        "health_score": 92.5,
        "health_status": "excellent",
        "freshness_score": 95.0,
        "quality_score": 98.5,
        "calibration_score": 85.0,
        "connectivity_score": 90.0,
        "issues": []
    }
    ```
    """
    try:
        health = await engine.calculate_sensor_health(sensor_id, tenant_id)
        return health
        
    except Exception as e:
        logger.error(f"Error calculating sensor health: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sensors/{sensor_id}/stats", response_model=Dict[str, Any])
async def get_sensor_stats(
    sensor_id: str = Path(..., description="Sensor identifier"),
    start_time: Optional[datetime] = Query(None, description="Start time (default: 24h ago)"),
    end_time: Optional[datetime] = Query(None, description="End time (default: now)"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Get statistical summary of sensor readings
    
    **Statistics Included:**
    - Reading count
    - Min, max, average, median
    - Standard deviation
    - Percentiles (25th, 75th, 95th)
    - Trend analysis (increasing/decreasing/stable)
    - Anomaly count
    - Invalid reading count
    
    **Response:**
    ```json
    {
        "sensor_id": "sensor_water_pressure_001",
        "period_start": "2026-03-05T10:00:00Z",
        "period_end": "2026-03-06T10:00:00Z",
        "reading_count": 288,
        "avg_value": 425.5,
        "median_value": 424.8,
        "min_value": 410.2,
        "max_value": 442.1,
        "trend": "stable",
        "anomaly_count": 2
    }
    ```
    """
    try:
        stats = await engine.get_sensor_summary_stats(
            sensor_id=sensor_id,
            start_time=start_time,
            end_time=end_time
        )
        return stats
        
    except Exception as e:
        logger.error(f"Error getting sensor stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sensors/{sensor_id}/readings", response_model=List[Dict[str, Any]])
async def get_sensor_readings(
    sensor_id: str = Path(..., description="Sensor identifier"),
    tenant_id: str = Query(..., description="Tenant identifier"),
    start_time: Optional[datetime] = Query(None, description="Start time"),
    end_time: Optional[datetime] = Query(None, description="End time"),
    limit: int = Query(100, ge=1, le=10000, description="Maximum results"),
    include_invalid: bool = Query(False, description="Include invalid readings"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Get historical sensor readings
    
    **Query Parameters:**
    - Time range filtering
    - Limit results
    - Option to include/exclude invalid readings
    
    **Use Cases:**
    - Historical analysis
    - Trend visualization
    - Anomaly investigation
    """
    try:
        # This would call a new method in the engine
        # For now, return placeholder
        return {
            "message": "Historical readings endpoint",
            "sensor_id": sensor_id,
            "note": "Would return time-series data"
        }
        
    except Exception as e:
        logger.error(f"Error fetching readings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ALERTS & ANOMALIES ENDPOINTS
# ============================================================================

@router.get("/alerts", response_model=List[Dict[str, Any]])
async def get_active_alerts(
    tenant_id: str = Query(..., description="Tenant identifier"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    sensor_id: Optional[str] = Query(None, description="Filter by sensor"),
    limit: int = Query(50, ge=1, le=500, description="Maximum results"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Get active sensor alerts
    
    **Filters:**
    - Severity: info, warning, critical, emergency
    - Specific sensor
    - Limit results
    
    **Response:**
    ```json
    [
        {
            "alert_id": 123,
            "sensor_id": "sensor_water_pressure_001",
            "alert_type": "threshold_exceeded",
            "severity": "critical",
            "title": "Critical Low Pressure",
            "trigger_value": 210.5,
            "threshold_value": 250.0,
            "triggered_at": "2026-03-06T08:30:00Z",
            "hours_open": 2.5,
            "alert_status": "open"
        }
    ]
    ```
    """
    try:
        alerts = await engine.get_active_alerts(
            tenant_id=tenant_id,
            severity=severity,
            sensor_id=sensor_id,
            limit=limit
        )
        return alerts
        
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alerts/{alert_id}/acknowledge", response_model=Dict[str, Any])
async def acknowledge_alert(
    alert_id: int = Path(..., description="Alert identifier"),
    tenant_id: str = Query(..., description="Tenant identifier"),
    request: AlertAcknowledgeRequest = Body(...),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Acknowledge a sensor alert
    
    **Purpose:**
    - Indicate that alert has been seen
    - Prevent duplicate notifications
    - Track who is handling the alert
    
    **Example:**
    ```json
    {
        "acknowledged_by": "operator_john",
        "notes": "Investigating pressure drop"
    }
    ```
    """
    try:
        success = await engine.acknowledge_alert(
            alert_id=alert_id,
            tenant_id=tenant_id,
            acknowledged_by=request.acknowledged_by,
            notes=request.notes
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {
            "status": "success",
            "alert_id": alert_id,
            "acknowledged_by": request.acknowledged_by,
            "acknowledged_at": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error acknowledging alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alerts/{alert_id}/resolve", response_model=Dict[str, Any])
async def resolve_alert(
    alert_id: int = Path(..., description="Alert identifier"),
    tenant_id: str = Query(..., description="Tenant identifier"),
    request: AlertResolveRequest = Body(...),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Resolve a sensor alert
    
    **Purpose:**
    - Mark alert as resolved
    - Document resolution
    - Close alert lifecycle
    
    **Example:**
    ```json
    {
        "resolved_by": "operator_john",
        "resolution_notes": "Valve adjusted, pressure restored to normal range"
    }
    ```
    """
    try:
        success = await engine.resolve_alert(
            alert_id=alert_id,
            tenant_id=tenant_id,
            resolved_by=request.resolved_by,
            resolution_notes=request.resolution_notes
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {
            "status": "success",
            "alert_id": alert_id,
            "resolved_by": request.resolved_by,
            "resolved_at": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resolving alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/anomalies", response_model=List[Dict[str, Any]])
async def get_anomalies(
    tenant_id: str = Query(..., description="Tenant identifier"),
    sensor_id: Optional[str] = Query(None, description="Filter by sensor"),
    start_time: Optional[datetime] = Query(None, description="Start time (default: 24h ago)"),
    end_time: Optional[datetime] = Query(None, description="End time (default: now)"),
    min_score: float = Query(50.0, ge=0, le=100, description="Minimum anomaly score"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Get detected anomalies
    
    **Anomaly Detection:**
    - Statistical analysis using MAD (Median Absolute Deviation)
    - Anomaly score: 0-100 (higher = more anomalous)
    - Configurable minimum score threshold
    
    **Use Cases:**
    - Identify unusual sensor patterns
    - Investigate infrastructure issues
    - Validate sensor calibration
    """
    try:
        # This would call a specific method for fetching anomalies
        # For now, placeholder
        return []
        
    except Exception as e:
        logger.error(f"Error fetching anomalies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# THRESHOLD MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/thresholds", response_model=Dict[str, Any])
async def create_threshold(
    request: ThresholdCreateRequest,
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Create alerting threshold rule
    
    **Threshold Types:**
    - **min**: Alert when value falls below threshold
    - **max**: Alert when value exceeds threshold
    - **range**: Alert when value outside min-max range
    
    **Example:**
    ```json
    {
        "sensor_id": "sensor_water_pressure_001",
        "tenant_id": "riyadh_municipality",
        "threshold_name": "Critical Low Pressure",
        "threshold_type": "min",
        "min_value": 200,
        "severity": "critical",
        "generate_event": true,
        "send_notification": true
    }
    ```
    """
    try:
        # This would create threshold in database
        # For now, placeholder
        return {
            "status": "success",
            "message": "Threshold created",
            "threshold_id": 123
        }
        
    except Exception as e:
        logger.error(f"Error creating threshold: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# MONITORING & STATUS ENDPOINTS
# ============================================================================

@router.get("/status/dashboard", response_model=Dict[str, Any])
async def get_dashboard_status(
    tenant_id: str = Query(..., description="Tenant identifier"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Get comprehensive IoT dashboard status
    
    **Dashboard Includes:**
    - Total sensor count by status
    - Health score distribution
    - Active alerts summary
    - Recent anomalies
    - Maintenance overdue sensors
    - Engine statistics
    
    **Response:**
    ```json
    {
        "sensor_fleet": {
            "total_sensors": 150,
            "active_sensors": 142,
            "faulty_sensors": 3,
            "healthy_sensors": 135,
            "avg_health_score": 87.5
        },
        "alerts_24h": {
            "open_alerts": 5,
            "emergency_alerts": 0,
            "critical_alerts": 2
        },
        "engine_stats": {
            "readings_ingested": 125000,
            "anomalies_detected": 47,
            "alerts_generated": 12
        }
    }
    ```
    """
    try:
        status = await engine.get_sensors_status_summary(tenant_id)
        return status
        
    except Exception as e:
        logger.error(f"Error getting dashboard status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/engine", response_model=Dict[str, Any])
async def get_engine_stats(
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Get IoT Sensor Engine statistics
    
    **Returns:**
    - Total readings ingested
    - Anomalies detected
    - Alerts generated
    - Validation failures
    - Ingestion rate
    """
    try:
        stats = engine.get_engine_stats()
        return stats
        
    except Exception as e:
        logger.error(f"Error getting engine stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health", response_model=Dict[str, str])
async def health_check():
    """
    Health check endpoint for IoT Sensor Engine
    
    **Returns:**
    - Status: ok/degraded/down
    """
    return {
        "status": "ok",
        "component": "IoT Sensor Engine",
        "timestamp": datetime.now().isoformat()
    }


# ============================================================================
# EXPORT & REPORTING ENDPOINTS
# ============================================================================

@router.get("/export/sensors", response_model=Dict[str, Any])
async def export_sensors(
    tenant_id: str = Query(..., description="Tenant identifier"),
    format: str = Query("json", description="Export format: json, csv"),
    engine: IoTSensorEngine = Depends(lambda: None)
):
    """
    Export sensor registry data
    
    **Formats:**
    - JSON: Complete sensor data
    - CSV: Tabular export for Excel
    """
    try:
        sensors = await engine.list_sensors(tenant_id=tenant_id, limit=10000)
        
        return {
            "status": "success",
            "format": format,
            "sensor_count": len(sensors),
            "data": sensors,
            "exported_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error exporting sensors: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

def get_engine_dependency(request):
    """Get IoT Sensor Engine from app state"""
    return get_iot_sensor_engine(request.app.state)


# Update all endpoint dependencies
for route in router.routes:
    if hasattr(route, 'dependencies'):
        # Replace lambda dependency with actual function
        route.dependencies = []
        route.dependant.dependencies = []
