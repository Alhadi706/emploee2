# Digital Twin Engine - Simulation Examples & Documentation

**Created:** March 6, 2026  
**Status:** Production Ready  
**Purpose:** Dynamic simulation model of city infrastructure and urban systems

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Core Concepts](#core-concepts)
4. [Example 1: Infrastructure Failure Simulation](#example-1-infrastructure-failure-simulation)
5. [Example 2: Flood Event Simulation](#example-2-flood-event-simulation)
6. [Example 3: Traffic Surge Analysis](#example-3-traffic-surge-analysis)
7. [Example 4: Urban Expansion Impact](#example-4-urban-expansion-impact)
8. [Example 5: Cascading Failure Analysis](#example-5-cascading-failure-analysis)
9. [Example 6: Real-Time State Updates](#example-6-real-time-state-updates)
10. [Example 7: Service Disruption Calculation](#example-7-service-disruption-calculation)
11. [API Reference](#api-reference)
12. [Integration Patterns](#integration-patterns)
13. [Configuration](#configuration)
14. [Testing](#testing)
15. [Performance Optimization](#performance-optimization)

---

## System Overview

The **Digital Twin Engine** creates a dynamic, real-time simulation model of city infrastructure and urban systems with:

- **Real-Time State Tracking**: Monitor condition, risk, and service status of all infrastructure entities
- **Multi-Scenario Simulation**: Execute "what-if" scenarios to predict impacts
- **Cascading Impact Prediction**: Model failure propagation through dependency graphs
- **Service Disruption Analysis**: Calculate population and economic impacts
- **Sensor Integration**: Feed real-time sensor data into digital twin state
- **Decision Support**: Provide actionable insights for infrastructure management

### Components

| Component | Description | Lines |
|-----------|-------------|-------|
| **schema_digital_twin.sql** | Database schema (8 tables, 4 functions, 4 views) | ~1,400 lines |
| **digital_twin_engine.py** | Core Python simulation engine | ~950 lines |
| **digital_twin_router.py** | REST API endpoints | ~550 lines |

### Database Tables

| Table | Purpose | Sample Records |
|-------|---------|----------------|
| `digital_twin_states` | Current state of infrastructure entities | 8 default entities |
| `entity_relationships` | Dependency graph (who depends on what) | 6 relationships |
| `simulation_scenarios` | Predefined scenario templates | 5 scenarios |
| `digital_twin_simulations` | Simulation execution history | Runtime data |
| `simulation_impacts` | Predicted impacts from simulations | Per entity |
| `digital_twin_sensors` | Sensor network | 4 sample sensors |
| `sensor_readings` | Time series sensor data | Continuous |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    REAL-TIME SENSORS                            │
│  (Strain, Pressure, Water Level, Traffic Volume, Temperature)   │
└────────────┬────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                 DIGITAL TWIN ENGINE                             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  State Management                                         │  │
│  │  - Update entity states from sensors                      │  │
│  │  - Track condition, risk, service status                  │  │
│  │  - Detect threshold violations                            │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Simulation Engine                                        │  │
│  │  - Execute scenario templates                             │  │
│  │  - Calculate direct impacts                               │  │
│  │  - Predict cascading failures                             │  │
│  │  - Calculate service disruptions                          │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Dependency Graph Engine                                  │  │
│  │  - Model entity relationships                             │  │
│  │  - Calculate cascade propagation                          │  │
│  │  - Identify affected entities (recursive)                 │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    POSTGRESQL DATABASE                          │
│  - Entity states (condition, risk, service status)              │
│  - Entity relationships (dependency graph)                      │
│  - Simulation results (impacts, disruptions)                    │
│  - Sensor data (time series)                                    │
└─────────────────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      REST API (FastAPI)                         │
│  POST /simulate - Run simulation                                │
│  GET  /state/{id} - Get entity state                            │
│  POST /state/{id} - Update entity state                         │
│  POST /impact/predict - Quick impact prediction                 │
│  GET  /impact/cascade/{id} - Identify affected entities         │
│  GET  /dashboard - Comprehensive dashboard                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## Core Concepts

### Digital Twin State

Each infrastructure entity has a real-time state:

```python
{
  "entity_id": "road_001",
  "entity_type": "road",
  "entity_name": "King Fahd Road - Main",
  
  # Condition
  "current_condition": "operational",  # operational, degraded, failed, offline
  "condition_score": 85.0,  # 0-100
  "health_percentage": 88.0,  # 0-100
  
  # Risk
  "risk_level": "low",  # low, medium, high, critical
  "risk_score": 25.0,  # 0-100
  "failure_probability": 15.0,  # % probability
  
  # Service
  "service_status": "available",  # available, limited, unavailable
  "service_capacity_percentage": 95.0,  # % of full capacity
  "current_load_percentage": 75.0,  # % current usage
  
  # Dependencies
  "upstream_dependencies": [],  # Entities this depends on
  "downstream_dependents": ["bridge_001", "traffic_signal_001"],  # Entities that depend on this
  
  # Predictions
  "predicted_failure_date": "2027-06-15",
  "estimated_remaining_life_years": 25.0
}
```

### Simulation Scenarios

Predefined templates for common events:

| Scenario Code | Description | Severity Levels | Duration |
|---------------|-------------|-----------------|----------|
| `infrastructure_failure` | Critical infrastructure component failure | low, medium, high, catastrophic | 24h |
| `flood_event` | Urban flooding with drainage overload | low, medium, high, catastrophic | 48h |
| `traffic_surge` | Traffic volume increase beyond capacity | low, medium, high | 12h |
| `urban_expansion` | Rapid population growth impacts | medium, high | 1+ years |
| `climate_extreme` | Extreme weather events | medium, high, catastrophic | 72h |

### Impact Types

| Impact Type | Description | Cascade Level |
|-------------|-------------|---------------|
| **direct** | Primary entity directly affected by event | 0 |
| **cascading** | Secondary entities affected through dependencies | 1-5 |
| **secondary** | Indirect effects (e.g., traffic rerouting) | Variable |
| **tertiary** | Third-order effects (e.g., economic impact) | Variable |

### Dependency Relationships

| Relationship Type | Description | Example |
|-------------------|-------------|---------|
| `depends_on` | Functional dependency | Pump station depends on power grid |
| `connected_to` | Physical connection | Road connected to bridge |
| `serves` | Service provision | Utility serves building |
| `supplies` | Resource supply | Treatment plant supplies pump station |
| `adjacent_to` | Geographic proximity | Drainage adjacent to road |
| `upstream` | Flow direction (utility) | Upstream water source |
| `downstream` | Flow direction (utility) | Downstream consumers |

---

## Example 1: Infrastructure Failure Simulation

### Scenario
A major water pump station (utility_001) fails. System must predict:
- Direct impact on pump station
- Cascading impacts on dependent buildings
- Service disruption to population
- Recovery time and priorities

### Step 1: Check Current State

```bash
GET /api/v1/digital-twin/state/utility_001

# Response:
{
  "entity_id": "utility_001",
  "entity_name": "Water Pump Station #5",
  "entity_type": "utility",
  "current_condition": "operational",
  "condition_score": 72.0,
  "risk_level": "high",
  "risk_score": 65.0,
  "failure_probability": 45.0,
  "service_status": "available",
  "service_capacity_percentage": 85.0,
  "downstream_dependents": ["building_001", "building_002"],
  "age_years": 28.0,
  "predicted_failure_date": "2026-12-01"
}
```

### Step 2: Run Simulation

```bash
POST /api/v1/digital-twin/simulate
Content-Type: application/json

{
  "tenant_id": "riyadh_municipality",
  "scenario_code": "infrastructure_failure",
  "target_entity_id": "utility_001",
  "severity_level": "high",
  "parameters": {
    "failure_reason": "pump_malfunction",
    "onset_speed": "instant"
  }
}

# Response:
{
  "status": "success",
  "simulation": {
    "simulation_id": "sim_20260306_143022_5678",
    "status": "completed",
    "execution_time_seconds": 0.85,
    "summary": {
      "total_entities_analyzed": 3,
      "entities_impacted": 3,
      "entities_failed": 1,
      "entities_degraded": 2,
      "population_affected": 16500,
      "cascade_depth_reached": 1,
      "service_disruption_score": 245.8
    },
    "impacts": [
      {
        "entity_id": "utility_001",
        "entity_name": "Water Pump Station #5",
        "impact_type": "direct",
        "cascade_level": 0,
        "baseline_condition": 72.0,
        "predicted_condition": 22.0,
        "baseline_service_capacity": 85.0,
        "predicted_service_capacity": 0.0,
        "condition_degradation_pct": 69.4,
        "service_reduction_pct": 100.0,
        "service_disrupted": true,
        "disruption_severity": "complete",
        "estimated_downtime_hours": 24,
        "affected_population": 15000,
        "disruption_score": 100.0
      },
      {
        "entity_id": "building_001",
        "entity_name": "City Hall Complex",
        "impact_type": "cascading",
        "cascade_level": 1,
        "baseline_condition": 92.0,
        "predicted_condition": 80.0,
        "baseline_service_capacity": 100.0,
        "predicted_service_capacity": 72.0,
        "service_disrupted": false,
        "disruption_severity": "moderate",
        "propagated_from": "utility_001",
        "affected_population": 800
      },
      {
        "entity_id": "building_002",
        "impact_type": "cascading",
        "cascade_level": 1,
        "predicted_service_capacity": 68.0,
        "disruption_severity": "moderate",
        "affected_population": 700
      }
    ],
    "service_disruptions": {
      "total_entities": 3,
      "service_disrupted_count": 1,
      "total_disruption_score": 245.8,
      "total_population_affected": 16500,
      "severity_distribution": {
        "complete": 1,
        "severe": 0,
        "moderate": 2,
        "minimal": 0
      },
      "by_entity_type": {
        "utility": {
          "count": 1,
          "disrupted": 1,
          "total_score": 100.0,
          "population": 15000
        },
        "building": {
          "count": 2,
          "disrupted": 0,
          "total_score": 145.8,
          "population": 1500
        }
      }
    }
  }
}
```

### Step 3: Analyze Cascading Impacts

```bash
GET /api/v1/digital-twin/impact/cascade/utility_001?tenant_id=riyadh_municipality&max_depth=3

# Response:
[
  {
    "entity_id": "building_001",
    "entity_type": "building",
    "entity_name": "City Hall Complex",
    "cascade_level": 1,
    "impact_score": 2.0,
    "current_condition": "operational",
    "current_risk_level": "low"
  },
  {
    "entity_id": "building_002",
    "cascade_level": 1,
    "impact_score": 1.8
  }
]
```

### Step 4: Calculate Recovery Priorities

```python
# Based on simulation results:
recovery_priorities = [
    {
        "entity": "utility_001",
        "priority": 10,  # Highest
        "reason": "Critical utility serving 15,000 people",
        "estimated_recovery_hours": 24,
        "estimated_cost": 50000
    },
    {
        "entity": "building_001",
        "priority": 7,
        "reason": "City Hall - government operations",
        "recovery_hours": 12,
        "cost": 5000
    }
]
```

---

## Example 2: Flood Event Simulation

### Scenario
Heavy rainfall causes urban flooding in Al-Malaz district. Drainage network reaches capacity. Predict impacts on roads, drainage, and utilities.

### Step 1: Check Drainage State

```bash
GET /api/v1/digital-twin/state/drainage_001

# Response:
{
  "entity_id": "drainage_001",
  "entity_name": "Al-Malaz Drainage Network",
  "current_condition": "degraded",
  "condition_score": 55.0,
  "service_capacity_percentage": 60.0,
  "current_load_percentage": 95.0,  # Nearly at capacity!
  "flood_risk_level": "high",
  "age_years": 35.0,
  "metadata": {
    "capacity_cubic_meters": 5000,
    "blockage_percentage": 40
  }
}
```

### Step 2: Run Flood Simulation

```bash
POST /api/v1/digital-twin/simulate
Content-Type: application/json

{
  "tenant_id": "riyadh_municipality",
  "scenario_code": "flood_event",
  "target_entity_id": "drainage_001",
  "severity_level": "high",
  "parameters": {
    "rainfall_mm": 80,
    "duration_hours": 6,
    "affected_area_km2": 5.0
  }
}

# Response:
{
  "simulation_id": "sim_20260306_150000_7890",
  "summary": {
    "total_entities_analyzed": 5,
    "entities_failed": 1,
    "entities_degraded": 3,
    "population_affected": 12000,
    "cascade_depth_reached": 2
  },
  "impacts": [
    {
      "entity_id": "drainage_001",
      "impact_type": "direct",
      "baseline_condition": 55.0,
      "predicted_condition": 18.0,  # Severe degradation
      "service_reduction_pct": 83.3,
      "disruption_severity": "complete",
      "affected_population": 3000
    },
    {
      "entity_id": "road_002",
      "entity_name": "Olaya Street - Section A",
      "impact_type": "cascading",
      "cascade_level": 1,
      "baseline_condition": 62.0,
      "predicted_condition": 45.0,
      "service_reduction_pct": 42.8,
      "disruption_severity": "severe",
      "affected_population": 5000,
      "propagated_from": "drainage_001"
    },
    {
      "entity_id": "utility_001",
      "impact_type": "cascading",
      "cascade_level": 1,
      "predicted_condition": 60.0,
      "service_reduction_pct": 25.0,
      "disruption_severity": "moderate"
    }
  ]
}
```

### Step 3: Preventive Action

Based on simulation, take preventive measures:

```python
# Update drainage state after emergency clearing
POST /api/v1/digital-twin/state/drainage_001
{
  "condition_score": 70.0,
  "service_capacity": 80.0,
  "metadata": {
    "emergency_clearing_completed": true,
    "blockage_percentage": 20
  }
}

# Re-run simulation to verify improvement
```

---

## Example 3: Traffic Surge Analysis

### Scenario
Major event at stadium causes traffic surge. Predict impact on road network capacity.

### Quick Impact Prediction (No Full Simulation)

```bash
POST /api/v1/digital-twin/impact/predict
Content-Type: application/json

{
  "tenant_id": "riyadh_municipality",
  "entity_id": "road_001",
  "event_type": "traffic_increase",
  "severity_factor": 1.8
}

# Response:
{
  "status": "success",
  "impact": {
    "entity_id": "road_001",
    "entity_name": "King Fahd Road - Main",
    "event_type": "traffic_increase",
    "severity_factor": 1.8,
    "baseline": {
      "condition_score": 85.0,
      "service_capacity": 95.0,
      "risk_level": "low"
    },
    "predicted": {
      "condition_score": 79.4,
      "service_capacity": 41.0,  # Capacity drops significantly
      "disruption_severity": "moderate"
    },
    "impact": {
      "condition_degradation_pct": 6.6,
      "service_reduction_pct": 56.8,
      "service_disrupted": true,
      "affected_population": 5000
    }
  }
}
```

### Decision Support

Based on prediction:
- **Action 1**: Activate adaptive traffic signals for flow optimization
- **Action 2**: Deploy traffic police to key intersections
- **Action 3**: Enable public transit shuttle service
- **Action 4**: Issue traffic advisory via mobile app

---

## Example 4: Urban Expansion Impact

### Scenario
New residential development adds 10,000 residents to district. Predict long-term infrastructure stress.

### Simulation Configuration

```bash
POST /api/v1/digital-twin/simulate
{
  "tenant_id": "riyadh_municipality",
  "scenario_code": "urban_expansion",
  "target_entity_id": "road_001",
  "severity_level": "medium",
  "parameters": {
    "new_population": 10000,
    "development_area_km2": 2.5,
    "phasing_years": 3,
    "peak_traffic_increase_pct": 35
  }
}

# Response includes:
# - Road capacity stress: 70% → 105% (over capacity)
# - Utility demand increase: 25%
# - Drainage capacity: 60% → 85%
# - Recommended upgrades: road widening, utility capacity expansion
```

### Long-Term Planning

```python
# Generate infrastructure upgrade recommendations
recommendations = [
    {
        "entity": "road_001",
        "action": "lane_expansion",
        "from_lanes": 6,
        "to_lanes": 8,
        "estimated_cost": 5000000,
        "timeline_months": 18,
        "priority": "high"
    },
    {
        "entity": "utility_001",
        "action": "capacity_upgrade",
        "capacity_increase_pct": 30,
        "estimated_cost": 2000000,
        "timeline_months": 12,
        "priority": "medium"
    }
]
```

---

## Example 5: Cascading Failure Analysis

### Scenario
Bridge (bridge_001) suffers structural damage. Analyze full cascade of impacts.

### Step 1: Identify All Affected Entities

```bash
GET /api/v1/digital-twin/impact/cascade/bridge_001?tenant_id=riyadh_municipality&max_depth=5

# Response:
[
  {
    "entity_id": "road_003",
    "cascade_level": 1,
    "impact_score": 2.5,
    "current_condition": "operational"
  },
  {
    "entity_id": "road_004",
    "cascade_level": 1,
    "impact_score": 2.5
  },
  {
    "entity_id": "traffic_signal_002",
    "cascade_level": 2,
    "impact_score": 1.6
  },
  {
    "entity_id": "business_district_001",
    "cascade_level": 3,
    "impact_score": 0.8
  }
]
```

### Step 2: Calculate Total Service Disruption

```bash
POST /api/v1/digital-twin/impact/service-disruption
{
  "tenant_id": "riyadh_municipality",
  "entity_ids": ["bridge_001", "road_003", "road_004", "traffic_signal_002"]
}

# Response:
{
  "total_entities": 4,
  "entities_disrupted": 3,
  "total_disruption_score": 387.5,
  "avg_disruption_score": 96.9,
  "affected_population": 25000,
  "disruptions_by_type": {
    "bridge": {
      "count": 1,
      "total_score": 150.0,
      "population": 8000
    },
    "road": {
      "count": 2,
      "total_score": 200.0,
      "population": 10000
    },
    "traffic_signal": {
      "count": 1,
      "total_score": 37.5,
      "population": 7000
    }
  }
}
```

### Step 3: Create Dependency Graph Visualization

```python
# Get dependency graph for visualization
GET /api/v1/digital-twin/dependencies/bridge_001?tenant_id=riyadh_municipality

# Response:
{
  "entity_id": "bridge_001",
  "entity_name": "Al-Olaya Overpass",
  "upstream_dependencies": [
    {
      "target_entity_id": "road_001",
      "target_entity_name": "King Fahd Road - Main",
      "relationship_type": "connected_to",
      "relationship_strength": "critical",
      "impact_factor": 2.5
    }
  ],
  "downstream_dependents": [
    {
      "source_entity_id": "road_003",
      "relationship_type": "connected_to",
      "relationship_strength": "critical",
      "impact_factor": 2.5
    },
    {
      "source_entity_id": "road_004",
      "relationship_type": "connected_to",
      "relationship_strength": "critical",
      "impact_factor": 2.5
    }
  ],
  "dependency_count": 1,
  "dependent_count": 2
}

# Visualize as graph:
#
#     road_001
#        │
#        ▼
#   bridge_001 (FAILED)
#        │
#   ┌────┴────┐
#   ▼         ▼
# road_003  road_004
#              │
#              ▼
#      traffic_signal_002
```

---

## Example 6: Real-Time State Updates

### Scenario
Sensors detect abnormal readings. Update digital twin state in real-time.

### Step 1: Record Sensor Reading

```bash
POST /api/v1/digital-twin/sensors/sensor_003/reading?reading_value=2.8&is_anomaly=true

# Sensor: Water level in drainage (threshold: 3.0m)
# Reading: 2.8m (approaching threshold)

# Response:
{
  "status": "recorded",
  "reading_id": "reading_sensor_003_20260306_160500_1234",
  "sensor_id": "sensor_003",
  "alert_active": false
}
```

### Step 2: Update Entity State

```bash
POST /api/v1/digital-twin/state/drainage_001
{
  "condition_score": 50.0,
  "service_capacity": 55.0,
  "risk_score": 75.0,
  "sensor_readings": {
    "water_level_meters": 2.8,
    "flow_rate_cubic_meters_per_second": 4.5
  }
}

# Response:
{
  "status": "updated",
  "result": {
    "entity_id": "drainage_001",
    "previous_state": {
      "condition_score": 55.0,
      "risk_level": "high"
    },
    "updated_state": {
      "condition_score": 50.0,
      "risk_level": "high",
      "last_updated": "2026-03-06T16:05:30"
    },
    "alerts": []
  }
}
```

### Step 3: Critical Threshold Crossed - Auto Simulation

```bash
# Update triggers critical threshold
POST /api/v1/digital-twin/state/drainage_001
{
  "condition_score": 18.0,  # FAILED condition
  "service_capacity": 15.0,
  "risk_score": 95.0
}

# Response includes alert:
{
  "alerts": [
    {
      "type": "condition_failure",
      "message": "Entity drainage_001 FAILED",
      "entity_id": "drainage_001"
    }
  ]
}

# System automatically triggers simulation:
# simulate_event(
#     scenario_code='infrastructure_failure',
#     target_entity_id='drainage_001',
#     severity_level='high',
#     auto_triggered=True
# )
```

---

## Example 7: Service Disruption Calculation

### Scenario
Calculate current service disruption across multiple degraded entities.

### Real-Time Disruption Analysis

```bash
POST /api/v1/digital-twin/impact/service-disruption
{
  "tenant_id": "riyadh_municipality",
  "entity_ids": [
    "road_002",
    "drainage_001",
    "utility_001",
    "bridge_001"
  ]
}

# Response:
{
  "status": "success",
  "disruption": {
    "total_entities": 4,
    "entities_disrupted": 2,
    "total_disruption_score": 178.5,
    "avg_disruption_score": 44.6,
    "affected_population": 23500,
    "disruptions_by_type": {
      "road": {
        "count": 1,
        "total_score": 65.3,
        "population": 5000
      },
      "drainage": {
        "count": 1,
        "total_score": 80.2,
        "population": 3000
      },
      "utility": {
        "count": 1,
        "total_score": 25.0,
        "population": 15000
      },
      "bridge": {
        "count": 1,
        "total_score": 8.0,
        "population": 500
      }
    }
  }
}
```

### Dashboard Integration

```bash
# Get comprehensive dashboard
GET /api/v1/digital-twin/dashboard?tenant_id=riyadh_municipality

# Response:
{
  "tenant_id": "riyadh_municipality",
  "timestamp": "2026-03-06T16:30:00",
  "overall_stats": {
    "total_entities": 8,
    "available_count": 6,
    "operational_count": 5,
    "avg_condition": 72.5,
    "avg_capacity": 78.3,
    "high_risk_count": 2
  },
  "health_by_type": [
    {
      "entity_type": "road",
      "total_entities": 2,
      "operational_count": 1,
      "degraded_count": 1,
      "avg_condition_score": 73.5
    },
    {
      "entity_type": "utility",
      "total_entities": 2,
      "operational_count": 2,
      "avg_condition_score": 80.0,
      "critical_risk_count": 0,
      "high_risk_count": 1
    }
  ],
  "high_risk_entities": [
    {
      "entity_id": "utility_001",
      "entity_name": "Water Pump Station #5",
      "risk_level": "high",
      "risk_score": 65.0,
      "failure_probability": 45.0
    },
    {
      "entity_id": "drainage_001",
      "risk_level": "high",
      "maintenance_overdue": true
    }
  ],
  "recent_simulations": [
    {
      "simulation_id": "sim_20260306_143022_5678",
      "scenario_name": "Infrastructure Component Failure",
      "entities_impacted": 3,
      "population_affected": 16500
    }
  ]
}
```

---

## API Reference

### Simulation Endpoints

#### POST /api/v1/digital-twin/simulate
Execute simulation scenario.

**Request:**
```json
{
  "tenant_id": "riyadh_municipality",
  "scenario_code": "infrastructure_failure",
  "target_entity_id": "utility_001",
  "severity_level": "high",
  "parameters": {
    "custom_param": "value"
  }
}
```

**Response:** Simulation results with impacts, cascades, service disruptions.

#### GET /api/v1/digital-twin/simulations/{simulation_id}
Get detailed simulation results.

#### GET /api/v1/digital-twin/simulations?tenant_id={id}
List recent simulations.

#### GET /api/v1/digital-twin/scenarios?tenant_id={id}
Get available scenario templates.

### State Management Endpoints

#### GET /api/v1/digital-twin/state/{entity_id}
Get current digital twin state for entity.

#### POST /api/v1/digital-twin/state/{entity_id}
Update entity state.

**Request:**
```json
{
  "condition_score": 75.0,
  "service_capacity": 80.0,
  "risk_score": 35.0,
  "sensor_readings": {
    "temperature": 45.5
  }
}
```

#### GET /api/v1/digital-twin/health?tenant_id={id}&entity_type={type}
Get infrastructure health metrics.

#### GET /api/v1/digital-twin/high-risk?tenant_id={id}&limit={n}
Get high-risk entities requiring attention.

### Impact Analysis Endpoints

#### POST /api/v1/digital-twin/impact/predict
Quick impact prediction (no full simulation).

#### POST /api/v1/digital-twin/impact/service-disruption
Calculate service disruption across entities.

#### GET /api/v1/digital-twin/impact/cascade/{entity_id}?max_depth={n}
Identify entities affected through dependencies.

### Dependency Graph Endpoints

#### GET /api/v1/digital-twin/dependencies/{entity_id}
Get entity dependencies and dependents.

### Sensor Endpoints

#### GET /api/v1/digital-twin/sensors/{entity_id}
Get sensors attached to entity.

#### GET /api/v1/digital-twin/sensors/{sensor_id}/readings?limit={n}
Get recent sensor readings (time series).

#### POST /api/v1/digital-twin/sensors/{sensor_id}/reading
Record new sensor reading.

### Dashboard Endpoint

#### GET /api/v1/digital-twin/dashboard?tenant_id={id}
Get comprehensive dashboard data.

---

## Integration Patterns

### 1. Event-Driven State Updates

```python
# Subscribe to sensor events
@event_bus.subscribe("sensor_reading_recorded")
async def on_sensor_reading(event_data):
    digital_twin = get_digital_twin_engine()
    
    # Update entity state based on sensor
    await digital_twin.update_entity_state(
        entity_id=event_data['entity_id'],
        sensor_readings={
            event_data['sensor_type']: event_data['reading_value']
        }
    )
```

### 2. Integration with Early Warning Engine

```python
# Digital twin triggers early warning
digital_twin.register_event_listener('state_alert', 
    lambda data: early_warning_engine.create_alert(
        alert_type=data['type'],
        entity_id=data['entity_id'],
        severity='high'
    )
)
```

### 3. Integration with Forecasting Engine

```python
# Use forecasts to predict future state
forecasts = await forecasting_engine.predict_infrastructure_condition(
    entity_id='road_001',
    forecast_horizon_days=30
)

# Update digital twin with predictions
await digital_twin.update_entity_state(
    entity_id='road_001',
    predicted_failure_date=forecasts['predicted_failure_date'],
    estimated_remaining_life=forecasts['remaining_life_years']
)
```

### 4. Integration with Workflow Engine

```python
# Trigger maintenance workflow on critical simulation
@digital_twin.register_event_listener('simulation_completed')
async def on_simulation_complete(event_data):
    if event_data['severity_level'] == 'critical':
        # Start emergency maintenance workflow
        await workflow_engine.start_workflow(
            template_code='emergency_maintenance',
            entity_id=event_data['target_entity_id']
        )
```

---

## Configuration

### Environment Variables

```bash
# Digital Twin Settings
DIGITAL_TWIN_CASCADE_DECAY_FACTOR=0.8
DIGITAL_TWIN_MIN_CASCADE_THRESHOLD=0.1
DIGITAL_TWIN_MAX_CASCADE_DEPTH=5

# Auto-simulation triggers
DIGITAL_TWIN_AUTO_SIMULATE_ON_FAILURE=true
DIGITAL_TWIN_AUTO_SIMULATE_SEVERITY=high

# Sensor integration
DIGITAL_TWIN_SENSOR_UPDATE_INTERVAL_SECONDS=60
```

### Customizing Simulation Parameters

```python
# Modify engine parameters
digital_twin = get_digital_twin_engine()
digital_twin.cascade_decay_factor = 0.7  # Faster decay
digital_twin.max_cascade_depth = 7  # Deeper cascade analysis
```

---

## Testing

### Unit Tests

```python
import pytest
from digital_twin_engine import DigitalTwinEngine

@pytest.mark.asyncio
async def test_simulate_infrastructure_failure():
    engine = DigitalTwinEngine(db_pool)
    
    result = await engine.simulate_event(
        tenant_id="test_tenant",
        scenario_code="infrastructure_failure",
        target_entity_id="test_utility_001",
        severity_level="high"
    )
    
    assert result['status'] == 'completed'
    assert result['summary']['entities_impacted'] > 0
    assert result['summary']['cascade_depth_reached'] >= 0

@pytest.mark.asyncio
async def test_cascading_impact_calculation():
    engine = DigitalTwinEngine(db_pool)
    
    affected = await engine.identify_affected_entities(
        tenant_id="test_tenant",
        source_entity_id="test_bridge_001",
        max_depth=3
    )
    
    assert len(affected) > 0
    assert all(e['cascade_level'] <= 3 for e in affected)
```

### Integration Tests

```bash
# Deploy SQL schema
psql -U digital -d digital_employees -f schema_digital_twin.sql

# Start server
python main.py

# Run simulation
curl -X POST http://localhost:8000/api/v1/digital-twin/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "riyadh_municipality",
    "scenario_code": "infrastructure_failure",
    "target_entity_id": "utility_001",
    "severity_level": "high"
  }'

# Verify results
curl http://localhost:8000/api/v1/digital-twin/simulations/{simulation_id}
```

---

## Performance Optimization

### Database Indexing

```sql
-- Already created in schema
CREATE INDEX idx_digital_twin_states_condition ON digital_twin_states(current_condition, tenant_id);
CREATE INDEX idx_digital_twin_states_risk ON digital_twin_states(risk_level, tenant_id);
CREATE INDEX idx_entity_rel_source ON entity_relationships(source_entity_id, tenant_id);
```

### Query Optimization

```python
# Use views for complex aggregations
health = await conn.fetch("""
    SELECT * FROM v_infrastructure_health
    WHERE tenant_id = $1
""", tenant_id)

# Use recursive SQL for cascade calculations
# (Already optimized in calculate_cascade_impact function)
```

### Caching Strategy

```python
# Cache entity states (short TTL due to real-time updates)
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_entity_state_cached(entity_id):
    # Cache for 30 seconds
    return db.fetch_entity_state(entity_id)
```

### Simulation Performance

```python
# Limit cascade depth for faster simulations
result = await engine.simulate_event(
    ...,
    parameters={'max_cascade_depth': 3}  # Reduce from default 5
)

# Use quick prediction for non-critical decisions
impact = await engine.predict_impact(...)  # Faster than full simulation
```

---

## Conclusion

The Digital Twin Engine provides comprehensive infrastructure simulation with:

✅ **Real-time state tracking** of all infrastructure entities  
✅ **Multi-scenario simulation** (5 predefined scenarios)  
✅ **Cascading impact prediction** through dependency graphs  
✅ **Service disruption analysis** with population impact  
✅ **Sensor integration** for real-time data feeds  
✅ **Decision support** for infrastructure management  
✅ **Automatic simulation triggers** on critical events  

For support or questions, contact the development team.

---

**Document Version:** 1.0  
**Last Updated:** March 6, 2026  
**Maintainer:** Digital Infrastructure Team
