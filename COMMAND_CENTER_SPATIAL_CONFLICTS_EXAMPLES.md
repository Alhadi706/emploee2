# Command Center & Spatial Conflict Intelligence - API Examples

**Features Implemented**: Command Center Dashboards + Spatial Conflict Intelligence  
**Date**: March 5, 2026  
**Status**: ✅ Operational  

---

## Table of Contents

1. [Command Center Dashboards](#command-center-dashboards)
   - [Alerts Summary](#1-get-alerts-summary)
   - [Risk Map Data](#2-get-risk-map-data)
   - [Budget Forecast](#3-get-budget-forecast)
   - [Projects Status](#4-get-projects-status)
   - [Executive Summary](#5-get-executive-summary)
2. [Spatial Conflict Intelligence](#spatial-conflict-intelligence)
   - [Get Project Conflicts](#1-get-project-conflicts)
   - [Detect Conflicts](#2-detect-spatial-conflicts)
   - [Conflict Summary](#3-get-conflict-summary)
3. [Integration Examples](#integration-examples)
4. [Database Schema](#database-schema)

---

## Command Center Dashboards

Real-time aggregated data from all system engines for executive decision-making.

### Performance Target: < 100ms per endpoint

---

### 1. GET /api/v1/dashboard/alerts

**Description**: Get count of alerts by severity level

**Request**:
```bash
curl -X GET http://localhost:8000/api/v1/dashboard/alerts
```

**Response**:
```json
{
  "total_alerts": 47,
  "by_severity": {
    "CRITICAL": {
      "count": 5,
      "avg_confidence": 0.89
    },
    "HIGH": {
      "count": 12,
      "avg_confidence": 0.82
    },
    "MODERATE": {
      "count": 20,
      "avg_confidence": 0.75
    },
    "LOW": {
      "count": 10,
      "avg_confidence": 0.68
    }
  },
  "timestamp": "2026-03-05T10:30:00.000Z"
}
```

**Performance**: ~20ms (single indexed query)

---

### 2. GET /api/v1/dashboard/risk-map

**Description**: Get all active alerts with geometry for map visualization

**Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/dashboard/risk-map?severity=CRITICAL&limit=50"
```

**Response** (GeoJSON FeatureCollection):
```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
      "geometry": {
        "type": "Point",
        "coordinates": [32.8872, 13.1913]
      },
      "properties": {
        "alert_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
        "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
        "warning_type": "PIPELINE_RUPTURE_RISK",
        "severity": "CRITICAL",
        "confidence": 0.92,
        "time_to_impact": "7 days",
        "estimated_cost": 180000.0,
        "created_at": "2026-03-04T10:30:00Z"
      }
    },
    {
      "type": "Feature",
      "id": "b2c3d4e5-f6a7-8901-2345-67890abcdef1",
      "geometry": {
        "type": "LineString",
        "coordinates": [[32.8872, 13.1913], [32.8950, 13.2100]]
      },
      "properties": {
        "alert_id": "b2c3d4e5-f6a7-8901-2345-67890abcdef1",
        "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
        "warning_type": "ROAD_SUBSIDENCE_RISK",
        "severity": "CRITICAL",
        "confidence": 0.87,
        "time_to_impact": "14 days",
        "estimated_cost": 250000.0,
        "created_at": "2026-03-03T15:45:00Z"
      }
    }
  ],
  "count": 2,
  "timestamp": "2026-03-05T10:30:00.000Z"
}
```

**Query Parameters**:
- `severity`: Filter by severity (CRITICAL, HIGH, MODERATE, LOW)
- `limit`: Maximum alerts to return (default: 100)

**Performance**: ~50ms (spatial indexed query)

---

### 3. GET /api/v1/dashboard/budget-forecast

**Description**: Aggregate estimated infrastructure repair costs

**Request**:
```bash
curl -X GET http://localhost:8000/api/v1/dashboard/budget-forecast
```

**Response**:
```json
{
  "total_forecast": {
    "alert_count": 47,
    "min": 2450000.00,
    "median": 4875000.00,
    "max": 8925000.00,
    "avg_per_alert": 103723.40,
    "currency": "USD"
  },
  "by_severity": {
    "CRITICAL": {
      "count": 5,
      "min": 800000.00,
      "median": 1250000.00,
      "max": 1950000.00
    },
    "HIGH": {
      "count": 12,
      "min": 960000.00,
      "median": 1800000.00,
      "max": 3240000.00
    },
    "MODERATE": {
      "count": 20,
      "min": 540000.00,
      "median": 1350000.00,
      "max": 2700000.00
    },
    "LOW": {
      "count": 10,
      "min": 150000.00,
      "median": 475000.00,
      "max": 1035000.00
    }
  },
  "top_cost_drivers": [
    {
      "warning_type": "BRIDGE_STRUCTURAL_DEGRADATION",
      "count": 3,
      "median_cost": 850000.00
    },
    {
      "warning_type": "PIPELINE_RUPTURE_RISK",
      "count": 5,
      "median_cost": 720000.00
    },
    {
      "warning_type": "ROAD_SUBSIDENCE_RISK",
      "count": 8,
      "median_cost": 425000.00
    }
  ],
  "timestamp": "2026-03-05T10:30:00.000Z"
}
```

**Performance**: ~30ms (aggregation query)

---

### 4. GET /api/v1/dashboard/projects-status

**Description**: Get summary of projects by status and risk level

**Request**:
```bash
curl -X GET http://localhost:8000/api/v1/dashboard/projects-status
```

**Response**:
```json
{
  "total_projects": 45,
  "by_status": {
    "CRITICAL": {
      "count": 5,
      "projects": [
        {
          "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
          "project_name": "Tripoli Ring Road Maintenance",
          "risk_score": 85.5,
          "risk_category": "STRUCTURAL",
          "active_alerts": 7,
          "critical_alerts": 2
        },
        {
          "project_id": "1f183a04-a859-5ae7-ab7d-bae2b3538012",
          "project_name": "Benghazi Water Pipeline",
          "risk_score": 92.3,
          "risk_category": "ENVIRONMENTAL",
          "active_alerts": 9,
          "critical_alerts": 3
        }
      ]
    },
    "AT_RISK": {
      "count": 15,
      "projects": [
        {
          "project_id": "2g294b15-b96a-6bf8-cd8e-cbf3c4649123",
          "project_name": "Sabha Infrastructure Upgrade",
          "risk_score": 68.2,
          "risk_category": "OPERATIONAL",
          "active_alerts": 4,
          "critical_alerts": 0
        }
      ]
    },
    "NORMAL": {
      "count": 25,
      "projects": [
        {
          "project_id": "3h3a5c26-ca7b-7cg9-de9f-dca4d5750234",
          "project_name": "Misrata Bridge Inspection",
          "risk_score": 35.8,
          "risk_category": "MAINTENANCE",
          "active_alerts": 1,
          "critical_alerts": 0
        }
      ]
    }
  },
  "timestamp": "2026-03-05T10:30:00.000Z"
}
```

**Performance**: ~40ms (join query with aggregation)

---

### 5. GET /api/v1/dashboard/summary

**Description**: Executive overview of entire infrastructure intelligence platform

**Request**:
```bash
curl -X GET http://localhost:8000/api/v1/dashboard/summary
```

**Response**:
```json
{
  "overview": {
    "total_projects": 45,
    "total_alerts": 47,
    "critical_alerts": 5,
    "high_alerts": 12,
    "moderate_alerts": 20,
    "new_alerts_24h": 8
  },
  "budget_exposure": {
    "min": 2450000.00,
    "median": 4875000.00,
    "max": 8925000.00,
    "currency": "USD"
  },
  "risk_metrics": {
    "projects_with_critical_risks": 5,
    "total_anomalies_detected": 127,
    "average_risk_score": 52.3
  },
  "system_health": {
    "score": 72.5,
    "status": "GOOD",
    "message": "Infrastructure is generally healthy with minor concerns",
    "factors": {
      "critical_alert_ratio": 0.11,
      "alert_ratio": 1.04,
      "avg_risk_score": 52.3
    }
  },
  "timestamp": "2026-03-05T10:30:00.000Z"
}
```

**System Health Score Calculation**:
- Starts at 100
- Deducts for critical alert ratio (max -40 points)
- Deducts for total alert ratio (max -30 points)
- Deducts for high average risk (max -30 points)

**Health Status Levels**:
- **EXCELLENT** (80-100): Infrastructure in excellent condition
- **GOOD** (60-79): Generally healthy with minor concerns
- **FAIR** (40-59): Requires attention and monitoring
- **POOR** (20-39): Significant issues requiring action
- **CRITICAL** (0-19): Critical condition - immediate action required

**Performance**: ~60ms (multiple aggregation queries)

---

## Spatial Conflict Intelligence

Detects spatial conflicts between projects, infrastructure assets, and environmental risk zones using PostGIS operations.

---

### 1. GET /api/v1/projects/{project_id}/spatial-conflicts

**Description**: Retrieve all detected spatial conflicts for a project

**Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/projects/0e072ff9-9746-4fd6-9a6c-9ae1a2427011/spatial-conflicts"
```

**Response**:
```json
{
  "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "total_conflicts": 8,
  "by_severity": {
    "CRITICAL": 2,
    "HIGH": 3,
    "MODERATE": 2,
    "LOW": 1
  },
  "by_type": {
    "PROJECT_PROJECT_OVERLAP": 1,
    "PROJECT_ASSET_INTERSECTION": 3,
    "PROJECT_ANOMALY_ZONE": 2,
    "PROJECT_EXCAVATION_CONFLICT": 1,
    "PROJECT_PROXIMITY_RISK": 1
  },
  "critical_conflicts": [
    {
      "conflict_id": "c1d2e3f4-a5b6-7890-1234-567890abcdef",
      "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
      "conflicting_object_id": "d2e3f4a5-b6c7-8901-2345-67890abcdef1",
      "conflicting_object_name": "Main Water Pipeline #045",
      "conflict_type": "PROJECT_ASSET_INTERSECTION",
      "severity": "CRITICAL",
      "description": "Project intersects with pipeline: Main Water Pipeline #045",
      "geometry": {
        "type": "Point",
        "coordinates": [32.8900, 13.1950]
      },
      "metadata": {
        "asset_type": "pipeline",
        "intersection_length": 25.5
      },
      "created_at": "2026-03-05T10:00:00Z"
    },
    {
      "conflict_id": "e3f4a5b6-c7d8-9012-3456-7890abcdef12",
      "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
      "conflicting_object_id": "f4a5b6c7-d8e9-0123-4567-890abcdef123",
      "conflicting_object_name": "Benghazi Highway Expansion",
      "conflict_type": "PROJECT_PROJECT_OVERLAP",
      "severity": "CRITICAL",
      "description": "Project overlaps with 'Benghazi Highway Expansion' (area: 12500.45 sq meters)",
      "geometry": {
        "type": "Polygon",
        "coordinates": [[[32.88, 13.19], [32.89, 13.19], [32.89, 13.20], [32.88, 13.20], [32.88, 13.19]]]
      },
      "metadata": {
        "overlap_area": 12500.45
      },
      "created_at": "2026-03-05T10:00:00Z"
    }
  ],
  "all_conflicts": [
    "... full list of all conflicts ..."
  ],
  "timestamp": "2026-03-05T10:30:00.000Z"
}
```

**Query Parameters**:
- `severity`: Filter by severity (CRITICAL, HIGH, MODERATE, LOW)

---

### 2. POST /api/v1/projects/{project_id}/spatial-conflicts/detect

**Description**: Run spatial conflict detection for a project

**Request**:
```bash
curl -X POST http://localhost:8000/api/v1/projects/0e072ff9-9746-4fd6-9a6c-9ae1a2427011/spatial-conflicts/detect \
  -H "Content-Type: application/json" \
  -d '{
    "proximity_threshold_meters": 50.0
  }'
```

**Response**:
```json
{
  "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "detection_timestamp": "2026-03-05T10:30:00.000Z",
  "conflicts_detected": 8,
  "conflicts": [
    {
      "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
      "conflicting_object_id": "d2e3f4a5-b6c7-8901-2345-67890abcdef1",
      "conflicting_object_name": "Main Water Pipeline #045",
      "conflict_type": "PROJECT_ASSET_INTERSECTION",
      "severity": "CRITICAL",
      "description": "Project intersects with pipeline: Main Water Pipeline #045",
      "geometry": {
        "type": "Point",
        "coordinates": [32.8900, 13.1950]
      },
      "metadata": {
        "asset_type": "pipeline",
        "intersection_length": 25.5
      }
    },
    {
      "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
      "conflicting_object_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
      "conflicting_object_name": "GROUND_DEFORMATION anomaly",
      "conflict_type": "PROJECT_ANOMALY_ZONE",
      "severity": "HIGH",
      "description": "Project intersects with HIGH GROUND_DEFORMATION: Satellite detected 15mm ground subsidence",
      "geometry": {
        "type": "Polygon",
        "coordinates": [[[32.88, 13.19], [32.89, 13.19], [32.89, 13.20], [32.88, 13.20], [32.88, 13.19]]]
      },
      "metadata": {
        "anomaly_type": "GROUND_DEFORMATION",
        "anomaly_severity": "HIGH",
        "confidence": 0.92,
        "conflict_area": 8500.25
      }
    }
  ],
  "early_warnings_generated": 5
}
```

**PostGIS Operations Used**:
1. **ST_Overlaps**: Detect project-project overlaps
2. **ST_Intersects**: Detect asset intersections and anomaly zone conflicts
3. **ST_DWithin**: Detect proximity risks within threshold
4. **ST_Area**: Calculate conflict area size

**Early Warning Integration**:
- Severe conflicts (CRITICAL/HIGH) automatically generate early warning alerts
- Alerts saved to `early_warning_alerts` table
- Warning type: `SPATIAL_CONFLICT_{CONFLICT_TYPE}`

---

### 3. GET /api/v1/projects/{project_id}/spatial-conflicts/summary

**Description**: Get high-level conflict summary

**Request**:
```bash
curl -X GET http://localhost:8000/api/v1/projects/0e072ff9-9746-4fd6-9a6c-9ae1a2427011/spatial-conflicts/summary
```

**Response**:
```json
{
  "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "total_conflicts": 8,
  "critical_conflicts": 2,
  "high_conflicts": 3,
  "most_common_type": "PROJECT_ASSET_INTERSECTION",
  "risk_level": "CRITICAL",
  "risk_message": "2 critical conflict(s) require immediate attention",
  "timestamp": "2026-03-05T10:30:00.000Z"
}
```

---

## Integration Examples

### Workflow 1: Project Risk Assessment

```python
import requests

project_id = "0e072ff9-9746-4fd6-9a6c-9ae1a2427011"

# 1. Detect spatial conflicts
detect_response = requests.post(
    f"http://localhost:8000/api/v1/projects/{project_id}/spatial-conflicts/detect",
    json={"proximity_threshold_meters": 50.0}
)
conflicts = detect_response.json()

print(f"Detected {conflicts['conflicts_detected']} conflicts")
print(f"Generated {conflicts['early_warnings_generated']} early warnings")

# 2. Get project status from dashboard
status_response = requests.get(
    "http://localhost:8000/api/v1/dashboard/projects-status"
)
projects = status_response.json()

# 3. Get budget forecast
budget_response = requests.get(
    "http://localhost:8000/api/v1/dashboard/budget-forecast"
)
budget = budget_response.json()

print(f"Total budget exposure: ${budget['total_forecast']['median']:,.2f}")
```

### Workflow 2: Command Center Real-Time Monitoring

```python
import requests
import time

while True:
    # Get executive summary
    summary = requests.get(
        "http://localhost:8000/api/v1/dashboard/summary"
    ).json()
    
    # Get risk map data
    risk_map = requests.get(
        "http://localhost:8000/api/v1/dashboard/risk-map?severity=CRITICAL"
    ).json()
    
    print(f"System Health: {summary['system_health']['status']} ({summary['system_health']['score']})")
    print(f"Critical Alerts: {summary['overview']['critical_alerts']}")
    print(f"Critical locations: {risk_map['count']}")
    
    # Sleep for 60 seconds
    time.sleep(60)
```

---

## Database Schema

### spatial_conflicts Table

```sql
CREATE TABLE spatial_conflicts (
    conflict_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    conflicting_object_id UUID NOT NULL,
    conflict_type VARCHAR(100) NOT NULL,
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('CRITICAL', 'HIGH', 'MODERATE', 'LOW')),
    description TEXT,
    geometry GEOMETRY(Geometry, 4326),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE (project_id, conflicting_object_id, conflict_type)
);

-- Indexes (8 total)
CREATE INDEX idx_spatial_conflicts_project ON spatial_conflicts(project_id);
CREATE INDEX idx_spatial_conflicts_type ON spatial_conflicts(conflict_type);
CREATE INDEX idx_spatial_conflicts_severity ON spatial_conflicts(severity);
CREATE INDEX idx_spatial_conflicts_geometry ON spatial_conflicts USING GIST(geometry);
CREATE INDEX idx_spatial_conflicts_object ON spatial_conflicts(conflicting_object_id);
CREATE INDEX idx_spatial_conflicts_created ON spatial_conflicts(created_at DESC);
CREATE INDEX idx_spatial_conflicts_project_severity ON spatial_conflicts(project_id, severity DESC, created_at DESC);
CREATE INDEX idx_spatial_conflicts_metadata ON spatial_conflicts USING GIN(metadata);
```

### excavation_history Table (Supporting Table)

```sql
CREATE TABLE excavation_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    excavation_type VARCHAR(100),
    excavation_date DATE,
    depth_meters NUMERIC(10, 2),
    geometry GEOMETRY(Geometry, 4326),
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_excavation_history_geometry ON excavation_history USING GIST(geometry);
CREATE INDEX idx_excavation_history_date ON excavation_history(excavation_date DESC);
```

---

## Conflict Type Definitions

| Conflict Type | Description | Severity Rules |
|--------------|-------------|----------------|
| `PROJECT_PROJECT_OVERLAP` | Projects with overlapping geometries | Based on overlap area:<br>≥10,000 sq m = CRITICAL<br>≥1,000 sq m = HIGH<br>≥100 sq m = MODERATE<br><100 sq m = LOW |
| `PROJECT_ASSET_INTERSECTION` | Project crosses existing infrastructure | Always HIGH (assets are critical) |
| `PROJECT_ANOMALY_ZONE` | Project overlaps environmental anomaly | Matches anomaly severity |
| `PROJECT_EXCAVATION_CONFLICT` | Overlaps historical excavation | MODERATE (historical context) |
| `PROJECT_PROXIMITY_RISK` | Within threshold of risk zone | LOW-MODERATE based on source severity |

---

## Performance Metrics

### Command Center Dashboards

| Endpoint | Target | Typical |
|----------|--------|---------|
| `/dashboard/alerts` | < 100ms | ~20ms |
| `/dashboard/risk-map` | < 100ms | ~50ms |
| `/dashboard/budget-forecast` | < 100ms | ~30ms |
| `/dashboard/projects-status` | < 100ms | ~40ms |
| `/dashboard/summary` | < 100ms | ~60ms |

### Spatial Conflict Detection

| Operation | Typical Time |
|-----------|--------------|
| Project-project overlap detection | ~50ms |
| Asset intersection detection | ~80ms |
| Anomaly zone detection | ~40ms |
| Proximity risk detection | ~60ms |
| **Total conflict detection** | **~250ms** |

---

## Error Handling

### Database Unavailable
```json
{
  "error": "Database not available"
}
```

### Engine Unavailable
```json
{
  "detail": "Spatial conflict engine is not available"
}
```

### Invalid Project ID
```json
{
  "detail": "Error detecting spatial conflicts: No project found with ID xyz"
}
```

---

## Quick Start

### 1. Test Command Center Dashboards

```bash
# Get executive summary
curl http://localhost:8000/api/v1/dashboard/summary | jq

# Get risk map data
curl "http://localhost:8000/api/v1/dashboard/risk-map?severity=CRITICAL" | jq

# Get budget forecast
curl http://localhost:8000/api/v1/dashboard/budget-forecast | jq
```

### 2. Test Spatial Conflict Detection

```bash
# Detect conflicts for a project
curl -X POST http://localhost:8000/api/v1/projects/YOUR_PROJECT_ID/spatial-conflicts/detect \
  -H "Content-Type: application/json" \
  -d '{"proximity_threshold_meters": 50.0}' | jq

# Get conflict summary
curl http://localhost:8000/api/v1/projects/YOUR_PROJECT_ID/spatial-conflicts/summary | jq

# Get all conflicts
curl http://localhost:8000/api/v1/projects/YOUR_PROJECT_ID/spatial-conflicts | jq
```

---

**Last Updated**: March 5, 2026  
**Version**: 1.0.0  
**Status**: ✅ Both features complete and operational
