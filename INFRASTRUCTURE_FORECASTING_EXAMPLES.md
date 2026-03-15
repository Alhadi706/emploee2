# Infrastructure Forecasting Engine - Examples & Documentation

**Feature**: Long-term Infrastructure Risk Prediction (3-10 years)  
**Date**: March 5, 2026  
**Status**: ✅ Operational  

---

## Table of Contents

1. [Overview](#overview)
2. [Analysis Signals](#analysis-signals)
3. [API Endpoints](#api-endpoints)
4. [Example Responses](#example-responses)
5. [Integration with Early Warning](#integration-with-early-warning)
6. [Database Schema](#database-schema)
7. [Quick Start Guide](#quick-start-guide)

---

## Overview

The Infrastructure Forecasting Engine provides **long-term risk prediction** for infrastructure assets over a 3-10 year horizon. Unlike the Early Warning Engine (which focuses on immediate risks), this system forecasts **strategic infrastructure failures** requiring long-term planning and budget allocation.

### Key Features

- **Multi-Signal Analysis**: Combines 5 signals for comprehensive forecasting
- **Degradation Curves**: Year-by-year condition predictions
- **Remaining Useful Life (RUL)**: Estimates years until critical failure
- **Projected Failure Year**: Identifies when replacement needed
- **Cost Estimation**: Replacement cost calculations
- **Confidence Scoring**: Transparent confidence levels based on data quality
- **Early Warning Integration**: Auto-generates strategic warnings for failures < 5 years

### Forecasting Horizon

- **Short-term**: 3-5 years (strategic planning)
- **Mid-term**: 5-7 years (budget cycles)
- **Long-term**: 7-10 years (capital planning)

---

## Analysis Signals

The forecasting engine analyzes **5 key signals** to predict infrastructure degradation:

### 1. Asset Age Analysis

**Purpose**: Time-based deterioration modeling

**Metrics**:
- Current age (years since installation)
- Expected lifespan (industry standards)
- Age ratio (0-1, where 1 = end of life)
- Age-based condition (exponential decay model)

**Expected Lifespans** (industry standards):
- Roads: 25 years
- Bridges: 75 years
- Pipelines: 50 years
- Water Systems: 40 years
- Drainage: 35 years
- Electrical: 30 years
- Buildings: 60 years
- Tunnels: 100 years

**Formula**:
```
age_ratio = current_age / expected_lifespan
age_based_condition = 100 * exp(-2.5 * age_ratio)
```

### 2. Degradation Trend Analysis

**Purpose**: Historical degradation rate analysis with extrapolation

**Data Source**: `project_risk_summary` historical observations

**Metrics**:
- Observation count (data quality indicator)
- Degradation rate per year (% condition loss)
- Trend direction (improving, stable, degrading)
- Extrapolated conditions (3, 5, 10 years)

**Method**: Linear regression on historical condition scores
```
condition(t) = intercept + slope * t
degradation_rate = -slope  (positive = degrading)
```

**Data Quality Levels**:
- **Sufficient**: ≥2 observations
- **Insufficient**: <2 observations (fallback to age-based model)

### 3. Environmental Impact Assessment

**Purpose**: Climate and environmental stress factors

**Data Source**: `spatial_anomalies` table (last 2 years)

**Metrics**:
- Anomaly count by severity (CRITICAL, HIGH, MODERATE)
- Environmental stress factor (1.0-3.0 multiplier)
- Dominant anomaly type

**Stress Factor Calculation**:
```
stress_factor = 1.0 + (critical_count * 0.5) + (high_count * 0.3) + (moderate_count * 0.1)
stress_factor = min(stress_factor, 3.0)  // Cap at 3x
```

**Impact**: Environmental stress **accelerates degradation**

### 4. Repair History Analysis

**Purpose**: Maintenance effectiveness and repair pattern analysis

**Data Source**: `project_decision_options` (repair/maintenance records)

**Metrics**:
- Total repairs
- Repairs last year
- Repairs last 5 years
- Average repair interval (months)
- Maintenance effectiveness (0-1)
- Repair trend (increasing, stable, decreasing)

**Maintenance Effectiveness**:
- **0.9**: No repairs needed (excellent maintenance)
- **0.7**: Occasional repairs (acceptable)
- **0.5**: Frequent repairs (concerning)
- **0.3**: Very frequent repairs (poor maintenance)

**Impact**: Better maintenance **slows degradation**

### 5. Operational Stress Analysis

**Purpose**: Usage intensity and load factors

**Data Source**: `project_risk_summary` (latest risk score)

**Metrics**:
- Stress level (LOW, MODERATE, HIGH, CRITICAL)
- Stress factor (1.0-2.0 multiplier)
- Criticality score (0-100)

**Stress Mapping**:
- Risk ≥80: CRITICAL (2.0x)
- Risk ≥60: HIGH (1.5x)
- Risk ≥40: MODERATE (1.2x)
- Risk <40: LOW (1.0x)

**Impact**: Higher stress **accelerates degradation**

---

## Degradation Curve Model

**Mathematical Model**: Exponential decay with multi-factor adjustments

```
adjusted_rate = base_rate * env_factor * op_factor / maintenance_effectiveness
k = adjusted_rate / 100
condition(t) = current_condition * exp(-k * t)
```

**Parameters**:
- `base_rate`: Historical degradation rate (2-10% per year)
- `env_factor`: Environmental stress multiplier (1.0-3.0)
- `op_factor`: Operational stress multiplier (1.0-2.0)
- `maintenance_effectiveness`: Maintenance quality (0.3-1.0)

**Condition Levels**:
- **EXCELLENT**: 90-100%
- **GOOD**: 70-89%
- **FAIR**: 50-69%
- **POOR**: 30-49%
- **CRITICAL**: 0-29%

---

## API Endpoints

### 1. GET /api/v1/projects/{id}/forecast

**Description**: Get or generate infrastructure forecast for a project

**Query Parameters**:
- `asset_type` (optional): Asset type (default: "road")
- `forecast_years` (optional): Years to forecast (default: 10, range: 3-20)
- `force_regenerate` (optional): Force new forecast (default: false)

**Caching**: Returns cached forecast if < 30 days old (unless `force_regenerate=true`)

**Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/projects/0e072ff9-9746-4fd6-9a6c-9ae1a2427011/forecast?asset_type=road&forecast_years=10"
```

**Response**: See [Example 1: Complete Forecast](#example-1-complete-infrastructure-forecast)

---

### 2. POST /api/v1/projects/{id}/forecast/generate

**Description**: Force generation of new infrastructure forecast

**Request Body**:
```json
{
  "asset_type": "road",
  "forecast_years": 10,
  "save_to_database": true,
  "generate_strategic_warning": true
}
```

**Request**:
```bash
curl -X POST http://localhost:8000/api/v1/projects/0e072ff9-9746-4fd6-9a6c-9ae1a2427011/forecast/generate \
  -H "Content-Type: application/json" \
  -d '{
    "asset_type": "bridge",
    "forecast_years": 10,
    "save_to_database": true,
    "generate_strategic_warning": true
  }'
```

**Response**: Same as GET endpoint

---

### 3. GET /api/v1/forecasts/critical

**Description**: Get all critical forecasts (failure within 3 years)

**Query Parameters**:
- `limit` (optional): Maximum results (default: 50, range: 1-500)

**Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/forecasts/critical?limit=20"
```

**Response**: See [Example 2: Critical Forecasts](#example-2-critical-forecasts-list)

---

### 4. GET /api/v1/forecasts/strategic

**Description**: Get strategic planning forecasts (failure in 3-5 years)

**Query Parameters**:
- `limit` (optional): Maximum results (default: 100, range: 1-500)

**Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/forecasts/strategic?limit=50"
```

**Response**: Similar to critical forecasts

---

### 5. GET /api/v1/forecasts/summary

**Description**: Get system-wide forecast summary

**Request**:
```bash
curl -X GET http://localhost:8000/api/v1/forecasts/summary
```

**Response**: See [Example 3: System Summary](#example-3-system-wide-summary)

---

### 6. POST /api/v1/forecasts/batch-generate

**Description**: Batch generate forecasts for all high-risk projects

**Query Parameters**:
- `min_risk_score` (optional): Minimum risk score (default: 40, range: 0-100)
- `forecast_years` (optional): Years to forecast (default: 10, range: 3-20)

**Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/forecasts/batch-generate?min_risk_score=50&forecast_years=10"
```

**Response**:
```json
{
  "success": true,
  "total_forecasts_generated": 45,
  "critical_forecasts": 8,
  "strategic_forecasts": 15,
  "min_risk_score_used": 50,
  "forecast_years": 10,
  "timestamp": "2026-03-05T14:30:00.000Z"
}
```

---

## Example Responses

### Example 1: Complete Infrastructure Forecast

**Scenario**: Road infrastructure with 15 years age, moderate degradation

```json
{
  "forecast_id": "f1a2b3c4-d5e6-7890-1234-567890abcdef",
  "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "asset_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "asset_type": "road",
  "forecast_generated_at": "2026-03-05T14:30:00.000Z",
  
  "current_condition": 62.5,
  "current_condition_level": "FAIR",
  
  "remaining_life_years": 7,
  "projected_failure_year": 2033,
  "estimated_replacement_cost": 750000.00,
  
  "confidence": 0.825,
  "confidence_level": "HIGH",
  
  "degradation_curve": [
    {
      "year": 2026,
      "years_from_now": 0,
      "predicted_condition": 62.5,
      "condition_level": "FAIR"
    },
    {
      "year": 2027,
      "years_from_now": 1,
      "predicted_condition": 58.3,
      "condition_level": "FAIR"
    },
    {
      "year": 2028,
      "years_from_now": 2,
      "predicted_condition": 54.4,
      "condition_level": "FAIR"
    },
    {
      "year": 2029,
      "years_from_now": 3,
      "predicted_condition": 50.7,
      "condition_level": "FAIR"
    },
    {
      "year": 2030,
      "years_from_now": 4,
      "predicted_condition": 47.3,
      "condition_level": "POOR"
    },
    {
      "year": 2031,
      "years_from_now": 5,
      "predicted_condition": 44.1,
      "condition_level": "POOR"
    },
    {
      "year": 2032,
      "years_from_now": 6,
      "predicted_condition": 41.1,
      "condition_level": "POOR"
    },
    {
      "year": 2033,
      "years_from_now": 7,
      "predicted_condition": 38.3,
      "condition_level": "POOR"
    },
    {
      "year": 2034,
      "years_from_now": 8,
      "predicted_condition": 35.7,
      "condition_level": "POOR"
    },
    {
      "year": 2035,
      "years_from_now": 9,
      "predicted_condition": 33.3,
      "condition_level": "POOR"
    },
    {
      "year": 2036,
      "years_from_now": 10,
      "predicted_condition": 31.1,
      "condition_level": "POOR"
    }
  ],
  
  "analysis_components": {
    "age_analysis": {
      "asset_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
      "asset_type": "road",
      "installation_date": "2011-03-15T00:00:00",
      "current_age_years": 15.0,
      "expected_lifespan_years": 25,
      "age_ratio": 0.600,
      "age_based_condition": 45.3
    },
    "degradation_analysis": {
      "observation_count": 12,
      "degradation_rate_per_year": 4.2,
      "trend_direction": "degrading",
      "current_condition": 68.5,
      "extrapolated_3year_condition": 56.1,
      "extrapolated_5year_condition": 48.5,
      "extrapolated_10year_condition": 27.5,
      "data_quality": "sufficient",
      "regression_slope": -4.2,
      "regression_intercept": 72.7
    },
    "environmental_analysis": {
      "anomaly_count": 5,
      "critical_anomaly_count": 1,
      "high_anomaly_count": 2,
      "moderate_anomaly_count": 2,
      "environmental_stress_factor": 1.6,
      "dominant_anomaly_type": "GROUND_DEFORMATION"
    },
    "repair_analysis": {
      "total_repairs": 8,
      "repairs_last_year": 2,
      "repairs_last_5_years": 6,
      "average_repair_interval_months": 18.5,
      "maintenance_effectiveness": 0.7,
      "repair_trend": "stable",
      "data_available": true
    },
    "stress_analysis": {
      "stress_level": "MODERATE",
      "stress_factor": 1.2,
      "criticality_score": 45,
      "risk_category": "OPERATIONAL"
    }
  },
  
  "forecast_parameters": {
    "base_degradation_rate_per_year": 4.2,
    "environmental_stress_factor": 1.6,
    "operational_stress_factor": 1.2,
    "maintenance_effectiveness": 0.7,
    "forecast_years": 10
  }
}
```

---

### Example 2: Critical Forecasts List

**Scenario**: Infrastructure assets requiring immediate attention

```json
[
  {
    "forecast_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
    "project_id": "1f183a04-a859-5ae7-ab7d-bae2b3538012",
    "project_name": "Benghazi Coastal Highway",
    "remaining_life_years": 1,
    "projected_failure_year": 2027,
    "current_condition": 28.5,
    "estimated_replacement_cost": 2500000.00,
    "confidence": 0.92
  },
  {
    "forecast_id": "b2c3d4e5-f6a7-8901-2345-67890abcdef1",
    "project_id": "2g294b15-b96a-6bf8-cd8e-cbf3c4649123",
    "project_name": "Sabha Water Pipeline",
    "remaining_life_years": 2,
    "projected_failure_year": 2028,
    "current_condition": 35.2,
    "estimated_replacement_cost": 1800000.00,
    "confidence": 0.87
  },
  {
    "forecast_id": "c3d4e5f6-a7b8-9012-3456-7890abcdef12",
    "project_id": "3h3a5c26-ca7b-7cg9-de9f-dca4d5750234",
    "project_name": "Tripoli Bridge #7",
    "remaining_life_years": 3,
    "projected_failure_year": 2029,
    "current_condition": 42.8,
    "estimated_replacement_cost": 4200000.00,
    "confidence": 0.81
  }
]
```

---

### Example 3: System-Wide Summary

**Scenario**: Overview of all infrastructure forecasts

```json
{
  "total_forecasts": 127,
  "critical_count": 12,
  "strategic_count": 28,
  "long_term_count": 87,
  "total_estimated_costs_5_years": 45800000.00,
  "total_estimated_costs_10_years": 128500000.00,
  "avg_confidence": 0.78,
  "forecasts_by_year": {
    "2027": 5,
    "2028": 7,
    "2029": 10,
    "2030": 15,
    "2031": 18,
    "2032": 22,
    "2033": 20,
    "2034": 16,
    "2035": 10,
    "2036": 4
  }
}
```

---

## Integration with Early Warning

The forecasting engine **automatically integrates** with the Early Warning Engine when projected failures are within **5 years**.

### Strategic Warning Generation

**Trigger Condition**: `remaining_life_years <= 5`

**Warning Severity Mapping**:
- Remaining life ≤ 1 year: **CRITICAL**
- Remaining life ≤ 2 years: **HIGH**
- Remaining life ≤ 3 years: **MODERATE**
- Remaining life ≤ 5 years: **LOW**

### Example Strategic Warning

```json
{
  "project_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "asset_id": "0e072ff9-9746-4fd6-9a6c-9ae1a2427011",
  "warning_type": "long_term_infrastructure_failure_risk",
  "severity": "MODERATE",
  "confidence_score": 0.825,
  "estimated_time_to_impact": "3 years",
  "estimated_budget_min": 600000.00,
  "estimated_budget_median": 750000.00,
  "estimated_budget_max": 975000.00,
  "recommended_action": [
    {
      "action": "Strategic Planning",
      "priority": "high",
      "description": "Plan for asset replacement/major rehabilitation by 2029"
    },
    {
      "action": "Budget Allocation",
      "priority": "high",
      "description": "Allocate $750,000 for replacement"
    },
    {
      "action": "Preventive Maintenance",
      "priority": "medium",
      "description": "Implement enhanced maintenance program to extend asset life"
    }
  ],
  "metadata": {
    "forecast_id": "f1a2b3c4-d5e6-7890-1234-567890abcdef",
    "current_condition": 62.5,
    "projected_failure_year": 2029,
    "asset_type": "road",
    "forecast_confidence": "HIGH"
  }
}
```

---

## Database Schema

### infrastructure_forecasts Table

**Columns** (10):
- `forecast_id` (UUID, PK): Unique forecast identifier
- `asset_id` (UUID): Asset being forecasted
- `project_id` (UUID, FK): Parent project reference
- `current_condition` (NUMERIC 0-100): Current condition score
- `remaining_life_years` (INTEGER): Years until critical failure
- `projected_failure_year` (INTEGER): Year of projected failure
- `confidence` (NUMERIC 0-1): Forecast confidence score
- `estimated_replacement_cost` (NUMERIC): Replacement cost estimate (USD)
- `metadata` (JSONB): Extended forecast data
- `created_at` / `updated_at` (TIMESTAMP): Timestamps

**Indexes** (8):
1. `idx_forecasts_project` - project_id
2. `idx_forecasts_asset` - asset_id
3. `idx_forecasts_remaining_life` - remaining_life_years ASC (priority ordering)
4. `idx_forecasts_failure_year` - projected_failure_year ASC
5. `idx_forecasts_confidence` - confidence DESC
6. `idx_forecasts_created` - created_at DESC
7. `idx_forecasts_project_latest` - composite (project_id, created_at DESC)
8. `idx_forecasts_metadata` - GIN index for JSONB queries

**Views** (3):
1. `critical_infrastructure_forecasts` - Failure within 3 years
2. `strategic_planning_forecasts` - Failure in 3-5 years
3. `latest_project_forecasts` - Most recent forecast per project

---

## Quick Start Guide

### 1. Generate Forecast for a Project

```bash
# Get or generate forecast (uses cache if < 30 days old)
curl -X GET http://localhost:8000/api/v1/projects/YOUR_PROJECT_ID/forecast | jq

# Force regenerate
curl -X GET "http://localhost:8000/api/v1/projects/YOUR_PROJECT_ID/forecast?force_regenerate=true" | jq
```

### 2. View Critical Assets

```bash
# Get all assets requiring immediate attention
curl -X GET http://localhost:8000/api/v1/forecasts/critical | jq

# Filter to top 10
curl -X GET "http://localhost:8000/api/v1/forecasts/critical?limit=10" | jq
```

### 3. View System Summary

```bash
# Get overview of all forecasts
curl -X GET http://localhost:8000/api/v1/forecasts/summary | jq
```

### 4. Batch Generate Forecasts

```bash
# Generate for all high-risk projects (risk score >= 50)
curl -X POST "http://localhost:8000/api/v1/forecasts/batch-generate?min_risk_score=50" | jq
```

### 5. Query Database Directly

```sql
-- Get critical forecasts
SELECT * FROM critical_infrastructure_forecasts LIMIT 10;

-- Get latest forecast for a project
SELECT * FROM latest_project_forecasts 
WHERE project_id = 'your-uuid';

-- Calculate total costs for next 5 years
SELECT 
    SUM(estimated_replacement_cost) AS total_cost,
    COUNT(*) AS asset_count
FROM infrastructure_forecasts
WHERE remaining_life_years <= 5;
```

---

## Use Cases

### 1. Strategic Capital Planning

**Goal**: Plan 10-year capital expenditures

**Method**:
```bash
# Get system summary
curl http://localhost:8000/api/v1/forecasts/summary

# Analyze forecasts_by_year
# Allocate budget for each year based on projected failures
```

**Output**: Multi-year capital budget plan

---

### 2. Preventive Maintenance Prioritization

**Goal**: Identify assets needing enhanced maintenance

**Method**:
```bash
# Get critical forecasts
curl http://localhost:8000/api/v1/forecasts/critical

# Filter by maintenance_effectiveness < 0.6 (poor maintenance)
# Implement preventive programs for these assets
```

**Output**: Prioritized maintenance schedule

---

### 3. Risk-Based Asset Management

**Goal**: Risk-based replacement scheduling

**Method**:
```bash
# Query forecasts with high confidence and low remaining life
SELECT * FROM infrastructure_forecasts
WHERE confidence > 0.8 AND remaining_life_years <= 5
ORDER BY remaining_life_years ASC;
```

**Output**: High-confidence replacement schedule

---

## Performance Metrics

| Operation | Typical Time | Notes |
|-----------|--------------|-------|
| Generate forecast (single project) | 1-2 seconds | Depends on historical data volume |
| Get cached forecast | <50ms | Database lookup only |
| Batch generate (50 projects) | 60-90 seconds | Parallel processing possible |
| Get critical forecasts | <100ms | Indexed query |
| Get system summary | <200ms | Multiple aggregation queries |

---

## Future Enhancements

1. **Machine Learning Integration**: Train ML models on historical degradation patterns
2. **3D Degradation Modeling**: Incorporate depth/elevation factors
3. **Climate Change Scenarios**: Model impact of different climate scenarios
4. **Asset Interdependency**: Factor in cascading failures
5. **Economic Modeling**: Dynamic cost adjustments based on inflation/market conditions
6. **Optimization Algorithms**: Optimal replacement scheduling under budget constraints

---

**Last Updated**: March 5, 2026  
**Version**: 1.0.0  
**Status**: ✅ Production Ready
