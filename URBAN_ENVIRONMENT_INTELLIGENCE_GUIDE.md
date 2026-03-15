# 🌳 Urban and Environmental Intelligence Engine
## Comprehensive Environmental Quality & Services Analysis for Cities and Municipalities

**Version:** 1.0.0 | **Phase:** 24 | **Status:** Production Ready

---

## 📋 Table of Contents

1. [Executive Overview](#executive-overview)
2. [Strategic Value](#strategic-value)
3. [Analysis Components](#analysis-components)
4. [Scoring Methodology](#scoring-methodology)
5. [Service Standards](#service-standards)
6. [API Endpoints](#api-endpoints)
7. [Complete Usage Examples](#complete-usage-examples)
8. [Recommendation System](#recommendation-system)
9. [Database Schema](#database-schema)
10. [Integration Patterns](#integration-patterns)
11. [Use Cases](#use-cases)
12. [Troubleshooting](#troubleshooting)

---

## 🎯 Executive Overview

The **Urban and Environmental Intelligence Engine** provides comprehensive environmental quality and urban services analysis for cities and municipalities. It evaluates five critical dimensions of urban health:

| Dimension | What We Measure | Key Metrics |
|-----------|-----------------|-------------|
| **🌳 Green Coverage** | Vegetation density, tree count, parks | Tree density, NDVI, green coverage % |
| **🌡️ Urban Heat** | Temperature distribution, heat islands | Average temperature, heat risk level |
| **💨 Environmental Quality** | Air quality, waste sites, hazards | Air Quality Index (AQI), pollution count |
| **🏥 Services Distribution** | Essential urban services availability | Schools, hospitals, parks per 10K population |
| **🚗 Accessibility** | Connectivity, distances, coverage gaps | Accessibility score, road density, service distances |

### Key Capabilities

✅ **Comprehensive Analysis**: 5 environmental and urban dimensions analyzed in parallel  
✅ **Evidence-Based Scoring**: Environmental score (0-100) and Urban Quality score (0-100)  
✅ **Actionable Recommendations**: Up to 10 recommendations with priority actions  
✅ **Real-Time Data**: Leverages NASA NDVI, spatial anomalies, and project databases  
✅ **Standards-Based**: Compares service ratios against international standards  
✅ **Gap Identification**: Identifies critical service coverage gaps automatically

---

## 💡 Strategic Value

### For Urban Planners
- **Evidence-Based Planning**: Data-driven insights for urban development decisions
- **Service Optimization**: Identify underserved areas requiring new facilities
- **Environmental Protection**: Monitor and improve green coverage and air quality
- **Heat Mitigation**: Detect urban heat islands and prioritize cooling strategies

### For Municipal Leaders
- **Resource Allocation**: Direct investments to areas with greatest need
- **Performance Tracking**: Monitor environmental and service quality over time
- **Citizen Well-Being**: Improve quality of life through targeted interventions
- **Sustainability Goals**: Track progress toward environmental targets

### For Infrastructure Departments
- **Facility Planning**: Determine optimal locations for new schools, hospitals, parks
- **Network Optimization**: Improve road connectivity in poorly served areas
- **Accessibility Enhancement**: Reduce travel distances to essential services
- **Environmental Compliance**: Ensure air quality and environmental standards are met

---

## 🔬 Analysis Components

### 1. 🌳 Green Coverage Analysis

**Purpose**: Assess vegetation density, tree coverage, and green spaces availability

#### Data Sources
- **NASA NDVI Table**: Normalized Difference Vegetation Index satellite data (90-day window)
- **Projects Table**: Parks, green spaces, recreation facilities

#### Metrics Calculated

| Metric | Description | Formula |
|--------|-------------|---------|
| **Tree Count** | Estimated number of trees | High NDVI observations × 15 trees |
| **Tree Density** | Trees per square kilometer | Tree count / Area (km²) |
| **Parks Count** | Number of parks and green spaces | Count from projects table |
| **Green Coverage %** | Percentage of area with vegetation | (High + Moderate NDVI) / Total × 100 |
| **Average NDVI** | Mean vegetation index | AVG(ndvi_value) |
| **Vegetation Quality** | Overall vegetation health | Multi-factor score (EXCELLENT to VERY_POOR) |

#### NDVI Interpretation

```
NDVI Range    | Vegetation Level  | Trees per Observation | Quality Factor
------------- | ----------------- | --------------------- | ---------------
> 0.7         | Excellent         | ~20 trees             | 40 points
0.6 - 0.7     | High              | ~15 trees             | 30 points
0.4 - 0.6     | Moderate          | ~8 trees              | 20 points
0.3 - 0.4     | Low               | ~3 trees              | 10 points
< 0.3         | Very Low          | < 2 trees             | 5 points
```

#### Vegetation Quality Assessment

**Formula**: NDVI Component (40pts) + Coverage Component (35pts) + Density Component (25pts)

**NDVI Component (0-40 points)**:
- NDVI > 0.7: 40 points (Excellent)
- NDVI > 0.5: 30 points (Good)
- NDVI > 0.3: 20 points (Moderate)
- NDVI ≤ 0.3: 10 points (Poor)

**Coverage Component (0-35 points)**:
- Coverage > 50%: 35 points (Excellent)
- Coverage > 30%: 25 points (Good)
- Coverage > 15%: 15 points (Fair)
- Coverage ≤ 15%: 5 points (Poor)

**Tree Density Component (0-25 points)**:
- Density > 500 trees/km²: 25 points
- Density > 200 trees/km²: 18 points
- Density > 100 trees/km²: 10 points
- Density ≤ 100 trees/km²: 5 points

**Quality Levels**:
- **EXCELLENT**: Total ≥ 80 points
- **GOOD**: Total ≥ 65 points
- **FAIR**: Total ≥ 45 points
- **POOR**: Total ≥ 25 points
- **VERY_POOR**: Total < 25 points

---

### 2. 🌡️ Urban Heat Analysis

**Purpose**: Identify heat islands, assess temperature risks, and prioritize cooling strategies

#### Data Sources
- **Spatial Anomalies Table**: Urban heat island detections (90-day window)
- **Fallback**: Assumes 25°C average, 35°C max if no data available

#### Metrics Calculated

| Metric | Description | Range |
|--------|-------------|-------|
| **Average Temperature** | Mean land surface temperature (°C) | 15-50°C |
| **Max Temperature** | Peak temperature detected | 20-60°C |
| **Temperature Variability** | Standard deviation of temperatures | 0-20°C |
| **Heat Risk Level** | Overall heat risk classification | NONE to CRITICAL |
| **Heat Islands Detected** | Number of heat island locations | 0-50+ |

#### Heat Risk Assessment

**Formula**: Avg Temp (40pts) + Max Temp (30pts) + Heat Islands (20pts) + Variability (10pts)

**Average Temperature Component (0-40 points)**:
```python
if avg_temp > 35°C:  40 points  # CRITICAL
if avg_temp > 30°C:  30 points  # HIGH
if avg_temp > 25°C:  15 points  # MODERATE
if avg_temp ≤ 25°C:   5 points  # LOW
```

**Max Temperature Component (0-30 points)**:
```python
if max_temp > 45°C:  30 points  # EXTREME
if max_temp > 40°C:  20 points  # HIGH
if max_temp > 35°C:  10 points  # MODERATE
if max_temp ≤ 35°C:   5 points  # NORMAL
```

**Heat Islands Component (0-20 points)**:
```python
if heat_islands > 5:  20 points  # MANY
if heat_islands > 2:  10 points  # SEVERAL
if heat_islands ≤ 2:   5 points  # FEW
```

**Variability Component (0-10 points)**:
```python
if variability > 10°C:  10 points  # HIGH
if variability > 5°C:    5 points  # MODERATE
if variability ≤ 5°C:    2 points  # LOW
```

**Risk Levels**:
- **CRITICAL**: Score ≥ 80 (Immediate action required)
- **HIGH**: Score ≥ 60 (Action needed soon)
- **MODERATE**: Score ≥ 40 (Monitor closely)
- **LOW**: Score ≥ 20 (Acceptable)
- **NONE**: Score < 20 (Optimal)

---

### 3. 💨 Environmental Quality Analysis

**Purpose**: Assess air quality, pollution levels, waste sites, and environmental hazards

#### Data Sources
- **Spatial Anomalies Table**: air_pollution, water_pollution, soil_contamination, environmental_hazard, vegetation_stress
- **Projects Table**: Waste sites, landfills, dumps

#### Air Quality Index (AQI) Calculation

**Formula**: Base 50 + (CRITICAL anomalies × 100) + (HIGH anomalies × 50) + (MODERATE anomalies × 20)

**AQI Categories**:
```
AQI Range     | Category                  | Health Impact
------------- | ------------------------- | ---------------
0 - 50        | GOOD                      | No health concerns
51 - 100      | MODERATE                  | Acceptable for most people
101 - 150     | UNHEALTHY_SENSITIVE       | Sensitive groups may be affected
151 - 200     | UNHEALTHY                 | Everyone may experience effects
201 - 300     | VERY_UNHEALTHY            | Health alert - serious effects
301 - 500     | HAZARDOUS                 | Emergency conditions
```

#### Environmental Quality Scoring

**Formula**: Start at 100, then deduct points

**Deductions**:
- **AQI Impact (max -40 points)**:
  - AQI > 200: -40 points (VERY_UNHEALTHY)
  - AQI > 150: -30 points (UNHEALTHY)
  - AQI > 100: -20 points (UNHEALTHY_SENSITIVE)
  - AQI > 50: -10 points (MODERATE)

- **Waste Sites (max -20 points)**:
  - Each waste site: -5 points (cap at 20)

- **Environmental Hazards (max -30 points)**:
  - Each CRITICAL hazard: -10 points
  - Each HIGH hazard: -5 points
  - Cap at -30 total

**Quality Levels**:
- **EXCELLENT**: Score ≥ 80
- **GOOD**: Score ≥ 65
- **FAIR**: Score ≥ 45
- **POOR**: Score ≥ 25
- **VERY_POOR**: Score < 25

---

### 4. 🏥 Services Distribution Analysis

**Purpose**: Evaluate availability and distribution of essential urban services

#### Service Types Analyzed

| Service Category | Asset Types | Standard per 10K | Distance Standard |
|-----------------|-------------|------------------|-------------------|
| **Schools** | school, education | 2.0 | 1,000m (1 km) |
| **Hospitals** | hospital, medical, health_facility | 0.5 | 5,000m (5 km) |
| **Parks** | park, recreation, green_space | 1.5 | 500m (0.5 km) |
| **Water Facilities** | water_facility, water_treatment | 0.2 | 15,000m (15 km) |
| **Sewer Facilities** | sewer, wastewater, sewer_facility | 0.2 | - |
| **Public Transport** | bus_station, metro_station, transit | varies | 800m |

#### Service Ratio Calculation

```python
Service Ratio = (Facility Count / (Population / 10,000))
```

**Example**:
- Area population: 50,000
- Schools count: 8
- Schools ratio = 8 / (50,000 / 10,000) = 8 / 5 = 1.6 per 10K

#### Coverage Assessment

For each service type, compare actual ratio to standard:

```python
Ratio / Standard = Coverage Factor

Coverage Factor ≥ 1.2  →  EXCELLENT
Coverage Factor ≥ 0.8  →  ADEQUATE
Coverage Factor ≥ 0.5  →  INSUFFICIENT
Coverage Factor < 0.5  →  CRITICAL_GAP
```

**Coverage Levels**:
- **EXCELLENT**: Exceeds standards by 20%+
- **ADEQUATE**: Meets 80-120% of standard
- **INSUFFICIENT**: 50-80% of standard (improvement needed)
- **CRITICAL_GAP**: < 50% of standard (urgent action required)

#### Population Estimation

If population data not available:
```python
Estimated Population = Area (km²) × 2,000 people/km²
```

---

### 5. 🚗 Accessibility Analysis

**Purpose**: Evaluate road connectivity, service accessibility, and identify coverage gaps

#### Road Connectivity Assessment

**Road Density** = Roads Count / Area (km²)

**Connectivity Levels**:
```
Density (roads/km²) | Connectivity Level | Description
------------------- | ------------------ | ------------
> 20                | EXCELLENT          | Urban core, high accessibility
10 - 20             | GOOD               | Well-connected areas
5 - 10              | MODERATE           | Average connectivity
< 5                 | POOR               | Sparse road network
```

#### Service Distance Analysis

Calculate distance to nearest facility for each service type:

```sql
MIN(ST_Distance(area_centroid, facility_location))
```

**Distance Standards** (max acceptable distance):
- School: 1,000m (1 km)
- Hospital: 5,000m (5 km)
- Park: 500m (0.5 km)
- Water Facility: 15,000m (15 km)
- Public Transport: 800m

#### Service Gap Identification

**Gap Types**:

1. **Distance Gaps**:
   - CRITICAL: Distance > 2× standard
   - Gap: Distance > 1× standard

2. **Coverage Gaps**:
   - Service coverage is CRITICAL_GAP or INSUFFICIENT

**Example Gaps**:
```
"Nearest school 2.5 km away (standard: 1 km) - CRITICAL distance gap"
"Hospitals: CRITICAL_GAP coverage - urgent action required"
```

#### Accessibility Score Calculation

**Formula**: Start at 100, then deduct points

**Deductions**:
- **Road Connectivity**:
  - POOR: -30 points
  - MODERATE: -15 points
  - GOOD: -5 points
  - EXCELLENT: 0 points

- **Service Distances** (for each service):
  - Distance > 2× standard: -15 points
  - Distance > 1× standard: -8 points

- **Coverage Gaps**:
  - Each CRITICAL gap: -10 points
  - Each other gap: -5 points

**Accessibility Levels**:
- **EXCELLENT**: Score 80-100
- **GOOD**: Score 65-79
- **FAIR**: Score 45-64
- **POOR**: Score 25-44
- **VERY_POOR**: Score < 25

---

## 📊 Scoring Methodology

### Environmental Score (0-100)

Measures overall environmental health of the area.

**Formula**:
```python
Environmental Score = Green Coverage (40%) + Heat Inverse (30%) + Environmental Quality (30%)
```

**Components**:

1. **Green Coverage Component (0-40 points)**:
   ```python
   if green_coverage_pct > 40%:  40 points
   if green_coverage_pct > 25%:  30 points
   if green_coverage_pct > 15%:  20 points
   if green_coverage_pct ≤ 15%:  10 points
   ```

2. **Heat Component (0-30 points)** - INVERSE scoring:
   ```python
   NONE risk:      30 points  (best)
   LOW risk:       22 points
   MODERATE risk:  15 points
   HIGH risk:       8 points
   CRITICAL risk:   0 points  (worst)
   ```

3. **Environmental Quality Component (0-30 points)**:
   ```python
   EXCELLENT:  30 points
   GOOD:       22 points
   FAIR:       15 points
   POOR:        8 points
   VERY_POOR:   0 points
   ```

**Score Interpretation**:
- **80-100**: Excellent environmental conditions
- **65-79**: Good environmental health
- **45-64**: Fair conditions, improvements recommended
- **25-44**: Poor conditions, action needed
- **0-24**: Critical environmental issues

---

### Urban Quality Score (0-100)

Measures quality and accessibility of urban services.

**Formula**:
```python
Urban Quality Score = Services (40%) + Accessibility (35%) + Parks (25%)
```

**Components**:

1. **Services Component (0-40 points)**:
   ```python
   # For each service type (schools, hospitals, parks, water, sewer, transport):
   if coverage == EXCELLENT:    +10 points
   if coverage == ADEQUATE:     +6 points
   if coverage == INSUFFICIENT: +3 points
   if coverage == CRITICAL_GAP: +0 points
   
   # Maximum 40 points total
   ```

2. **Accessibility Component (0-35 points)**:
   ```python
   Accessibility Points = (Accessibility Score / 100) × 35
   ```

3. **Parks Component (0-25 points)**:
   ```python
   if parks_count > 10:  25 points
   if parks_count > 5:   18 points
   if parks_count > 2:   10 points
   if parks_count ≤ 2:    5 points
   ```

**Score Interpretation**:
- **80-100**: Excellent service availability and accessibility
- **65-79**: Good urban services
- **45-64**: Adequate services, some gaps
- **25-44**: Poor service coverage, improvements needed
- **0-24**: Critical service deficiencies

---

## 📏 Service Standards

### International Standards (per 10,000 population)

Based on WHO, UN-Habitat, and international urban planning guidelines:

| Service | Standard per 10K | Minimum per 10K | Optimal per 10K |
|---------|------------------|-----------------|-----------------|
| **Schools** | 2.0 | 1.5 | 2.5 |
| **Hospitals/Clinics** | 0.5 | 0.3 | 0.8 |
| **Parks** | 1.5 | 1.0 | 2.0 |
| **Water Facilities** | 0.2 | 0.1 | 0.3 |
| **Sewer Facilities** | 0.2 | 0.1 | 0.3 |

### Regional Adaptations

Standards can be adjusted based on:
- **Urban Density**: Higher density areas may need fewer facilities per capita but must maintain accessibility
- **Climate**: Arid regions may need different green coverage targets
- **Economic Level**: Developing areas may have phased targets
- **Cultural Context**: Service priorities may vary by region

---

## 🔌 API Endpoints

### 1. Complete Environmental Analysis

**Endpoint**: `GET /api/v1/areas/{area_id}/environmental-analysis`

**Description**: Comprehensive analysis of all 5 environmental and urban dimensions

**Parameters**:
- `area_id` (path, required): Area/project identifier
- `buffer_meters` (query, optional): Buffer radius in meters (500-50,000), default: 5000
- `save_to_database` (query, optional): Save results to database, default: true

**cURL Example**:
```bash
curl -X GET "http://localhost:8000/api/v1/areas/CITY_001/environmental-analysis?buffer_meters=5000&save_to_database=true" \
  -H "accept: application/json"
```

**Response Structure**:
```json
{
  "analysis_id": "uuid-here",
  "area_id": "CITY_001",
  "area_name": "Downtown District",
  "area_size_km2": 12.5,
  "green_coverage": {
    "tree_count": 2850,
    "tree_density_per_km2": 228.0,
    "parks_count": 8,
    "green_coverage_percentage": 32.5,
    "average_ndvi": 0.58,
    "vegetation_quality": "GOOD",
    "green_space_ratio": 0.15,
    "confidence": 0.75
  },
  "urban_heat": {
    "average_temperature_celsius": 27.3,
    "max_temperature_celsius": 38.5,
    "temperature_variability": 6.2,
    "heat_risk_level": "MODERATE",
    "heat_islands_detected": 3,
    "heat_island_locations": [
      {
        "location_wkt": "POINT(46.7121 24.6774)",
        "severity": "HIGH",
        "temperature_celsius": 38.5,
        "confidence_score": 0.85
      }
    ],
    "confidence": 0.65
  },
  "environmental_quality": {
    "air_quality_index": 95.0,
    "air_quality_category": "MODERATE",
    "waste_sites_nearby": 2,
    "environmental_hazards": 1,
    "quality_level": "GOOD",
    "anomalies_detected": 8,
    "major_issues": [
      {
        "issue_type": "air_pollution",
        "severity": "MODERATE",
        "location_wkt": "POINT(46.7156 24.6802)",
        "description": "Elevated PM2.5 levels detected",
        "confidence_score": 0.72
      }
    ],
    "confidence": 0.70
  },
  "services_distribution": {
    "schools_count": 12,
    "hospitals_count": 3,
    "parks_count": 8,
    "water_facilities_count": 2,
    "sewer_facilities_count": 3,
    "public_transport_stations": 15,
    "total_services": 43,
    "service_density_per_km2": 3.44,
    "estimated_population": 25000,
    "service_ratios_per_10k": {
      "schools": 1.92,
      "hospitals": 0.48,
      "parks": 1.28,
      "water_facilities": 0.32,
      "sewer_facilities": 0.48,
      "public_transport": 2.40
    },
    "coverage_assessment": {
      "schools": "ADEQUATE",
      "hospitals": "ADEQUATE",
      "parks": "INSUFFICIENT",
      "water_facilities": "EXCELLENT",
      "sewer_facilities": "EXCELLENT",
      "public_transport": "EXCELLENT"
    },
    "confidence": 0.80
  },
  "accessibility": {
    "accessibility_score": 68.0,
    "accessibility_level": "GOOD",
    "road_connectivity": "GOOD",
    "average_distances_to_services": {
      "school_distance_m": 850.0,
      "hospital_distance_m": 3200.0,
      "park_distance_m": 420.0
    },
    "service_coverage_gaps": [
      "Parks: INSUFFICIENT coverage - improve distribution"
    ],
    "confidence": 0.75
  },
  "environmental_score": 68.5,
  "urban_quality_score": 72.3,
  "recommendations": [
    "🌱 Expand tree planting programs to improve green coverage",
    "🌡️ Monitor 3 detected urban heat island locations",
    "📍 Improve parks distribution to meet community needs",
    "🚗 Good accessibility detected - maintain current standards"
  ],
  "priority_actions": [
    {
      "priority": 2,
      "urgency": "MODERATE",
      "category": "green_coverage",
      "action": "Expand tree planting in low-vegetation zones",
      "expected_impact": "Increase green coverage from 32.5% to 40%+"
    },
    {
      "priority": 2,
      "urgency": "MODERATE",
      "category": "services",
      "action": "Add 2-3 new parks in underserved areas",
      "expected_impact": "Achieve adequate parks coverage"
    }
  ],
  "buffer_meters": 5000,
  "analysis_duration_seconds": 3.42,
  "analyzed_at": "2025-02-24T10:30:45.123456Z",
  "status": "success"
}
```

---

### 2. Urban Services Analysis

**Endpoint**: `GET /api/v1/areas/{area_id}/urban-services-analysis`

**Description**: Focused analysis of urban services distribution and accessibility

**Parameters**:
- `area_id` (path, required): Area/project identifier
- `buffer_meters` (query, optional): Buffer radius in meters (500-50,000), default: 5000
- `save_to_database` (query, optional): Save results to database, default: true

**cURL Example**:
```bash
curl -X GET "http://localhost:8000/api/v1/areas/CITY_002/urban-services-analysis?buffer_meters=3000" \
  -H "accept: application/json"
```

**Response Structure**:
```json
{
  "analysis_id": "uuid-here",
  "area_id": "CITY_002",
  "area_name": "Residential Zone B",
  "area_size_km2": 8.2,
  "services_distribution": {
    "schools_count": 6,
    "hospitals_count": 1,
    "parks_count": 3,
    "water_facilities_count": 1,
    "sewer_facilities_count": 1,
    "public_transport_stations": 5,
    "total_services": 17,
    "service_density_per_km2": 2.07,
    "estimated_population": 16400,
    "service_ratios_per_10k": {
      "schools": 1.83,
      "hospitals": 0.30,
      "parks": 0.91,
      "water_facilities": 0.30,
      "sewer_facilities": 0.30,
      "public_transport": 1.52
    },
    "coverage_assessment": {
      "schools": "ADEQUATE",
      "hospitals": "INSUFFICIENT",
      "parks": "INSUFFICIENT",
      "water_facilities": "EXCELLENT",
      "sewer_facilities": "EXCELLENT",
      "public_transport": "ADEQUATE"
    },
    "confidence": 0.80
  },
  "accessibility": {
    "accessibility_score": 58.0,
    "accessibility_level": "FAIR",
    "road_connectivity": "MODERATE",
    "average_distances_to_services": {
      "school_distance_m": 1200.0,
      "hospital_distance_m": 6500.0,
      "park_distance_m": 750.0
    },
    "service_coverage_gaps": [
      "Hospital distance 6.5 km exceeds standard of 5 km",
      "Hospitals: INSUFFICIENT coverage - improve distribution",
      "Parks: INSUFFICIENT coverage - improve distribution"
    ],
    "confidence": 0.75
  },
  "buffer_meters": 3000,
  "analyzed_at": "2025-02-24T10:35:22.987654Z",
  "status": "success"
}
```

---

### 3. Critical Environmental Areas

**Endpoint**: `GET /api/v1/environmental-analysis/critical-areas`

**Description**: List areas with critical environmental conditions requiring immediate attention

**Parameters**:
- `limit` (query, optional): Maximum number of results (1-100), default: 20

**cURL Example**:
```bash
curl -X GET "http://localhost:8000/api/v1/environmental-analysis/critical-areas?limit=10" \
  -H "accept: application/json"
```

**Response Structure**:
```json
[
  {
    "area_id": "CITY_005",
    "area_name": "Industrial District",
    "priority_level": 1,
    "primary_issue": "POOR_AIR_QUALITY",
    "environmental_score": 32.5,
    "urban_quality_score": 45.8,
    "heat_risk_level": "HIGH",
    "air_quality_index": 185.0,
    "critical_gaps_count": 2,
    "analysis_date": "2025-02-23T14:20:15.123456Z"
  },
  {
    "area_id": "CITY_012",
    "area_name": "Suburban Area C",
    "priority_level": 1,
    "primary_issue": "LOW_GREEN_COVERAGE",
    "environmental_score": 28.0,
    "urban_quality_score": 52.3,
    "heat_risk_level": "MODERATE",
    "air_quality_index": 78.0,
    "critical_gaps_count": 3,
    "analysis_date": "2025-02-22T09:45:30.654321Z"
  }
]
```

---

### 4. Environmental Summary Statistics

**Endpoint**: `GET /api/v1/environmental-analysis/summary`

**Description**: System-wide environmental analysis statistics

**cURL Example**:
```bash
curl -X GET "http://localhost:8000/api/v1/environmental-analysis/summary" \
  -H "accept: application/json"
```

**Response Structure**:
```json
{
  "total_areas_analyzed": 45,
  "total_analyses": 128,
  "analyses_last_30_days": 62,
  "avg_environmental_score": 64.2,
  "avg_urban_quality_score": 58.7,
  "critical_heat_risk_areas": 8,
  "poor_air_quality_areas": 12,
  "low_green_coverage_areas": 15,
  "total_service_gaps": 87,
  "areas_with_critical_gaps": 23,
  "latest_analysis_date": "2025-02-24T10:30:45.123456Z"
}
```

---

### 5. Health Check

**Endpoint**: `GET /api/v1/environmental-analysis/health`

**Description**: Check health status of Urban & Environmental Intelligence Engine

**cURL Example**:
```bash
curl -X GET "http://localhost:8000/api/v1/environmental-analysis/health" \
  -H "accept: application/json"
```

**Response Structure**:
```json
{
  "status": "healthy",
  "engine_available": true,
  "database_available": true,
  "total_analyses": 128,
  "latest_analysis_date": "2025-02-24T10:30:45.123456Z",
  "timestamp": "2025-02-24T11:15:30.789012Z"
}
```

---

## 💡 Complete Usage Examples

### Example 1: New Development Site - Initial Assessment

**Scenario**: Evaluating environmental and service conditions for a proposed residential development

**API Call**:
```bash
curl -X GET "http://localhost:8000/api/v1/areas/DEV_SITE_A1/environmental-analysis?buffer_meters=3000" \
  -H "accept: application/json"
```

**Analysis Results**:
- **Environmental Score**: 42.5 (Poor - intervention needed)
- **Urban Quality Score**: 38.0 (Poor - major service gaps)

**Key Findings**:
- Green Coverage: 12% (Target: 25%+) - CRITICAL
- Heat Risk: MODERATE (avg 28.5°C, 2 heat islands detected)
- Air Quality: MODERATE (AQI: 95)
- Schools: CRITICAL_GAP (0.8 per 10K, need 2.0)
- Hospitals: INSUFFICIENT (0.3 per 10K, need 0.5)
- Accessibility: POOR (score 38, limited road connectivity)

**Priority Actions**:
1. **CRITICAL** - Construct 8-10 new schools (estimated 40,000 population)
2. **HIGH** - Add 2-3 hospitals/clinics
3. **HIGH** - Launch tree planting initiative (target: 3,500 trees)
4. **MODERATE** - Improve road network (increase connectivity from POOR to GOOD)
5. **MODERATE** - Create 6-8 new parks

**Decision**: Development should proceed WITH conditions:
- Reserve 25% of land for green spaces and parks
- Include 2 schools and 1 clinic in development plan
- Implement tree planting program before construction
- Design road network with GOOD connectivity standard

---

### Example 2: Existing City District - Environmental Improvement Plan

**Scenario**: City wants to improve environmental quality in an established district

**API Call**:
```bash
curl -X GET "http://localhost:8000/api/v1/areas/DOWNTOWN_01/environmental-analysis?buffer_meters=5000" \
  -H "accept: application/json"
```

**Analysis Results**:
- **Environmental Score**: 55.8 (Fair - improvements recommended)
- **Urban Quality Score**: 72.5 (Good - maintain standards)

**Key Findings**:
- Green Coverage: 22% (Below target of 30%)
- Heat Risk: MODERATE (avg 27°C, 3 heat islands)
- Air Quality: MODERATE (AQI: 105 - sensitive groups affected)
- Services: Generally ADEQUATE, parks INSUFFICIENT
- Accessibility: GOOD (score 72)

**Recommendations**:
1. 🌱 Expand tree planting - add 1,200 trees to reach 25% coverage
2. 🌡️ Implement heat mitigation in 3 heat island zones (green roofs, shading)
3. 💨 Reduce emissions through traffic management (target: AQI < 100)
4. 🏞️ Create 3 new parks in underserved areas
5. 🚗 Maintain current good accessibility standards

**5-Year Improvement Plan**:
- **Year 1**: Plant 400 trees, create 1 new park
- **Year 2**: Install green roofs on 20 buildings, plant 400 trees
- **Year 3**: Implement traffic emission controls, create 2 parks, plant 400 trees
- **Year 4**: Expand green corridors to connect parks
- **Year 5**: Final assessment, target Environmental Score > 70

**Budget Estimate**: $8.5M over 5 years
**Expected Outcomes**:
- Green coverage: 22% → 32%
- Heat risk: MODERATE → LOW
- AQI: 105 → 85 (MODERATE → GOOD)
- Environmental score: 55.8 → 72.0

---

### Example 3: Infrastructure Gap Analysis for Municipality

**Scenario**: Municipality needs to identify service coverage gaps across all districts

**API Call 1** - Get critical areas:
```bash
curl -X GET "http://localhost:8000/api/v1/environmental-analysis/critical-areas?limit=20" \
  -H "accept: application/json"
```

**API Call 2** - Get overall summary:
```bash
curl -X GET "http://localhost:8000/api/v1/environmental-analysis/summary" \
  -H "accept: application/json"
```

**Summary Results** (45 districts analyzed):
- Average Environmental Score: 64.2 (Good overall)
- Average Urban Quality Score: 58.7 (Fair - gaps exist)
- Critical Heat Risk Areas: 8 districts
- Poor Air Quality: 12 districts
- Low Green Coverage: 15 districts
- Total Service Gaps: 87 gaps across all districts
- Areas with Critical Gaps: 23 districts (51%)

**Critical Areas Identified** (Priority 1):

| District | Primary Issue | Env Score | Urban Score | Critical Gaps |
|----------|---------------|-----------|-------------|---------------|
| District 05 | POOR_AIR_QUALITY | 32.5 | 45.8 | 2 |
| District 12 | LOW_GREEN_COVERAGE | 28.0 | 52.3 | 3 |
| District 18 | HIGH_HEAT_RISK | 38.5 | 48.2 | 2 |
| District 23 | MULTIPLE_ISSUES | 35.0 | 38.5 | 4 |
| District 31 | LOW_GREEN_COVERAGE | 30.5 | 55.0 | 1 |

**Gap Analysis by Service Type**:
```
Service          | Total Gaps | CRITICAL | INSUFFICIENT
---------------- | ---------- | -------- | ------------
Schools          | 18         | 8        | 10
Hospitals        | 15         | 6        | 9
Parks            | 22         | 5        | 17
Water            | 8          | 2        | 6
Sewer            | 12         | 4        | 8
Transport        | 12         | 3        | 9
TOTAL            | 87         | 28       | 59
```

**Infrastructure Investment Priorities**:

**Phase 1 (Next 2 years)** - Address CRITICAL gaps:
- 8 new schools in Districts 05, 12, 18, 23, 31, 34, 38, 42
- 6 new hospitals/clinics in Districts 05, 12, 23, 27, 34, 38
- 5 new parks in Districts 12, 18, 23, 31, 38
- 2 water facilities in Districts 27, 42
- 4 sewer facilities in Districts 05, 18, 31, 34
- 3 public transport upgrades in Districts 12, 23, 31
- **Estimated Cost**: $125M

**Phase 2 (Years 3-5)** - Address INSUFFICIENT gaps:
- 10 additional schools
- 9 additional clinics
- 17 additional parks
- 6 water facility upgrades
- 8 sewer infrastructure projects
- 9 transport network expansions
- **Estimated Cost**: $180M

**Environmental Improvements** (Parallel to infrastructure):
- District Heat Mitigation Program (8 districts): $15M
- Air Quality Improvement (12 districts): $22M
- Tree Planting Initiative (15 districts): $8M
- **Total Environmental Cost**: $45M

**Total 5-Year Investment**: $350M
**Expected Municipal-Wide Improvements**:
- Environmental Score: 64.2 → 75.0
- Urban Quality Score: 58.7 → 72.0
- Critical Gaps: 28 → 0
- Insufficient Gaps: 59 → 15

---

### Example 4: Comparative Analysis - Before/After Development

**Scenario**: Track environmental changes after major urban development project

**Initial Analysis** (Before Development - Jan 2023):
```bash
curl -X GET "http://localhost:8000/api/v1/areas/ZONE_C4/environmental-analysis"
```

**Results**:
```json
{
  "environmental_score": 48.5,
  "urban_quality_score": 42.0,
  "green_coverage": {
    "green_coverage_percentage": 18.0,
    "tree_count": 850,
    "vegetation_quality": "POOR"
  },
  "urban_heat": {
    "heat_risk_level": "HIGH",
    "average_temperature_celsius": 31.2,
    "heat_islands_detected": 5
  },
  "services_distribution": {
    "schools_count": 2,
    "hospitals_count": 0,
    "parks_count": 1,
    "coverage_assessment": {
      "schools": "CRITICAL_GAP",
      "hospitals": "CRITICAL_GAP",
      "parks": "CRITICAL_GAP"
    }
  },
  "accessibility": {
    "accessibility_score": 35.0,
    "accessibility_level": "POOR"
  }
}
```

**Follow-Up Analysis** (After Development - Feb 2025):
```bash
curl -X GET "http://localhost:8000/api/v1/areas/ZONE_C4/environmental-analysis"
```

**Results**:
```json
{
  "environmental_score": 71.5,
  "urban_quality_score": 78.0,
  "green_coverage": {
    "green_coverage_percentage": 35.0,
    "tree_count": 3200,
    "vegetation_quality": "GOOD"
  },
  "urban_heat": {
    "heat_risk_level": "MODERATE",
    "average_temperature_celsius": 27.8,
    "heat_islands_detected": 1
  },
  "services_distribution": {
    "schools_count": 8,
    "hospitals_count": 2,
    "parks_count": 7,
    "coverage_assessment": {
      "schools": "ADEQUATE",
      "hospitals": "ADEQUATE",
      "parks": "EXCELLENT"
    }
  },
  "accessibility": {
    "accessibility_score": 75.0,
    "accessibility_level": "GOOD"
  }
}
```

**Change Analysis**:

| Metric | Before | After | Change | % Improvement |
|--------|--------|-------|--------|---------------|
| **Environmental Score** | 48.5 | 71.5 | +23.0 | +47.4% |
| **Urban Quality Score** | 42.0 | 78.0 | +36.0 | +85.7% |
| **Green Coverage** | 18.0% | 35.0% | +17.0% | +94.4% |
| **Tree Count** | 850 | 3,200 | +2,350 | +276.5% |
| **Heat Risk** | HIGH | MODERATE | -1 level | Improved |
| **Average Temperature** | 31.2°C | 27.8°C | -3.4°C | -10.9% |
| **Heat Islands** | 5 | 1 | -4 | -80.0% |
| **Schools** | 2 | 8 | +6 | +300.0% |
| **Hospitals** | 0 | 2 | +2 | N/A |
| **Parks** | 1 | 7 | +6 | +600.0% |
| **Accessibility Score** | 35.0 | 75.0 | +40.0 | +114.3% |

**Key Achievements**:
✅ Environmental Score improved from POOR to GOOD  
✅ Urban Quality Score improved from POOR to GOOD  
✅ All service categories now ADEQUATE or better  
✅ Heat risk reduced by one level  
✅ Temperature dropped by 3.4°C  
✅ Heat islands reduced from 5 to 1  
✅ Green coverage nearly doubled  
✅ Accessibility improved from POOR to GOOD  

**Development ROI**: The $85M investment delivered:
- Improved quality of life for 22,000 residents
- Eliminated 3 CRITICAL service gaps
- Reduced urban heat island effect by 80%
- Created 6 new parks and 2,350 trees
- Enhanced property values (estimated +35%)

---

## 🎯 Recommendation System

The engine generates two types of recommendations:

### 1. General Recommendations

Up to 10 recommendations covering all analysis dimensions:

#### Green Coverage Recommendations
```python
if green_coverage_pct < 20%:
    "🌳 CRITICAL: Increase tree planting - area has insufficient green coverage (<20%)"
    "Target: Plant approximately X trees to reach minimum standards"
elif green_coverage_pct < 30%:
    "🌱 Expand tree planting programs to improve green coverage"
```

#### Urban Heat Recommendations
```python
if heat_risk in [CRITICAL, HIGH]:
    "🌡️ URGENT: Implement urban heat mitigation strategies"
    "Install green roofs, increase tree canopy, and create cooling corridors"
if heat_islands > 0:
    "Address X detected urban heat island locations"
```

#### Air Quality Recommendations
```python
if AQI > 150:
    "💨 CRITICAL: Air quality is unhealthy - implement pollution reduction measures"
elif AQI > 100:
    "Monitor and improve air quality through emission controls"
```

#### Service Distribution Recommendations
```python
for each CRITICAL_GAP service:
    "🏥 URGENT: Critical shortage of {service} - prioritize new construction"
for each INSUFFICIENT service:
    "📍 Improve {service} distribution to meet community needs"
```

#### Accessibility Recommendations
```python
if accessibility_score < 50:
    "🚗 Poor accessibility detected - improve road network and connectivity"
for each CRITICAL gap (top 3):
    "⚠️ {gap_description}"
```

### 2. Priority Actions

Top 5 actions with urgency levels (CRITICAL, HIGH, MODERATE):

```json
[
  {
    "priority": 1,
    "urgency": "CRITICAL",
    "category": "urban_heat",
    "action": "Implement immediate heat mitigation in identified heat island zones",
    "expected_impact": "Reduce urban temperatures by 2-5°C"
  },
  {
    "priority": 1,
    "urgency": "HIGH",
    "category": "services",
    "action": "Construct new schools facilities in underserved areas",
    "expected_impact": "Improve service coverage to adequate levels"
  },
  {
    "priority": 2,
    "urgency": "HIGH",
    "category": "green_coverage",
    "action": "Launch comprehensive tree planting initiative",
    "expected_impact": "Increase green coverage from 12% to 25%+"
  },
  {
    "priority": 1,
    "urgency": "CRITICAL",
    "category": "air_quality",
    "action": "Implement emission reduction programs and traffic management",
    "expected_impact": "Reduce AQI from 185 to below 100"
  },
  {
    "priority": 2,
    "urgency": "MODERATE",
    "category": "accessibility",
    "action": "Improve road network and public transportation infrastructure",
    "expected_impact": "Enhance accessibility score from 38 to 60+"
  }
]
```

**Priority Levels**:
- **Priority 1**: Urgent action required (health/safety risk)
- **Priority 2**: Important improvement (quality of life)

**Urgency Levels**:
- **CRITICAL**: Immediate action (0-6 months)
- **HIGH**: Action soon (6-18 months)
- **MODERATE**: Action recommended (18-36 months)

---

## 🗄️ Database Schema

### Tables

#### urban_environment_metrics
Stores comprehensive environmental analysis results.

**Key Fields**:
- `analysis_id` (UUID, PK): Unique analysis identifier
- `area_id` (TEXT): Area/project identifier
- `green_coverage_percentage` (NUMERIC): Green coverage %
- `heat_risk_level` (TEXT): NONE to CRITICAL
- `air_quality_index` (NUMERIC): AQI 0-500
- `environmental_score` (NUMERIC): Overall environmental score 0-100
- `urban_quality_score` (NUMERIC): Overall urban quality score 0-100
- `recommendations` (JSONB): List of recommendations
- `priority_actions` (JSONB): Priority actions with urgency
- `created_at` (TIMESTAMP): Analysis timestamp

**Indexes**: 7 indexes for fast queries on area_id, scores, risk levels, AQI

#### urban_service_distribution
Stores urban services distribution and accessibility analysis.

**Key Fields**:
- `analysis_id` (UUID, PK): Unique analysis identifier
- `area_id` (TEXT): Area/project identifier
- `schools_count`, `hospitals_count`, `parks_count`, etc. (INTEGER): Facility counts
- `service_ratios_per_10k` (JSONB): Ratios per 10,000 population
- `coverage_assessment` (JSONB): Coverage levels per service
- `service_accessibility_score` (NUMERIC): Overall accessibility 0-100
- `service_coverage_gaps` (JSONB): List of identified gaps
- `critical_gaps_count` (INTEGER): Number of critical gaps
- `created_at` (TIMESTAMP): Analysis timestamp

**Indexes**: 7 indexes for fast queries on area_id, accessibility, critical gaps

### Views

#### v_critical_environmental_areas
Lists areas with critical environmental conditions.

**Filters**:
- Heat risk CRITICAL or HIGH
- AQI > 150
- Green coverage < 15%
- Environmental score < 40
- Urban quality score < 40

**Sort**: Priority level (1-3), environmental score ASC

#### v_service_gap_areas
Lists areas with critical service coverage gaps.

**Filters**:
- Critical gaps count > 0
- Service accessibility score < 50
- Accessibility level POOR or VERY_POOR

**Sort**: Priority level, critical gaps count DESC

#### v_latest_environmental_analysis
Most recent analysis for each area (DISTINCT ON area_id).

**Joins**: Environmental metrics + Service distribution

#### v_environmental_trends
Historical trend analysis for each area.

**Statistics**:
- Analysis count
- Average/min/max scores over time
- Trend indicators (IMPROVING, DECLINING, STABLE)

### Functions

#### get_area_environmental_trend(area_id, days_back)
Returns historical timeline of environmental and urban metrics for an area.

**Parameters**:
- `area_id` (TEXT): Area identifier
- `days_back` (INTEGER): Historical window, default 365 days

**Returns**: Table with date, scores, metrics

#### get_priority_improvement_areas(min_env_score, min_urban_score, limit)
Identifies areas requiring priority improvements.

**Parameters**:
- `min_env_score` (NUMERIC): Minimum environmental score threshold, default 50.0
- `min_urban_score` (NUMERIC): Minimum urban quality score threshold, default 50.0
- `limit` (INTEGER): Maximum results, default 20

**Returns**: Table with area, scores, issues, priority level

#### get_environmental_summary_stats()
System-wide statistics for all environmental analyses.

**Returns**: Single row with aggregate statistics

---

## 🔗 Integration Patterns

### 1. Automated Monitoring Dashboard

**Use Case**: Real-time monitoring of municipal environmental health

**Implementation**:
```python
import asyncio
import httpx

async def monitor_environmental_health():
    async with httpx.AsyncClient() as client:
        # Get summary statistics
        summary = await client.get("http://localhost:8000/api/v1/environmental-analysis/summary")
        stats = summary.json()
        
        # Check for critical areas
        critical = await client.get("http://localhost:8000/api/v1/environmental-analysis/critical-areas?limit=5")
        critical_areas = critical.json()
        
        # Alert if thresholds exceeded
        if stats['critical_heat_risk_areas'] > 10:
            send_alert("Heat risk threshold exceeded", stats)
        
        if stats['poor_air_quality_areas'] > 15:
            send_alert("Air quality concern", stats)
        
        if len(critical_areas) > 0 and critical_areas[0]['priority_level'] == 1:
            send_urgent_alert(critical_areas[0])
        
        return {
            'summary': stats,
            'critical_areas': critical_areas,
            'alert_triggered': stats['critical_heat_risk_areas'] > 10
        }

# Run every 6 hours
asyncio.run(monitor_environmental_health())
```

---

### 2. Development Approval Workflow

**Use Case**: Integrate environmental analysis into development approval process

**Implementation**:
```python
async def evaluate_development_proposal(proposal_id, location):
    # Step 1: Analyze current environmental conditions
    analysis = await get_environmental_analysis(location, buffer_meters=3000)
    
    # Step 2: Evaluate suitability
    suitability = {
        'environmental_score': analysis['environmental_score'],
        'urban_quality_score': analysis['urban_quality_score'],
        'critical_issues': [],
        'conditions': [],
        'approved': False
    }
    
    # Step 3: Check for blockers
    if analysis['urban_heat']['heat_risk_level'] == 'CRITICAL':
        suitability['critical_issues'].append("Critical heat risk - additional cooling measures required")
    
    if analysis['environmental_quality']['air_quality_index'] > 200:
        suitability['critical_issues'].append("Very unhealthy air quality - development not recommended")
        return suitability  # Reject
    
    # Step 4: Set conditions
    if analysis['green_coverage']['green_coverage_percentage'] < 20:
        suitability['conditions'].append("Minimum 30% green space required in development plan")
    
    if 'schools' in analysis['services_distribution']['coverage_assessment'] and \
       analysis['services_distribution']['coverage_assessment']['schools'] == 'CRITICAL_GAP':
        suitability['conditions'].append("Must include school facility or contribute to school fund")
    
    # Step 5: Approval decision
    if len(suitability['critical_issues']) == 0:
        suitability['approved'] = True
    
    return suitability
```

---

### 3. Budget Allocation Optimizer

**Use Case**: Optimize municipal budget allocation based on environmental priorities

**Implementation**:
```python
async def optimize_infrastructure_budget(total_budget_usd):
    # Get all areas needing improvement
    priority_areas = await get_priority_improvement_areas(
        min_env_score=50.0,
        min_urban_score=50.0,
        limit=100
    )
    
    # Categorize improvements by type and urgency
    improvements = {
        'schools': [],
        'hospitals': [],
        'parks': [],
        'heat_mitigation': [],
        'air_quality': [],
        'tree_planting': []
    }
    
    # Estimated costs per improvement type
    costs = {
        'schools': 5_000_000,
        'hospitals': 15_000_000,
        'parks': 1_500_000,
        'heat_mitigation': 2_000_000,
        'air_quality': 3_000_000,
        'tree_planting': 500_000
    }
    
    # Allocate budget to priority 1 items first
    allocated = 0
    recommendations = []
    
    for area in priority_areas:
        if area['priority_level'] == 1:
            # Determine improvement type needed
            if area['critical_gaps_count'] > 0:
                # Service gaps
                gaps = area['service_coverage_gaps']
                for gap_type in ['schools', 'hospitals', 'parks']:
                    if gap_type in str(gaps).lower():
                        cost = costs[gap_type]
                        if allocated + cost <= total_budget_usd:
                            recommendations.append({
                                'area_id': area['area_id'],
                                'improvement_type': gap_type,
                                'cost': cost,
                                'priority': 1,
                                'expected_score_improvement': 15
                            })
                            allocated += cost
            
            if area['heat_risk_level'] == 'CRITICAL':
                cost = costs['heat_mitigation']
                if allocated + cost <= total_budget_usd:
                    recommendations.append({
                        'area_id': area['area_id'],
                        'improvement_type': 'heat_mitigation',
                        'cost': cost,
                        'priority': 1,
                        'expected_score_improvement': 12
                    })
                    allocated += cost
    
    # Allocate remaining budget to priority 2 items
    for area in priority_areas:
        if area['priority_level'] == 2 and allocated < total_budget_usd:
            if area['green_coverage_percentage'] < 20:
                cost = costs['tree_planting']
                if allocated + cost <= total_budget_usd:
                    recommendations.append({
                        'area_id': area['area_id'],
                        'improvement_type': 'tree_planting',
                        'cost': cost,
                        'priority': 2,
                        'expected_score_improvement': 8
                    })
                    allocated += cost
    
    return {
        'total_budget': total_budget_usd,
        'allocated': allocated,
        'remaining': total_budget_usd - allocated,
        'recommendations': recommendations,
        'total_improvements': len(recommendations),
        'expected_areas_improved': len(set([r['area_id'] for r in recommendations]))
    }
```

---

## 🎯 Use Cases

### 1. Urban Planning & Development
- **Master Plan Development**: Assess current conditions to inform 10-20 year master plans
- **Zoning Decisions**: Evaluate environmental capacity before approving new zoning
- **Development Impact Assessment**: Predict environmental effects of proposed developments
- **Infrastructure Prioritization**: Data-driven prioritization of roads, schools, hospitals

### 2. Environmental Management
- **Air Quality Monitoring**: Track AQI trends and identify pollution hotspots
- **Heat Island Mitigation**: Detect and prioritize cooling interventions
- **Green Space Planning**: Optimize tree planting and park creation
- **Climate Adaptation**: Assess vulnerability to urban heat and environmental stress

### 3. Municipal Services
- **Service Gap Analysis**: Identify underserved areas for schools, hospitals, parks
- **Facility Location Planning**: Determine optimal locations for new facilities
- **Accessibility Enhancement**: Improve road networks and public transport
- **Performance Benchmarking**: Compare municipal performance against standards

### 4. Public Health
- **Environmental Health Assessment**: Correlate environmental conditions with health outcomes
- **Vulnerable Population Protection**: Prioritize interventions in high-risk areas
- **Air Quality Health Alerts**: Trigger alerts when AQI exceeds thresholds
- **Heat Wave Preparedness**: Identify areas requiring cooling centers

### 5. Sustainability & SDGs
- **SDG 11 (Sustainable Cities)**: Track progress toward sustainable urban development
- **SDG 13 (Climate Action)**: Monitor and mitigate urban climate impacts
- **Environmental Reporting**: Generate reports for sustainability initiatives
- **Green City Rankings**: Benchmark environmental performance against other cities

---

## 🔧 Troubleshooting

### Issue 1: Low Confidence Scores

**Symptoms**:
```json
{
  "green_coverage": {"confidence": 0.3},
  "urban_heat": {"confidence": 0.3}
}
```

**Causes**:
- Insufficient NASA NDVI data (< 10 observations)
- No temperature data in spatial_anomalies
- Area geometry not found

**Solutions**:
1. Verify NDVI data availability:
   ```sql
   SELECT COUNT(*) FROM nasa_ndvi 
   WHERE ST_DWithin(geometry, area_geometry, 5000)
   AND observation_date >= NOW() - INTERVAL '90 days';
   ```

2. Check spatial anomalies:
   ```sql
   SELECT COUNT(*) FROM spatial_anomalies 
   WHERE anomaly_type = 'urban_heat_island'
   AND created_at >= NOW() - INTERVAL '90 days';
   ```

3. Verify area exists:
   ```sql
   SELECT project_id, project_name FROM projects WHERE project_id = 'AREA_ID';
   ```

**Mitigation**: Engine uses fallback values when data unavailable, but confidence is lowered

---

### Issue 2: Analysis Returns 404 Error

**Symptoms**:
```json
{
  "detail": "Area not found or analysis failed"
}
```

**Causes**:
- Area ID does not exist in projects table
- Area geometry is NULL or invalid
- Database connection issue

**Solutions**:
1. Verify area exists:
   ```sql
   SELECT project_id, ST_IsValid(geometry) FROM projects WHERE project_id = 'AREA_ID';
   ```

2. Check area has valid geometry:
   ```sql
   SELECT ST_GeometryType(geometry), ST_SRID(geometry) FROM projects WHERE project_id = 'AREA_ID';
   ```

3. Test database connection:
   ```bash
   curl http://localhost:8000/api/v1/environmental-analysis/health
   ```

---

### Issue 3: High AQI Despite Few Anomalies

**Symptoms**:
- AQI = 285 (VERY_UNHEALTHY)
- Only 3 air pollution anomalies detected

**Causes**:
- Severity of anomalies is high (2 CRITICAL, 1 HIGH)
- AQI formula: Base 50 + (2 × 100) + (1 × 50) = 300, capped at 500

**Explanation**: AQI is intentionally sensitive to severe anomalies

**Solutions**:
- This is expected behavior - verify anomalies are legitimate
- Review `major_issues` in response to see critical pollution sources
- Consider investigating and remediating pollution sources

---

### Issue 4: Service Coverage Shows CRITICAL_GAP But Facilities Exist

**Symptoms**:
- Schools count: 5
- Schools coverage: CRITICAL_GAP
- Estimated population: 80,000

**Causes**:
- Service ratio: 5 / (80,000 / 10,000) = 0.625 per 10K
- Standard: 2.0 per 10K
- Coverage factor: 0.625 / 2.0 = 0.31 < 0.5 → CRITICAL_GAP

**Solutions**:
1. Verify population estimate is accurate:
   ```sql
   SELECT metadata->>'population' FROM projects WHERE project_id = 'AREA_ID';
   ```

2. If population overestimated, correct in database:
   ```sql
   UPDATE projects 
   SET metadata = jsonb_set(metadata, '{population}', '45000')
   WHERE project_id = 'AREA_ID';
   ```

3. Verify all schools counted (check asset_type values):
   ```sql
   SELECT asset_type, COUNT(*) FROM projects 
   WHERE asset_type IN ('school', 'education')
   AND ST_DWithin(geometry, area_geometry, 5000)
   GROUP BY asset_type;
   ```

---

### Issue 5: Temperature Data Fallback (Heat Analysis Unreliable)

**Symptoms**:
```json
{
  "urban_heat": {
    "average_temperature_celsius": 25.0,
    "heat_risk_level": "LOW",
    "confidence": 0.3
  }
}
```

**Causes**:
- No temperature data in spatial_anomalies for this area
- Engine uses fallback: 25°C avg, 35°C max, 5°C variability

**Solutions**:
1. Check if spatial anomaly ingestion is working:
   ```sql
   SELECT COUNT(*), MAX(created_at) FROM spatial_anomalies WHERE anomaly_type = 'urban_heat_island';
   ```

2. If no recent data, check anomaly detection pipeline

3. Consider integrating additional temperature data sources (weather stations)

**Mitigation**: Low confidence score indicates unreliable heat analysis - proceed with caution

---

### Issue 6: Slow Analysis Performance (> 10 seconds)

**Symptoms**:
- Analysis takes 12-15 seconds
- `analysis_duration_seconds`: 14.2

**Causes**:
- Large buffer radius (> 10km)
- High density of projects/anomalies in area
- Missing database indexes

**Solutions**:
1. Reduce buffer radius:
   ```bash
   curl "http://localhost:8000/api/v1/areas/CITY_01/environmental-analysis?buffer_meters=3000"
   ```

2. Verify indexes exist:
   ```sql
   SELECT indexname FROM pg_indexes WHERE tablename IN ('nasa_ndvi', 'spatial_anomalies', 'projects');
   ```

3. Create missing spatial indexes:
   ```sql
   CREATE INDEX IF NOT EXISTS idx_projects_geometry_gist ON projects USING GIST(geometry);
   CREATE INDEX IF NOT EXISTS idx_nasa_ndvi_geometry_gist ON nasa_ndvi USING GIST(geometry);
   CREATE INDEX IF NOT EXISTS idx_anomalies_geometry_gist ON spatial_anomalies USING GIST(geometry);
   ```

4. Analyze tables:
   ```sql
   ANALYZE nasa_ndvi;
   ANALYZE spatial_anomalies;
   ANALYZE projects;
   ```

**Expected Performance**:
- Small area (< 5 km²), buffer 3km: 1-3 seconds
- Medium area (5-20 km²), buffer 5km: 3-6 seconds
- Large area (> 20 km²), buffer 10km: 6-10 seconds

---

## 📝 Best Practices

### 1. Buffer Radius Selection
- **Urban Core**: 2-3 km (dense, well-defined boundaries)
- **Suburban Areas**: 5 km (standard, balanced)
- **Rural/Large Areas**: 10-15 km (sparse, wide influence)
- **Regional Analysis**: 20-50 km (large-scale patterns)

### 2. Analysis Frequency
- **High Priority Areas**: Weekly (critical conditions)
- **Standard Monitoring**: Monthly (routine tracking)
- **Trend Analysis**: Quarterly (compare changes)
- **Annual Reporting**: Yearly (comprehensive review)

### 3. Data Quality
- Ensure NASA NDVI data updated regularly (weekly ideal)
- Maintain spatial anomalies with <7 day lag
- Update project database when facilities constructed
- Validate population estimates annually

### 4. Interpretation Guidelines
- **Confidence < 0.5**: Exercise caution, data may be insufficient
- **Confidence 0.5-0.7**: Reliable but verify critical findings
- **Confidence > 0.7**: High reliability, suitable for decisions

### 5. Action Prioritization
- **Priority 1 + CRITICAL urgency**: Address within 0-6 months
- **Priority 1 + HIGH urgency**: Address within 6-18 months
- **Priority 2**: Address within 18-36 months
- **Recommendations only**: Long-term planning (3-5 years)

---

## 📈 Future Enhancements

### Planned Features (Phase 25+)
- **Predictive Analytics**: Forecast environmental conditions 5-10 years ahead
- **Climate Scenarios**: Model impacts of climate change on urban areas
- **Cost-Benefit Analysis**: Estimate ROI for environmental interventions
- **Citizen Feedback Integration**: Incorporate resident complaints and suggestions
- **Real-Time Monitoring**: Live AQI and temperature tracking
- **Mobile App**: Field assessments on tablets/smartphones
- **Comparative Analysis**: Benchmark against similar cities globally
- **ML-Based Recommendations**: Learn optimal interventions from historical data

---

## 📞 Support

**Documentation**: This guide  
**API Reference**: FastAPI auto-generated docs at `/docs`  
**Health Check**: `GET /api/v1/environmental-analysis/health`  
**Database Schema**: See [Database Schema](#database-schema) section  

**For Technical Issues**:
1. Check [Troubleshooting](#troubleshooting) section
2. Verify database connectivity
3. Review application logs
4. Check data availability (NDVI, spatial anomalies)

---

## 📜 Version History

**v1.0.0** (2025-02-24)
- Initial release
- 5 analysis components
- 2 overall scores
- 5 REST API endpoints
- 2 database tables, 4 views, 3 functions
- Comprehensive recommendation system
- Priority actions with urgency levels

---

## 🎓 Conclusion

The **Urban and Environmental Intelligence Engine** provides municipalities with the data-driven insights needed to create healthier, more sustainable cities. By combining environmental quality analysis (green coverage, urban heat, air quality) with urban services assessment (schools, hospitals, parks, accessibility), the engine delivers actionable intelligence for:

✅ **Strategic Planning** - Evidence-based master plans and development decisions  
✅ **Resource Allocation** - Optimized infrastructure investment based on actual needs  
✅ **Environmental Protection** - Proactive heat mitigation and air quality improvement  
✅ **Service Optimization** - Eliminate critical gaps in schools, hospitals, and parks  
✅ **Citizen Well-Being** - Improve quality of life through targeted interventions  

With comprehensive scoring, standards-based assessment, and prioritized recommendations, the engine transforms complex environmental and urban data into clear, actionable intelligence for municipal leaders.

---

**End of Urban and Environmental Intelligence Engine Guide**
