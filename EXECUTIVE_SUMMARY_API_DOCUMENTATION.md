# Executive Summary API - Phase 11 Documentation

## Overview
The Executive Summary endpoint aggregates the full project intelligence pipeline into a single unified response.

**Created:** March 4, 2026  
**Status:** ✅ Operational

## Architecture

### Data Sources
The executive summary combines data from 5 intelligence modules:

1. **Risk Analysis** (`project_risk_summary`)
   - Risk score and category
   - Confidence levels

2. **Causal Analysis** (`project_causal_analysis`)
   - Root causes
   - Impact assessment
   - Chain depth

3. **Simulation Results** (`project_simulations`)
   - Risk reduction projections
   - Cost estimates
   - Simulation types

4. **Narrative Generation** (`project_narratives`)
   - Executive headlines
   - Situation summaries

5. **Decision Options** (`project_decision_options`)
   - Available actions
   - Expected outcomes
   - Cost estimates

### Components

#### 1. Backend Module
**File:** `backend/executive_summary_engine.py` (451 lines)

**Main Function:**
```python
generate_executive_summary(project_id: str) -> Dict[str, Any]
```

**Data Collection Functions:**
- `get_risk_summary()` - Risk state
- `get_causal_analysis()` - Root cause analysis
- `get_simulation_results()` - Simulation projections
- `get_narrative()` - Executive narrative
- `get_decision_options()` - Available decisions
- `get_project_basic_info()` - Project metadata

#### 2. API Endpoint
**Route:** `GET /api/v1/projects/{project_id}/executive-summary`

**Headers:**
- `X-Authority-ID` (required) - Authority UUID

**Response Model:** `ExecutiveSummaryResponse`

## API Usage

### Request
```bash
curl -X GET "http://localhost:8000/api/v1/projects/{project_id}/executive-summary" \
  -H "X-Authority-ID: {authority-uuid}" \
  -H "Content-Type: application/json"
```

### Response Example
```json
{
  "project_id": "ec2340ff-dc5b-499f-ada4-9e36329ff904",
  "project_name": "Test Project for Workflow Actions",
  "project_status": "in_progress",
  "priority": "high",
  "generated_at": "2026-03-04T09:59:15.059090Z",
  
  "risk": {
    "score": 32.75,
    "category": "MODERATE",
    "available": true
  },
  
  "cause": {
    "root_cause": "Asset degradation accelerating",
    "impact": "Financial and infrastructure disruption",
    "chain_depth": 3,
    "available": true
  },
  
  "simulation": {
    "risk_reduction": 22.5,
    "estimated_cost": 331875.0,
    "simulation_type": "preventive_maintenance",
    "projected_risk": 10.25,
    "available": true
  },
  
  "narrative": {
    "headline": "Urgent: Asset Deterioration Requires Immediate Action",
    "situation_summary": "Critical infrastructure showing signs...",
    "available": true
  },
  
  "decisions": [
    {
      "decision_id": "afa2e7ae-184b-4714-be48-d50cccfa928d",
      "type": "immediate_action",
      "risk_reduction": 61.2,
      "estimated_cost": 1593000.0,
      "confidence": 0.8
    }
  ],
  
  "confidence": 0.81,
  
  "data_completeness": {
    "risk_available": true,
    "causal_available": true,
    "simulation_available": true,
    "narrative_available": true,
    "decisions_count": 1
  }
}
```

## Response Structure

### Top-Level Fields
| Field | Type | Description |
|-------|------|-------------|
| `project_id` | UUID | Project identifier |
| `project_name` | string | Project name |
| `project_status` | string | Current status (draft, in_progress, etc.) |
| `priority` | string | Priority level (low, medium, high, critical) |
| `generated_at` | ISO 8601 | Timestamp of summary generation |
| `confidence` | float | Overall confidence score (0-1) |

### Risk Object
| Field | Type | Description |
|-------|------|-------------|
| `score` | float | Risk score (0-100) |
| `category` | string | Risk category (LOW, MODERATE, HIGH, CRITICAL) |
| `available` | boolean | Data availability flag |

### Cause Object
| Field | Type | Description |
|-------|------|-------------|
| `root_cause` | string | Identified root cause |
| `impact` | string | Final effect/impact |
| `chain_depth` | integer | Length of causal chain |
| `available` | boolean | Data availability flag |

### Simulation Object
| Field | Type | Description |
|-------|------|-------------|
| `risk_reduction` | float | Projected risk reduction (%) |
| `estimated_cost` | float | Estimated financial impact |
| `simulation_type` | string | Type of simulation run |
| `projected_risk` | float | Projected risk score after action |
| `available` | boolean | Data availability flag |

### Narrative Object
| Field | Type | Description |
|-------|------|-------------|
| `headline` | string | Executive headline |
| `situation_summary` | string | Brief situation description |
| `available` | boolean | Data availability flag |

### Decision Array
Each decision object contains:
| Field | Type | Description |
|-------|------|-------------|
| `decision_id` | UUID | Decision option identifier |
| `type` | string | Action type (immediate_action, monitoring, etc.) |
| `risk_reduction` | float | Expected risk reduction (%) |
| `estimated_cost` | float | Estimated cost |
| `confidence` | float | Confidence level (0-1) |

### Data Completeness Object
| Field | Type | Description |
|-------|------|-------------|
| `risk_available` | boolean | Risk data present |
| `causal_available` | boolean | Causal analysis present |
| `simulation_available` | boolean | Simulation data present |
| `narrative_available` | boolean | Narrative present |
| `decisions_count` | integer | Number of decision options |

## Behavior

### Data Aggregation
- If data exists → Returns aggregated summary
- If data missing → Sets `available: false` for that module
- Never fails due to missing data
- Returns partial summaries when some modules incomplete

### Confidence Calculation
Overall confidence is calculated as:
```
average(risk_confidence, decision_confidence_1, decision_confidence_2, ...)
```

### Performance
- Runs in async thread pool to avoid blocking
- Typical response time: 50-200ms
- Uses read-only database queries
- No data generation (retrieval only)

## Error Handling

### Status Codes
| Code | Meaning |
|------|---------|
| 200 | Success - summary returned |
| 404 | Project not found or access denied |
| 503 | Executive summary engine unavailable |
| 500 | Internal server error |

### Error Response
```json
{
  "detail": "Error description"
}
```

## Database Schema

### Required Tables
1. `unified_projects` - Project metadata
2. `project_risk_summary` - Risk analysis results
3. `project_causal_analysis` - Causal chain analysis
4. `project_simulations` - Simulation results
5. `project_narratives` - Generated narratives
6. `project_decision_options` - Available decision options

### Setup Script
```bash
python3 setup_intelligence_tables.py
```

Creates all required tables with test data.

## Testing

### Automated Test
```bash
python3 test_executive_summary.py
```

**Test Coverage:**
- API health check
- Executive summary retrieval
- Data completeness validation
- Response structure verification

### Manual Test
```bash
curl -X GET "http://localhost:8000/api/v1/projects/ec2340ff-dc5b-499f-ada4-9e36329ff904/executive-summary" \
  -H "X-Authority-ID: 00000000-0000-0000-0000-000000000001"
```

## Integration Points

### Upstream Dependencies
- Unified Projects API (project metadata)
- Risk Analysis Engine (Phase 7)
- Causal Chain Engine (Phase 8)
- Simulation Engine (Phase 9)
- Narrative Generation (Phase 9)
- Decision Intelligence (Phase 9)

### Downstream Consumers
- Frontend dashboard
- Executive reports
- Mobile applications
- Third-party integrations

## Future Enhancements

### Planned
1. Caching layer for frequently accessed summaries
2. Historical trend analysis
3. Comparative project analysis
4. Export to PDF/Excel formats
5. Real-time summary updates via WebSocket
6. Custom summary templates
7. Multi-language support

### Performance Optimizations
1. Database view for common queries
2. Redis caching
3. Batch summary generation
4. Materialized views for aggregations

## Maintenance

### Monitoring
- Response times
- Error rates
- Data completeness metrics
- Cache hit rates (when implemented)

### Logs
Located in backend container:
```bash
docker logs digital_employees_backend | grep "executive_summary"
```

### Common Issues

**Issue:** "Executive summary engine is not available"  
**Solution:** Verify `executive_summary_engine.py` is in backend directory and restart container

**Issue:** "Project not found or access denied"  
**Solution:** Verify project exists and belongs to requesting authority

**Issue:** All modules show `available: false`  
**Solution:** Generate intelligence data using respective engines (Phase 7-9)

## Contact
Digital Employees Platform Team  
March 4, 2026
