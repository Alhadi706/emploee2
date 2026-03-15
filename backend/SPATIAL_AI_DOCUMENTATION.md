# AI Spatial Reasoning Engine - Installation & Usage Guide

**Created:** March 11, 2026  
**Database:** digital_employees (PostgreSQL 16, Port 5433)  
**Schema:** spatial_ai  
**Status:** Ready for deployment

---

## 🚀 Installation

Execute the schema creation script:

```bash
sudo -u postgres psql -p 5433 -d digital_employees -f /tmp/schema_spatial_ai.sql
```

Or via psql interactive:

```bash
sudo -u postgres psql -p 5433 -d digital_employees
\i /home/alhadi/digital_employees/backend/schema_spatial_ai.sql
```

---

## 📋 Schema Overview

The **AI Spatial Reasoning Engine** connects the cognitive intelligence system with the GIS engineering workspace, enabling AI-powered spatial analysis, predictive maintenance, and automated recommendations for infrastructure intelligence.

### Integration Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   AI SPATIAL REASONING ENGINE                │
│                      (spatial_ai schema)                     │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────────────┐  ┌──────────────────┐  ┌─────────────┐ │
│  │  Spatial       │  │  Reasoning       │  │  Analysis   │ │
│  │  Contexts      │→ │  Requests        │→ │  Results    │ │
│  │                │  │                  │  │             │ │
│  └────────────────┘  └──────────────────┘  └─────────────┘ │
│         ↓                     ↓                    ↓        │
│  ┌────────────────┐  ┌──────────────────┐                  │
│  │  Risk          │  │  Recommendations │                  │
│  │  Scores        │  │                  │                  │
│  └────────────────┘  └──────────────────┘                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
         ↑                 ↑                 ↑
         │                 │                 │
┌────────┴─────────┐ ┌─────┴──────┐ ┌───────┴────────┐
│ project_hierarchy│ │gis_workspace│ │   cognitive    │
│   - projects     │ │  - sessions │ │  - reasoning   │
│   - assets       │ │  - layers   │ │  - sessions    │
│   - layers       │ │  - features │ │                │
└──────────────────┘ └─────────────┘ └────────────────┘
```

---

## 🗂️ Tables Created (5 Tables)

### 1. **spatial_contexts** - Spatial Understanding Storage

**Purpose:** Stores spatial context for AI reasoning about specific areas, features, or projects.

**Key Fields:**
- `id` (UUID) - Context identifier
- `context_type` - project_overview, layer_analysis, feature_inspection, area_assessment, network_analysis, risk_evaluation, predictive_maintenance, asset_clustering
- `project_id`, `layer_id`, `feature_id`, `asset_id` - Linked entities
- `geometry` (GEOMETRY) - Analysis area/focus geometry (PostGIS)
- `centroid`, `bounding_box` - Auto-calculated spatial properties
- `area_sqkm`, `perimeter_km` - Spatial metrics
- `spatial_summary` (TEXT) - Natural language description
  - Example: "Area containing 5 pump stations and 12km of pipelines in the northern district"
- `feature_count`, `asset_count` - Cached counts
- `analyzed_features` (JSONB) - Feature analysis cache
  ```json
  {
    "pumps": 5,
    "pipelines": {"count": 12, "total_length_km": 45.6},
    "wells": 8,
    "dominant_types": ["water_supply", "distribution"]
  }
  ```
- `spatial_statistics` (JSONB) - Statistical analysis
  ```json
  {
    "average_distance_between_assets": 2.3,
    "network_density": "medium",
    "coverage_percentage": 65,
    "critical_assets": 3
  }
  ```
- `context_status` - active, outdated, obsolete, pending_update

**Indexes:**
- Spatial: GIST indexes on geometry, centroid, bounding_box
- Standard: project_id, layer_id, feature_id, asset_id, type, status
- JSON: GIN indexes on analyzed_features, spatial_statistics

**Triggers:**
- Auto-calculates centroid, bounding_box, area, perimeter from geometry

---

### 2. **spatial_reasoning_requests** - AI Query Tracking

**Purpose:** Tracks AI analysis requests from engineers asking questions about spatial data.

**Key Fields:**
- `id` (UUID) - Request identifier
- `request_code` (VARCHAR) - Unique request code
- `user_id`, `user_name`, `department_id` - User context
- `project_id` - Project being analyzed
- `session_id` - GIS workspace session (if applicable)
- `request_type` - spatial_query, risk_assessment, failure_prediction, optimization_suggestion, anomaly_detection, network_analysis, impact_analysis, maintenance_planning, asset_assessment, what_if_scenario, proximity_analysis, coverage_analysis
- `query_text` (TEXT) - Natural language question
  - Example: "What pumps are at risk of failure in the next 6 months?"
- `query_language` - Default: 'en'
- `context_id` - Links to spatial_contexts
- `query_geometry` (GEOMETRY) - User-selected analysis area
- `parameters` (JSONB) - Request parameters
  ```json
  {
    "time_horizon_days": 180,
    "risk_threshold": 0.7,
    "include_dependencies": true,
    "analysis_depth": "detailed"
  }
  ```
- `priority` - low, normal, high, urgent, critical
- `request_status` - pending, queued, processing, completed, failed, cancelled, pending_review
- `processing_started_at`, `processing_completed_at`, `processing_duration_ms` - Timing
- `ai_model_version`, `reasoning_engine` - AI model info
- `results_count` - Number of results generated
- `confidence_score` - Overall confidence (0-100)
- `user_rating` (1-5), `user_feedback`, `was_helpful` - User feedback

**Indexes:**
- Standard: user_id, project_id, context_id, type, status, priority, created_at
- Spatial: GIST on query_geometry
- Full-text: GIN on query_text for search

**Triggers:**
- Auto-tracks processing start/completion times
- Auto-calculates processing duration

---

### 3. **spatial_analysis_results** - AI-Generated Insights

**Purpose:** Stores AI-generated spatial analysis results, insights, and findings.

**Key Fields:**
- `id` (UUID) - Result identifier
- `request_id` - Links to spatial_reasoning_requests
- `context_id` - Spatial context
- `result_type` - spatial_insight, risk_identification, failure_prediction, optimization_plan, anomaly_report, network_topology, impact_assessment, maintenance_schedule, asset_evaluation, scenario_outcome, proximity_report, coverage_map
- `result_category` - critical, warning, info, optimization, prediction
- `analysis_summary` (TEXT) - Natural language summary
  - Example: "3 pumps show high risk of failure within 6 months due to age and usage patterns"
- `detailed_findings` (TEXT) - Extended analysis
- `confidence_score` (0-100), `quality_score` (0-100)
- `reliability_level` - very_high, high, medium, low, experimental
- `evidence_sources` (JSONB) - Data sources used
  ```json
  [
    {"type": "historical_data", "count": 150},
    {"type": "sensor_readings", "source": "SCADA", "count": 1200},
    {"type": "maintenance_records", "count": 45}
  ]
  ```
- `reasoning_chain` (JSONB) - Explainable AI reasoning steps
- `affected_features`, `affected_assets`, `affected_projects` - UUID arrays
- `result_geometries` (GEOMETRY) - Spatial results (GeometryCollection)
- `result_areas` (JSONB) - Named result zones
  ```json
  [
    {"name": "High Risk Zone", "geometry": {...}, "severity": "high"},
    {"name": "Moderate Risk Zone", "geometry": {...}, "severity": "medium"}
  ]
  ```
- `recommended_actions` (JSONB) - Action recommendations
  ```json
  [
    {
      "action": "Schedule pump inspection",
      "priority": "high",
      "timeframe": "2 weeks",
      "estimated_cost": 5000,
      "expected_benefit": "Prevent catastrophic failure"
    }
  ]
  ```
- `key_metrics` (JSONB) - Analysis metrics
  ```json
  {
    "total_risk_score": 75.3,
    "assets_at_risk": 8,
    "estimated_downtime_hours": 48,
    "potential_cost_impact": 150000
  }
  ```
- `predictions` (JSONB) - Predictive analytics
  ```json
  [
    {
      "entity_id": "pump-123",
      "prediction": "failure",
      "probability": 0.85,
      "predicted_date": "2026-06-15",
      "confidence": 0.78
    }
  ]
  ```
- `visualization_config` (JSONB) - UI hints for visualization
- `result_status` - draft, active, superseded, archived
- `is_actionable`, `requires_review` - Flags
- `reviewed_by`, `reviewed_at`, `review_status`, `review_notes` - Review tracking

**Indexes:**
- Standard: request_id, context_id, type, category, status, confidence, actionable, created_at
- Spatial: GIST on result_geometries
- JSON: GIN on recommended_actions, predictions, key_metrics
- Arrays: GIN on affected_features, affected_assets

**Triggers:**
- Auto-updates request results_count

---

### 4. **spatial_risk_scores** ⭐ - Predictive Risk Engine

**Purpose:** AI-calculated risk levels for infrastructure assets with failure predictions.

**Key Fields:**
- `id` (UUID) - Risk score identifier
- `asset_id` - Asset being analyzed
- `feature_id` - GIS feature (if applicable)
- `project_id`, `layer_id` - Context
- `asset_code`, `asset_name`, `asset_type` - Asset identification
- `asset_location` (GEOMETRY Point) - Spatial location
- `risk_type` - failure_risk, performance_degradation, safety_hazard, environmental_impact, operational_disruption, maintenance_overdue, capacity_exceedance, structural_integrity, corrosion_risk, flooding_risk, seismic_vulnerability
- `risk_category` - technical, operational, environmental, safety
- `probability` (0-1) - Likelihood of risk event
- `impact_score` (0-100) - Severity of impact
- `risk_score` (0-100) - **Auto-calculated: probability × impact_score**
- `risk_level` - **Auto-calculated:** critical (80+), high (60+), medium (40+), low (20+), minimal (<20)
- `predicted_failure_date` - AI prediction of failure date
- `prediction_window_days` - Prediction confidence window
- `time_to_failure_days` - **Auto-calculated** days until failure
- `failure_mode` - Specific failure type (e.g., "bearing failure", "pipe burst")
- `risk_factors` (JSONB) - Contributing factors with weights
  ```json
  [
    {"factor": "age", "weight": 0.3, "value": 15, "contribution": 25},
    {"factor": "usage_intensity", "weight": 0.25, "value": 85, "contribution": 21},
    {"factor": "maintenance_frequency", "weight": 0.2, "value": 30, "contribution": 15}
  ]
  ```
- `primary_risk_factor` - Top contributing factor
- `data_sources` (JSONB) - Evidence sources
- `model_confidence` (0-100) - AI model confidence
- `analysis_id` - Links to spatial_analysis_results
- `calculation_method`, `ai_model_version` - AI metadata
- `risk_trend` - increasing, stable, decreasing, fluctuating
- `previous_risk_score`, `risk_change_percentage` - Trend tracking
- `mitigation_status` - none, planned, in_progress, completed, not_required
- `mitigation_deadline` - Deadline for mitigation
- `alert_sent`, `alert_sent_at`, `notification_recipients` - Alerting
- `is_active`, `requires_immediate_action` - Status flags
- `reviewed_by_engineer`, `reviewed_by`, `reviewed_at`, `review_notes` - Engineer review

**Indexes:**
- Standard: asset_id, feature_id, project_id, risk_type, risk_level, risk_score, failure_date, action_required, trend
- Spatial: GIST on asset_location
- JSON: GIN on risk_factors
- Composite: (asset_id, risk_type), (project_id, risk_level)

**Triggers:**
- **Auto-calculates risk_score** from probability × impact_score
- **Auto-determines risk_level** based on risk_score thresholds
- **Auto-sets requires_immediate_action** for critical/high risks
- **Auto-calculates time_to_failure_days** from predicted_failure_date

**Key Features:**
- Predictive failure analytics
- Multi-factor risk assessment
- Trend analysis and change tracking
- Automatic alerting capability
- Engineer review workflow

---

### 5. **spatial_recommendations** - Actionable AI Recommendations

**Purpose:** AI-generated actionable recommendations for infrastructure management.

**Key Fields:**
- `id` (UUID) - Recommendation identifier
- `recommendation_code` (VARCHAR) - Unique code
- `title` (VARCHAR 500) - Recommendation title
- `project_id`, `feature_id`, `asset_id`, `layer_id` - Context
- `analysis_result_id`, `risk_score_id`, `generated_by_request_id` - Source linkage
- `recommendation_type` - preventive_maintenance, corrective_action, replacement, upgrade, inspection, monitoring, process_optimization, capacity_expansion, network_reconfiguration, emergency_response, design_modification, operational_adjustment
- `recommendation_category` - maintenance, operations, safety, efficiency, expansion
- `recommendation_text` (TEXT) - Detailed description
- `expected_benefits`, `justification` (TEXT) - Rationale
- `risk_reduction_percentage` - Expected risk reduction
- `expected_improvement` (JSONB) - Quantified improvements
  ```json
  {
    "efficiency_increase": 15,
    "downtime_reduction": 30,
    "lifespan_extension_years": 5
  }
  ```
- `priority` - critical, high, medium, low
- `urgency_level` - immediate, urgent, planned, long_term
- `recommended_deadline` - Suggested completion date
- `recommended_timeframe` - Human-readable timeframe
- `estimated_cost`, `estimated_cost_min`, `estimated_cost_max` - Cost range
- `cost_currency` - Default: USD
- `cost_breakdown` (JSONB) - Itemized costs
  ```json
  {
    "labor": 5000,
    "materials": 15000,
    "equipment": 3000,
    "downtime_cost": 2000
  }
  ```
- `estimated_savings` - Expected cost savings
- `payback_period_months` - ROI payback period
- `roi_percentage` - Return on investment
- `implementation_steps` (JSONB) - Step-by-step plan
  ```json
  [
    {"step": 1, "description": "Shut down pump", "duration": "2 hours"},
    {"step": 2, "description": "Replace bearings", "duration": "4 hours"}
  ]
  ```
- `required_resources` (JSONB) - Resource requirements
  ```json
  [
    {"type": "specialist", "role": "mechanical_engineer", "count": 2},
    {"type": "equipment", "name": "crane", "duration": "1 day"}
  ]
  ```
- `estimated_duration` - Total duration
- `requires_shutdown`, `shutdown_duration_hours` - Downtime requirements
- `dependent_recommendations`, `prerequisite_recommendations` - Dependencies (UUID arrays)
- `affected_features`, `affected_assets`, `affected_systems` - Impact scope
- `impact_scope` - single_asset, multiple_assets, system_wide, project_wide, regional
- `recommendation_geometry`, `work_area` (GEOMETRY) - Spatial data
- `confidence_score` (0-100) - AI confidence
- `recommendation_status` - proposed, under_review, approved, rejected, scheduled, in_progress, completed, deferred, cancelled
- `approval_required`, `approved_by`, `approved_at`, `approval_notes` - Approval workflow
- `rejection_reason` - If rejected
- `assigned_to`, `assigned_department_id` - Assignment
- `scheduled_start_date`, `scheduled_completion_date` - Schedule
- `actual_start_date`, `actual_completion_date` - Actuals
- `completion_percentage` (0-100) - Progress tracking
- `actual_cost`, `actual_duration_hours` - Actual metrics
- `outcome_notes`, `was_successful` - Outcome tracking
- `effectiveness_rating` (1-5), `user_feedback` - Feedback

**Indexes:**
- Standard: project_id, feature_id, asset_id, type, priority+urgency, status, pending status, deadline, cost, assigned_to
- Spatial: GIST on recommendation_geometry, work_area
- JSON: GIN on expected_improvement, cost_breakdown, implementation_steps
- Arrays: GIN on affected_features, affected_assets

**Key Features:**
- Complete lifecycle tracking (proposed → completed)
- ROI and cost-benefit analysis
- Approval workflow
- Progress tracking
- Dependency management
- Outcome measurement

---

## ⚙️ Triggers (4 Automatic Triggers)

### 1. **trigger_update_spatial_context_stats**
- **Table:** spatial_contexts
- **When:** BEFORE INSERT OR UPDATE OF geometry
- **Function:** `update_spatial_context_stats()`
- **Action:** 
  - Auto-calculates centroid from geometry
  - Auto-calculates bounding_box
  - Auto-calculates area_sqkm for Polygons
  - Auto-calculates perimeter_km for Polygons

### 2. **trigger_calculate_risk_score**
- **Table:** spatial_risk_scores
- **When:** BEFORE INSERT OR UPDATE OF probability, impact_score
- **Function:** `calculate_risk_score()`
- **Action:**
  - **Calculates risk_score**: probability × impact_score
  - **Determines risk_level**:
    - ≥80 → critical (sets requires_immediate_action = TRUE)
    - ≥60 → high (sets requires_immediate_action = TRUE)
    - ≥40 → medium
    - ≥20 → low
    - <20 → minimal
  - **Calculates time_to_failure_days** from predicted_failure_date

### 3. **trigger_update_request_processing**
- **Table:** spatial_reasoning_requests
- **When:** BEFORE UPDATE OF request_status
- **Function:** `update_request_processing_time()`
- **Action:**
  - Sets processing_started_at when status changes to 'processing'
  - Sets processing_completed_at when status changes to 'completed'
  - Calculates processing_duration_ms

### 4. **trigger_update_results_count**
- **Table:** spatial_analysis_results
- **When:** AFTER INSERT OR UPDATE
- **Function:** `update_request_results_count()`
- **Action:**
  - Updates results_count in spatial_reasoning_requests

---

## 🔧 Functions (7 Query & Analysis Functions)

### Query Functions:

#### 1. **get_spatial_context_for_area(geometry, project_id)**
Retrieves spatial contexts intersecting with a given area.

**Parameters:**
- `p_geometry` - Geometry to search
- `p_project_id` - Optional project filter

**Returns:** Table with context details and GeoJSON

**Example:**
```sql
SELECT * FROM spatial_ai.get_spatial_context_for_area(
    ST_MakeEnvelope(45.0, 24.0, 46.0, 25.0, 4326),
    'project-uuid'::uuid
);
```

#### 2. **get_high_risk_assets(project_id, risk_threshold, limit)**
Returns high-risk assets for a project sorted by risk score.

**Parameters:**
- `p_project_id` - Project to analyze
- `p_risk_threshold` - Minimum risk score (default: 60)
- `p_limit` - Maximum results (default: 50)

**Returns:** Table with asset risk details

**Example:**
```sql
-- Get critical assets with risk score >= 70
SELECT * FROM spatial_ai.get_high_risk_assets(
    'project-uuid'::uuid,
    70,
    25
);
```

#### 3. **get_pending_recommendations(project_id, priority_filter)**
Returns pending recommendations for a project.

**Parameters:**
- `p_project_id` - Project to analyze
- `p_priority_filter` - Optional priority filter ('critical', 'high', etc.)

**Returns:** Table with recommendation details sorted by priority

**Example:**
```sql
-- Get all critical/high priority recommendations
SELECT * FROM spatial_ai.get_pending_recommendations(
    'project-uuid'::uuid,
    'high'
);
```

#### 4. **get_recent_spatial_requests(user_id, project_id, days_back)**
Returns recent spatial reasoning requests.

**Parameters:**
- `p_user_id` - Optional user filter
- `p_project_id` - Optional project filter
- `p_days_back` - Days to look back (default: 30)

**Returns:** Table with request history

**Example:**
```sql
-- Get my requests from last 7 days
SELECT * FROM spatial_ai.get_recent_spatial_requests(
    'user-uuid'::uuid,
    NULL,
    7
);
```

#### 5. **get_assets_requiring_action(project_id)**
Returns assets requiring immediate action with associated recommendations.

**Parameters:**
- `p_project_id` - Optional project filter

**Returns:** Table with asset risks and recommendation counts

**Example:**
```sql
-- Get all assets needing immediate attention
SELECT * FROM spatial_ai.get_assets_requiring_action('project-uuid'::uuid);
```

---

## 📊 Views (3 Analytical Views)

### 1. **vw_active_high_risk_assets**
Summary of all active high-risk (critical/high) assets across projects.

**Columns:** project_id, asset details, risk metrics, location, predictions

**Example:**
```sql
SELECT * FROM spatial_ai.vw_active_high_risk_assets
WHERE project_id = 'project-uuid'::uuid
ORDER BY risk_score DESC
LIMIT 10;
```

### 2. **vw_critical_recommendations**
Summary of critical/high priority recommendations that are active.

**Columns:** recommendation details, status, costs, ROI, assignments

**Example:**
```sql
SELECT * FROM spatial_ai.vw_critical_recommendations
WHERE recommendation_status IN ('approved', 'scheduled')
  AND estimated_cost < 50000;
```

### 3. **vw_spatial_analysis_performance**
Performance metrics for spatial analysis requests (last 30 days).

**Metrics:** request counts, completion rates, processing times, confidence scores, user ratings

**Example:**
```sql
-- See which request types perform best
SELECT * FROM spatial_ai.vw_spatial_analysis_performance
ORDER BY avg_confidence DESC, avg_rating DESC;
```

---

## 🔗 Foreign Key Integration

### Connections to project_hierarchy:
- `spatial_contexts.project_id` → projects(id) CASCADE
- `spatial_contexts.asset_id` → project_assets(id) SET NULL
- `spatial_reasoning_requests.project_id` → projects(id) CASCADE
- `spatial_risk_scores.project_id` → projects(id) CASCADE
- `spatial_risk_scores.asset_id` → project_assets(id) CASCADE
- `spatial_recommendations.project_id` → projects(id) CASCADE
- `spatial_recommendations.asset_id` → project_assets(id) SET NULL

### Connections to gis_workspace:
- `spatial_contexts.layer_id` → workspace_layers(id) SET NULL
- `spatial_contexts.feature_id` → workspace_features(id) SET NULL
- `spatial_reasoning_requests.session_id` → workspace_sessions(id) SET NULL
- `spatial_risk_scores.feature_id` → workspace_features(id) SET NULL
- `spatial_recommendations.feature_id` → workspace_features(id) SET NULL

---

## 🎯 Use Cases & Examples

### Use Case 1: Request AI Risk Assessment

```sql
-- 1. Create spatial reasoning request
INSERT INTO spatial_ai.spatial_reasoning_requests (
    user_id, project_id, request_type, query_text, priority
) VALUES (
    'user-uuid', 
    'project-uuid',
    'risk_assessment',
    'Identify all pumps with high failure risk in the next 6 months',
    'high'
) RETURNING id;

-- 2. AI processes request and generates risk scores
INSERT INTO spatial_ai.spatial_risk_scores (
    asset_id, project_id, risk_type, probability, impact_score,
    predicted_failure_date, failure_mode
) VALUES (
    'pump-123-uuid',
    'project-uuid',
    'failure_risk',
    0.85,  -- 85% probability
    90,    -- High impact
    '2026-07-15',  -- Predicted failure date
    'bearing failure'
);
-- Risk score auto-calculated: 0.85 × 90 = 76.5 (HIGH)
-- Risk level auto-set: high
-- requires_immediate_action auto-set: TRUE

-- 3. AI generates recommendations
INSERT INTO spatial_ai.spatial_recommendations (
    project_id, asset_id, recommendation_type, title,
    recommendation_text, priority, estimated_cost
) VALUES (
    'project-uuid',
    'pump-123-uuid',
    'preventive_maintenance',
    'Replace pump bearings before failure',
    'Schedule immediate bearing replacement to prevent catastrophic failure',
    'high',
    8500
);
```

### Use Case 2: Query High-Risk Assets

```sql
-- Get all critical/high risk assets
SELECT * FROM spatial_ai.get_high_risk_assets('project-uuid'::uuid, 60);

-- Or use the view
SELECT 
    asset_name,
    risk_type,
    risk_score,
    time_to_failure_days,
    failure_mode
FROM spatial_ai.vw_active_high_risk_assets
WHERE project_id = 'project-uuid'::uuid
  AND time_to_failure_days < 180  -- Within 6 months
ORDER BY risk_score DESC;
```

### Use Case 3: Track Recommendation Lifecycle

```sql
-- 1. Propose recommendation (AI-generated)
-- Already inserted from Use Case 1

-- 2. Review and approve
UPDATE spatial_ai.spatial_recommendations
SET recommendation_status = 'approved',
    approved_by = 'manager-uuid',
    approved_at = CURRENT_TIMESTAMP
WHERE id = 'recommendation-uuid';

-- 3. Schedule and assign
UPDATE spatial_ai.spatial_recommendations
SET recommendation_status = 'scheduled',
    assigned_to = 'engineer-uuid',
    scheduled_start_date = '2026-04-01',
    scheduled_completion_date = '2026-04-03'
WHERE id = 'recommendation-uuid';

-- 4. Start implementation
UPDATE spatial_ai.spatial_recommendations
SET recommendation_status = 'in_progress',
    actual_start_date = CURRENT_TIMESTAMP,
    completion_percentage = 10
WHERE id = 'recommendation-uuid';

-- 5. Complete and record outcome
UPDATE spatial_ai.spatial_recommendations
SET recommendation_status = 'completed',
    actual_completion_date = CURRENT_TIMESTAMP,
    completion_percentage = 100,
    actual_cost = 8200,
    was_successful = TRUE,
    effectiveness_rating = 5,
    user_feedback = 'Bearing replacement successful, pump operating normally'
WHERE id = 'recommendation-uuid';
```

### Use Case 4: Spatial Query with Context

```sql
-- 1. Create spatial context for analysis area
INSERT INTO spatial_ai.spatial_contexts (
    context_name, context_type, project_id,
    geometry, spatial_summary
) VALUES (
    'Northern District Analysis',
    'area_assessment',
    'project-uuid',
    ST_Buffer(ST_MakePoint(45.5, 24.5)::geography, 5000)::geometry,  -- 5km radius
    'Analysis of water infrastructure in northern district'
) RETURNING id;

-- 2. Query features in context
SELECT 
    wf.id,
    wf.feature_name,
    wf.feature_type,
    ST_AsGeoJSON(wf.geometry) as geojson
FROM gis_workspace.workspace_features wf
INNER JOIN spatial_ai.spatial_contexts sc ON sc.id = 'context-uuid'
WHERE ST_Intersects(wf.geometry, sc.geometry)
  AND wf.deleted_at IS NULL;

-- 3. Request AI analysis for context
INSERT INTO spatial_ai.spatial_reasoning_requests (
    user_id, project_id, context_id, request_type, query_text
) VALUES (
    'user-uuid',
    'project-uuid',
    'context-uuid',
    'network_analysis',
    'Analyze the water network efficiency in this area and suggest optimizations'
);
```

---

## 📈 Performance Monitoring

### Monitor AI Request Performance

```sql
SELECT * FROM spatial_ai.vw_spatial_analysis_performance
ORDER BY avg_processing_ms;
```

### Track Critical Recommendations

```sql
SELECT 
    COUNT(*) as total_critical,
    COUNT(*) FILTER (WHERE recommendation_status = 'completed') as completed,
    COUNT(*) FILTER (WHERE recommendation_status IN ('approved', 'scheduled')) as pending_action,
    SUM(estimated_cost) as total_estimated_cost,
    AVG(roi_percentage) as avg_roi
FROM spatial_ai.spatial_recommendations
WHERE priority = 'critical'
  AND deleted_at IS NULL;
```

### Risk Trend Analysis

```sql
SELECT 
    asset_type,
    risk_type,
    COUNT(*) as total_risks,
    AVG(risk_score) as avg_risk_score,
    COUNT(*) FILTER (WHERE risk_trend = 'increasing') as increasing_risks,
    COUNT(*) FILTER (WHERE requires_immediate_action = TRUE) as action_required
FROM spatial_ai.spatial_risk_scores
WHERE is_active = TRUE
  AND project_id = 'project-uuid'::uuid
GROUP BY asset_type, risk_type
ORDER BY avg_risk_score DESC;
```

---

## 🚀 Next Steps

1. **Execute the schema:**
   ```bash
   sudo -u postgres psql -p 5433 -d digital_employees -f /tmp/schema_spatial_ai.sql
   ```

2. **Verify installation:**
   ```sql
   \dt spatial_ai.*;
   \df spatial_ai.*;
   \dv spatial_ai.*;
   ```

3. **Integrate with AI/ML pipeline:**
   - Connect reasoning engine to spatial_reasoning_requests
   - Implement request processing workflow
   - Generate risk scores using predictive models
   - Produce recommendations using optimization algorithms

4. **Build UI integration:**
   - Map-based AI query interface
   - Risk visualization dashboards
   - Recommendation management system
   - Alert notification system

5. **Test with sample data:**
   - Create test spatial contexts
   - Submit test reasoning requests
   - Generate sample risk scores
   - Create test recommendations

---

**Status:** Schema ready for deployment  
**Integration:** Fully connected to project_hierarchy, gis_workspace, cognitive schemas  
**AI Features:** Predictive analytics, spatial reasoning, automated recommendations  
**PostGIS:** Complete spatial intelligence support
