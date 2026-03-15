# Executive Command Center - Dashboard Examples & Documentation

**Created:** March 6, 2026  
**Status:** Production Ready  
**Purpose:** Real-time operational intelligence dashboards for leadership and decision makers

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Dashboard Examples](#dashboard-examples)
4. [API Reference](#api-reference)
5. [Integration Patterns](#integration-patterns)
6. [Configuration](#configuration)

---

## System Overview

The **Executive Command Center** aggregates operational intelligence from multiple engines to provide real-time dashboards for executive decision-making.

### Data Sources

The Executive Command Center aggregates data from:

| Engine | Data Provided |
|--------|---------------|
| **Digital Twin Engine** | Infrastructure health, risk scores, entity states, simulation results |
| **Workflow Engine** | Active workflows, backlog, overdue tasks, completion metrics |
| **Knowledge Memory Engine** | Learning insights, FAQ patterns, response improvements |
| **Forecasting Engine** | Predictive maintenance, failure predictions, capacity forecasts |
| **Early Warning Engine** | Critical alerts, incident reports, safety warnings |
| **Government Operations Engine** | Government entity performance, service delivery metrics |
| **National Infrastructure Engine** | Multi-region aggregation, national trends |

### Components

| Component | Description | Lines |
|-----------|-------------|-------|
| **schema_executive_command_center.sql** | Database schema (5 tables, 3 functions, 4 views) | ~1,200 lines |
| **executive_command_center.py** | Core Python aggregation engine | ~650 lines |
| **executive_router.py** | REST API endpoints | ~550 lines |

### Database Tables

| Table | Purpose |
|-------|---------|
| `executive_snapshots` | Periodic snapshots of executive metrics |
| `executive_alerts` | High-priority alerts for executive attention |
| `infrastructure_priorities` | Strategic investment priorities |
| `risk_zones` | Geographic zones with elevated risk |
| `executive_insights` | AI-generated insights and recommendations |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    DATA SOURCES                                 │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐     │
│  │ Digital Twin  │  │   Workflow    │  │   Knowledge   │     │
│  │    Engine     │  │    Engine     │  │    Memory     │     │
│  └───────┬───────┘  └───────┬───────┘  └───────┬───────┘     │
│          │                   │                   │             │
└──────────┼───────────────────┼───────────────────┼─────────────┘
           │                   │                   │
           ▼                   ▼                   ▼
┌─────────────────────────────────────────────────────────────────┐
│          EXECUTIVE COMMAND CENTER AGGREGATION ENGINE            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Snapshot Generator                                       │  │
│  │  - Infrastructure health score (0-100)                    │  │
│  │  - Operational efficiency score (0-100)                   │  │
│  │  - Risk index (0-100)                                     │  │
│  │  - Active incidents count                                 │  │
│  │  - Critical alerts count                                  │  │
│  │  - Workflow backlog                                       │  │
│  │  - Maintenance backlog                                    │  │
│  │  - Budget risk projection                                 │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Intelligence Aggregation                                 │  │
│  │  - Top 5 risks                                            │  │
│  │  - Top 5 failing assets                                   │  │
│  │  - Top 5 priorities                                       │  │
│  │  - Geographic risk zones                                  │  │
│  │  - Trend indicators                                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Alert Management                                         │  │
│  │  - Critical alert detection                               │  │
│  │  - Executive escalation                                   │  │
│  │  - Status tracking                                        │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    POSTGRESQL DATABASE                          │
│  - Executive snapshots (periodic aggregations)                  │
│  - Executive alerts (high-priority notifications)               │
│  - Infrastructure priorities (strategic investments)            │
│  - Risk zones (geographic risk assessment)                      │
│  - Executive insights (AI recommendations)                      │
└─────────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────────┐
│                  REST API (FastAPI) ENDPOINTS                   │
│  GET  /api/v1/executive/overview                                │
│  GET  /api/v1/executive/risk-map                                │
│  GET  /api/v1/executive/incidents                               │
│  GET  /api/v1/executive/infrastructure-health                   │
│  GET  /api/v1/executive/priorities                              │
│  GET  /api/v1/executive/failing-assets                          │
│  POST /api/v1/executive/snapshot                                │
│  GET  /api/v1/executive/summary                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Dashboard Examples

### Example 1: Executive Overview Dashboard

**Use Case:** Chief Executive needs comprehensive system status at a glance.

```bash
GET /api/v1/executive/overview?tenant_id=riyadh_municipality

# Response:
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "overview": {
    "snapshot_id": "snap_20260306_140000_riya",
    "generated_at": "2026-03-06T14:00:00",
    
    # KEY METRICS
    "infrastructure_health_score": 78.5,  # 0-100 (Higher = Better)
    "operational_efficiency_score": 82.3,  # 0-100 (Higher = Better)
    "risk_index": 42.8,  # 0-100 (Lower = Better)
    "service_quality_score": 85.2,  # 0-100 (Higher = Better)
    
    # INFRASTRUCTURE STATUS
    "total_infrastructure_entities": 8,
    "operational_entities": 5,  # 62.5% operational
    "degraded_entities": 2,  # 25% degraded
    "failed_entities": 1,  # 12.5% failed
    "critical_risk_entities": 2,
    
    # ACTIVE ISSUES
    "active_incidents": 3,
    "critical_alerts": 1,
    "high_priority_alerts": 2,
    
    # WORKFLOW STATUS
    "workflow_backlog": 12,
    "active_workflows": 8,
    "overdue_workflows": 3,
    "completed_today": 15,
    
    # MAINTENANCE STATUS
    "maintenance_backlog": 5,
    "overdue_maintenance": 2,
    "emergency_repairs": 1,
    
    # FINANCIAL PROJECTIONS
    "budget_risk_projection": 2500000.00,  # SAR
    "estimated_maintenance_cost": 3200000.00,  # SAR
    "estimated_emergency_cost": 500000.00,  # SAR
    
    # GEOGRAPHIC RISK
    "critical_risk_zones": 1,
    "affected_population": 12000,
    
    # TREND INDICATORS (vs previous period)
    "trends": {
      "health_score_change": -2.3,  # % change
      "health_trend": "declining",
      "risk_index_change": 5.1,  # % change
      "risk_trend": "increasing",
      "incidents_change": 1,
      "incidents_trend": "worsening"
    },
    
    # TOP 5 CRITICAL ALERTS
    "top_alerts": [
      {
        "alert_id": "alert_exec_001",
        "alert_type": "infrastructure_failure",
        "severity": "critical",
        "priority": 10,
        "alert_title": "Water Pump Station #5 High Failure Risk",
        "affected_population": 15000,
        "operational_impact": "severe",
        "financial_impact": 50000.00,
        "requires_executive_action": true,
        "status": "active",
        "age_hours": 12.5,
        "created_at": "2026-03-06T01:30:00"
      },
      {
        "alert_id": "alert_exec_002",
        "alert_type": "service_disruption",
        "severity": "high",
        "priority": 8,
        "alert_title": "Drainage Network Near Capacity",
        "affected_population": 3000,
        "status": "acknowledged",
        "acknowledged_by": "operations_manager",
        "age_hours": 6.2
      }
    ],
    
    # TOP 5 PRIORITIES
    "top_priorities": [
      {
        "priority_id": "pri_infra_001",
        "priority_rank": 1,
        "priority_category": "replacement",
        "priority_title": "Replace Aging Water Pump Station",
        "entity_name": "Water Pump Station #5",
        "current_condition_score": 72.0,
        "risk_reduction_potential": 80.0,  # %
        "population_benefited": 15000,
        "estimated_cost": 2000000.00,
        "roi_score": 85.5,
        "status": "identified",
        "recommended_start_date": "2026-04-01"
      },
      {
        "priority_id": "pri_infra_002",
        "priority_rank": 2,
        "priority_category": "maintenance",
        "priority_title": "Upgrade Al-Malaz Drainage Network",
        "estimated_cost": 3500000.00,
        "population_benefited": 12000,
        "status": "approved"
      }
    ],
    
    # TOP 5 FAILING ASSETS
    "failing_assets": [
      {
        "entity_id": "utility_001",
        "entity_name": "Water Pump Station #5",
        "entity_type": "utility",
        "current_condition": "degraded",
        "condition_score": 72.0,
        "risk_level": "high",
        "risk_score": 65.0,
        "failure_probability": 45.0,  # %
        "predicted_failure_date": "2026-12-01",
        "age_years": 28,
        "maintenance_overdue": true
      },
      {
        "entity_id": "drainage_001",
        "entity_name": "Al-Malaz Drainage Network",
        "current_condition": "degraded",
        "condition_score": 55.0,
        "risk_level": "high",
        "failure_probability": 38.0
      }
    ]
  }
}
```

#### Dashboard Visualization

```
╔══════════════════════════════════════════════════════════════════╗
║           RIYADH MUNICIPALITY - EXECUTIVE DASHBOARD              ║
║                    March 6, 2026 - 14:00                         ║
╠══════════════════════════════════════════════════════════════════╣
║  SYSTEM HEALTH                                                   ║
║  ┌─────────────────────────────────────────────────────────┐    ║
║  │ Infrastructure Health    [████████────] 78.5%  ↓ -2.3%  │    ║
║  │ Operational Efficiency   [█████████───] 82.3%           │    ║
║  │ Risk Index              [█████───────] 42.8%  ↑ +5.1%  │    ║
║  │ Service Quality         [█████████───] 85.2%           │    ║
║  └─────────────────────────────────────────────────────────┘    ║
║                                                                  ║
║  INFRASTRUCTURE STATUS           ACTIVE ISSUES                  ║
║  ┌──────────────────────┐       ┌──────────────────────┐      ║
║  │ ⚙️  Operational:  5  │       │ 🚨 Critical:      1  │      ║
║  │ ⚠️  Degraded:     2  │       │ ⚠️  High Priority: 2  │      ║
║  │ ❌ Failed:        1  │       │ 📋 Active:        3  │      ║
║  │ 🔴 Critical Risk: 2  │       │ 🔧 Overdue:       3  │      ║
║  └──────────────────────┘       └──────────────────────┘      ║
║                                                                  ║
║  💰 FINANCIAL IMPACT                                            ║
║  ┌─────────────────────────────────────────────────────────┐    ║
║  │ Budget Risk:      SAR 2,500,000                          │    ║
║  │ Maintenance Cost: SAR 3,200,000                          │    ║
║  │ Emergency Cost:   SAR   500,000                          │    ║
║  └─────────────────────────────────────────────────────────┘    ║
║                                                                  ║
║  🚨 TOP CRITICAL ALERTS                                         ║
║  ┌─────────────────────────────────────────────────────────┐    ║
║  │ 1. Water Pump Station #5 High Failure Risk              │    ║
║  │    Impact: 15,000 people | SAR 50,000 | 12.5 hours ago  │    ║
║  │    🔴 REQUIRES EXECUTIVE ACTION                          │    ║
║  │                                                           │    ║
║  │ 2. Drainage Network Near Capacity                        │    ║
║  │    Impact: 3,000 people | Acknowledged | 6.2 hours ago   │    ║
║  └─────────────────────────────────────────────────────────┘    ║
╚══════════════════════════════════════════════════════════════════╝
```

---

### Example 2: Risk Map Dashboard

**Use Case:** Identify geographic zones requiring immediate attention.

```bash
GET /api/v1/executive/risk-map?tenant_id=riyadh_municipality

# Response:
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "risk_zones_count": 1,
  "risk_zones": [
    {
      "zone_id": "zone_risk_001",
      "zone_name": "Al-Malaz District",
      "zone_type": "district",
      
      # GEOGRAPHIC BOUNDARIES (GeoJSON)
      "zone_geometry": {
        "type": "Polygon",
        "coordinates": [
          [[46.72, 24.68], [46.73, 24.68], [46.73, 24.69], [46.72, 24.69], [46.72, 24.68]]
        ]
      },
      "zone_centroid": {"type": "Point", "coordinates": [46.725, 24.685]},
      "zone_area_km2": 2.5,
      
      # RISK ASSESSMENT
      "risk_level": "high",
      "overall_risk_score": 78.5,
      "infrastructure_risk_score": 85.0,
      "environmental_risk_score": 75.0,
      "social_risk_score": 65.0,
      
      # RISK FACTORS
      "primary_risk_factors": [
        "aging_infrastructure",
        "drainage_inadequacy",
        "flood_prone"
      ],
      
      # IMPACT
      "population_at_risk": 12000,
      "critical_infrastructure_count": 5,
      "failed_entities_count": 1,
      "degraded_entities_count": 2,
      "high_risk_entities_count": 2,
      "active_incidents": 2,
      "active_alerts": 3,
      
      # RECOMMENDED ACTIONS
      "recommended_actions": [
        "Upgrade drainage network",
        "Replace aging utility",
        "Enhanced monitoring"
      ],
      "estimated_mitigation_cost": 3500000.00,
      
      # MONITORING
      "status": "active",
      "monitoring_intensity": "enhanced",
      "last_inspection_date": "2026-02-15T10:00:00"
    }
  ]
}
```

#### Risk Map Visualization

```
┌─────────────────────────────────────────────────────────────────┐
│                    RISK MAP - GEOGRAPHIC VIEW                    │
│                                                                  │
│     Legend:  🔴 Critical  🟠 High  🟡 Medium  🟢 Low            │
│                                                                  │
│  Riyadh Municipality                                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                                                           │  │
│  │         🟢                 🟡                             │  │
│  │                                                           │  │
│  │    🟡           🟠 Al-Malaz District                     │  │
│  │                   ├─ 12,000 population at risk           │  │
│  │                   ├─ 5 critical infrastructure           │  │
│  │                   ├─ Risk Score: 78.5                    │  │
│  │                   └─ Mitigation Cost: SAR 3.5M           │  │
│  │                                                           │  │
│  │         🟢                 🟢                             │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  Risk Factors:                                                  │
│  • Aging infrastructure (85% risk)                              │
│  • Drainage inadequacy (75% risk)                               │
│  • Flood-prone area (65% risk)                                  │
│                                                                  │
│  Recommended Actions:                                           │
│  1. Upgrade drainage network (Priority 1)                       │
│  2. Replace aging utility (Priority 2)                          │
│  3. Enhanced monitoring (Ongoing)                               │
└─────────────────────────────────────────────────────────────────┘
```

---

### Example 3: Infrastructure Health Breakdown

**Use Case:** Detailed health analysis by infrastructure type.

```bash
GET /api/v1/executive/infrastructure-health?tenant_id=riyadh_municipality

# Response:
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "infrastructure_health": {
    "total_entities": 8,
    "by_type": [
      {
        "entity_type": "utility",
        "total_count": 2,
        "operational": 2,
        "degraded": 0,
        "failed": 0,
        "avg_condition": 80.0,
        "avg_service_capacity": 86.5,
        "critical_risk_count": 1
      },
      {
        "entity_type": "road",
        "total_count": 2,
        "operational": 1,
        "degraded": 1,
        "failed": 0,
        "avg_condition": 73.5,
        "avg_service_capacity": 78.0,
        "critical_risk_count": 0
      },
      {
        "entity_type": "drainage",
        "total_count": 1,
        "operational": 0,
        "degraded": 1,
        "failed": 0,
        "avg_condition": 55.0,
        "avg_service_capacity": 60.0,
        "critical_risk_count": 1
      },
      {
        "entity_type": "bridge",
        "total_count": 1,
        "operational": 1,
        "degraded": 0,
        "failed": 0,
        "avg_condition": 78.0,
        "avg_service_capacity": 90.0,
        "critical_risk_count": 0
      },
      {
        "entity_type": "building",
        "total_count": 1,
        "operational": 1,
        "degraded": 0,
        "failed": 0,
        "avg_condition": 92.0,
        "avg_service_capacity": 100.0,
        "critical_risk_count": 0
      },
      {
        "entity_type": "traffic_signal",
        "total_count": 1,
        "operational": 1,
        "degraded": 0,
        "failed": 0,
        "avg_condition": 80.0,
        "avg_service_capacity": 95.0,
        "critical_risk_count": 0
      }
    ]
  }
}
```

---

### Example 4: Executive Summary (Concise)

**Use Case:** Quick briefing for executive meeting.

```bash
GET /api/v1/executive/summary?tenant_id=riyadh_municipality

# Response:
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "timestamp": "2026-03-06T14:30:00",
  
  "key_metrics": {
    "infrastructure_health_score": 78.5,
    "risk_index": 42.8,
    "active_incidents": 3,
    "critical_alerts": 1,
    "workflow_backlog": 12,
    "maintenance_backlog": 5,
    "budget_risk_projection": 2500000.00
  },
  
  "top_risks": [
    {
      "alert_title": "Water Pump Station #5 High Failure Risk",
      "severity": "critical",
      "affected_population": 15000,
      "financial_impact": 50000.00
    },
    {
      "alert_title": "Drainage Network Near Capacity",
      "severity": "high",
      "affected_population": 3000
    }
  ],
  
  "top_failing_assets": [
    {
      "entity_name": "Water Pump Station #5",
      "condition_score": 72.0,
      "failure_probability": 45.0,
      "age_years": 28
    },
    {
      "entity_name": "Al-Malaz Drainage Network",
      "condition_score": 55.0,
      "failure_probability": 38.0
    }
  ],
  
  "top_priorities": [
    {
      "priority_title": "Replace Aging Water Pump Station",
      "estimated_cost": 2000000.00,
      "population_benefited": 15000,
      "roi_score": 85.5
    },
    {
      "priority_title": "Upgrade Al-Malaz Drainage Network",
      "estimated_cost": 3500000.00,
      "population_benefited": 12000
    }
  ]
}
```

#### Executive Summary Visualization

```
╔══════════════════════════════════════════════════════════════════╗
║              EXECUTIVE SUMMARY - RIYADH MUNICIPALITY             ║
║                      March 6, 2026 - 14:30                       ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  📊 KEY METRICS                                                  ║
║  ├─ Infrastructure Health:  78.5%  (Declining ↓)                ║
║  ├─ Risk Index:            42.8%  (Increasing ↑)                ║
║  ├─ Active Incidents:      3                                     ║
║  ├─ Critical Alerts:       1      (REQUIRES ATTENTION)           ║
║  ├─ Workflow Backlog:      12                                    ║
║  └─ Budget Risk:          SAR 2.5M                               ║
║                                                                  ║
║  🚨 TOP 3 RISKS                                                  ║
║  1. Water Pump Station #5 High Failure Risk                     ║
║     • Impact: 15,000 people                                     ║
║     • Cost: SAR 50,000                                          ║
║     • Status: CRITICAL - EXECUTIVE ACTION REQUIRED              ║
║                                                                  ║
║  2. Drainage Network Near Capacity                              ║
║     • Impact: 3,000 people                                      ║
║     • Status: HIGH - Being Addressed                            ║
║                                                                  ║
║  ⚙️  TOP 3 FAILING ASSETS                                        ║
║  1. Water Pump Station #5 (72% condition, 45% failure risk)     ║
║  2. Al-Malaz Drainage (55% condition, 38% failure risk)         ║
║  3. Olaya Street Section (62% condition, 35% failure risk)      ║
║                                                                  ║
║  🎯 TOP 3 PRIORITIES                                             ║
║  1. Replace Aging Water Pump Station                            ║
║     Cost: SAR 2.0M | Benefit: 15,000 people | ROI: 85.5        ║
║                                                                  ║
║  2. Upgrade Al-Malaz Drainage Network                           ║
║     Cost: SAR 3.5M | Benefit: 12,000 people                     ║
║                                                                  ║
║  3. Road Maintenance (Olaya Street)                             ║
║     Cost: SAR 500K | Benefit: 5,000 people                      ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
```

---

### Example 5: Generating Executive Snapshot

**Use Case:** Generate new snapshot for specific reporting period.

```bash
POST /api/v1/executive/snapshot
Content-Type: application/json

{
  "tenant_id": "riyadh_municipality",
  "snapshot_period": "daily",
  "generated_by": "ceo_office"
}

# Response:
{
  "status": "generated",
  "snapshot": {
    "snapshot_id": "snap_20260306_150000_riya",
    "tenant_id": "riyadh_municipality",
    "generated_at": "2026-03-06T15:00:00",
    "snapshot_period": "daily",
    "generated_by": "ceo_office",
    ... (complete snapshot data)
  }
}
```

---

### Example 6: Managing Executive Alerts

**Use Case:** Acknowledge and resolve critical alerts.

#### Create Executive Alert

```bash
POST /api/v1/executive/alerts
Content-Type: application/json

{
  "tenant_id": "riyadh_municipality",
  "alert_type": "budget_overrun",
  "alert_category": "financial",
  "severity": "high",
  "alert_title": "Emergency Maintenance Budget Exceeded",
  "alert_description": "Q1 emergency maintenance costs exceeded budget by 25%. Additional SAR 500K required.",
  "affected_systems": ["utility_001", "drainage_001"],
  "financial_impact": 500000.00,
  "operational_impact": "moderate",
  "reputational_risk": "medium",
  "source_engine": "finance_system",
  "metadata": {
    "quarter": "Q1",
    "budget_amount": 2000000.00,
    "actual_amount": 2500000.00,
    "overrun_percentage": 25.0
  }
}

# Response:
{
  "status": "created",
  "alert_id": "alert_budget_overrun_20260306_150500"
}
```

#### Acknowledge Alert

```bash
PATCH /api/v1/executive/alerts/alert_exec_001
Content-Type: application/json

{
  "status": "acknowledged",
  "acknowledged_by": "operations_director"
}

# Response:
{
  "status": "updated",
  "alert_id": "alert_exec_001"
}
```

#### Resolve Alert

```bash
PATCH /api/v1/executive/alerts/alert_exec_001
Content-Type: application/json

{
  "status": "resolved",
  "acknowledged_by": "operations_director",
  "resolution_notes": "Scheduled pump station replacement for Q2. Emergency budget approved. Temporary backup system activated."
}

# Response:
{
  "status": "updated",
  "alert_id": "alert_exec_001"
}
```

---

## API Reference

### Executive Overview Endpoints

#### GET /api/v1/executive/overview
Get comprehensive executive overview dashboard.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier

**Returns:**
- Latest snapshot metrics
- Top 5 critical alerts
- Top 5 priorities
- Top 5 failing assets
- Trend indicators

---

#### GET /api/v1/executive/summary
Get concise executive summary.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier

**Returns:**
- Key metrics
- Top 3 risks
- Top 3 failing assets
- Top 3 priorities

---

#### GET /api/v1/executive/health
Health check for Executive Command Center.

**Returns:**
- Service status
- Integration statuses

---

### Infrastructure Health Endpoints

#### GET /api/v1/executive/infrastructure-health
Get infrastructure health breakdown by entity type.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier

**Returns:**
- Health metrics by entity type
- Operational/degraded/failed counts
- Average scores

---

#### GET /api/v1/executive/failing-assets
Get top failing infrastructure assets.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier
- `limit` (optional): Maximum assets (default: 10, max: 100)

**Returns:**
- Failed/degraded assets
- Condition scores
- Failure probabilities

---

### Risk & Alerts Endpoints

#### GET /api/v1/executive/risk-map
Get risk map data for geographic visualization.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier

**Returns:**
- Risk zones with GeoJSON boundaries
- Risk scores
- Population at risk
- Recommended actions

---

#### GET /api/v1/executive/incidents
Get active incidents and critical alerts.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier
- `limit` (optional): Maximum incidents (default: 20, max: 100)

**Returns:**
- Critical and high severity alerts
- Incident details
- Impact assessment

---

#### GET /api/v1/executive/alerts
Get executive alerts with filtering.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier
- `severity` (optional): Filter by severity
- `status` (optional): Filter by status
- `limit` (optional): Maximum alerts (default: 50, max: 200)

---

#### POST /api/v1/executive/alerts
Create new executive alert.

**Request Body:**
```json
{
  "tenant_id": "string",
  "alert_type": "string",
  "alert_category": "operational|financial|safety|compliance",
  "severity": "critical|high|medium|low",
  "alert_title": "string",
  "alert_description": "string",
  "affected_systems": ["string"],
  "affected_population": 0,
  "operational_impact": "severe|moderate|minor|negligible",
  "financial_impact": 0,
  "reputational_risk": "high|medium|low"
}
```

---

#### PATCH /api/v1/executive/alerts/{alert_id}
Update alert status.

**Request Body:**
```json
{
  "status": "acknowledged|investigating|resolved|dismissed",
  "acknowledged_by": "string",
  "resolution_notes": "string"
}
```

---

### Priorities Endpoints

#### GET /api/v1/executive/priorities
Get top infrastructure priorities.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier
- `limit` (optional): Maximum priorities (default: 10, max: 50)

**Returns:**
- Ranked priorities
- Cost estimates
- ROI scores
- Population benefited

---

### Snapshot Endpoints

#### POST /api/v1/executive/snapshot
Generate new executive snapshot.

**Request Body:**
```json
{
  "tenant_id": "string",
  "snapshot_period": "hourly|daily|weekly|monthly",
  "generated_by": "string"
}
```

---

#### GET /api/v1/executive/snapshots
Get recent executive snapshots.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier
- `limit` (optional): Number of snapshots (default: 10, max: 50)

---

#### GET /api/v1/executive/snapshots/{snapshot_id}
Get specific snapshot by ID.

---

### Insights Endpoints

#### GET /api/v1/executive/insights
Get AI-generated executive insights.

**Query Parameters:**
- `tenant_id` (required): Tenant identifier
- `category` (optional): operational|financial|strategic|risk
- `limit` (optional): Maximum insights (default: 10, max: 50)

---

## Integration Patterns

### 1. Automated Snapshot Generation

```python
# Schedule hourly snapshots
import asyncio
from executive_command_center import get_executive_command_center

async def generate_periodic_snapshots():
    """Background task to generate hourly snapshots"""
    executive = get_executive_command_center()
    
    while True:
        try:
            await asyncio.sleep(3600)  # 1 hour
            
            # Generate snapshot for all tenants
            for tenant_id in get_all_tenants():
                snapshot = await executive.generate_snapshot(
                    tenant_id=tenant_id,
                    snapshot_period='hourly',
                    generated_by='system'
                )
                print(f"Generated snapshot {snapshot['snapshot_id']} for {tenant_id}")
        
        except Exception as e:
            print(f"Snapshot generation error: {e}")

# Start background task
asyncio.create_task(generate_periodic_snapshots())
```

### 2. Event-Driven Alert Creation

```python
# Create executive alert on critical infrastructure failure
@event_bus.subscribe("infrastructure_failure")
async def on_infrastructure_failure(event_data):
    executive = get_executive_command_center()
    
    # Escalate to executive if critical
    if event_data.get('severity') == 'critical':
        alert_id = await executive.create_executive_alert(
            tenant_id=event_data['tenant_id'],
            alert_type='infrastructure_failure',
            alert_category='operational',
            severity='critical',
            alert_title=f"{event_data['entity_name']} Critical Failure",
            alert_description=event_data['description'],
            affected_systems=[event_data['entity_id']],
            affected_population=event_data.get('affected_population', 0),
            operational_impact='severe',
            financial_impact=event_data.get('estimated_cost', 0),
            source_engine='digital_twin_engine',
            source_entity_id=event_data['entity_id']
        )
        print(f"Executive alert created: {alert_id}")
```

### 3. Dashboard Integration

```javascript
// Frontend: Fetch executive dashboard
async function loadExecutiveDashboard(tenantId) {
    const response = await fetch(`/api/v1/executive/overview?tenant_id=${tenantId}`);
    const data = await response.json();
    
    if (data.status === 'success') {
        renderHealthScores(data.overview);
        renderCriticalAlerts(data.overview.top_alerts);
        renderTopPriorities(data.overview.top_priorities);
        renderFailingAssets(data.overview.failing_assets);
        renderTrends(data.overview.trends);
    }
}

// Refresh every 5 minutes
setInterval(() => loadExecutiveDashboard('riyadh_municipality'), 300000);
```

---

## Configuration

### Environment Variables

```bash
# Executive Command Center Settings
EXEC_SNAPSHOT_INTERVAL_MINUTES=60
EXEC_ALERT_THRESHOLD_CRITICAL=80
EXEC_HEALTH_THRESHOLD_WARNING=60
EXEC_CACHE_TTL_SECONDS=300

# Integration Settings
ENABLE_AUTO_SNAPSHOT_GENERATION=true
ENABLE_AUTO_ALERT_ESCALATION=true
```

### Customizing Snapshot Generation

```python
# Modify snapshot interval
executive = get_executive_command_center()
executive.snapshot_interval_minutes = 30  # Generate every 30 minutes
executive.alert_threshold_critical = 85  # Adjust alert threshold
```

---

## Testing

### Integration Tests

```bash
# Deploy SQL schema
psql -U digital -d digital_employees -f schema_executive_command_center.sql

# Start server
python main.py

# Test overview endpoint
curl http://localhost:8000/api/v1/executive/overview?tenant_id=riyadh_municipality

# Test snapshot generation
curl -X POST http://localhost:8000/api/v1/executive/snapshot \
  -H "Content-Type: application/json" \
  -d '{"tenant_id": "riyadh_municipality", "snapshot_period": "hourly"}'
```

---

## Conclusion

The Executive Command Center provides comprehensive operational intelligence with:

✅ **Real-time aggregation** from multiple engines  
✅ **Executive-level metrics** (health scores, risk indices)  
✅ **Geographic risk visualization** with GeoJSON boundaries  
✅ **Critical alert management** with escalation workflows  
✅ **Strategic priority tracking** with ROI analysis  
✅ **Trend analysis** for decision support  
✅ **Automated snapshot generation** for historical tracking  

For support or questions, contact the development team.

---

**Document Version:** 1.0  
**Last Updated:** March 6, 2026  
**Maintainer:** Executive Intelligence Team
