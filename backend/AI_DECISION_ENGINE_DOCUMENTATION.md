# 🧠 AI Decision Intelligence Engine - Phase 27

## Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Decision Models](#decision-models)
4. [Multi-Factor Scoring System](#multi-factor-scoring-system)
5. [API Reference](#api-reference)
6. [Database Schema](#database-schema)
7. [Integration Guide](#integration-guide)
8. [Usage Examples](#usage-examples)
9. [Performance Optimization](#performance-optimization)
10. [Maintenance & Operations](#maintenance--operations)

---

## Overview

The **AI Decision Intelligence Engine** is a strategic decision support system that generates data-driven recommendations for infrastructure planning, service improvements, and operational optimization. It analyzes city data across multiple dimensions to identify opportunities, gaps, risks, and future needs.

### Key Features

✅ **5 Specialized Decision Models**
- Infrastructure Investment Analysis
- Service Gap Detection
- Risk Mitigation Prioritization
- Urban Growth Planning
- Resource Optimization

✅ **Multi-Factor Scoring System**
- 6-dimensional recommendation evaluation
- Weighted overall score calculation
- Priority-based categorization

✅ **Comprehensive Recommendations**
- Implementation plans with detailed steps
- Risk assessment and dependencies
- Cost/timeline estimates
- Population impact analysis

✅ **Feedback Learning Loop**
- Implementation outcome tracking
- Prediction accuracy validation
- Continuous model improvement

✅ **Strategic Integration**
- Data Lake Engine integration
- Digital Twin data access
- Scenario Simulation support
- Executive Reporting alignment

### Business Value

| Benefit | Impact |
|---------|--------|
| **Data-Driven Decisions** | Replace intuition with evidence-based recommendations |
| **Strategic Planning** | Proactive infrastructure planning aligned with future needs |
| **Risk Reduction** | Identify and prioritize high-risk infrastructure before failures |
| **Service Equity** | Detect and address underserved populations and areas |
| **Financial Optimization** | Find efficiency improvements and cost savings opportunities |
| **Population Impact** | Quantify and maximize citizen benefits from projects |

---

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                                                               │
│                AI DECISION INTELLIGENCE ENGINE                │
│                                                               │
├────────────────┬──────────────────┬───────────────────────┬──┤
│ Decision Models│  Scoring Engine  │  Recommendation Gen   │DB│
├────────────────┴──────────────────┴───────────────────────┴──┤
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │Infrastructure│  │ Service Gap  │  │ Risk Mitigation  │  │
│  │  Investment  │  │  Detection   │  │   Prioritization │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
│                                                               │
│  ┌──────────────┐  ┌──────────────────────────────────────┐  │
│  │ Urban Growth │  │  Resource Optimization              │  │
│  │   Planning   │  │                                     │  │
│  └──────────────┘  └──────────────────────────────────────┘  │
│                                                               │
├────────────────────────────────────────────────────────────────┤
│                        REST API Layer                          │
│  POST /analyze  │  GET /recommendations  │  POST /feedback  │
└────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
1. DATA COLLECTION
   ├─ City metrics (population, budget, services)
   ├─ Infrastructure condition data
   ├─ Service coverage statistics
   ├─ Risk assessments
   └─ Resource utilization metrics
          │
          ▼
2. MODEL EXECUTION
   ├─ Apply decision model algorithms
   ├─ Query relevant datasets
   ├─ Calculate opportunity scores
   └─ Generate recommendation candidates
          │
          ▼
3. SCORING & PRIORITIZATION
   ├─ Evaluate 6 scoring dimensions
   ├─ Calculate weighted overall score
   ├─ Assign priority levels
   └─ Rank recommendations
          │
          ▼
4. RECOMMENDATION GENERATION
   ├─ Create implementation plans
   ├─ Identify risks and dependencies
   ├─ Estimate costs and timelines
   └─ Calculate population impact
          │
          ▼
5. STORAGE & DELIVERY
   ├─ Store in database
   ├─ Return via REST API
   ├─ Track implementation
   └─ Collect feedback for learning
```

---

## Decision Models

### 1. Infrastructure Investment Model

**Purpose:** Identify and prioritize infrastructure investment needs based on asset condition, capacity, and population growth.

**Analysis Factors:**
- Asset aging (condition score < 60)
- Population growth areas (rate > 5%)
- Service overutilization (capacity > 85%)
- Criticality levels

**Recommendations Generated:**
1. **Replace Aging Infrastructure** 
   - Target: Critical assets in poor condition
   - Priority: Based on condition score and impact
   - Timeline: Immediate to 6 months

2. **Expand Infrastructure in Growth Areas**
   - Target: Districts with population increase > 5%
   - Priority: Proactive capacity planning
   - Timeline: 12-24 months

3. **Upgrade Overutilized Services**
   - Target: Services at > 85% capacity
   - Priority: Prevent service failures
   - Timeline: 6-12 months

**Configuration:**
```python
{
    "weight_impact": 0.30,
    "weight_cost": 0.25,
    "weight_population": 0.25,
    "weight_urgency": 0.20
}
```

**Example Output:**
```json
{
  "recommendation_id": "infra_inv_202603_001",
  "title": "Replace Aging Water Infrastructure in District 5",
  "priority": "critical",
  "overall_score": 87.5,
  "estimated_cost": 5000000,
  "estimated_duration": 180,
  "affected_population": 45000,
  "implementation_steps": [
    "1. Conduct detailed asset condition survey",
    "2. Design replacement system",
    "3. Secure funding and approvals",
    "4. Procure materials and contractors",
    "5. Execute replacement with minimal service disruption"
  ]
}
```

---

### 2. Service Gap Detection Model

**Purpose:** Identify geographic and demographic populations lacking adequate service coverage.

**Analysis Factors:**
- Geographic coverage ratios (< 70%)
- Demographic access rates (< 60%)
- Service quality metrics
- Equity considerations

**Recommendations Generated:**
1. **Address Geographic Service Gaps**
   - Target: Underserved districts
   - Priority: Based on gap severity and population
   - Focus: Spatial equity

2. **Improve Demographic Group Access**
   - Target: Groups with low access rates
   - Priority: Social equity priority
   - Focus: Barrier removal

**Configuration:**
```python
{
    "gap_threshold": 0.3,  # 30% gap triggers recommendation
    "population_threshold": 1000,
    "priority_underserved": true
}
```

**Example Output:**
```json
{
  "recommendation_id": "svc_gap_202603_002",
  "title": "Establish Healthcare Facility in South District",
  "priority": "high",
  "overall_score": 82.3,
  "estimated_cost": 3000000,
  "affected_population": 25000,
  "impact_categories": ["service_delivery", "social"]
}
```

---

### 3. Risk Mitigation Model

**Purpose:** Prioritize risk reduction initiatives based on probability, impact, and cost-effectiveness.

**Analysis Factors:**
- Infrastructure failure probability (>= 70%)
- Public safety risks (severity >= 70)
- Expected loss calculations
- Mitigation ROI

**Recommendations Generated:**
1. **Mitigate Infrastructure Failure Risks**
   - Target: High-risk assets (probability × impact)
   - Priority: Critical if expected loss > threshold
   - Focus: Preventive action

2. **Address Public Safety Concerns**
   - Target: High-severity safety risks
   - Priority: Immediate action for severity > 85
   - Focus: Citizen protection

**Configuration:**
```python
{
    "risk_threshold": 0.7,
    "cost_effectiveness_weight": 0.35,
    "impact_weight": 0.65
}
```

**Example Output:**
```json
{
  "recommendation_id": "risk_mit_202603_003",
  "title": "Reinforce Bridge #47 - High Structural Risk",
  "priority": "critical",
  "overall_score": 91.2,
  "risk_reduction": 95,
  "estimated_cost": 2500000,
  "supporting_data": {
    "failure_probability": 0.78,
    "expected_loss": 12000000,
    "roi": 480
  }
}
```

---

### 4. Urban Growth Model

**Purpose:** Predict city growth patterns and recommend proactive infrastructure development.

**Analysis Factors:**
- Population projections (10-year horizon)
- Capacity gap analysis
- Land use patterns
- Economic development trends

**Recommendations Generated:**
1. **Comprehensive Growth Planning**
   - Target: Citywide strategic planning
   - Priority: Long-term vision alignment
   - Scope: Integrated master plan

2. **Targeted Capacity Expansion**
   - Target: Specific infrastructure gaps
   - Priority: Prevent future bottlenecks
   - Scope: Service-specific expansion

**Configuration:**
```python
{
    "growth_horizon_years": 10,
    "confidence_threshold": 0.75,
    "capacity_buffer": 0.2  # 20% over projected demand
}
```

**Example Output:**
```json
{
  "recommendation_id": "growth_202603_004",
  "title": "10-Year Transportation Infrastructure Growth Plan",
  "priority": "high",
  "overall_score": 88.7,
  "estimated_cost": 50000000,
  "estimated_duration": 3650,
  "affected_population": 150000,
  "supporting_data": {
    "projected_population_growth": 25,
    "current_capacity_utilization": 72,
    "future_capacity_needed": 125
  }
}
```

---

### 5. Resource Optimization Model

**Purpose:** Identify opportunities to improve operational efficiency and reduce costs.

**Analysis Factors:**
- Resource utilization rates (< 60%)
- Cost reduction opportunities (payback <= 36 months)
- Optimization potential (> 20%)
- ROI calculations

**Recommendations Generated:**
1. **Optimize Underutilized Resources**
   - Target: Assets with low utilization
   - Priority: Based on opportunity value
   - Actions: Consolidation, reallocation, disposal

2. **Implement Cost Reduction Initiatives**
   - Target: High-ROI opportunities
   - Priority: Financial impact priority
   - Actions: Process improvement, technology adoption

**Configuration:**
```python
{
    "efficiency_threshold": 0.7,
    "roi_minimum": 1.5,
    "payback_period_max": 36  # months
}
```

**Example Output:**
```json
{
  "recommendation_id": "resource_opt_202603_005",
  "title": "Consolidate Underutilized Maintenance Facilities",
  "priority": "medium",
  "overall_score": 75.4,
  "estimated_cost": 500000,
  "cost_efficiency": 88,
  "supporting_data": {
    "current_utilization": 45,
    "projected_savings_annual": 750000,
    "payback_months": 8,
    "roi": 1.5
  }
}
```

---

## Multi-Factor Scoring System

### Scoring Dimensions

Each recommendation is evaluated across 6 independent dimensions:

#### 1. Impact Score (0-100)
- **Definition:** Expected magnitude of positive change
- **Factors:** Scope, scale, criticality, strategic alignment
- **Weight in Overall:** 25%

#### 2. Cost Efficiency (0-100)
- **Definition:** Value for money, return on investment
- **Factors:** Cost per unit benefit, financial efficiency
- **Weight in Overall:** 20%

#### 3. Risk Reduction (0-100)
- **Definition:** Risk mitigation achieved by implementation
- **Factors:** Failure probability reduction, safety improvement
- **Weight in Overall:** 20%

#### 4. Population Benefit (0-100)
- **Definition:** Number of citizens positively affected
- **Factors:** Direct beneficiaries, indirect impact
- **Weight in Overall:** 20%

#### 5. Feasibility (0-100)
- **Definition:** Implementation practicality and success probability
- **Factors:** Technical feasibility, resource availability, complexity
- **Weight in Overall:** 10%

#### 6. Urgency (0-100)
- **Definition:** Time sensitivity, need for immediate action
- **Factors:** Current condition, degradation rate, risk timeline
- **Weight in Overall:** 5%

### Overall Score Calculation

```
Overall Score = (Impact × 0.25) + 
                (Cost Efficiency × 0.20) + 
                (Risk Reduction × 0.20) + 
                (Population Benefit × 0.20) + 
                (Feasibility × 0.10) + 
                (Urgency × 0.05)
```

### Priority Assignment

| Priority | Criteria | Score Range | Action Timeframe |
|----------|----------|-------------|------------------|
| **Critical** | Condition < 40 OR Impact > 85 | 85-100 | Immediate |
| **High** | Condition < 60 OR Impact > 70 | 70-84 | 0-3 months |
| **Medium** | Impact > 50 | 50-69 | 3-6 months |
| **Low** | General improvement | 30-49 | 6-12 months |
| **Optional** | Nice to have | 0-29 | Future consideration |

---

## API Reference

### Base URL
```
/api/ai-decisions
```

### Authentication
All endpoints require standard API authentication via tenant context.

---

### Endpoint 1: POST /analyze

**Generate AI Decision Recommendations**

Requests AI-powered decision analysis using specified models.

**Request Body:**
```json
{
  "tenant_id": "riyadh_gov",
  "model_types": ["infrastructure_investment", "service_gap_detection"],
  "input_data": {
    "focus_area": "transportation",
    "budget_limit": 50000000
  },
  "context": {
    "planning_horizon": "2025-2030",
    "priority": "citizen_satisfaction"
  },
  "constraints": {
    "max_duration_months": 24,
    "environmental_impact": "low"
  }
}
```

**Response:**
```json
{
  "success": true,
  "message": "Successfully generated 12 recommendations from 2 models",
  "timestamp": "2026-03-07T10:30:00Z",
  "tenant_id": "riyadh_gov",
  "models_executed": ["infrastructure_investment", "service_gap_detection"],
  "total_recommendations": 12,
  "recommendations_by_model": {
    "infrastructure_investment": 7,
    "service_gap_detection": 5
  },
  "priority_breakdown": {
    "critical": 2,
    "high": 5,
    "medium": 3,
    "low": 2
  },
  "total_estimated_cost": 45000000,
  "total_affected_population": 250000,
  "average_overall_score": 78.5,
  "recommendations": {
    "infrastructure_investment": [/* array of recommendations */],
    "service_gap_detection": [/* array of recommendations */]
  }
}
```

**Status Codes:**
- `200 OK` - Analysis completed successfully
- `400 Bad Request` - Invalid request parameters
- `503 Service Unavailable` - Engine not initialized

---

### Endpoint 2: GET /recommendations

**Retrieve Recommendations with Filters**

Get stored recommendations with flexible filtering options.

**Query Parameters:**
```
tenant_id (required)    - Tenant identifier
model_types             - Comma-separated model types
priorities              - Comma-separated priorities
statuses                - Comma-separated statuses
min_score               - Minimum overall score (0-100)
max_cost                - Maximum estimated cost
impact_categories       - Comma-separated impact categories
created_after           - ISO 8601 timestamp
created_before          - ISO 8601 timestamp
limit                   - Maximum results (1-500, default: 50)
```

**Example Request:**
```
GET /api/ai-decisions/recommendations?tenant_id=riyadh_gov&priorities=critical,high&min_score=70&limit=20
```

**Response:**
```json
{
  "success": true,
  "total_count": 15,
  "filters_applied": {
    "tenant_id": "riyadh_gov",
    "priorities": ["critical", "high"],
    "min_score": 70,
    "limit": 20
  },
  "recommendations": [/* array of recommendations */],
  "aggregates": {
    "total_cost": 38500000,
    "total_population": 185000,
    "avg_score": 81.2,
    "priority_counts": {
      "critical": 3,
      "high": 12
    },
    "category_counts": {
      "infrastructure": 8,
      "service_delivery": 5,
      "financial": 2
    }
  }
}
```

**Status Codes:**
- `200 OK` - Recommendations retrieved successfully
- `500 Internal Server Error` - Retrieval failed

---

### Endpoint 3: POST /feedback

**Submit Recommendation Feedback**

Submit implementation feedback for continuous learning.

**Request Body:**
```json
{
  "recommendation_id": "infra_inv_202603_001",
  "tenant_id": "riyadh_gov",
  "rating": 4,
  "feedback_text": "Recommendation was highly accurate and actionable",
  "implemented": true,
  "implementation_date": "2026-02-01T00:00:00Z",
  "outcome_description": "Successfully replaced aging water infrastructure",
  "actual_cost": 4800000,
  "actual_duration": 90,
  "actual_impact": 82,
  "lessons_learned": "Early stakeholder engagement was critical",
  "would_recommend_again": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Feedback submitted successfully",
  "feedback_id": "fb_20260307_001",
  "recommendation_id": "infra_inv_202603_001",
  "timestamp": "2026-03-07T11:45:00Z"
}
```

**Status Codes:**
- `201 Created` - Feedback submitted successfully
- `400 Bad Request` - Invalid feedback data
- `500 Internal Server Error` - Submission failed

---

### Endpoint 4: GET /decisions

**Get Decision Intelligence Dashboard**

Retrieve comprehensive dashboard with metrics and insights.

**Query Parameters:**
```
tenant_id (required)    - Tenant identifier
include_top             - Number of top recommendations (1-50, default: 10)
```

**Example Request:**
```
GET /api/ai-decisions/decisions?tenant_id=riyadh_gov&include_top=15
```

**Response:**
```json
{
  "success": true,
  "tenant_id": "riyadh_gov",
  "timestamp": "2026-03-07T12:00:00Z",
  "metrics": {
    "total_recommendations": 45,
    "pending_count": 18,
    "approved_count": 12,
    "in_progress_count": 8,
    "completed_count": 7,
    "critical_pending": 3,
    "avg_overall_score": 76.8,
    "total_estimated_cost": 125000000,
    "total_affected_population": 450000
  },
  "top_recommendations": [/* top 15 recommendations */],
  "insights": [
    {
      "type": "alert",
      "category": "critical_pending",
      "message": "3 critical recommendations require immediate attention",
      "priority": 1
    },
    {
      "type": "opportunity",
      "category": "high_value",
      "message": "7 high-value opportunities (score > 80) available",
      "priority": 2
    }
  ],
  "recent_activity": [/* recent 5 activities */]
}
```

**Status Codes:**
- `200 OK` - Dashboard retrieved successfully
- `500 Internal Server Error` - Dashboard generation failed

---

## Database Schema

### Tables

#### 1. decision_models
Stores decision model configurations and metadata.

**Key Fields:**
- `model_id` (UUID, PK)
- `model_type` (VARCHAR)
- `model_version` (VARCHAR)
- `model_config` (JSONB)
- `is_active` (BOOLEAN)
- `accuracy_score` (DECIMAL)

#### 2. decision_recommendations
Main table for AI-generated recommendations.

**Key Fields:**
- `recommendation_id` (VARCHAR, PK)
- `tenant_id` (VARCHAR)
- `model_type` (VARCHAR)
- `title`, `description` (TEXT)
- `priority`, `status` (VARCHAR)
- `impact_score`, `cost_efficiency`, `risk_reduction`, `population_benefit`, `feasibility`, `urgency`, `overall_score` (DECIMAL)
- `estimated_cost`, `estimated_duration`, `affected_population` (NUMERIC)
- `implementation_steps`, `risks`, `dependencies` (JSONB)

#### 3. decision_inputs
Tracks input data used for model executions.

**Key Fields:**
- `input_id` (UUID, PK)
- `recommendation_id` (FK)
- `input_data`, `context`, `constraints` (JSONB)
- `data_completeness`, `data_freshness_hours` (NUMERIC)

#### 4. decision_history
Historical record of decisions and outcomes.

**Key Fields:**
- `history_id` (UUID, PK)
- `recommendation_id` (VARCHAR)
- `decision_type`, `decision_maker`, `decision_rationale` (VARCHAR/TEXT)
- `outcome_achieved` (BOOLEAN)
- `actual_cost`, `actual_duration`, `actual_impact` (NUMERIC)
- `roi`, `effectiveness_score` (DECIMAL)

#### 5. decision_feedback
User feedback on recommendations.

**Key Fields:**
- `feedback_id` (UUID, PK)
- `recommendation_id` (VARCHAR)
- `rating` (INTEGER 1-5)
- `implemented` (BOOLEAN)
- `prediction_accuracy`, `cost_accuracy`, `timeline_accuracy` (VARCHAR)
- `lessons_learned` (TEXT)

### Views

- **v_ai_decisions_dashboard** - Real-time dashboard metrics
- **v_top_recommendations** - Top-scored pending recommendations
- **v_model_performance** - Performance metrics by model type
- **v_recommendation_outcomes** - Outcome analysis vs predictions

### Functions

- **calculate_recommendation_score()** - Calculate weighted overall score
- **get_recommendation_insights()** - Generate actionable insights
- **archive_old_recommendations()** - Archive old records

---

## Integration Guide

### Initialize AI Decision Engine

```python
from ai_decision_engine import initialize_ai_decision_engine

# In main.py startup
engine = await initialize_ai_decision_engine(db_pool)
```

### Use in Application Code

```python
from ai_decision_engine import get_ai_decision_engine, DecisionModelType, DecisionInputs

# Get engine instance
engine = get_ai_decision_engine()

# Generate recommendations
recommendations = await engine.generate_recommendations(
    tenant_id="riyadh_gov",
    model_types=[
        DecisionModelType.INFRASTRUCTURE_INVESTMENT,
        DecisionModelType.SERVICE_GAP_DETECTION
    ],
    inputs=DecisionInputs(
        tenant_id="riyadh_gov",
        model_type=DecisionModelType.INFRASTRUCTURE_INVESTMENT,
        input_data={"focus": "transportation"},
        context={"year": 2026},
        constraints={"budget_max": 10000000}
    )
)

# Process recommendations
for model_type, recs in recommendations.items():
    for rec in recs:
        print(f"Recommendation: {rec.title}")
        print(f"Priority: {rec.priority.value}")
        print(f"Overall Score: {rec.scores.overall_score()}")
```

### Integration with Other Engines

#### Data Lake Integration
```python
# Models query Data Lake for city metrics
city_data = await data_lake_engine.query_city_data(tenant_id)
infrastructure_data = await data_lake_engine.get_infrastructure_status(tenant_id)
```

#### Digital Twin Integration
```python
# Use real-time infrastructure status
twin_data = await digital_twin_engine.get_twin_state(tenant_id)
# Feed into decision models
```

#### Scenario Simulation Integration
```python
# Test recommendation outcomes via simulation
simulation_result = await scenario_engine.simulate_recommendation(recommendation_id)
```

---

## Usage Examples

### Example 1: Infrastructure Investment Analysis

```python
from ai_decision_engine import get_ai_decision_engine, DecisionModelType, DecisionInputs

engine = get_ai_decision_engine()

# Analyze infrastructure investment needs
recommendations = await engine.generate_recommendations(
    tenant_id="riyadh_gov",
    model_types=[DecisionModelType.INFRASTRUCTURE_INVESTMENT],
    inputs=DecisionInputs(
        tenant_id="riyadh_gov",
        model_type=DecisionModelType.INFRASTRUCTURE_INVESTMENT,
        input_data={
            "focus_infrastructure": ["water", "roads", "electrical"],
            "budget_available": 50000000
        },
        context={
            "planning_year": 2026,
            "priority_districts": ["District-1", "District-5"]
        },
        constraints={
            "max_project_cost": 15000000,
            "completion_by": "2027-12-31"
        }
    )
)

# Process recommendations
for rec in recommendations[DecisionModelType.INFRASTRUCTURE_INVESTMENT]:
    print(f"\n{'='*70}")
    print(f"Title: {rec.title}")
    print(f"Priority: {rec.priority.value}")
    print(f"Overall Score: {rec.scores.overall_score():.2f}")
    print(f"Estimated Cost: ${rec.estimated_cost:,.0f}")
    print(f"Affected Population: {rec.affected_population:,}")
    print(f"\nImplementation Steps:")
    for step in rec.implementation_steps:
        print(f"  • {step}")
```

### Example 2: Service Gap Detection

```python
# Identify underserved populations
recommendations = await engine.generate_recommendations(
    tenant_id="riyadh_gov",
    model_types=[DecisionModelType.SERVICE_GAP_DETECTION],
    inputs=DecisionInputs(
        tenant_id="riyadh_gov",
        model_type=DecisionModelType.SERVICE_GAP_DETECTION,
        input_data={
            "service_types": ["healthcare", "education", "transportation"],
            "coverage_threshold": 0.7  # 70% minimum coverage
        },
        context={
            "equity_priority": True,
            "focus_underserved": True
        }
    )
)

# Analyze gaps
for rec in recommendations[DecisionModelType.SERVICE_GAP_DETECTION]:
    gap_severity = rec.supporting_data.get("gap_severity", 0)
    print(f"Gap: {rec.title} (Severity: {gap_severity:.1f}%)")
    print(f"Population Affected: {rec.affected_population:,}")
```

### Example 3: Multi-Model Analysis

```python
# Run comprehensive analysis with multiple models
all_models = [
    DecisionModelType.INFRASTRUCTURE_INVESTMENT,
    DecisionModelType.SERVICE_GAP_DETECTION,
    DecisionModelType.RISK_MITIGATION,
    DecisionModelType.URBAN_GROWTH,
    DecisionModelType.RESOURCE_OPTIMIZATION
]

recommendations = await engine.generate_recommendations(
    tenant_id="riyadh_gov",
    model_types=all_models,
    inputs=DecisionInputs(
        tenant_id="riyadh_gov",
        model_type=all_models[0],  # Will be overridden per model
        input_data={},
        context={"comprehensive_analysis": True}
    )
)

# Aggregate results
total_recs = sum(len(recs) for recs in recommendations.values())
total_cost = sum(
    sum(rec.estimated_cost or 0 for rec in recs)
    for recs in recommendations.values()
)
total_population = sum(
    sum(rec.affected_population or 0 for rec in recs)
    for recs in recommendations.values()
)

print(f"\nComprehensive Analysis Results:")
print(f"Total Recommendations: {total_recs}")
print(f"Total Estimated Cost: ${total_cost:,.0f}")
print(f"Total Population Impact: {total_population:,} residents")
```

### Example 4: Feedback Submission

```python
# Submit implementation feedback
feedback_id = await engine.submit_feedback(
    recommendation_id="infra_inv_202603_001",
    tenant_id="riyadh_gov",
    feedback={
        "rating": 5,
        "implemented": True,
        "implementation_date": datetime(2026, 2, 1),
        "outcome_description": "Project completed successfully, exceeded expectations",
        "actual_cost": 4750000,  # vs estimated 5000000
        "actual_duration": 165,  # vs estimated 180 days
        "actual_impact": 88,  # vs predicted 82
        "lessons_learned": "Modular approach enabled faster deployment",
        "would_recommend_again": True
    }
)

print(f"Feedback submitted: {feedback_id}")
```

---

## Performance Optimization

### Query Optimization

**Recommendation Retrieval:**
```sql
-- Use indexes for common filters
CREATE INDEX idx_recommendations_tenant_status ON decision_recommendations(tenant_id, status);
CREATE INDEX idx_recommendations_overall_score ON decision_recommendations(overall_score DESC);
```

**Limit Result Sets:**
```python
# Always use limits to prevent large data transfer
recommendations = await engine.get_recommendations(
    tenant_id=tenant_id,
    filters={"limit": 50}  # Default: 50
)
```

### Caching Strategy

**Model Results Caching:**
```python
# Cache recommendations for short periods
cache_key = f"recommendations:{tenant_id}:{model_type}"
cached = await redis.get(cache_key)
if cached:
    return json.loads(cached)

# Generate fresh recommendations
recommendations = await engine.generate_recommendations(...)

# Cache for 5 minutes
await redis.setex(cache_key, 300, json.dumps(recommendations))
```

### Batch Processing

**Generate Multiple Models Simultaneously:**
```python
# Models execute independently, can parallelize
import asyncio

async def generate_all_models(tenant_id):
    tasks = [
        engine.infrastructure_investment_model(tenant_id, inputs),
        engine.service_gap_detection_model(tenant_id, inputs),
        engine.risk_mitigation_model(tenant_id, inputs)
    ]
    results = await asyncio.gather(*tasks)
    return results
```

---

## Maintenance & Operations

### Monitoring

**Key Metrics to Track:**
- Model execution time (target: < 2 seconds per model)
- Recommendation generation rate (recommendations/hour)
- Feedback submission rate
- Prediction accuracy (actual vs estimated)
- Implementation success rate

**Health Checks:**
```python
# Check engine availability
health = await engine.health_check()
# Returns: {"status": "healthy", "models_active": 5}
```

### Model Retraining

**When to Retrain:**
- Prediction accuracy drops below 70%
- Feedback indicates systematic biases
- City data patterns change significantly
- Quarterly scheduled retraining

**Retraining Process:**
```sql
-- Gather training data from outcomes
SELECT
    r.*,
    h.actual_cost,
    h.actual_duration,
    h.actual_impact,
    h.outcome_achieved
FROM decision_recommendations r
JOIN decision_history h ON r.recommendation_id = h.recommendation_id
WHERE h.outcome_achieved IS NOT NULL
  AND created_at > NOW() - INTERVAL '1 year';
```

### Database Maintenance

**Archive Old Records:**
```sql
-- Run monthly
SELECT * FROM archive_old_recommendations(365);
-- Archives completed recommendations older than 1 year
```

**Vacuum Tables:**
```bash
# Weekly maintenance
psql -c "VACUUM ANALYZE decision_recommendations;"
psql -c "VACUUM ANALYZE decision_feedback;"
```

### Backup Strategy

**Critical Data to Backup:**
- decision_models (model configurations)
- decision_recommendations (active recommendations)
- decision_feedback (learning data)
- decision_history (outcomes for retraining)

**Backup Schedule:**
- Daily: Incremental backups
- Weekly: Full backups
- Monthly: Archive to cold storage

---

## Troubleshooting

### Common Issues

**Issue: No Recommendations Generated**
```
Cause: Insufficient data in source tables
Solution: Verify data availability in:
  - city_metrics
  - infrastructure_assets
  - service_coverage
  - risk_assessments
```

**Issue: Low Prediction Accuracy**
```
Cause: Model parameters out of sync with city characteristics
Solution: Adjust model configurations:
  - Retrain with recent feedback data
  - Tune scoring weights
  - Update thresholds
```

**Issue: Slow Performance**
```
Cause: Large dataset queries without limits
Solution:
  - Add query limits in filters
  - Enable result caching
  - Optimize database indexes
```

---

## Support & Contributing

**Documentation:** Phase 27 - AI Decision Intelligence Engine  
**Version:** 1.0.0  
**Created:** March 7, 2026  
**Team:** Digital Platform Team

For issues or questions, contact the platform team or consult the technical audit reports.

---

**🧠 AI Decision Intelligence Engine - Strategic Insights for Smart Cities**
