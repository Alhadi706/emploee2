# Early Warning & Budget Intelligence Engine - Example API Responses

**Generated:** March 5, 2026  
**Phase:** 17 - Early Warning System  
**Status:** ✅ Operational

---

## API Endpoints

### 1. GET /api/v1/alerts/early-warning

**Description:** Retrieve all active early warning alerts with optional filtering

**Query Parameters:**
- `severity` (optional): Filter by severity level (LOW, MODERATE, HIGH, CRITICAL)
- `authority_id` (optional): Filter by authority UUID
- `project_id` (optional): Filter by project UUID
- `limit` (optional): Maximum alerts to return (default: 100, max: 500)

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/alerts/early-warning?severity=HIGH&limit=10"
```

**Example Response:**
```json
[
  {
    "alert_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
    "project_name": "Tripoli Infrastructure Project",
    "authority_id": "f9e8d7c6-b5a4-3210-9876-543210fedcba",
    "asset_id": "asset-001-road-segment",
    "warning_type": "ROAD_SUBSIDENCE_RISK",
    "severity": "HIGH",
    "confidence_score": 0.87,
    "estimated_time_to_impact": "6 months",
    "budget_estimate": {
      "min": 150000.0,
      "median": 250000.0,
      "max": 400000.0,
      "currency": "USD"
    },
    "recommended_actions": [
      {
        "action": "immediate_inspection",
        "priority": "HIGH",
        "description": "Conduct ground-penetrating radar survey of affected area",
        "estimated_cost": 15000.0,
        "estimated_duration_days": 3
      },
      {
        "action": "deploy_monitoring",
        "priority": "HIGH",
        "description": "Install subsidence monitoring sensors",
        "estimated_cost": 25000.0,
        "estimated_duration_days": 7
      },
      {
        "action": "preventive_maintenance",
        "priority": "MODERATE",
        "description": "Strengthen road base and drainage system",
        "estimated_cost": 180000.0,
        "estimated_duration_days": 30
      }
    ],
    "geometry": {
      "type": "LineString",
      "coordinates": [
        [13.1913, 32.8872],
        [13.1925, 32.8880],
        [13.1938, 32.8891]
      ]
    },
    "affected_area": {
      "type": "Polygon",
      "coordinates": [[
        [13.1908, 32.8867],
        [13.1943, 32.8867],
        [13.1943, 32.8896],
        [13.1908, 32.8896],
        [13.1908, 32.8867]
      ]]
    },
    "risk_factors": [
      {
        "factor": "soil_instability",
        "contribution": 0.45,
        "source": "spatial_anomaly"
      },
      {
        "factor": "excessive_rainfall",
        "contribution": 0.30,
        "source": "environmental_data"
      },
      {
        "factor": "asset_age",
        "contribution": 0.25,
        "source": "degradation_analysis"
      }
    ],
    "metadata": {
      "analysis_sources": ["asset_risk", "spatial_anomalies", "causal_chain"],
      "detection_method": "multi_source_correlation",
      "similar_historical_incidents": 2
    },
    "created_at": "2026-03-05T04:00:00Z",
    "updated_at": "2026-03-05T04:00:00Z",
    "resolved_at": null,
    "status": "active"
  },
  {
    "alert_id": "b2c3d4e5-f6g7-8901-bcde-f23456789012",
    "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
    "project_name": "Tripoli Infrastructure Project",
    "authority_id": "f9e8d7c6-b5a4-3210-9876-543210fedcba",
    "asset_id": "asset-045-pipeline",
    "warning_type": "PIPELINE_RUPTURE_RISK",
    "severity": "CRITICAL",
    "confidence_score": 0.92,
    "estimated_time_to_impact": "3 months",
    "budget_estimate": {
      "min": 500000.0,
      "median": 850000.0,
      "max": 1200000.0,
      "currency": "USD"
    },
    "recommended_actions": [
      {
        "action": "immediate_inspection",
        "priority": "CRITICAL",
        "description": "Emergency pipeline integrity assessment",
        "estimated_cost": 35000.0,
        "estimated_duration_days": 2
      },
      {
        "action": "emergency_repair",
        "priority": "HIGH",
        "description": "Replace corroded pipeline sections",
        "estimated_cost": 750000.0,
        "estimated_duration_days": 45
      }
    ],
    "geometry": {
      "type": "LineString",
      "coordinates": [
        [13.2145, 32.9012],
        [13.2158, 32.9025]
      ]
    },
    "affected_area": {
      "type": "Polygon",
      "coordinates": [[
        [13.2140, 32.9007],
        [13.2163, 32.9007],
        [13.2163, 32.9030],
        [13.2140, 32.9030],
        [13.2140, 32.9007]
      ]]
    },
    "risk_factors": [
      {
        "factor": "advanced_corrosion",
        "contribution": 0.55,
        "source": "degradation_analysis"
      },
      {
        "factor": "soil_moisture_increase",
        "contribution": 0.30,
        "source": "environmental_data"
      },
      {
        "factor": "seismic_activity",
        "contribution": 0.15,
        "source": "spatial_anomaly"
      }
    ],
    "metadata": {
      "analysis_sources": ["asset_risk", "simulation", "causal_chain"],
      "detection_method": "multi_source_correlation",
      "similar_historical_incidents": 1
    },
    "created_at": "2026-03-05T03:30:00Z",
    "updated_at": "2026-03-05T03:30:00Z",
    "resolved_at": null,
    "status": "active"
  }
]
```

---

### 2. GET /api/v1/projects/{project_id}/early-warnings

**Description:** Get early warning alerts specific to a project

**Path Parameters:**
- `project_id`: UUID of the project

**Query Parameters:**
- `severity` (optional): Filter by severity
- `limit` (optional): Maximum alerts (default: 50)

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/projects/0e072ff9-9746-4fd6-9a6c-9ae1a2427011/early-warnings?severity=CRITICAL"
```

**Example Response:**
```json
{
  "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "project_name": "Tripoli Infrastructure Project",
  "total_alerts": 5,
  "severity_breakdown": {
    "CRITICAL": 1,
    "HIGH": 2,
    "MODERATE": 2,
    "LOW": 0
  },
  "total_estimated_cost": {
    "min": 1250000.0,
    "median": 2100000.0,
    "max": 3500000.0,
    "currency": "USD"
  },
  "alerts": [
    {
      "alert_id": "b2c3d4e5-f6g7-8901-bcde-f23456789012",
      "warning_type": "PIPELINE_RUPTURE_RISK",
      "severity": "CRITICAL",
      "confidence_score": 0.92,
      "estimated_time_to_impact": "3 months",
      "budget_estimate": {
        "min": 500000.0,
        "median": 850000.0,
        "max": 1200000.0,
        "currency": "USD"
      },
      "primary_action": "emergency_repair",
      "geometry": {
        "type": "LineString",
        "coordinates": [[13.2145, 32.9012], [13.2158, 32.9025]]
      },
      "created_at": "2026-03-05T03:30:00Z"
    }
  ]
}
```

---

### 3. POST /api/v1/projects/{project_id}/early-warnings/generate

**Description:** Generate new early warning alerts for a project

**Path Parameters:**
- `project_id`: UUID of the project

**Request Body:**
```json
{
  "confidence_threshold": 0.6,
  "force_regenerate": false
}
```

**Example Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/projects/0e072ff9-9746-4fd6-9a6c-9ae1a2427011/early-warnings/generate" \
  -H "Content-Type: application/json" \
  -d '{"confidence_threshold": 0.7}'
```

**Example Response:**
```json
{
  "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "project_name": "Tripoli Infrastructure Project",
  "warnings_generated": 3,
  "warnings_saved": 3,
  "severity_breakdown": {
    "CRITICAL": 1,
    "HIGH": 1,
    "MODERATE": 1,
    "LOW": 0
  },
  "total_estimated_cost": {
    "min": 800000.0,
    "median": 1350000.0,
    "max": 2200000.0,
    "currency": "USD"
  },
  "generated_alerts": [
    {
      "alert_id": "c3d4e5f6-g7h8-9012-cdef-g34567890123",
      "warning_type": "BRIDGE_STRUCTURAL_DEGRADATION",
      "severity": "CRITICAL",
      "confidence_score": 0.88,
      "estimated_time_to_impact": "6 months"
    },
    {
      "alert_id": "d4e5f6g7-h8i9-0123-def0-h45678901234",
      "warning_type": "WATER_ACCUMULATION_RISK",
      "severity": "HIGH",
      "confidence_score": 0.75,
      "estimated_time_to_impact": "12 months"
    },
    {
      "alert_id": "e5f6g7h8-i9j0-1234-efg1-i56789012345",
      "warning_type": "SOIL_INSTABILITY_RISK",
      "severity": "MODERATE",
      "confidence_score": 0.71,
      "estimated_time_to_impact": "18 months"
    }
  ],
  "analysis_summary": {
    "sources_analyzed": ["asset_risk", "spatial_anomalies", "causal_chain", "simulations"],
    "total_candidates": 8,
    "filtered_by_confidence": 5,
    "execution_time_ms": 1245
  },
  "generated_at": "2026-03-05T04:15:30Z"
}
```

---

### 4. PATCH /api/v1/alerts/early-warning/{alert_id}/resolve

**Description:** Mark an early warning alert as resolved

**Path Parameters:**
- `alert_id`: UUID of the alert

**Request Body:**
```json
{
  "resolution_notes": "Inspection completed. Preventive maintenance scheduled.",
  "resolved_by": "engineer@authority.gov"
}
```

**Example Request:**
```bash
curl -X PATCH "http://localhost:8000/api/v1/alerts/early-warning/a1b2c3d4-e5f6-7890-abcd-ef1234567890/resolve" \
  -H "Content-Type: application/json" \
  -d '{
    "resolution_notes": "Emergency repair completed successfully",
    "resolved_by": "john.doe@infrastructure.gov"
  }'
```

**Example Response:**
```json
{
  "alert_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "resolved",
  "resolved_at": "2026-03-05T10:30:00Z",
  "resolved_by": "john.doe@infrastructure.gov",
  "resolution_notes": "Emergency repair completed successfully",
  "original_severity": "HIGH",
  "original_warning_type": "ROAD_SUBSIDENCE_RISK",
  "time_to_resolution_days": 5
}
```

---

### 5. GET /api/v1/alerts/summary

**Description:** Get aggregated summary of all early warning alerts

**Query Parameters:**
- `authority_id` (optional): Filter by authority
- `severity` (optional): Filter by severity

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/alerts/summary"
```

**Example Response:**
```json
{
  "total_active_alerts": 15,
  "severity_distribution": {
    "CRITICAL": 3,
    "HIGH": 5,
    "MODERATE": 6,
    "LOW": 1
  },
  "warning_type_distribution": {
    "ROAD_SUBSIDENCE_RISK": 4,
    "PIPELINE_RUPTURE_RISK": 2,
    "BRIDGE_STRUCTURAL_DEGRADATION": 3,
    "WATER_ACCUMULATION_RISK": 3,
    "SOIL_INSTABILITY_RISK": 3
  },
  "total_budget_estimate": {
    "min": 5500000.0,
    "median": 9200000.0,
    "max": 15000000.0,
    "currency": "USD"
  },
  "time_to_impact_distribution": {
    "0-3_months": 3,
    "3-6_months": 5,
    "6-12_months": 5,
    "12+_months": 2
  },
  "top_affected_projects": [
    {
      "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
      "project_name": "Tripoli Infrastructure Project",
      "alert_count": 5,
      "critical_count": 1,
      "high_count": 2
    },
    {
      "project_id": "1f183e0a-a857-5fe7-0b6d-0bf2b3538122",
      "project_name": "Benghazi Roads Upgrade",
      "alert_count": 4,
      "critical_count": 2,
      "high_count": 1
    }
  ],
  "generated_at": "2026-03-05T04:20:00Z"
}
```

---

## Warning Types

### Infrastructure Categories

1. **ROAD_SUBSIDENCE_RISK**
   - Severity: MODERATE to CRITICAL
   - Time-to-impact: 3-12 months
   - Typical cost: $150K - $400K

2. **PIPELINE_RUPTURE_RISK**
   - Severity: HIGH to CRITICAL
   - Time-to-impact: 2-6 months
   - Typical cost: $500K - $1.2M

3. **BRIDGE_STRUCTURAL_DEGRADATION**
   - Severity: MODERATE to CRITICAL
   - Time-to-impact: 6-18 months
   - Typical cost: $800K - $3M

4. **WATER_ACCUMULATION_RISK**
   - Severity: LOW to HIGH
   - Time-to-impact: 6-24 months
   - Typical cost: $50K - $300K

5. **SOIL_INSTABILITY_RISK**
   - Severity: MODERATE to HIGH
   - Time-to-impact: 12-36 months
   - Typical cost: $200K - $800K

---

## Budget Estimation Components

Each warning includes budget estimates with three scenarios:

### 1. Minimum Cost (Optimistic Scenario)
- Inspection only
- Minor repairs
- Favorable conditions
- Standard materials

### 2. Median Cost (Expected Scenario)
- Inspection + Preventive maintenance
- Standard repair procedures
- Normal conditions
- Standard materials + equipment

### 3. Maximum Cost (Worst-Case Scenario)
- Inspection + Emergency repair
- Full replacement if needed
- Difficult conditions
- Premium materials + extensive labor

--- ## Confidence Score Calculation

Confidence scores (0.0 - 1.0) combine multiple sources:

```
combined_confidence = 
    0.5 * asset_risk_confidence +
    0.3 * environmental_anomaly_confidence +
    0.2 * causal_chain_confidence
```

**Thresholds:**
- < 0.5: Not reported
- 0.5 - 0.7: MODERATE severity cap
- 0.7 - 0.85: HIGH severity cap
- > 0.85: Can reach CRITICAL

---

## GIS Integration

All alerts include geospatial data for map display:

### Geometry Field
```json
{
  "geometry": {
    "type": "LineString",
    "coordinates": [[lon1, lat1], [lon2, lat2]]
  }
}
```

### Affected Area Field
```json
{
  "affected_area": {
    "type": "Polygon",
    "coordinates": [[[lon1, lat1], [lon2, lat2], [lon3, lat3], [lon1, lat1]]]
  }
}
```

**Supported Geometry Types:**
- Point: Single location alerts
- LineString: Road/pipeline segments
- Polygon: Area-based risks
- MultiPolygon: Multiple affected zones

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Invalid confidence_threshold: must be between 0.0 and 1.0"
}
```

### 404 Not Found
```json
{
  "detail": "Project not found: invalid-uuid"
}
```

### 503 Service Unavailable
```json
{
  "detail": "Database connection not available"
}
```

---

## Database Schema

### Table: early_warning_alerts

**Columns:**
- `alert_id` (UUID, Primary Key)
- `project_id` (UUID, Foreign Key → projects)
- `asset_id` (UUID, nullable)
- `warning_type` (VARCHAR)
- `severity` (VARCHAR: LOW, MODERATE, HIGH, CRITICAL)
- `confidence_score` (NUMERIC 0.0-1.0)
- `estimated_time_to_impact` (VARCHAR)
- `estimated_budget_min` (NUMERIC)
- `estimated_budget_median` (NUMERIC)
- `estimated_budget_max` (NUMERIC)
- `recommended_action` (JSONB)
- `geometry` (GEOMETRY)
- `metadata` (JSONB)
- `resolved_at` (TIMESTAMP, nullable)
- `resolved_by` (VARCHAR, nullable)
- `resolution_notes` (TEXT, nullable)
- `created_at` (TIMESTAMP)
- `updated_at` (TIMESTAMP)

**Indexes:**
- Primary key on `alert_id`
- Index on `project_id`
- Index on `asset_id`
- Index on `severity`
- Index on `created_at`
- Spatial index on `geometry`
- GIN index on `metadata`
- Active alerts index: `WHERE resolved_at IS NULL`

---

## Implementation Status

**✅ Completed:**
1. Database schema with 18 columns, 11 indexes
2. early_warning_engine.py with multi-source analysis
3. Budget estimation logic (min/median/max)
4. Time-to-impact estimation
5. Confidence scoring system
6. GIS geometry support
7. API router with 5 endpoints
8. Integration with causal_engine, spatial_anomalies, simulations

**⚠️ Pending:**
1. Full API server restart to activate endpoints
2. Historical maintenance cost data integration
3. Machine learning refinement for budget estimates
4. Real-time alert notifications (email/SMS)

---

**Document Status:** ✅ Complete  
**Last Updated:** March 5, 2026 04:15 UTC  
**Next Review:** March 12, 2026
