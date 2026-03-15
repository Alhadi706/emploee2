# 📊 Data Lake and Advanced Analytics Engine - Complete Guide

**Component 17/17 of Digital Employees Platform**

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Data Lake Tables](#data-lake-tables)
4. [Data Ingestion Examples](#data-ingestion-examples)
5. [Analytics Functions](#analytics-functions)
6. [API Examples](#api-examples)
7. [Dashboard Integration](#dashboard-integration)
8. [SQL Query Examples](#sql-query-examples)
9. [Use Cases](#use-cases)
10. [Testing Guide](#testing-guide)
11. [Deployment](#deployment)

---

## Overview

The **Data Lake and Advanced Analytics Engine** provides centralized data collection, storage, and analysis capabilities for the entire Digital Employees Platform. It enables data-driven decision making through:

- **Comprehensive Data Collection**: Ingests data from all 16 system components
- **Advanced Analytics**: City performance scoring, service gap detection, infrastructure optimization
- **Historical Aggregations**: Daily, monthly, yearly trend analysis
- **Real-time Insights**: Operational intelligence dashboards
- **Multi-dimensional Analysis**: Performance across multiple dimensions

### Key Features

- ✅ 5 specialized data lake tables (events, metrics, infrastructure, operations, environment)
- ✅ 6 analytics functions (city performance, service gaps, infrastructure usage, operational insights, aggregations)
- ✅ 4 analytical views (daily performance, monthly summary, infrastructure health, service quality trends)
- ✅ 22 REST API endpoints for analytics access
- ✅ Real-time event ingestion via Event Bus
- ✅ Automatic data collection from Digital Twin, Workflow, Monitoring engines
- ✅ Environmental data integration (NASA, sensors, IoT)
- ✅ Background workers for scheduled aggregations

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      DATA SOURCES                                │
├─────────────────────────────────────────────────────────────────┤
│  Event Bus  │  Digital Twin  │  Workflow Engine  │  Monitoring  │
│  Government Ops  │  Knowledge Engine  │  Environmental Router  │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                   DATA INGESTION PIPELINE                        │
├─────────────────────────────────────────────────────────────────┤
│  • ingest_event_data()           • ingest_operation_data()     │
│  • ingest_sensor_data()          • ingest_environmental_data() │
│  • ingest_workflow_data()        • ingest_infrastructure_snapshot() │
│  • ingest_metric_data()                                         │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DATA LAKE TABLES                            │
├─────────────────────────────────────────────────────────────────┤
│  data_lake_events          │  All system events (event_bus)    │
│  data_lake_metrics         │  Performance metrics (monitoring)  │
│  data_lake_infrastructure  │  Asset state (digital_twin)       │
│  data_lake_operations      │  Workflows & tasks (workflow)     │
│  data_lake_environment     │  Sensor data (environmental)      │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                   ANALYTICS FUNCTIONS                            │
├─────────────────────────────────────────────────────────────────┤
│  • calculate_city_performance()  → Overall city score (0-100)  │
│  • detect_service_gaps()         → SLA breaches, degradation   │
│  • analyze_infrastructure_usage() → Utilization optimization   │
│  • generate_operational_insights() → Efficiency trends         │
│  • aggregate_daily_metrics()     → Daily rollup                │
│  • aggregate_monthly_metrics()   → Monthly strategic analysis  │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                     REST API ENDPOINTS                           │
├─────────────────────────────────────────────────────────────────┤
│  /api/v1/analytics/city-performance                             │
│  /api/v1/analytics/infrastructure-usage                         │
│  /api/v1/analytics/service-gaps                                 │
│  /api/v1/analytics/operational-insights                         │
│  /api/v1/analytics/dashboard-overview                           │
│  ... (22 endpoints total)                                       │
└─────────────────────────────────────────────────────────────────┘
```

### Integration with System Components

| Component | Integration Type | Data Flow |
|-----------|-----------------|-----------|
| Event Bus | Real-time subscription | All system events → `data_lake_events` |
| Digital Twin Engine | Periodic snapshots | Infrastructure state → `data_lake_infrastructure` |
| Workflow Engine | Activity tracking | Workflow executions → `data_lake_operations` |
| Monitoring Engine | Metric collection | Performance metrics → `data_lake_metrics` |
| Government Operations | Service tracking | Citizen services → `data_lake_operations` |
| Knowledge Engine | Learning data source | All tables → Knowledge learning |
| Environmental Router | Sensor data ingestion | NASA/IoT data → `data_lake_environment` |

---

## Data Lake Tables

### 1. data_lake_events

**Purpose**: Store all event-driven architecture events

**Schema**:
```sql
CREATE TABLE data_lake_events (
    record_id SERIAL PRIMARY KEY,
    event_id UUID NOT NULL,
    tenant_id VARCHAR(100) NOT NULL,
    source_engine VARCHAR(100) NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    event_category VARCHAR(50) NOT NULL,  -- system, user, workflow, infrastructure, incident
    severity_level VARCHAR(20) NOT NULL,  -- info, warning, error, critical
    data_type VARCHAR(100) NOT NULL,
    data_payload JSONB NOT NULL,
    user_id VARCHAR(100),
    location_name VARCHAR(255),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    correlation_id UUID,
    event_timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Indexes**: 8 total
- `idx_datalake_events_tenant_time` (tenant_id, event_timestamp DESC)
- `idx_datalake_events_type_time` (event_type, event_timestamp DESC)
- `idx_datalake_events_source_time` (source_engine, event_timestamp DESC)
- `idx_datalake_events_category` (event_category)
- `idx_datalake_events_severity` (severity_level)
- `idx_datalake_events_correlation` (correlation_id)
- `idx_datalake_events_payload` (data_payload GIN)
- `idx_datalake_events_location` (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) GIST)

**Example Data**:
```json
{
  "record_id": 1,
  "event_id": "evt_workflow_12345",
  "tenant_id": "riyadh_municipality",
  "source_engine": "workflow_engine",
  "event_type": "workflow_started",
  "event_category": "workflow",
  "severity_level": "info",
  "data_payload": {
    "workflow_name": "Road Maintenance Request",
    "priority": "high",
    "assigned_to": "dept_maintenance"
  },
  "event_timestamp": "2025-02-24T10:30:00Z"
}
```

---

### 2. data_lake_metrics

**Purpose**: Store monitoring and performance metrics

**Schema**:
```sql
CREATE TABLE data_lake_metrics (
    record_id SERIAL PRIMARY KEY,
    metric_id UUID DEFAULT gen_random_uuid(),
    tenant_id VARCHAR(100) NOT NULL,
    source_engine VARCHAR(100) NOT NULL,
    metric_name VARCHAR(150) NOT NULL,
    metric_category VARCHAR(100) NOT NULL,  -- performance, availability, capacity, quality
    metric_type VARCHAR(50) NOT NULL,  -- gauge, counter, histogram, summary
    metric_value DECIMAL(20, 6),
    data_type VARCHAR(100) NOT NULL,
    data_payload JSONB NOT NULL,
    resource_id VARCHAR(255),
    
    -- Multi-dimensional analysis
    dimension_1 VARCHAR(100),
    dimension_2 VARCHAR(100),
    dimension_3 VARCHAR(100),
    
    -- Aggregation support
    aggregation_period VARCHAR(20) DEFAULT 'raw',  -- raw, hourly, daily, monthly
    min_value DECIMAL(20, 6),
    max_value DECIMAL(20, 6),
    avg_value DECIMAL(20, 6),
    sum_value DECIMAL(20, 6),
    count_value INTEGER,
    
    -- Alerts
    threshold_min DECIMAL(20, 6),
    threshold_max DECIMAL(20, 6),
    alert_triggered BOOLEAN DEFAULT FALSE,
    
    measured_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Example Data**:
```json
{
  "metric_name": "api_response_time",
  "metric_category": "performance",
  "metric_type": "gauge",
  "metric_value": 125.50,
  "dimension_1": "gis_router",
  "dimension_2": "upload_endpoint",
  "dimension_3": "production",
  "aggregation_period": "hourly",
  "min_value": 85.20,
  "max_value": 250.80,
  "avg_value": 125.50,
  "count_value": 142,
  "data_payload": {
    "endpoint": "/api/v1/gis/upload",
    "status_code": 200,
    "request_count": 142
  }
}
```

---

### 3. data_lake_infrastructure

**Purpose**: Store infrastructure asset state and changes

**Schema**:
```sql
CREATE TABLE data_lake_infrastructure (
    record_id SERIAL PRIMARY KEY,
    asset_id VARCHAR(255) NOT NULL,
    tenant_id VARCHAR(100) NOT NULL,
    source_engine VARCHAR(100) NOT NULL,
    asset_type VARCHAR(100) NOT NULL,  -- road, building, water_network, power_grid, park
    asset_category VARCHAR(100) NOT NULL,  -- transportation, utilities, facilities, public_spaces
    data_type VARCHAR(100) NOT NULL,
    asset_name VARCHAR(255) NOT NULL,
    data_payload JSONB NOT NULL,
    
    -- Location
    location_name VARCHAR(255),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    geom GEOMETRY(Point, 4326),
    
    -- State
    state VARCHAR(50) NOT NULL,  -- active, maintenance, degraded, failed, planned
    condition_score DECIMAL(5, 2),  -- 0-100
    health_status VARCHAR(50),  -- excellent, good, fair, poor, critical
    utilization_rate DECIMAL(5, 2),  -- 0-100
    
    -- Lifecycle
    installed_date DATE,
    last_maintenance_date DATE,
    next_maintenance_date DATE,
    age_in_years DECIMAL(5, 2),
    remaining_life_percentage DECIMAL(5, 2),
    expected_lifespan_years INTEGER,
    
    -- Financial
    acquisition_cost DECIMAL(15, 2),
    replacement_cost DECIMAL(15, 2),
    annual_maintenance_cost DECIMAL(15, 2),
    
    -- Relationships
    parent_asset_id VARCHAR(255),
    
    snapshot_timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Example Data**:
```json
{
  "asset_id": "road_kr_001",
  "asset_type": "road",
  "asset_category": "transportation",
  "asset_name": "King Fahd Road Section 1",
  "state": "active",
  "condition_score": 88.5,
  "health_status": "good",
  "utilization_rate": 75.2,
  "location_name": "Riyadh Central",
  "latitude": 24.7136,
  "longitude": 46.6753,
  "installed_date": "2015-03-15",
  "last_maintenance_date": "2024-12-10",
  "next_maintenance_date": "2025-06-10",
  "age_in_years": 9.9,
  "remaining_life_percentage": 60.5,
  "expected_lifespan_years": 25,
  "replacement_cost": 15000000.00,
  "annual_maintenance_cost": 250000.00
}
```

---

### 4. data_lake_operations

**Purpose**: Store operational activities, workflows, tasks

**Schema**:
```sql
CREATE TABLE data_lake_operations (
    record_id SERIAL PRIMARY KEY,
    operation_id VARCHAR(255) NOT NULL,
    tenant_id VARCHAR(100) NOT NULL,
    source_engine VARCHAR(100) NOT NULL,
    operation_type VARCHAR(100) NOT NULL,  -- workflow, task, ticket, inspection, permit
    operation_category VARCHAR(100) NOT NULL,  -- maintenance, service, admin, emergency
    data_type VARCHAR(100) NOT NULL,
    operation_name VARCHAR(255) NOT NULL,
    data_payload JSONB NOT NULL,
    
    -- Workflow
    workflow_id VARCHAR(255),
    workflow_status VARCHAR(50),  -- pending, in_progress, completed, failed
    
    -- Status
    status VARCHAR(50) NOT NULL,
    priority VARCHAR(20) NOT NULL,  -- low, medium, high, critical
    
    -- SLA
    sla_target_hours INTEGER,
    sla_due_date TIMESTAMP,
    sla_breached BOOLEAN DEFAULT FALSE,
    
    -- Timing
    created_at_timestamp TIMESTAMP NOT NULL,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    duration_minutes INTEGER,
    
    -- Quality
    quality_score DECIMAL(5, 2),  -- 0-100
    customer_satisfaction DECIMAL(3, 1),  -- 1-5
    outcome TEXT,
    
    -- Resources
    assigned_to VARCHAR(255),
    assigned_department VARCHAR(255),
    
    -- Cost
    estimated_cost DECIMAL(15, 2),
    actual_cost DECIMAL(15, 2),
    resource_hours DECIMAL(8, 2),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Example Data**:
```json
{
  "operation_id": "op_maint_56789",
  "operation_type": "task",
  "operation_category": "maintenance",
  "operation_name": "Road Pothole Repair",
  "workflow_id": "wf_maintenance_001",
  "workflow_status": "completed",
  "status": "completed",
  "priority": "high",
  "sla_target_hours": 48,
  "sla_breached": false,
  "created_at_timestamp": "2025-02-20T08:00:00Z",
  "started_at": "2025-02-20T09:30:00Z",
  "completed_at": "2025-02-21T16:45:00Z",
  "duration_minutes": 1875,
  "quality_score": 92.5,
  "customer_satisfaction": 4.5,
  "assigned_to": "team_road_maintenance",
  "estimated_cost": 5000.00,
  "actual_cost": 4750.00,
  "resource_hours": 16.5
}
```

---

### 5. data_lake_environment

**Purpose**: Store environmental and sensor data

**Schema**:
```sql
CREATE TABLE data_lake_environment (
    record_id SERIAL PRIMARY KEY,
    sensor_id VARCHAR(255) NOT NULL,
    tenant_id VARCHAR(100) NOT NULL,
    source_engine VARCHAR(100) NOT NULL,
    data_type VARCHAR(100) NOT NULL,
    sensor_type VARCHAR(100) NOT NULL,  -- ground_station, satellite, iot_device, manual_reading
    measurement_category VARCHAR(100) NOT NULL,  -- meteorological, pollution, resource, safety
    data_payload JSONB NOT NULL,
    
    -- Location
    location_name VARCHAR(255) NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    altitude DECIMAL(10, 2),
    geom GEOMETRY(Point, 4326),
    
    -- Measurement
    measurement_name VARCHAR(150) NOT NULL,
    measurement_value DECIMAL(15, 6) NOT NULL,
    measurement_unit VARCHAR(50) NOT NULL,
    measurements JSONB,  -- For compound sensors (multiple readings)
    
    -- Quality
    data_quality VARCHAR(50) DEFAULT 'good',  -- excellent, good, acceptable, questionable, poor
    confidence_level DECIMAL(3, 2),  -- 0.00-1.00
    
    -- Thresholds
    threshold_min DECIMAL(15, 6),
    threshold_max DECIMAL(15, 6),
    threshold_breached BOOLEAN DEFAULT FALSE,
    alert_level VARCHAR(20) DEFAULT 'normal',  -- normal, warning, danger, critical
    
    -- Compliance
    standard_reference VARCHAR(100),  -- WHO, EPA, local standard
    compliance_status VARCHAR(50),  -- compliant, non_compliant, pending
    
    -- Aggregation
    aggregation_period VARCHAR(20) DEFAULT 'raw',
    min_value DECIMAL(15, 6),
    max_value DECIMAL(15, 6),
    avg_value DECIMAL(15, 6),
    sample_count INTEGER,
    
    measured_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Example Data**:
```json
{
  "sensor_id": "sensor_aqi_001",
  "sensor_type": "ground_station",
  "measurement_category": "pollution",
  "measurement_name": "pm2.5",
  "measurement_value": 35.6,
  "measurement_unit": "µg/m³",
  "location_name": "Riyadh Central Station",
  "latitude": 24.7136,
  "longitude": 46.6753,
  "data_quality": "excellent",
  "confidence_level": 0.98,
  "threshold_min": 0,
  "threshold_max": 50,
  "threshold_breached": false,
  "alert_level": "normal",
  "standard_reference": "WHO Air Quality Guidelines",
  "compliance_status": "compliant",
  "measurements": {
    "pm2.5": 35.6,
    "pm10": 68.2,
    "temperature": 28.5,
    "humidity": 45.2
  }
}
```

---

## Data Ingestion Examples

### Example 1: Ingest Event from Event Bus

```python
from data_lake_engine import get_data_lake_engine
from datetime import datetime

async def ingest_workflow_event():
    """Ingest workflow started event"""
    data_lake = get_data_lake_engine()
    
    record_id = await data_lake.ingest_event_data(
        tenant_id="riyadh_municipality",
        event_id="evt_workflow_12345",
        event_type="workflow_started",
        event_category="workflow",
        severity_level="info",
        source_engine="workflow_engine",
        data_payload={
            "workflow_id": "wf_maintenance_001",
            "workflow_name": "Road Maintenance Request",
            "priority": "high",
            "assigned_to": "dept_maintenance",
            "created_by": "user_admin_001"
        },
        user_id="user_admin_001",
        location_name="Riyadh District 5",
        latitude=24.7136,
        longitude=46.6753
    )
    
    print(f"Event ingested: record_id={record_id}")
```

### Example 2: Ingest Infrastructure Snapshot

```python
async def ingest_road_snapshot():
    """Ingest road asset snapshot from Digital Twin Engine"""
    data_lake = get_data_lake_engine()
    
    record_id = await data_lake.ingest_infrastructure_snapshot(
        tenant_id="riyadh_municipality",
        asset_id="road_kr_001",
        asset_type="road",
        asset_category="transportation",
        asset_name="King Fahd Road Section 1",
        source_engine="digital_twin_engine",
        data_payload={
            "material": "asphalt",
            "lanes": 6,
            "length_km": 2.5,
            "last_inspection": "2025-02-15",
            "traffic_volume_daily": 45000
        },
        state="active",
        condition_score=88.5,
        health_status="good",
        utilization_rate=75.2,
        location_name="Riyadh Central",
        latitude=24.7136,
        longitude=46.6753
    )
    
    print(f"Infrastructure snapshot ingested: record_id={record_id}")
```

### Example 3: Ingest Operation from Workflow Engine

```python
async def ingest_maintenance_operation():
    """Ingest completed maintenance operation"""
    data_lake = get_data_lake_engine()
    
    record_id = await data_lake.ingest_operation_data(
        tenant_id="riyadh_municipality",
        operation_id="op_maint_56789",
        operation_type="task",
        operation_category="maintenance",
        operation_name="Road Pothole Repair",
        source_engine="workflow_engine",
        data_payload={
            "location": "King Fahd Road KM 12",
            "issue_type": "pothole",
            "severity": "moderate",
            "citizen_report_id": "report_12345"
        },
        status="completed",
        priority="high",
        workflow_id="wf_maintenance_001",
        workflow_status="completed",
        duration_minutes=1875,  # ~31 hours
        quality_score=92.5,
        customer_satisfaction=4.5
    )
    
    print(f"Operation ingested: record_id={record_id}")
```

### Example 4: Ingest Environmental Data (NASA)

```python
async def ingest_nasa_environmental_data():
    """Ingest NASA environmental measurements"""
    data_lake = get_data_lake_engine()
    
    # Measurements from NASA POWER API
    measurements = {
        "temperature": 28.5,
        "humidity": 45.2,
        "pressure": 1013.2,
        "wind_speed": 12.5,
        "precipitation": 0.0
    }
    
    record_ids = await data_lake.ingest_environmental_data(
        tenant_id="riyadh_municipality",
        sensor_id="nasa_power_riyadh",
        data_type="meteorological",
        sensor_type="satellite",
        source_engine="environmental_router",
        measurements=measurements,
        location_name="Riyadh",
        latitude=24.7136,
        longitude=46.6753,
        data_quality="excellent",
        metadata={
            "source": "NASA POWER API",
            "satellite": "MODIS",
            "data_version": "8.0"
        }
    )
    
    print(f"Environmental data ingested: {len(record_ids)} measurements")
```

### Example 5: Ingest Air Quality Sensor Data

```python
async def ingest_air_quality_data():
    """Ingest air quality sensor readings"""
    data_lake = get_data_lake_engine()
    
    # Single AQI reading
    record_id = await data_lake.ingest_sensor_data(
        tenant_id="riyadh_municipality",
        sensor_id="sensor_aqi_001",
        sensor_type="ground_station",
        measurement_name="pm2.5",
        measurement_value=35.6,
        measurement_unit="µg/m³",
        source_engine="environmental_router",
        data_payload={
            "pm2.5": 35.6,
            "pm10": 68.2,
            "aqi": 95,
            "sensor_status": "operational"
        },
        location_name="Riyadh Central Station",
        latitude=24.7136,
        longitude=46.6753,
        alert_level="normal",
        data_quality="excellent",
        threshold_breached=False
    )
    
    print(f"Air quality data ingested: record_id={record_id}")
```

### Example 6: Batch Ingestion from Monitoring Engine

```python
async def ingest_hourly_metrics_batch():
    """Batch ingest hourly performance metrics"""
    data_lake = get_data_lake_engine()
    
    # Metrics from monitoring engine
    metrics = [
        {
            "metric_name": "api_response_time",
            "metric_value": 125.50,
            "endpoint": "/api/v1/gis/upload"
        },
        {
            "metric_name": "database_query_time",
            "metric_value": 45.20,
            "query_type": "SELECT"
        },
        {
            "metric_name": "active_users",
            "metric_value": 142,
            "session_type": "web"
        }
    ]
    
    for metric in metrics:
        # Insert metric (would use ingest_metric_data method)
        pass
    
    print(f"Batch ingestion complete: {len(metrics)} metrics")
```

---

## Analytics Functions

### 1. calculate_city_performance()

**Purpose**: Calculate comprehensive city performance score across 5 dimensions

**Formula**:
```
Performance Score = 
  (Infrastructure Health × 0.25) +
  (Operational Efficiency × 0.25) +
  (Service Quality × 0.20) +
  (Environmental Compliance × 0.15) +
  (Citizen Satisfaction × 0.15)
```

**Python Usage**:
```python
from data_lake_engine import get_data_lake_engine
from datetime import datetime, timedelta

async def get_city_performance():
    """Get city performance for last 30 days"""
    data_lake = get_data_lake_engine()
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    performance = await data_lake.calculate_city_performance(
        tenant_id="riyadh_municipality",
        start_date=start_date,
        end_date=end_date
    )
    
    print(f"Overall Performance: {performance['performance_score']}/100")
    print(f"  - Infrastructure Health: {performance['infrastructure_health']}")
    print(f"  - Operational Efficiency: {performance['operational_efficiency']}")
    print(f"  - Service Quality: {performance['service_quality']}")
    print(f"  - Environmental Compliance: {performance['environmental_compliance']}")
    print(f"  - Citizen Satisfaction: {performance['citizen_satisfaction']}")
```

**Direct SQL Usage**:
```sql
SELECT * FROM calculate_city_performance(
    'riyadh_municipality',
    '2025-01-01'::date,
    '2025-01-31'::date
);

-- Returns:
-- performance_score | infrastructure_health | operational_efficiency | ...
--     85.5          |        90.0          |        82.5           | ...
```

**Example Output**:
```json
{
  "performance_score": 85.5,
  "infrastructure_health": 90.0,
  "operational_efficiency": 82.5,
  "service_quality": 88.0,
  "environmental_compliance": 75.0,
  "citizen_satisfaction": 92.0,
  "details": {
    "active_assets": 1250,
    "avg_condition": 90.0,
    "total_operations": 450,
    "on_time_operations": 371,
    "sla_compliance_rate": 82.4,
    "avg_quality": 88.0,
    "environmental_readings": 2400,
    "compliant_readings": 1800,
    "avg_satisfaction": 4.6
  }
}
```

---

### 2. detect_service_gaps()

**Purpose**: Identify service gaps and improvement opportunities

**Detection Criteria**:
- **SLA Breaches**: `sla_breached = true` grouped by category
- **Infrastructure Degradation**: `condition_score < 75`
- **Environmental Non-compliance**: `compliance_status = 'non_compliant'`

**Severity Levels**:
- **Critical**: affected_count ≥ 50
- **High**: affected_count ≥ 20
- **Medium**: affected_count ≥ 10
- **Low**: affected_count < 10

**Python Usage**:
```python
async def detect_gaps():
    """Detect service gaps in last 30 days"""
    data_lake = get_data_lake_engine()
    
    gaps = await data_lake.detect_service_gaps(
        tenant_id="riyadh_municipality",
        lookback_days=30
    )
    
    for gap in gaps:
        print(f"\n{gap['gap_type'].upper()} - {gap['severity'].upper()}")
        print(f"Category: {gap['gap_category']}")
        print(f"Affected: {gap['affected_count']}")
        print(f"Description: {gap['gap_description']}")
        print(f"Recommendations: {gap['recommendations']}")
```

**Direct SQL Usage**:
```sql
SELECT * FROM detect_service_gaps(
    'riyadh_municipality',
    30  -- lookback days
);

-- Returns:
-- gap_type | gap_category | severity | affected_count | gap_description | recommendations
-- sla_breach | maintenance | high    | 25            | High SLA...     | {...}
```

**Example Output**:
```json
[
  {
    "gap_type": "sla_breach",
    "gap_category": "maintenance",
    "severity": "high",
    "affected_count": 25,
    "avg_delay_hours": 12.5,
    "gap_description": "High SLA breach rate in maintenance category (25 breaches, avg delay 12.5 hours)",
    "recommendations": {
      "immediate": [
        "Review maintenance SLA targets",
        "Allocate additional maintenance resources",
        "Implement proactive maintenance scheduling"
      ],
      "long_term": [
        "Invest in preventive maintenance program",
        "Deploy predictive maintenance AI"
      ]
    }
  },
  {
    "gap_type": "infrastructure_degradation",
    "gap_category": "transportation",
    "severity": "medium",
    "affected_count": 15,
    "gap_description": "15 transportation assets with condition score below 75",
    "recommendations": {
      "immediate": [
        "Schedule inspections for degraded assets",
        "Prioritize repairs based on utilization"
      ]
    }
  }
]
```

---

### 3. analyze_infrastructure_usage()

**Purpose**: Analyze infrastructure utilization and identify optimization opportunities

**Classification**:
- **Underutilized**: `utilization_rate < 50%`
- **Optimal**: `50% ≤ utilization_rate ≤ 90%`
- **Overutilized**: `utilization_rate > 90%`

**Python Usage**:
```python
async def analyze_infrastructure():
    """Analyze infrastructure usage"""
    data_lake = get_data_lake_engine()
    
    # All asset types
    analysis = await data_lake.analyze_infrastructure_usage(
        tenant_id="riyadh_municipality",
        asset_type=None
    )
    
    for asset_analysis in analysis:
        print(f"\n{asset_analysis['asset_type'].upper()}")
        print(f"Total Assets: {asset_analysis['total_assets']}")
        print(f"Avg Utilization: {asset_analysis['avg_utilization']}%")
        print(f"Underutilized: {asset_analysis['underutilized_count']}")
        print(f"Overutilized: {asset_analysis['overutilized_count']}")
        print(f"Optimal: {asset_analysis['optimal_count']}")
        print(f"Avg Condition: {asset_analysis['avg_condition_score']}")
        print(f"Maintenance Required: {asset_analysis['maintenance_required_count']}")
        print(f"Recommendations: {asset_analysis['recommendations']}")
```

**Direct SQL Usage**:
```sql
-- All asset types
SELECT * FROM analyze_infrastructure_usage(
    'riyadh_municipality',
    NULL  -- all types
);

-- Specific asset type
SELECT * FROM analyze_infrastructure_usage(
    'riyadh_municipality',
    'road'
);
```

**Example Output**:
```json
[
  {
    "asset_type": "road",
    "total_assets": 450,
    "avg_utilization": 75.5,
    "underutilized_count": 45,
    "overutilized_count": 30,
    "optimal_count": 375,
    "avg_condition_score": 85.2,
    "maintenance_required_count": 25,
    "total_capacity": 2250000,
    "used_capacity": 1698750,
    "capacity_gap": 551250,
    "recommendations": {
      "underutilized": [
        "Consider repurposing 45 underutilized roads",
        "Review traffic patterns for optimization"
      ],
      "overutilized": [
        "Prioritize maintenance for 30 overutilized roads",
        "Consider capacity expansion projects"
      ],
      "maintenance": [
        "Schedule maintenance for 25 assets requiring attention"
      ]
    }
  }
]
```

---

### 4. generate_operational_insights()

**Purpose**: Generate operational insights with trend analysis

**Insights Categories**:
- **Workflow Efficiency**: Average resolution time trends
- **SLA Performance**: On-time completion rate trends
- **Quality Metrics**: Service quality changes
- **Resource Utilization**: Efficiency improvements/declines

**Trend Detection**:
- **Improving**: change_percentage < -5%
- **Declining**: change_percentage > 5%
- **Stable**: -5% ≤ change_percentage ≤ 5%

**Python Usage**:
```python
async def generate_insights():
    """Generate operational insights"""
    data_lake = get_data_lake_engine()
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    insights = await data_lake.generate_operational_insights(
        tenant_id="riyadh_municipality",
        start_date=start_date,
        end_date=end_date
    )
    
    for insight in insights:
        trend_indicator = "📉" if insight['trend'] == 'improving' else "📈" if insight['trend'] == 'declining' else "➡️"
        print(f"\n{trend_indicator} {insight['insight_type'].upper()}")
        print(f"Category: {insight['insight_category']}")
        print(f"Metric: {insight['metric_name']}")
        print(f"Current: {insight['metric_value']}")
        print(f"Previous: {insight['comparison_period_value']}")
        print(f"Change: {insight['change_percentage']}%")
        print(f"Insight: {insight['insight_text']}")
        print(f"Recommendations: {insight['recommendations']}")
```

**Example Output**:
```json
[
  {
    "insight_category": "workflow_efficiency",
    "insight_type": "trend",
    "metric_name": "average_resolution_time",
    "metric_value": 125.5,
    "trend": "improving",
    "comparison_period_value": 148.2,
    "change_percentage": -15.3,
    "insight_text": "Average resolution time improved by 15.3% (from 148.2 to 125.5 minutes)",
    "recommendations": {
      "continue": [
        "Maintain current workflow optimization practices",
        "Document successful process improvements"
      ],
      "enhance": [
        "Share best practices across departments",
        "Consider automating repetitive tasks"
      ]
    }
  },
  {
    "insight_category": "sla_performance",
    "insight_type": "trend",
    "metric_name": "on_time_completion_rate",
    "metric_value": 82.5,
    "trend": "declining",
    "comparison_period_value": 88.7,
    "change_percentage": -7.0,
    "insight_text": "SLA compliance declined by 7.0% (from 88.7% to 82.5%)",
    "recommendations": {
      "immediate": [
        "Review SLA targets for realism",
        "Identify bottlenecks in workflow execution",
        "Allocate additional resources to high-priority tasks"
      ],
      "long_term": [
        "Implement predictive capacity planning",
        "Enhance workflow automation"
      ]
    }
  }
]
```

---

### 5. aggregate_daily_metrics()

**Purpose**: Aggregate daily metrics across all data sources

**Python Usage**:
```python
from datetime import date

async def get_daily_summary():
    """Get daily metrics summary"""
    data_lake = get_data_lake_engine()
    
    yesterday = date.today() - timedelta(days=1)
    
    summary = await data_lake.aggregate_daily_metrics(
        tenant_id="riyadh_municipality",
        analysis_date=yesterday
    )
    
    print(f"Daily Summary for {summary['aggregation_date']}")
    print(f"Total Events: {summary['total_events']}")
    print(f"Total Operations: {summary['total_operations']}")
    print(f"Completed: {summary['completed_operations']}")
    print(f"Avg Duration: {summary['avg_operation_duration']} min")
    print(f"SLA Compliance: {summary['sla_compliance_rate']}%")
    print(f"Infrastructure Condition: {summary['avg_infrastructure_condition']}")
    print(f"Environmental Compliance: {summary['environmental_compliance_rate']}%")
    print(f"Critical Alerts: {summary['critical_alerts']}")
```

**Direct SQL Usage**:
```sql
SELECT * FROM aggregate_daily_metrics(
    'riyadh_municipality',
    '2025-02-23'::date
);
```

**Example Output**:
```json
{
  "aggregation_date": "2025-02-23",
  "total_events": 1250,
  "total_operations": 145,
  "completed_operations": 128,
  "avg_operation_duration": 125.5,
  "sla_compliance_rate": 88.3,
  "avg_infrastructure_condition": 87.5,
  "environmental_compliance_rate": 92.0,
  "critical_alerts": 3,
  "details": {
    "event_breakdown": {
      "workflow": 450,
      "incident": 125,
      "infrastructure": 350,
      "user": 225,
      "system": 100
    },
    "operation_breakdown": {
      "maintenance": 85,
      "service": 40,
      "admin": 15,
      "emergency": 5
    },
    "infrastructure_health": {
      "excellent": 450,
      "good": 600,
      "fair": 150,
      "poor": 45,
      "critical": 5
    }
  }
}
```

---

### 6. aggregate_monthly_metrics()

**Purpose**: Aggregate monthly metrics for strategic analysis

**Python Usage**:
```python
async def get_monthly_summary():
    """Get monthly metrics summary"""
    data_lake = get_data_lake_engine()
    
    # Current month
    now = datetime.now()
    
    summary = await data_lake.aggregate_monthly_metrics(
        tenant_id="riyadh_municipality",
        year=now.year,
        month=now.month
    )
    
    print(f"Monthly Summary for {summary['aggregation_year']}-{summary['aggregation_month']:02d}")
    print(f"Total Events: {summary['total_events']}")
    print(f"Total Operations: {summary['total_operations']}")
    print(f"Avg Duration: {summary['avg_operation_duration']} min")
    print(f"SLA Compliance: {summary['sla_compliance_rate']}%")
    print(f"Infrastructure Condition: {summary['avg_infrastructure_condition']}")
    print(f"Environmental Compliance: {summary['environmental_compliance_rate']}%")
    print(f"Maintenance Operations: {summary['total_maintenance_operations']}")
    print(f"Citizen Satisfaction: {summary['avg_citizen_satisfaction']}/5")
```

**Direct SQL Usage**:
```sql
SELECT * FROM aggregate_monthly_metrics(
    'riyadh_municipality',
    2025,  -- year
    2      -- month
);
```

---

## API Examples

### Base URL
```
http://localhost:8002/api/v1/analytics
```

### 1. Get City Performance

**Endpoint**: `GET /api/v1/analytics/city-performance`

**Query Parameters**:
- `tenant_id` (required): Tenant identifier
- `start_date` (optional): Start date (YYYY-MM-DD)
- `end_date` (optional): End date (YYYY-MM-DD)

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/city-performance?tenant_id=riyadh_municipality&start_date=2025-01-01&end_date=2025-01-31"
```

**Example Response**:
```json
{
  "success": true,
  "tenant_id": "riyadh_municipality",
  "period": {
    "start_date": "2025-01-01",
    "end_date": "2025-01-31"
  },
  "performance": {
    "performance_score": 85.5,
    "infrastructure_health": 90.0,
    "operational_efficiency": 82.5,
    "service_quality": 88.0,
    "environmental_compliance": 75.0,
    "citizen_satisfaction": 92.0,
    "details": {
      "active_assets": 1250,
      "total_operations": 450,
      "sla_compliance_rate": 82.4
    }
  }
}
```

---

### 2. Get Infrastructure Usage

**Endpoint**: `GET /api/v1/analytics/infrastructure-usage`

**Query Parameters**:
- `tenant_id` (required): Tenant identifier
- `asset_type` (optional): Filter by asset type

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/infrastructure-usage?tenant_id=riyadh_municipality&asset_type=road"
```

**Example Response**:
```json
{
  "success": true,
  "tenant_id": "riyadh_municipality",
  "asset_type_filter": "road",
  "infrastructure_analysis": [
    {
      "asset_type": "road",
      "total_assets": 450,
      "avg_utilization": 75.5,
      "underutilized_count": 45,
      "overutilized_count": 30,
      "optimal_count": 375,
      "avg_condition_score": 85.2,
      "maintenance_required_count": 25,
      "recommendations": {
        "underutilized": [
          "Review traffic patterns",
          "Consider repurposing"
        ],
        "overutilized": [
          "Prioritize maintenance",
          "Consider capacity expansion"
        ]
      }
    }
  ]
}
```

---

### 3. Detect Service Gaps

**Endpoint**: `GET /api/v1/analytics/service-gaps`

**Query Parameters**:
- `tenant_id` (required): Tenant identifier
- `lookback_days` (optional): Days to look back (default: 30)
- `severity` (optional): Filter by severity (critical, high, medium, low)

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/service-gaps?tenant_id=riyadh_municipality&lookback_days=30&severity=high"
```

**Example Response**:
```json
{
  "success": true,
  "tenant_id": "riyadh_municipality",
  "lookback_days": 30,
  "severity_filter": "high",
  "gaps_count": 2,
  "service_gaps": [
    {
      "gap_type": "sla_breach",
      "gap_category": "maintenance",
      "severity": "high",
      "affected_count": 25,
      "avg_delay_hours": 12.5,
      "gap_description": "High SLA breach rate in maintenance category",
      "recommendations": {
        "immediate": [
          "Review SLA targets",
          "Allocate additional resources"
        ]
      }
    }
  ]
}
```

---

### 4. Get Operational Insights

**Endpoint**: `GET /api/v1/analytics/operational-insights`

**Query Parameters**:
- `tenant_id` (required): Tenant identifier
- `start_date` (optional): Start date (YYYY-MM-DD)
- `end_date` (optional): End date (YYYY-MM-DD)

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/operational-insights?tenant_id=riyadh_municipality"
```

**Example Response**:
```json
{
  "success": true,
  "tenant_id": "riyadh_municipality",
  "period": {
    "start_date": "2025-01-25",
    "end_date": "2025-02-24"
  },
  "insights_count": 2,
  "operational_insights": [
    {
      "insight_category": "workflow_efficiency",
      "insight_type": "trend",
      "metric_name": "average_resolution_time",
      "metric_value": 125.5,
      "trend": "improving",
      "change_percentage": -15.3,
      "insight_text": "Resolution time improved by 15.3%",
      "recommendations": {
        "continue": ["Maintain current practices"]
      }
    }
  ]
}
```

---

### 5. Get Dashboard Overview

**Endpoint**: `GET /api/v1/analytics/dashboard-overview`

**Description**: Get comprehensive dashboard overview in single API call

**Query Parameters**:
- `tenant_id` (required): Tenant identifier

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/dashboard-overview?tenant_id=riyadh_municipality"
```

**Example Response**:
```json
{
  "success": true,
  "tenant_id": "riyadh_municipality",
  "period": {
    "start_date": "2025-01-25",
    "end_date": "2025-02-24"
  },
  "dashboard": {
    "city_performance": {
      "performance_score": 85.5,
      "infrastructure_health": 90.0,
      "operational_efficiency": 82.5,
      "service_quality": 88.0,
      "environmental_compliance": 75.0,
      "citizen_satisfaction": 92.0
    },
    "critical_gaps": [
      {
        "gap_type": "sla_breach",
        "severity": "high",
        "affected_count": 25
      }
    ],
    "infrastructure_summary": {
      "total_asset_types": 6,
      "avg_utilization": 72.5,
      "total_maintenance_required": 75
    },
    "key_insights": [
      {
        "metric_name": "resolution_time",
        "trend": "improving",
        "change_percentage": -15.3
      }
    ],
    "yesterday_summary": {
      "aggregation_date": "2025-02-23",
      "total_events": 1250,
      "total_operations": 145,
      "sla_compliance_rate": 88.3
    }
  }
}
```

---

### 6. Get Daily Summary

**Endpoint**: `GET /api/v1/analytics/daily-summary/{date}`

**Path Parameters**:
- `date`: Date in YYYY-MM-DD format

**Query Parameters**:
- `tenant_id` (required): Tenant identifier

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/daily-summary/2025-02-23?tenant_id=riyadh_municipality"
```

---

### 7. Get Monthly Summary

**Endpoint**: `GET /api/v1/analytics/monthly-summary/{year}/{month}`

**Path Parameters**:
- `year`: Year (e.g., 2025)
- `month`: Month (1-12)

**Query Parameters**:
- `tenant_id` (required): Tenant identifier

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/monthly-summary/2025/2?tenant_id=riyadh_municipality"
```

---

### 8. Get Yearly Trends

**Endpoint**: `GET /api/v1/analytics/yearly-trends/{year}`

**Path Parameters**:
- `year`: Year (e.g., 2025)

**Query Parameters**:
- `tenant_id` (required): Tenant identifier

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/yearly-trends/2025?tenant_id=riyadh_municipality"
```

---

### 9. Get Environmental Compliance

**Endpoint**: `GET /api/v1/analytics/environmental-compliance`

**Query Parameters**:
- `tenant_id` (required): Tenant identifier
- `start_date` (optional): Start date (YYYY-MM-DD)
- `end_date` (optional): End date (YYYY-MM-DD)
- `measurement_category` (optional): Filter by category

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/environmental-compliance?tenant_id=riyadh_municipality&measurement_category=pollution"
```

---

### 10. Get SLA Compliance

**Endpoint**: `GET /api/v1/analytics/sla-compliance`

**Query Parameters**:
- `tenant_id` (required): Tenant identifier
- `start_date` (optional): Start date (YYYY-MM-DD)
- `end_date` (optional): End date (YYYY-MM-DD)
- `operation_category` (optional): Filter by operation category

**Example Request**:
```bash
curl -X GET "http://localhost:8002/api/v1/analytics/sla-compliance?tenant_id=riyadh_municipality&operation_category=maintenance"
```

---

## Dashboard Integration

### Executive Dashboard Mock-up

```html
<!DOCTYPE html>
<html>
<head>
    <title>City Performance Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .dashboard { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
        .widget { background: #f5f5f5; padding: 20px; border-radius: 8px; }
        .score { font-size: 48px; font-weight: bold; color: #2196F3; }
        .metric { margin: 10px 0; }
        .label { color: #666; }
        .value { font-weight: bold; font-size: 20px; }
    </style>
</head>
<body>
    <h1>🏙️ Riyadh Municipality - City Performance Dashboard</h1>
    
    <div class="dashboard">
        <!-- Overall Performance -->
        <div class="widget">
            <h3>Overall Performance</h3>
            <div class="score" id="performanceScore">85.5</div>
            <p>City Performance Score</p>
        </div>
        
        <!-- Infrastructure Health -->
        <div class="widget">
            <h3>🏗️ Infrastructure Health</h3>
            <div class="metric">
                <span class="label">Condition:</span>
                <span class="value" id="infraHealth">90.0%</span>
            </div>
            <div class="metric">
                <span class="label">Utilization:</span>
                <span class="value" id="infraUtil">75.5%</span>
            </div>
        </div>
        
        <!-- Operational Efficiency -->
        <div class="widget">
            <h3>📋 Operations</h3>
            <div class="metric">
                <span class="label">SLA Compliance:</span>
                <span class="value" id="slaCompliance">82.5%</span>
            </div>
            <div class="metric">
                <span class="label">Avg Resolution:</span>
                <span class="value" id="avgResolution">125.5 min</span>
            </div>
        </div>
        
        <!-- Service Gaps -->
        <div class="widget">
            <h3>⚠️ Service Gaps</h3>
            <div id="serviceGaps">Loading...</div>
        </div>
        
        <!-- Environmental Compliance -->
        <div class="widget">
            <h3>🌍 Environment</h3>
            <div class="metric">
                <span class="label">Compliance:</span>
                <span class="value" id="envCompliance">75.0%</span>
            </div>
            <div class="metric">
                <span class="label">Air Quality:</span>
                <span class="value" id="airQuality">Good</span>
            </div>
        </div>
        
        <!-- Citizen Satisfaction -->
        <div class="widget">
            <h3>⭐ Satisfaction</h3>
            <div class="metric">
                <span class="label">Citizen Rating:</span>
                <span class="value" id="satisfaction">4.6/5.0</span>
            </div>
        </div>
    </div>
    
    <script>
        // Fetch dashboard data
        async function loadDashboard() {
            const response = await fetch(
                '/api/v1/analytics/dashboard-overview?tenant_id=riyadh_municipality'
            );
            const data = await response.json();
            
            if (data.success) {
                const perf = data.dashboard.city_performance;
                
                // Update UI
                document.getElementById('performanceScore').textContent = perf.performance_score.toFixed(1);
                document.getElementById('infraHealth').textContent = perf.infrastructure_health.toFixed(1) + '%';
                document.getElementById('slaCompliance').textContent = perf.operational_efficiency.toFixed(1) + '%';
                document.getElementById('envCompliance').textContent = perf.environmental_compliance.toFixed(1) + '%';
                document.getElementById('satisfaction').textContent = (perf.citizen_satisfaction / 20).toFixed(1) + '/5.0';
                
                // Service gaps
                const gaps = data.dashboard.critical_gaps;
                const gapsHtml = gaps.map(g => 
                    `<div>${g.gap_type}: ${g.affected_count} (${g.severity})</div>`
                ).join('');
                document.getElementById('serviceGaps').innerHTML = gapsHtml || 'No critical gaps';
            }
        }
        
        // Load on page load
        loadDashboard();
        
        // Refresh every 5 minutes
        setInterval(loadDashboard, 300000);
    </script>
</body>
</html>
```

---

## SQL Query Examples

### Query 1: Top 10 Most Frequent Events

```sql
SELECT 
    event_type,
    COUNT(*) as event_count,
    AVG(CASE WHEN severity_level = 'critical' THEN 1 ELSE 0 END) * 100 as critical_rate
FROM data_lake_events
WHERE tenant_id = 'riyadh_municipality'
  AND event_timestamp >= NOW() - INTERVAL '30 days'
GROUP BY event_type
ORDER BY event_count DESC
LIMIT 10;
```

### Query 2: Infrastructure Health by Category

```sql
SELECT 
    asset_category,
    COUNT(*) as total_assets,
    AVG(condition_score) as avg_condition,
    COUNT(*) FILTER (WHERE health_status = 'critical') as critical_count,
    COUNT(*) FILTER (WHERE health_status = 'poor') as poor_count,
    COUNT(*) FILTER (WHERE next_maintenance_date < NOW() + INTERVAL '30 days') as maintenance_due_soon
FROM data_lake_infrastructure
WHERE tenant_id = 'riyadh_municipality'
  AND state = 'active'
  AND snapshot_timestamp >= NOW() - INTERVAL '7 days'
GROUP BY asset_category
ORDER BY avg_condition ASC;
```

### Query 3: SLA Breach Analysis

```sql
SELECT 
    operation_category,
    priority,
    COUNT(*) as total_operations,
    COUNT(*) FILTER (WHERE sla_breached = true) as breached,
    ROUND(100.0 * COUNT(*) FILTER (WHERE sla_breached = true) / COUNT(*), 2) as breach_rate,
    AVG(duration_minutes) FILTER (WHERE status = 'completed') as avg_duration,
    AVG(sla_target_hours) as avg_sla_target
FROM data_lake_operations
WHERE tenant_id = 'riyadh_municipality'
  AND created_at_timestamp >= NOW() - INTERVAL '30 days'
GROUP BY operation_category, priority
ORDER BY breach_rate DESC;
```

### Query 4: Environmental Compliance by Location

```sql
SELECT 
    location_name,
    measurement_category,
    COUNT(*) as total_readings,
    COUNT(*) FILTER (WHERE compliance_status = 'compliant') as compliant_readings,
    ROUND(100.0 * COUNT(*) FILTER (WHERE compliance_status = 'compliant') / COUNT(*), 2) as compliance_rate,
    COUNT(*) FILTER (WHERE alert_level IN ('danger', 'critical')) as critical_alerts
FROM data_lake_environment
WHERE tenant_id = 'riyadh_municipality'
  AND measured_at >= NOW() - INTERVAL '7 days'
GROUP BY location_name, measurement_category
ORDER BY compliance_rate ASC
LIMIT 20;
```

### Query 5: Daily Event Trends

```sql
WITH daily_events AS (
    SELECT 
        DATE_TRUNC('day', event_timestamp) as event_day,
        event_category,
        COUNT(*) as event_count
    FROM data_lake_events
    WHERE tenant_id = 'riyadh_municipality'
      AND event_timestamp >= NOW() - INTERVAL '30 days'
    GROUP BY event_day, event_category
)
SELECT 
    event_day,
    SUM(event_count) as total_events,
    SUM(CASE WHEN event_category = 'incident' THEN event_count ELSE 0 END) as incidents,
    SUM(CASE WHEN event_category = 'workflow' THEN event_count ELSE 0 END) as workflows,
    SUM(CASE WHEN event_category = 'infrastructure' THEN event_count ELSE 0 END) as infrastructure_events
FROM daily_events
GROUP BY event_day
ORDER BY event_day DESC;
```

---

## Use Cases

### Use Case 1: City Manager Morning Briefing

**Scenario**: City manager logs in every morning to review city status

**API Calls**:
```bash
# 1. Get dashboard overview
curl -X GET "http://localhost:8002/api/v1/analytics/dashboard-overview?tenant_id=riyadh_municipality"

# 2. Get yesterday's summary
curl -X GET "http://localhost:8002/api/v1/analytics/daily-summary/2025-02-23?tenant_id=riyadh_municipality"

# 3. Check critical service gaps
curl -X GET "http://localhost:8002/api/v1/analytics/service-gaps?tenant_id=riyadh_municipality&severity=critical"
```

**Expected Output**:
- Overall city performance score: 85.5/100
- Infrastructure health: 90.0%
- 3 critical service gaps identified
- Yesterday: 1,250 events, 145 operations, 88.3% SLA compliance

---

### Use Case 2: Infrastructure Optimization Campaign

**Scenario**: Infrastructure department wants to optimize asset utilization

**API Calls**:
```bash
# 1. Analyze all infrastructure usage
curl -X GET "http://localhost:8002/api/v1/analytics/infrastructure-usage?tenant_id=riyadh_municipality"

# 2. Get infrastructure health details
curl -X GET "http://localhost:8002/api/v1/analytics/infrastructure-health?tenant_id=riyadh_municipality"

# 3. Check maintenance forecast
curl -X GET "http://localhost:8002/api/v1/analytics/infrastructure-maintenance?tenant_id=riyadh_municipality&days_ahead=90"
```

**Actions**:
- Identified 45 underutilized roads (< 50% capacity)
- Prioritized maintenance for 30 overutilized roads (> 90% capacity)
- Scheduled maintenance for 75 assets requiring attention in next 90 days

---

### Use Case 3: Environmental Monitoring

**Scenario**: Environmental department monitors air quality compliance

**API Calls**:
```bash
# 1. Get environmental compliance status
curl -X GET "http://localhost:8002/api/v1/analytics/environmental-compliance?tenant_id=riyadh_municipality&measurement_category=pollution"

# 2. Get PM2.5 trends (last 30 days)
curl -X GET "http://localhost:8002/api/v1/analytics/environmental-trends?tenant_id=riyadh_municipality&measurement_name=pm2.5&days=30&aggregation=daily"
```

**Findings**:
- 92% compliance rate for air quality measurements
- 3 locations with recurring threshold violations
- PM2.5 levels trending downward (-12% over 30 days)

---

### Use Case 4: Monthly Performance Report

**Scenario**: Generate monthly report for city council

**API Calls**:
```bash
# 1. Get monthly summary
curl -X GET "http://localhost:8002/api/v1/analytics/monthly-summary/2025/2?tenant_id=riyadh_municipality"

# 2. Get city performance for the month
curl -X GET "http://localhost:8002/api/v1/analytics/city-performance?tenant_id=riyadh_municipality&start_date=2025-02-01&end_date=2025-02-28"

# 3. Get operational insights
curl -X GET "http://localhost:8002/api/v1/analytics/operational-insights?tenant_id=riyadh_municipality&start_date=2025-02-01&end_date=2025-02-28"

# 4. Export comprehensive report
curl -X GET "http://localhost:8002/api/v1/analytics/export-report?tenant_id=riyadh_municipality&start_date=2025-02-01&end_date=2025-02-28&report_type=comprehensive"
```

**Report Contents**:
- Overall performance: 85.5/100 (↑ 2.3% from January)
- Total operations: 4,250 (↑ 8.5%)
- SLA compliance: 82.5% (↓ 1.2%)
- Infrastructure health: 90.0% (stable)
- Environmental compliance: 75.0% (↑ 5.0%)
- Key insight: Resolution time improved 15.3%

---

## Testing Guide

### Setup Test Environment

```bash
# 1. Install dependencies
pip install pytest pytest-asyncio httpx

# 2. Set environment variables
export DATABASE_URL="postgresql://user:pass@localhost:5432/digital_employees"
export JWT_SECRET="test_secret_key"

# 3. Initialize database schema
psql -U user -d digital_employees -f schema_data_lake.sql
```

### Unit Tests

```python
# tests/test_data_lake_engine.py

import pytest
from data_lake_engine import DataLakeEngine
from datetime import datetime

@pytest.mark.asyncio
async def test_ingest_event_data(db_pool):
    """Test event data ingestion"""
    engine = DataLakeEngine(db_pool)
    
    record_id = await engine.ingest_event_data(
        tenant_id="test_tenant",
        event_id="evt_test_001",
        event_type="test_event",
        event_category="system",
        severity_level="info",
        source_engine="test_engine",
        data_payload={"test": "data"}
    )
    
    assert record_id is not None
    assert record_id > 0

@pytest.mark.asyncio
async def test_calculate_city_performance(db_pool):
    """Test city performance calculation"""
    engine = DataLakeEngine(db_pool)
    
    performance = await engine.calculate_city_performance(
        tenant_id="test_tenant",
        start_date=datetime(2025, 1, 1),
        end_date=datetime(2025, 1, 31)
    )
    
    assert 'performance_score' in performance
    assert 0 <= performance['performance_score'] <= 100
    assert 'infrastructure_health' in performance
    assert 'operational_efficiency' in performance
```

### API Tests

```python
# tests/test_analytics_api.py

import pytest
from httpx import AsyncClient
from main import app

@pytest.mark.asyncio
async def test_get_city_performance():
    """Test city performance endpoint"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/analytics/city-performance",
            params={"tenant_id": "test_tenant"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data['success'] is True
    assert 'performance' in data
    assert 'performance_score' in data['performance']

@pytest.mark.asyncio
async def test_get_service_gaps():
    """Test service gaps endpoint"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/analytics/service-gaps",
            params={
                "tenant_id": "test_tenant",
                "lookback_days": 30
            }
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data['success'] is True
    assert 'service_gaps' in data
```

### Integration Tests

```python
# tests/test_data_lake_integration.py

import pytest
from data_lake_engine import DataLakeEngine
from event_bus import get_event_bus

@pytest.mark.asyncio
async def test_event_bus_integration(db_pool):
    """Test event bus integration"""
    engine = DataLakeEngine(db_pool)
    event_bus = get_event_bus()
    
    # Integrate
    engine.integrate_with_event_bus(event_bus)
    
    # Publish event
    await event_bus.publish(
        event_type="test_event",
        event_data={
            "tenant_id": "test_tenant",
            "event_id": "evt_integration_001",
            "test": "data"
        }
    )
    
    # Wait for ingestion
    await asyncio.sleep(1)
    
    # Verify ingestion
    async with db_pool.acquire() as conn:
        count = await conn.fetchval(
            "SELECT COUNT(*) FROM data_lake_events WHERE event_id = $1",
            "evt_integration_001"
        )
    
    assert count == 1
```

### Load Tests

```bash
# Run load test with 100 concurrent users
locust -f tests/load_test.py --host=http://localhost:8002 --users=100 --spawn-rate=10
```

```python
# tests/load_test.py

from locust import HttpUser, task, between

class AnalyticsUser(HttpUser):
    wait_time = between(1, 3)
    
    @task(3)
    def get_city_performance(self):
        """Get city performance (high frequency)"""
        self.client.get(
            "/api/v1/analytics/city-performance",
            params={"tenant_id": "riyadh_municipality"}
        )
    
    @task(2)
    def get_service_gaps(self):
        """Get service gaps (medium frequency)"""
        self.client.get(
            "/api/v1/analytics/service-gaps",
            params={"tenant_id": "riyadh_municipality"}
        )
    
    @task(1)
    def get_dashboard_overview(self):
        """Get dashboard overview (low frequency)"""
        self.client.get(
            "/api/v1/analytics/dashboard-overview",
            params={"tenant_id": "riyadh_municipality"}
        )
```

---

## Deployment

### Production Deployment Checklist

- [ ] Database schema deployed (schema_data_lake.sql)
- [ ] Indexes created on all tables
- [ ] Sample data inserted for testing
- [ ] Connection pool configured (min: 10, max: 50)
- [ ] Background workers enabled
- [ ] Event bus integration activated
- [ ] Monitoring integration enabled
- [ ] API rate limiting configured
- [ ] SSL certificates installed
- [ ] Backup strategy implemented
- [ ] Log rotation configured
- [ ] Performance monitoring enabled

### Docker Deployment

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgis/postgis:14-3.3
    environment:
      POSTGRES_DB: digital_employees
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./schema_data_lake.sql:/docker-entrypoint-initdb.d/schema_data_lake.sql
    ports:
      - "5432:5432"
  
  api:
    build: .
    environment:
      DATABASE_URL: postgresql://admin:${DB_PASSWORD}@postgres:5432/digital_employees
      JWT_SECRET: ${JWT_SECRET}
    ports:
      - "8002:8002"
    depends_on:
      - postgres

volumes:
  postgres_data:
```

### Scaling Recommendations

**Database**:
- Partition `data_lake_events` by month (time-series data)
- Partition `data_lake_metrics` by tenant_id and month
- Use read replicas for analytics queries
- Enable query result caching for expensive analytics

**Application**:
- Deploy multiple API instances behind load balancer
- Use Redis for distributed caching
- Implement request queuing for batch operations
- Enable horizontal pod autoscaling (Kubernetes)

**Monitoring**:
- Track query execution times
- Monitor database connection pool usage
- Alert on SLA compliance drops
- Track API endpoint response times

---

## Conclusion

The **Data Lake and Advanced Analytics Engine** is the final component (17/17) of the Digital Employees Platform, providing:

✅ **Centralized Data Collection** from all 16 system components  
✅ **Advanced Analytics** for city performance, infrastructure, operations  
✅ **Historical Aggregations** for strategic decision-making  
✅ **Real-time Insights** via REST API and dashboards  
✅ **Comprehensive Integration** with Event Bus, Digital Twin, Workflow, Monitoring engines  

**Key Metrics**:
- 5 Data Lake Tables (events, metrics, infrastructure, operations, environment)
- 6 Analytics Functions (city performance, service gaps, infrastructure usage, operational insights, aggregations)
- 4 Analytical Views (daily, monthly, infrastructure health, service quality)
- 22 REST API Endpoints
- 44 Database Indexes for high-performance queries
- Real-time event ingestion via Event Bus
- Background workers for automated aggregation

**Next Steps**:
1. Deploy to production environment
2. Configure monitoring and alerting
3. Train city staff on analytics dashboard
4. Implement custom analytics based on specific city needs
5. Integrate with external BI tools (Tableau, Power BI)

---

**Documentation Version**: 1.0.0  
**Component**: Data Lake and Advanced Analytics Engine (17/17)  
**Author**: Digital Employees Platform Team  
**Last Updated**: 2025-02-24
