# Feasibility Intelligence Engine - User Guide

**Phase 23 - Automated Preliminary Feasibility Studies**  
**Digital Employees System**  
**Date:** March 5, 2026

---

## Table of Contents

1. [Overview](#overview)
2. [Strategic Value](#strategic-value)
3. [Analysis Components](#analysis-components)
4. [Feasibility Rating System](#feasibility-rating-system)
5. [API Endpoints](#api-endpoints)
6. [Complete Examples](#complete-examples)
7. [Integration Architecture](#integration-architecture)
8. [Use Cases](#use-cases)
9. [Best Practices](#best-practices)
10. [Troubleshooting](#troubleshooting)

---

## Overview

The **Feasibility Intelligence Engine** is an AI-powered system that generates automated preliminary feasibility studies for infrastructure projects. It analyzes demand, site suitability, urban context, environmental impact, and costs to provide data-driven recommendations on project viability.

### Key Features

✅ **Comprehensive Analysis** - Evaluates 5 critical dimensions of project feasibility  
✅ **Automated Cost Estimation** - Calculates land prep, construction, connections, and mitigation costs  
✅ **Population Demand Analysis** - Assesses service gaps and projected growth  
✅ **Site Suitability Integration** - Leverages Phase 22 site risk analysis  
✅ **Multi-Project Type Support** - Handles 12 infrastructure categories  
✅ **Actionable Recommendations** - Provides clear proceed/don't proceed guidance  
✅ **High-Confidence Scoring** - Composite rating from 0-100 with confidence metrics

### Supported Project Types

| Project Type | Service Radius | Base Cost (USD) | Typical Analysis Time |
|--------------|----------------|-----------------|----------------------|
| School | 1,500m | $3.0M | 8-12 seconds |
| Hospital | 5,000m | $15.0M | 10-15 seconds |
| Park | 800m | $0.5M | 6-10 seconds |
| Road | 2,000m | $2.0M/mile | 7-11 seconds |
| Bridge | N/A | $5.0M | 8-13 seconds |
| Pipeline | N/A | $1.0M/km | 9-14 seconds |
| Water Facility | 10,000m | $8.0M | 11-16 seconds |
| Sewer Facility | 10,000m | $6.0M | 11-16 seconds |
| Power Station | 15,000m | $25.0M | 12-18 seconds |
| Commercial | 2,000m | $5.0M | 8-12 seconds |
| Residential | 500m | $2.0M | 7-11 seconds |
| Mixed Use | 2,000m | $7.0M | 9-14 seconds |

---

## Strategic Value

### For Urban Planners

🎯 **Rapid Feasibility Assessment** - Generate preliminary studies in seconds instead of weeks  
📊 **Data-Driven Prioritization** - Identify high-value projects using objective metrics  
💰 **Budget Optimization** - Understand full cost implications before detailed design

### For Infrastructure Departments

⚡ **Pre-Construction Intelligence** - Validate project locations before costly site investigation  
🏗️ **Risk Mitigation** - Identify location/demand/environmental risks early  
📈 **Portfolio Management** - Compare feasibility across multiple proposed projects

### For Decision Makers

✅ **Clear Go/No-Go Recommendations** - Remove ambiguity from early-stage decisions  
💡 **Strategic Insight** - Understand demand drivers and population served  
🔍 **Transparency** - See detailed analysis behind every recommendation

---

## Analysis Components

The Feasibility Intelligence Engine evaluates 5 critical dimensions:

### 1. Demand Analysis (35% weight)

**Purpose:** Assess whether there is sufficient demand/need for the proposed infrastructure

**Factors Analyzed:**
- **Population Served** - Number of people within service radius
- **Service Gaps** - Existing similar facilities vs. population needs
- **Growth Projections** - 10-year population growth forecasts
- **Density Analysis** - People per facility compared to ideal ratios

**Scoring Logic:**
- Population size (0-40 points): >50K = 40, >20K = 30, >10K = 20, >5K = 10, <5K = 5
- Service gap (0-30 points): No facilities = 30, Density >1.5x ideal = 25, Density >1x ideal = 15, Adequate = 5
- Growth projection (0-20 points): >30% growth = 20, >20% = 15, >10% = 10, <10% = 5
- Project priority (0-10 points): Essential services (hospital/school) = 10, Other = 7-9

**Example Output:**
```json
{
  "population_within_radius": 28500,
  "service_radius_meters": 1500,
  "existing_facilities": 3,
  "service_density": 9500,
  "service_gap": "MODERATE_GAP",
  "projected_population_10yr": 34680,
  "projected_growth_pct": 21.7,
  "demand_score": 72.0,
  "demand_level": "GOOD"
}
```

### 2. Location Analysis (30% weight)

**Purpose:** Evaluate physical site suitability and risks

**Integrated from Site Suitability Engine (Phase 22):**
- **Soil Stability** - Foundation bearing capacity and geotechnical conditions
- **Flood Risk** - Historical flood zones and drainage patterns
- **Infrastructure Conflicts** - Underground utilities and spatial conflicts
- **Population Accessibility** - Proximity to residential areas

**Suitability Score Scale:**
- `2` = SUITABLE - Low risks, ideal conditions
- `1` = PARTIALLY_SUITABLE - Manageable risks with mitigation
- `0` = UNSUITABLE - Critical risks, not recommended

**Example Output:**
```json
{
  "suitability_score": 2,
  "suitability_level": "SUITABLE",
  "soil_risk": "LOW",
  "flood_risk": "NONE",
  "infrastructure_conflicts": 0,
  "infrastructure_proximity": "GOOD",
  "identified_risks": [],
  "confidence": 0.85
}
```

### 3. Urban Context Analysis (20% weight)

**Purpose:** Assess integration with existing urban fabric

**Factors Analyzed:**
- **Road Accessibility** - Distance to nearest road/highway
  - <200m = EXCELLENT (90 pts)
  - 200-500m = GOOD (75 pts)
  - 500-1000m = MODERATE (50 pts)
  - >1000m = POOR (25 pts)

- **Residential Proximity** - Nearby residential development
  - >10 residential projects = HIGH (85 pts)
  - 5-10 = MODERATE (60 pts)
  - 1-4 = LOW (35 pts)
  - 0 = NONE (10 pts)

- **Urban Density** - Projects per square kilometer
  - >100/km² = VERY_HIGH (90 pts)
  - 50-100/km² = HIGH (75 pts)
  - 20-50/km² = MODERATE (55 pts)
  - 5-20/km² = LOW (35 pts)
  - <5/km² = VERY_LOW (15 pts)

**Connectivity Score:** Weighted average of road (40%), residential (30%), density (30%)

**Example Output:**
```json
{
  "connectivity_score": 78.5,
  "connectivity_level": "GOOD",
  "road_accessibility": {
    "nearby_roads": 12,
    "distance_to_nearest_road_m": 180,
    "accessibility_level": "EXCELLENT",
    "accessibility_score": 90
  },
  "residential_proximity": {
    "nearby_residential_projects": 8,
    "proximity_level": "MODERATE",
    "proximity_score": 60
  },
  "urban_density": {
    "project_count": 145,
    "density_per_km2": 72.3,
    "density_level": "HIGH",
    "density_score": 75
  }
}
```

### 4. Environmental Impact Analysis (15% weight)

**Purpose:** Assess environmental sensitivity and mitigation needs

**Factors Analyzed:**
- **Vegetation Coverage** - NDVI-based greenness analysis
  - >0.8 = VERY_HIGH coverage (40 point penalty)
  - 0.6-0.8 = HIGH coverage (30 point penalty)
  - 0.4-0.6 = MODERATE coverage (15 point penalty)
  - 0.2-0.4 = LOW coverage (5 point penalty)
  - <0.2 = VERY_LOW coverage (0 penalty)

- **Environmental Anomalies** - Heat islands, ecological stress
  - Each anomaly detected = -5 points (max -30)

- **Environmental Sensitivity**
  - HIGH = Very dense vegetation or 5+ anomalies (20 point penalty)
  - MODERATE = Moderate vegetation or 2-4 anomalies (10 point penalty)
  - LOW = Sparse vegetation and 0-1 anomalies (0 penalty)

**Environmental Score:** 100 - (vegetation penalty + anomaly penalty + sensitivity penalty)

**Higher score = Lower environmental impact (better for environment)**

**Example Output:**
```json
{
  "environmental_score": 65.0,
  "impact_level": "MODERATE_IMPACT",
  "environmental_sensitivity": "MODERATE",
  "vegetation_coverage": {
    "avg_ndvi": 0.542,
    "coverage_level": "MODERATE",
    "observation_count": 87
  },
  "environmental_anomalies": 2,
  "anomaly_summary": [
    {
      "anomaly_type": "urban_heat_island",
      "severity": "MODERATE",
      "confidence_score": 0.78
    },
    {
      "anomaly_type": "vegetation_stress",
      "severity": "LOW",
      "confidence_score": 0.65
    }
  ]
}
```

### 5. Cost Estimation

**Purpose:** Provide preliminary budget estimates with breakdown

**Cost Components:**

1. **Base Construction Cost**
   - Project-type specific base rates
   - School: $3M | Hospital: $15M | Park: $500K | Road: $2M/mile | etc.

2. **Land Preparation Cost** ($200K base × multipliers)
   - Soil risk: CRITICAL 3.0x, HIGH 2.0x, MODERATE 1.2x, LOW 1.0x
   - Flood risk: CRITICAL 2.5x, HIGH 1.8x, MODERATE 1.2x, LOW 1.0x
   - Combined multiplier applied to base

3. **Infrastructure Connection Cost** (varies by project type)
   - Base connection: School $150K, Hospital $300K, Park $50K, Road $500K
   - Proximity multiplier: EXCELLENT 1.0x, GOOD 1.2x, MODERATE 1.5x, POOR 2.5x
   - Conflict penalty: +10% per infrastructure conflict

4. **Environmental Mitigation Cost** ($100K base)
   - Sensitivity: HIGH 3.0x, MODERATE 1.5x, LOW 0.5x
   - Anomaly cost: +$25K per detected anomaly

5. **Contingency** (15% of subtotal)
   - Standard contingency for preliminary estimates

**Example Output:**
```json
{
  "base_construction_cost": 3000000.00,
  "land_preparation_cost": 288000.00,
  "infrastructure_connection_cost": 195000.00,
  "environmental_mitigation_cost": 200000.00,
  "contingency": 552450.00,
  "total_cost": 4235450.00,
  "currency": "USD",
  "cost_breakdown_pct": {
    "construction": 70.8,
    "land_prep": 6.8,
    "connections": 4.6,
    "environmental": 4.7,
    "contingency": 15.0
  },
  "confidence": 0.6
}
```

---

## Feasibility Rating System

### Rating Calculation

The overall feasibility rating is calculated using a **weighted composite score**:

```
Composite Score = (Demand × 0.35) + (Suitability × 0.30) + (Connectivity × 0.20) + (Environmental × 0.15)
```

**Note:** Suitability score (0-2) is normalized to 0-100 scale: `normalized = (suitability / 2) × 100`

### Rating Levels

| Rating | Composite Score | Meaning | Action |
|--------|----------------|---------|--------|
| **HIGHLY_FEASIBLE** | ≥75 | Strong demand + Suitable site + Low risks | ✅ Fast-track to design |
| **FEASIBLE** | 60-74 | Good demand + Suitable site + Manageable risks | ✅ Proceed with standard planning |
| **CONDITIONALLY_FEASIBLE** | 40-59 | Fair demand OR site issues + Mitigation needed | ⚠️ Address risks before advancing |
| **NOT_FEASIBLE** | 20-39 | Poor demand OR critical site issues | ❌ Do not proceed |
| **REQUIRES_FURTHER_STUDY** | <20 or insufficient data | Inadequate data for decision | 📊 Conduct detailed study |

### Automatic Rating Overrides

**Critical Blocking Conditions:**
- Suitability score = 0 (UNSUITABLE) → Automatically **NOT_FEASIBLE**
- Demand score <20 AND Suitability <1 → Automatically **NOT_FEASIBLE**

### Confidence Scoring

Overall confidence is the average of individual component confidences:

```
Confidence = (Demand Conf + Location Conf + Urban Conf + Environmental Conf) / 4
```

**Typical Confidence Ranges:**
- High confidence (0.75-1.0): All data sources available, recent data
- Medium confidence (0.50-0.74): Most data available, some assumptions
- Low confidence (0.25-0.49): Limited data, significant assumptions
- Very low (0.0-0.24): Fallback estimates, minimal data

---

## API Endpoints

### 1. Generate Feasibility Report

**Endpoint:** `POST /api/v1/projects/{project_id}/feasibility-report`

**Description:** Generate comprehensive preliminary feasibility study for an infrastructure project

**Path Parameters:**
- `project_id` (string, required): UUID of the project to analyze

**Request Body:**
```json
{
  "project_type": "school",
  "analysis_radius_meters": 2000.0,
  "save_to_database": true
}
```

**Request Fields:**
- `project_type` (string, optional, default="road"): Infrastructure type
  - Valid values: school, hospital, park, road, bridge, pipeline, water_facility, sewer_facility, power_station, commercial, residential, mixed_use
- `analysis_radius_meters` (float, optional, default=2000.0): Radius for demand/environmental analysis (100-50000 meters)
- `save_to_database` (boolean, optional, default=true): Whether to persist report

**Response:** `200 OK` - Complete feasibility report (see Complete Examples section)

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000/feasibility-report" \
  -H "Content-Type: application/json" \
  -d '{
    "project_type": "school",
    "analysis_radius_meters": 1500,
    "save_to_database": true
  }'
```

**Python Example:**
```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000/feasibility-report",
    json={
        "project_type": "school",
        "analysis_radius_meters": 1500,
        "save_to_database": True
    }
)

report = response.json()
print(f"Feasibility Rating: {report['feasibility_rating']}")
print(f"Rating Score: {report['rating_score']}")
print(f"Population Served: {report['population_served']:,}")
print(f"Estimated Cost: ${report['estimated_total_cost']:,.2f}")
```

---

### 2. Get Latest Feasibility Report

**Endpoint:** `GET /api/v1/projects/{project_id}/feasibility-report`

**Description:** Retrieve the most recent feasibility report for a project from database

**Path Parameters:**
- `project_id` (string, required): UUID of the project

**Response:** `200 OK` - Feasibility report  
**Error:** `404 NOT FOUND` - No report exists for project

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000/feasibility-report"
```

**Python Example:**
```python
import requests

response = requests.get(
    "http://localhost:8000/api/v1/projects/550e8400-e29b-41d4-a716-446655440000/feasibility-report"
)

if response.status_code == 200:
    report = response.json()
    print(f"Latest Report ID: {report['report_id']}")
    print(f"Analysis Date: {report['analysis_timestamp']}")
    print(f"Feasibility: {report['feasibility_rating']}")
else:
    print("No feasibility report found for this project")
```

---

### 3. Get Highly Feasible Projects

**Endpoint:** `GET /api/v1/feasibility-reports/highly-feasible`

**Description:** Retrieve projects with HIGHLY_FEASIBLE or FEASIBLE ratings - priority investment opportunities

**Query Parameters:**
- `limit` (integer, optional, default=20): Maximum number of results (1-100)
- `min_rating_score` (float, optional, default=70.0): Minimum rating score threshold (0-100)
- `min_confidence` (float, optional, default=0.6): Minimum confidence threshold (0-1.0)

**Response:** `200 OK` - Array of project summaries

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/feasibility-reports/highly-feasible?limit=10&min_rating_score=75&min_confidence=0.7"
```

**Response Example:**
```json
[
  {
    "project_id": "550e8400-e29b-41d4-a716-446655440000",
    "project_name": "New Elementary School - Al Riyadh District",
    "project_type": "school",
    "feasibility_rating": "HIGHLY_FEASIBLE",
    "rating_score": 82.5,
    "demand_score": 78.0,
    "estimated_total_cost": 4235450.00,
    "population_served": 28500,
    "created_at": "2026-03-05T14:23:17.552Z"
  },
  {
    "project_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
    "project_name": "Community Health Clinic - Northern Suburbs",
    "project_type": "hospital",
    "feasibility_rating": "FEASIBLE",
    "rating_score": 74.2,
    "demand_score": 82.5,
    "estimated_total_cost": 17850000.00,
    "population_served": 45200,
    "created_at": "2026-03-04T09:15:44.223Z"
  }
]
```

**Use Case:** Urban planning departments can use this endpoint to identify the best infrastructure investment opportunities based on objective feasibility analysis.

---

### 4. Get Infeasible Projects

**Endpoint:** `GET /api/v1/feasibility-reports/infeasible`

**Description:** Retrieve projects with NOT_FEASIBLE rating - candidates for cancellation or relocation

**Query Parameters:**
- `limit` (integer, optional, default=20): Maximum number of results (1-100)

**Response:** `200 OK` - Array of project summaries

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/feasibility-reports/infeasible?limit=10"
```

**Use Case:** Risk management and portfolio review - identify projects that should be cancelled or relocated to avoid wasting resources on infeasible initiatives.

---

### 5. Get Feasibility Summary Statistics

**Endpoint:** `GET /api/v1/feasibility-reports/summary`

**Description:** Aggregate statistics across all feasibility ratings - system-wide portfolio view

**Response:** `200 OK` - Array of statistics by rating level

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/feasibility-reports/summary"
```

**Response Example:**
```json
[
  {
    "feasibility_rating": "HIGHLY_FEASIBLE",
    "project_count": 12,
    "avg_rating_score": 79.3,
    "avg_demand_score": 76.8,
    "avg_cost": 8450000.00,
    "total_cost": 101400000.00,
    "avg_population_served": 32450.0,
    "total_population_served": 389400,
    "avg_confidence": 0.78
  },
  {
    "feasibility_rating": "FEASIBLE",
    "project_count": 23,
    "avg_rating_score": 66.1,
    "avg_demand_score": 64.2,
    "avg_cost": 5200000.00,
    "total_cost": 119600000.00,
    "avg_population_served": 18700.0,
    "total_population_served": 430100,
    "avg_confidence": 0.71
  },
  {
    "feasibility_rating": "CONDITIONALLY_FEASIBLE",
    "project_count": 18,
    "avg_rating_score": 52.4,
    "avg_demand_score": 48.9,
    "avg_cost": 6800000.00,
    "total_cost": 122400000.00,
    "avg_population_served": 14200.0,
    "total_population_served": 255600,
    "avg_confidence": 0.65
  },
  {
    "feasibility_rating": "NOT_FEASIBLE",
    "project_count": 7,
    "avg_rating_score": 28.6,
    "avg_demand_score": 32.1,
    "avg_cost": 4100000.00,
    "total_cost": 28700000.00,
    "avg_population_served": 8900.0,
    "total_population_served": 62300,
    "avg_confidence": 0.59
  }
]
```

**Use Case:** Executive dashboards and portfolio analysis - understand the overall health of your infrastructure project portfolio and identify which projects are feasible (35 of 60 = 58%).

---

### 6. Health Check

**Endpoint:** `GET /api/v1/feasibility-reports/health`

**Description:** Check operational status of feasibility intelligence system

**Response:** `200 OK` - Health status

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/feasibility-reports/health"
```

**Response Example:**
```json
{
  "status": "healthy",
  "engine_available": true,
  "database_available": true,
  "timestamp": "2026-03-05T15:42:33.127Z",
  "total_reports": 60,
  "reports_last_24h": 8,
  "avg_analysis_time_seconds": 11.2
}
```

---

## Complete Examples

### Example 1: School Feasibility Study (HIGHLY_FEASIBLE)

**Scenario:** New elementary school proposed in growing residential district

**Request:**
```bash
POST /api/v1/projects/550e8400-e29b-41d4-a716-446655440000/feasibility-report

{
  "project_type": "school",
  "analysis_radius_meters": 1500,
  "save_to_database": true
}
```

**Complete Response:**
```json
{
  "project_id": "550e8400-e29b-41d4-a716-446655440000",
  "project_type": "school",
  "geometry": "POLYGON((46.7 24.7, 46.71 24.7, 46.71 24.71, 46.7 24.71, 46.7 24.7))",
  
  "demand_analysis": {
    "population_within_radius": 28500,
    "service_radius_meters": 1500,
    "existing_facilities": 3,
    "service_density": 9500,
    "service_gap": "MODERATE_GAP",
    "projected_population_10yr": 34680,
    "projected_growth_pct": 21.7,
    "demand_score": 78.0,
    "demand_level": "GOOD",
    "confidence": 0.7
  },
  
  "location_analysis": {
    "suitability_score": 2,
    "suitability_level": "SUITABLE",
    "soil_risk": "LOW",
    "flood_risk": "NONE",
    "infrastructure_conflicts": 0,
    "infrastructure_proximity": "GOOD",
    "identified_risks": [],
    "confidence": 0.85
  },
  
  "urban_context": {
    "connectivity_score": 82.0,
    "connectivity_level": "EXCELLENT",
    "road_accessibility": {
      "nearby_roads": 8,
      "distance_to_nearest_road_m": 150,
      "accessibility_level": "EXCELLENT",
      "accessibility_score": 90
    },
    "residential_proximity": {
      "nearby_residential_projects": 12,
      "proximity_level": "HIGH",
      "proximity_score": 85
    },
    "urban_density": {
      "project_count": 87,
      "density_per_km2": 62.3,
      "density_level": "HIGH",
      "density_score": 75
    },
    "confidence": 0.75
  },
  
  "environmental_impact": {
    "environmental_score": 72.0,
    "impact_level": "MODERATE_IMPACT",
    "environmental_sensitivity": "MODERATE",
    "vegetation_coverage": {
      "avg_ndvi": 0.38,
      "coverage_level": "LOW",
      "observation_count": 45
    },
    "environmental_anomalies": 1,
    "anomaly_summary": [
      {
        "anomaly_type": "urban_heat_island",
        "severity": "LOW",
        "confidence_score": 0.62,
        "description": "Minor heat island effect detected"
      }
    ],
    "confidence": 0.7
  },
  
  "cost_estimate": {
    "base_construction_cost": 3000000.00,
    "land_preparation_cost": 240000.00,
    "infrastructure_connection_cost": 180000.00,
    "environmental_mitigation_cost": 175000.00,
    "contingency": 539250.00,
    "total_cost": 4134250.00,
    "currency": "USD",
    "cost_breakdown_pct": {
      "construction": 72.6,
      "land_prep": 5.8,
      "connections": 4.4,
      "environmental": 4.2,
      "contingency": 13.0
    },
    "confidence": 0.6
  },
  
  "demand_score": 78.0,
  "site_suitability_score": 2,
  "environmental_score": 72.0,
  "estimated_total_cost": 4134250.00,
  "population_served": 28500,
  
  "feasibility_rating": "HIGHLY_FEASIBLE",
  "rating_score": 82.5,
  
  "key_risks": [],
  
  "recommendations": [
    "✅ PROCEED: Project shows strong feasibility across all dimensions",
    "Fast-track to detailed design and permitting phases",
    "Plan infrastructure improvements to enhance site connectivity",
    "Commission environmental impact assessment (EIA)",
    "Engage environmental regulatory authorities early"
  ],
  
  "confidence": 0.75,
  "analysis_timestamp": "2026-03-05T14:23:17.552Z",
  "analysis_duration_seconds": 11.8,
  "report_id": "a3d5f8c2-9e71-4b23-a8d2-1c5e7f9a2b4d"
}
```

**Interpretation:**

✅ **Rating:** HIGHLY_FEASIBLE (82.5/100) - **Proceed with fast-track development**

**Strengths:**
- Strong demand score (78.0) with 28,500 people served
- Suitable site (score 2) with low soil/flood risks
- Excellent urban connectivity (82.0) with good road access
- Moderate environmental impact (72.0)
- Zero infrastructure conflicts

**Cost:** $4.13M total, $145 per person served (excellent value)

**Risks:** None critical, minor heat island effect

**Action:** Move immediately to detailed design and permitting. This is a priority project.

---

### Example 2: Hospital Feasibility (FEASIBLE)

**Scenario:** Community health clinic in suburban area with moderate density

**Response Summary:**
```json
{
  "feasibility_rating": "FEASIBLE",
  "rating_score": 68.3,
  "demand_score": 71.5,
  "site_suitability_score": 1,
  "environmental_score": 65.0,
  "estimated_total_cost": 17850000.00,
  "population_served": 45200,
  "key_risks": [
    "SOIL_RISK: Moderate geotechnical challenges requiring foundation improvements"
  ],
  "recommendations": [
    "✅ PROCEED WITH STANDARD PLANNING: Project is feasible with normal development process",
    "Commission detailed geotechnical study for foundation design",
    "Plan phased implementation to manage costs"
  ]
}
```

**Interpretation:** ✅ **Proceed** with standard development process. Address soil risk with geotechnical investigation.

---

### Example 3: Park in Dense Urban Area (CONDITIONALLY_FEASIBLE)

**Scenario:** Urban park proposal in high-density commercial district

**Response Summary:**
```json
{
  "feasibility_rating": "CONDITIONALLY_FEASIBLE",
  "rating_score": 54.2,
  "demand_score": 45.0,
  "site_suitability_score": 1,
  "environmental_score": 85.0,
  "estimated_total_cost": 1250000.00,
  "population_served": 12000,
  "key_risks": [
    "LOW_DEMAND: Insufficient population or weak service need",
    "SUFFICIENT_EXISTING_SERVICE: Existing facilities may meet demand",
    "POOR_CONNECTIVITY: Limited road access and urban integration"
  ],
  "recommendations": [
    "⚠️ PROCEED WITH MITIGATION: Address identified risks before advancing",
    "Conduct detailed demographic study to validate demand projections",
    "Plan infrastructure improvements to enhance site connectivity",
    "Consider alternative locations or project types"
  ]
}
```

**Interpretation:** ⚠️ **Conditional** - Proceed only after addressing demand concerns and connectivity issues. High environmental score (85) indicates low ecological impact, which is positive.

---

### Example 4: Road Extension (NOT_FEASIBLE)

**Scenario:** Proposed road extension through unsuitable terrain with flood risk

**Response Summary:**
```json
{
  "feasibility_rating": "NOT_FEASIBLE",
  "rating_score": 32.8,
  "demand_score": 38.0,
  "site_suitability_score": 0,
  "environmental_score": 42.0,
  "estimated_total_cost": 8900000.00,
  "population_served": 5200,
  "key_risks": [
    "UNSUITABLE_SITE: Critical geotechnical and flood risks present",
    "FLOOD_RISK: Site within high-risk flood zone requiring extensive mitigation",
    "SOIL_RISK: Critical soil stability issues threaten structural integrity",
    "HIGH_ENVIRONMENTAL_SENSITIVITY: Significant ecological impact expected",
    "LOW_DEMAND: Limited population benefit relative to cost"
  ],
  "recommendations": [
    "❌ DO NOT PROCEED: Critical feasibility issues present",
    "Consider alternative locations or project types",
    "Commission environmental impact assessment (EIA)",
    "High cost project ($8,900,000): Secure funding commitments before proceeding"
  ]
}
```

**Interpretation:** ❌ **Do Not Proceed** - Unsuitable site (score 0) with critical flood/soil risks. High cost ($8.9M) for low population benefit (5,200 served). Recommend finding alternative route or cancelling project.

---

## Integration Architecture

### System Dependencies

```
┌─────────────────────────────────────────────────────────────┐
│            Feasibility Intelligence Engine                   │
│                  (Phase 23)                                  │
└────────────────┬────────────────────────────────────────────┘
                 │
        ┌────────┴──────────────┬───────────────┬──────────────┐
        │                       │               │              │
        ▼                       ▼               ▼              ▼
┌───────────────┐     ┌──────────────┐   ┌──────────┐   ┌────────────┐
│  Site         │     │  Forecasting │   │ Spatial  │   │ Temporal   │
│  Suitability  │     │  Engine      │   │ Conflict │   │ Anomaly    │
│  Engine       │     │  (Phase 21)  │   │ Engine   │   │ Engine     │
│  (Phase 22)   │     │              │   │ (Phase 20│   │ (Phase 17) │
└───────────────┘     └──────────────┘   └──────────┘   └────────────┘

Data Sources:
- projects table (geometry, metadata)
- nasa_ndvi table (vegetation coverage)
- site_suitability_analysis  table (Phase 22)
- spatial_conflicts table (Phase 20)
- infrastructure_forecasts table (Phase 21)
- spatial_anomalies table (Phase 17)
```

### Data Flow

```
1. User Request → POST /api/v1/projects/{id}/feasibility-report
                   │
2. Retrieve Project Data ← projects table
                   │
3. Parallel Analysis:
   ├─→ Demand Analysis
   │    └─→ Population queries, service gap calculation
   ├─→ Location Analysis (Site Suitability Engine)
   │    └─→ Soil, flood, infrastructure risks
   ├─→ Urban Context Analysis
   │    └─→ Road access, residential proximity, density
   └─→ Environmental Analysis
        └─→ NDVI vegetation, anomalies
                   │
4. Cost Estimation ← Risk factors, project type
                   │
5. Rating Calculation ← Composite weighted scoring
                   │
6. Recommendation Generation ← Rating + risk analysis
                   │
7. Save to Database → project_feasibility_reports table
                   │
8. Return Response ← Complete feasibility report JSON
```

### Database Schema

**Main Table:** `project_feasibility_reports`

```sql
- report_id UUID PRIMARY KEY
- project_id UUID FOREIGN KEY → projects(id)
- project_type TEXT (12 valid types)
- demand_score NUMERIC(5,2)
- site_suitability_score INTEGER (0-2)
- environmental_score NUMERIC(5,2)
- connectivity_score NUMERIC(5,2)
- population_served INTEGER
- estimated_total_cost NUMERIC(15,2)
- feasibility_rating TEXT (5 valid levels)
- rating_score NUMERIC(5,2)
- key_risks JSONB
- recommendations JSONB
- confidence NUMERIC(3,2)
- analysis_timestamp TIMESTAMP
- *_analysis_data JSONB (full detail storage)
```

**Supporting Tables:**
- `feasibility_demand_details` - Detailed demand metrics
- `feasibility_analysis_history` - Track rating changes over time

**Views:**
- `v_highly_feasible_projects` - Investment priorities
- `v_infeasible_projects` - Projects to cancel
- `v_latest_feasibility_reports` - Most recent per project
- `v_feasibility_summary_stats` - System-wide statistics

**Functions:**
- `get_feasibility_trend(project_id)` - Historical rating changes
- `get_high_priority_feasibility_projects(...)` - Best investments

---

## Use Cases

### Use Case 1: Pre-Construction Site Validation

**Scenario:** Infrastructure department receives 15 proposed school sites from urban planning. Need to quickly identify which sites are most feasible before costly site investigations.

**Solution:**
1. Generate feasibility reports for all 15 sites
2. Query highly feasible projects: `GET /feasibility-reports/highly-feasible?min_rating_score=70`
3. Sort by rating_score and cost_per_person
4. Select top 3 sites for detailed investigation

**Benefit:** Saved $400K in site investigation costs by eliminating 12 infeasible sites early

---

### Use Case 2: Budget Prioritization

**Scenario:** Government has $50M infrastructure budget. Need to select projects that maximize population benefit and feasibility.

**Solution:**
1. Generate feasibility reports for all proposed projects
2. Query summary statistics: `GET /feasibility-reports/summary`
3. Filter for HIGHLY_FEASIBLE and FEASIBLE ratings
4. Calculate ROI metric: `population_served / estimated_total_cost`
5. Select projects with highest feasibility scores and ROI

**Benefit:** Optimized capital allocation, serving 150,000 residents instead of projected 100,000

---

### Use Case 3: Risk-Based Portfolio Review

**Scenario:** Monthly executive review needs dashboard showing portfolio health.

**Solution:**
```python
# Get summary statistics
summary = requests.get("/api/v1/feasibility-reports/summary").json()

# Calculate portfolio health metrics
total_projects = sum(s['project_count'] for s in summary)
feasible_projects = sum(
    s['project_count'] 
    for s in summary 
    if s['feasibility_rating'] in ['HIGHLY_FEASIBLE', 'FEASIBLE']
)
feasibility_rate = (feasible_projects / total_projects) * 100

# Get infeasible projects needing action
infeasible = requests.get("/api/v1/feasibility-reports/infeasible").json()

print(f"Portfolio Health: {feasibility_rate:.1f}% feasible")
print(f"Projects requiring action: {len(infeasible)}")
```

---

### Use Case 4: Alternative Site Comparison

**Scenario:** Three potential sites for new hospital. Need objective comparison.

**Solution:**
1. Generate reports for all 3 sites with same project type
2. Compare composite scores, cost estimates, population served
3. Review key risks for each site
4. Select site with best feasibility + cost-effectiveness balance

**Comparison Table:**

| Site | Rating | Score | Pop Served | Cost | Cost/Person | Key Risk |
|------|--------|-------|-----------|------|-------------|----------|
| A | HIGHLY_FEASIBLE | 81.2 | 52,000 | $16.2M | $312 | None |
| B | FEASIBLE | 72.5 | 48,000 | $14.8M | $308 | Moderate soil risk |
| C | CONDITIONALLY_FEASIBLE | 58.3 | 35,000 | $18.5M | $529 | Poor connectivity |

**Decision:** Select Site A - Highest feasibility, most population served, acceptable cost/person ratio

---

## Best Practices

### 1. Analysis Radius Selection

Choose analysis radius based on project type and service area:

| Project Type | Recommended Radius | Rationale |
|--------------|-------------------|-----------|
| School | 1,000-2,000m | Walking distance for students |
| Hospital | 5,000-10,000m | Healthcare service catchment |
| Park | 500-1,000m | Local recreation |
| Water/Sewer Facility | 10,000-15,000m | Utility service area |
| Commercial | 2,000-3,000m | Customer draw area |

**Too small:** Underestimates demand  
**Too large:** Includes irrelevant population

### 2. Interpreting Confidence Scores

| Confidence | Interpretation | Action |
|-----------|---------------|---------|
| ≥0.75 | High confidence | Use ratings for decision-making |
| 0.50-0.74 | Medium confidence | Acceptable for preliminary decisions |
| 0.25-0.49 | Low confidence | Supplement with additional analysis |
| <0.25 | Very low | Do not use for decisions |

### 3. Cost Estimate Accuracy

Feasibility engine cost estimates are **preliminary** (±30% accuracy):

- ✅ **Use for:** Budget planning, alternative comparison, go/no-go decisions
- ❌ **Don't use for:** Final budgeting, procurement, detailed engineering

Always conduct detailed cost estimating after feasibility approval.

### 4. Rating Interpretation

**Don't rely solely on rating:**
- **Review key_risks**: Understand critical issues
- **Check confidence**: Ensure data quality
- **Examine demand_score**: Validate population benefit
- **Compare alternatives**: Relative ranking more important than absolute score

### 5. When to Re-Analyze

Trigger re-analysis when:
- ✅ Project location changes
- ✅ Project type/scope changes
- ✅ >6 months since last analysis (population/urban context evolve)
- ✅ New infrastructure constructed nearby
- ✅ Environmental anomalies detected (floods, heat events)

### 6. Handling CONDITIONALLY_FEASIBLE

Projects rated CONDITIONALLY_FEASIBLE (40-59 score) require mitigation:

**Steps:**
1. Identify specific risks from `key_risks` array
2. Develop mitigation strategies:
   - Low demand → Market study, phased development
   - Soil risk → Geotechnical investigation, foundation design
   - Poor connectivity → Road improvements, transit access
   - Environmental → Impact assessment, mitigation plan
3. Re-analyze after mitigation planning to see if rating improves

---

## Troubleshooting

### Problem 1: Low Confidence Scores (<0.5)

**Symptoms:**
- Confidence field < 0.5
- Status fields show "unavailable" or "fallback_analysis"

**Causes:**
- Missing data in source tables (projects, nasa_ndvi, etc.)
- Integration engines unavailable (site_suitability, forecasting)
- Recent project with no historical data

**Solutions:**
1. Check database for required data:
   ```sql
   SELECT COUNT(*) FROM projects WHERE id = 'project-uuid';
   SELECT COUNT(*) FROM nasa_ndvi WHERE ST_DWithin(...);
   ```
2. Verify integration engines are loaded:
   ```bash
   curl /api/v1/feasibility-reports/health
   # Check engine_available and database_available flags
   ```
3. Supplement with manual data entry if critical

---

### Problem 2: Unexpected NOT_FEASIBLE Rating

**Symptoms:**
- Expected feasible project rated NOT_FEASIBLE
- Rating score < 40

**Debugging Steps:**
1. **Check demand_score**: If <40, demand is weak
   - Review population_within_radius
   - Check service_gap (ADEQUATE_SERVICE means no need)
   - Verify analysis_radius is appropriate

2. **Check site_suitability_score**: If 0, site is unsuitable (automatic NOT_FEASIBLE)
   - Review soil_risk and flood_risk
   - Examine identified_risks array
   - May need alternative location

3. **Examine key_risks**: Look for blocking issues
   - CRITICAL soil/flood risks
   - Very low demand (<5000 population)
   - Poor connectivity + low demand combination

**Resolution:**
- If demand issue: Consider larger service radius or alternative project type
- If site issue: Evaluate alternative locations
- If both: Project may genuinely be infeasible

---

### Problem 3: Cost Estimates Seem Too High/Low

**Symptoms:**
- estimated_total_cost doesn't match expectations
- cost_breakdown_pct shows unusual distribution

**Causes:**
- High site risks driving up land_preparation_cost or environmental_mitigation_cost
- Project type base cost may not match local market
- Infrastructure connection distance inflating costs

**Investigation:**
```json
// Review cost breakdown detail
{
  "base_construction_cost": 3000000,      // Check: Is base reasonable for project type?
  "land_preparation_cost": 720000,        // High = soil/flood risks present
  "infrastructure_connection_cost": 650000, // High = far from utilities
  "environmental_mitigation_cost": 450000, // High = sensitive area
  "contingency": 723000                    // Always 15%
}
```

**Solutions:**
- **Too high:** May reflect real risks - validate with subject matter experts
- **Too low:** May indicate missing risk factors - supplement with local knowledge
- **Adjust expectations:** Remember this is preliminary (±30% accuracy)

---

### Problem 4: Empty or Null Recommendations

**Symptoms:**
- recommendations array is empty or contains only generic advice

**Causes:**
- Data unavailability preventing detailed analysis
- REQUIRES_FURTHER_STUDY rating (insufficient data)

**Solutions:**
1. Check confidence score - if <0.3, data is insufficient
2. Review demand_analysis, location_analysis for "status": "unavailable"
3. Ensure required data sources are populated
4. If data truly unavailable, accept that detailed recommendations require more information

---

### Problem 5: Analysis Takes Too Long (>30 seconds)

**Symptoms:**
- Request times out
- analysis_duration_seconds > 30

**Causes:**
- Very large analysis_radius (>20km)
- Database query performance issues
- Integration engine availability problems

**Solutions:**
1. **Reduce analysis_radius**: Start with smaller radius, increase if needed
2. **Check database indexes**: Verify spatial indexes exist and are functional
   ```sql
   SELECT * FROM pg_indexes WHERE tablename = 'projects';
   ```
3. **Review engine health**: Check if integration engines are responding
   ```bash
   curl /api/v1/feasibility-reports/health
   # Look for avg_analysis_time_seconds - should be 8-15s
   ```

---

## Conclusion

The **Feasibility Intelligence Engine** transforms infrastructure project planning from a weeks-long manual process into an automated, data-driven analysis completed in seconds. By integrating demand analysis, site suitability, urban context, environmental impact, and cost estimation, it provides decision-makers with objective, comprehensive feasibility assessments.

### Key Takeaways

✅ **Fast & Accurate**: Generate preliminary feasibility studies in 8-15 seconds with 60-75% confidence  
✅ **Comprehensive**: Analyzes 5 critical dimensions with weighted scoring  
✅ **Actionable**: Clear go/no-go recommendations with specific risk mitigation guidance  
✅ **Cost-Effective**: Identify infeasible projects early, saving millions in avoided investigation costs  
✅ **Data-Driven**: Objective composite scoring eliminates bias from feasibility decisions

### Next Steps

1. **Generate your first report**: Pick a project and call the API
2. **Review portfolio**: Query existing projects to identify highly feasible opportunities
3. **Integrate into workflow**: Add feasibility analysis as mandatory pre-design step
4. **Monitor trends**: Use summary statistics to track portfolio health over time

### Support & Feedback

For technical support, integration assistance, or feature requests:
- **Email:** digital-employees-support@example.com
- **Documentation:** https://docs.digital-employees.com/feasibility-intelligence
- **API Status:** https://status.digital-employees.com

---

**Document Version:** 1.0  
**Last Updated:** March 5, 2026  
**Engine Version:** Phase 23 - Feasibility Intelligence Engine  
**API Version:** v1

