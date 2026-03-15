# Narrative Generation Engine - Example Output

## Example API Response

```json
{
  "narrative_id": "8329ef5f-8287-4ff3-a690-06b688183ad1",
  "project_id": "808edd3e-2cb7-4ffb-a89f-5779c5575058",
  "headline": "Moderate infrastructure risk detected requiring monitoring.",
  "situation_summary": "Current project risk score is 32.75 categorized as MODERATE. Infrastructure assets showing accelerating wear patterns with 0 high-criticality assets affected. Current risk score: 32.75",
  "main_causes": "Primary cause identified as asset degradation accelerating. This leads to failure probability increased.",
  "possible_impacts": "If unmanaged, the situation may lead to financial and infrastructure impact. Intermediate effects include service reliability decreases. Scenario analysis indicates potential risk reduction of 61.2% from 32.75 to 12.71. Estimated financial impact: 1,593,000 SAR.",
  "confidence_level": 0.8,
  "generated_from": "manual",
  "created_at": "2026-03-04T06:21:57.750835Z"
}
```

## Narrative Examples by Risk Category

### LOW Risk
```json
{
  "headline": "Low infrastructure risk detected requiring routine monitoring.",
  "situation_summary": "Current project risk score is 8.04 categorized as LOW. Asset condition is within acceptable parameters with minimal degradation indicators.",
  "main_causes": "Primary cause identified as normal wear and aging.",
  "possible_impacts": "If unmanaged, progressive escalation of risk factors may occur. Routine maintenance will maintain current low-risk state.",
  "confidence_level": 0.85
}
```

### MODERATE Risk  
```json
{
  "headline": "Moderate infrastructure risk detected requiring monitoring.",
  "situation_summary": "Current project risk score is 32.75 categorized as MODERATE. Infrastructure assets showing accelerating wear patterns.",
  "main_causes": "Primary cause identified as asset degradation accelerating. This leads to failure probability increased.",
  "possible_impacts": "If unmanaged, the situation may lead to financial and infrastructure impact. Scenario analysis indicates potential risk reduction of 61.2% with intervention.",
  "confidence_level": 0.80
}
```

### HIGH Risk
```json
{
  "headline": "High infrastructure risk detected with 3 high-criticality assets requiring attention.",
  "situation_summary": "Current project risk score is 58.42 categorized as HIGH. 3 high-criticality assets identified within project scope. Rapid deterioration patterns indicate elevated failure probability.",
  "main_causes": "Primary cause identified as critical condition decline. This leads to imminent failure risk.",
  "possible_impacts": "If unmanaged, the situation may lead to severe financial impact and safety risks. Intermediate effects include serious service disruption risk. Estimated financial impact: 4,200,000 SAR.",
  "confidence_level": 0.75
}
```

### CRITICAL Risk
```json
{
  "headline": "Critical infrastructure risk detected with 5 high-criticality assets requiring immediate action.",
  "situation_summary": "Current project risk score is 82.15 categorized as CRITICAL. 5 high-criticality assets identified within project scope. Critical infrastructure components approaching failure thresholds.",
  "main_causes": "Primary cause identified as critical condition decline. This leads to imminent failure risk.",
  "possible_impacts": "If unmanaged, the situation may lead to severe financial impact and safety risks. Intermediate effects include severe service outages likely leading to critical operational failures.",
  "confidence_level": 0.72
}
```

## Auto-Trigger Sources

Narratives are automatically generated when:

1. **risk_update**: After `project_risk_summary` is updated by risk engine
2. **simulation**: After a simulation is executed
3. **manual**: Via direct API call or CLI command

## CLI Usage

```bash
# Generate narrative for a project
python3 narrative_engine.py <project_id> [source]

# Example
python3 narrative_engine.py 808edd3e-2cb7-4ffb-a89f-5779c5575058 manual
```

## API Endpoint

```
GET /api/v1/projects/{project_id}/narrative
```

**Headers:**
- `X-Authority-ID`: Required authority UUID

**Response:** Returns latest narrative or generates new one if none exists

## Database Schema

```sql
CREATE TABLE project_narratives (
    narrative_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES unified_projects(project_id),
    headline TEXT NOT NULL,
    situation_summary TEXT NOT NULL,
    main_causes TEXT NOT NULL,
    possible_impacts TEXT NOT NULL,
    confidence_level NUMERIC(5,2) CHECK (confidence_level >= 0 AND confidence_level <= 1),
    generated_from VARCHAR(50) CHECK (generated_from IN ('risk_update', 'simulation', 'manual')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

## Integration Points

### Risk Engine (risk_engine.py)
After updating `project_risk_summary`:
```python
from narrative_engine import generate_project_narrative
generate_project_narrative(str(project_id), source='risk_update')
```

### Simulation Router (simulation_router.py)  
After storing simulation results:
```python
from narrative_engine import generate_project_narrative
generate_project_narrative(str(project_id), source='simulation')
```

## Key Features

- **Factual & Deterministic**: No opinions or recommendations, only facts
- **Concise**: Short, clear summaries for decision-makers
- **Multi-Source**: Combines risk, causal, and simulation data
- **Confidence Tracking**: Includes confidence level for each narrative
- **Versioned**: Each generation creates new record (audit trail)
- **Auto-Generated**: Triggers automatically on risk/simulation updates
