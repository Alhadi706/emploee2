# Spatial Intelligence API - Quick Reference

## Endpoint
```
GET /api/v1/projects/{project_id}/spatial-intelligence
```

## Example 1: Simple Request (Compact Response)
```bash
curl -s "http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence" \
  -H "X-Authority-ID: {authority-uuid}" | jq '{
    project: .project_name,
    risk: .overall_risk_level,
    total_conflicts: .total_conflicts_found,
    by_type: .conflicts_by_type
  }'
```

**Response:**
```json
{
  "project": "Test Project for Workflow Actions",
  "risk": "MEDIUM",
  "total_conflicts": 3,
  "by_type": {
    "project_overlaps": 2,
    "infrastructure_conflicts": 0,
    "ownership_conflicts": 0,
    "historical_signals": 1,
    "geological_risks": 0
  }
}
```

## Example 2: Risk Summary
```bash
curl -s "http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence" \
  -H "X-Authority-ID: {authority-uuid}" | jq '{
    risk_level: .overall_risk_level,
    confidence: .overall_confidence,
    summary: .summary,
    recommendations: .recommendations
  }'
```

**Response:**
```json
{
  "risk_level": "MEDIUM",
  "confidence": 0.79,
  "summary": {
    "critical_issues": 0,
    "high_risk_issues": 0,
    "medium_risk_issues": 3,
    "low_risk_issues": 0
  },
  "recommendations": [
    "✅ No critical spatial conflicts detected.",
    "⚠️ MEDIUM: 3 medium-risk issues require attention"
  ]
}
```

## Example 3: Detailed Conflicts
```bash
curl -s "http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence" \
  -H "X-Authority-ID: {authority-uuid}" | jq '.conflicts[] | {
    type: .conflict_type,
    risk: .risk_level,
    confidence: .confidence_score,
    description: .description,
    action: .suggested_action,
    source: .detected_from
  }'
```

**Response:**
```json
{
  "type": "project_overlap",
  "risk": "MEDIUM",
  "confidence": 0.85,
  "description": "Project overlaps with 'Overlapping Infrastructure Project' (in_progress)",
  "action": "Coordinate with overlapping project. Adjust boundaries or merge projects.",
  "source": "postgis_spatial_analysis"
}
{
  "type": "historical_activity",
  "risk": "MEDIUM",
  "confidence": 0.72,
  "description": "Possible historical excavation activity detected (2020)",
  "action": "Verification recommended before excavation. Consider ground-penetrating radar survey.",
  "source": "pattern_analysis"
}
```

## Example 4: Critical Issues Only
```bash
curl -s "http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence" \
  -H "X-Authority-ID: {authority-uuid}" | jq '{
    project: .project_name,
    critical: [.conflicts[] | select(.risk_level == "CRITICAL") | {
      type: .conflict_type,
      description: .description,
      action: .suggested_action
    }]
  }'
```

## Example 5: Infrastructure Conflicts
```bash
curl -s "http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence" \
  -H "X-Authority-ID: {authority-uuid}" | jq '{
    infrastructure_conflicts: [.conflicts[] | select(.conflict_type == "infrastructure_conflict") | {
      asset: .conflicting_object_name,
      distance: .distance_meters,
      risk: .risk_level,
      action: .suggested_action
    }]
  }'
```

## Example 6: Historical Signals
```bash
curl -s "http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence" \
  -H "X-Authority-ID: {authority-uuid}" | jq '{
    historical_activity: [.conflicts[] | select(.conflict_type == "historical_activity") | {
      description: .description,
      confidence: .confidence_score,
      source: .detected_from,
      action: .suggested_action
    }]
  }'
```

## Example 7: Geological Risks
```bash
curl -s "http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence" \
  -H "X-Authority-ID: {authority-uuid}" | jq '{
    geological_risks: [.conflicts[] | select(.conflict_type == "geological_risk") | {
      description: .description,
      risk: .risk_level,
      action: .suggested_action
    }]
  }'
```

## Example 8: Action Plan Generation
```bash
curl -s "http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence" \
  -H "X-Authority-ID: {authority-uuid}" | jq '{
    project: .project_name,
    overall_risk: .overall_risk_level,
    action_plan: [.conflicts[] | {
      priority: (if .risk_level == "CRITICAL" then 1 elif .risk_level == "HIGH" then 2 elif .risk_level == "MEDIUM" then 3 else 4 end),
      issue: .description,
      action: .suggested_action
    }] | sort_by(.priority)
  }'
```

## Conflict Type Filters

### Project Overlaps Only
```bash
jq '.conflicts[] | select(.conflict_type == "project_overlap")'
```

### Infrastructure Conflicts Only
```bash
jq '.conflicts[] | select(.conflict_type == "infrastructure_conflict")'
```

### Ownership Conflicts Only
```bash
jq '.conflicts[] | select(.conflict_type == "ownership_conflict")'
```

### Historical Activity Only
```bash
jq '.conflicts[] | select(.conflict_type == "historical_activity")'
```

### Geological Risks Only
```bash
jq '.conflicts[] | select(.conflict_type == "geological_risk")'
```

## Risk Level Filters

### Critical Issues
```bash
jq '.conflicts[] | select(.risk_level == "CRITICAL")'
```

### High Risk Issues
```bash
jq '.conflicts[] | select(.risk_level == "HIGH")'
```

### Medium Risk Issues
```bash
jq '.conflicts[] | select(.risk_level == "MEDIUM")'
```

### Low Risk Issues
```bash
jq '.conflicts[] | select(.risk_level == "LOW")'
```

## Confidence-Based Filtering

### High Confidence (>0.8)
```bash
jq '.conflicts[] | select(.confidence_score > 0.8)'
```

### Medium Confidence (0.6-0.8)
```bash
jq '.conflicts[] | select(.confidence_score >= 0.6 and .confidence_score <= 0.8)'
```

### Low Confidence (<0.6)
```bash
jq '.conflicts[] | select(.confidence_score < 0.6)'
```

## Common Use Cases

### 1. Pre-Approval Check
```bash
# Check if project has critical conflicts before approval
CRITICAL_COUNT=$(curl -s "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}" | jq '.summary.critical_issues')

if [ "$CRITICAL_COUNT" -gt 0 ]; then
  echo "Cannot approve: $CRITICAL_COUNT critical issues"
  exit 1
fi
```

### 2. Generate Conflict Report
```bash
curl -s "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}" | jq '{
    report_date: .analysis_timestamp,
    project: .project_name,
    risk_level: .overall_risk_level,
    critical_count: .summary.critical_issues,
    high_count: .summary.high_risk_issues,
    recommendations: .recommendations,
    conflicts: [.conflicts[] | {
      priority: .risk_level,
      issue: .description,
      mitigation: .suggested_action
    }]
  }' > spatial_conflict_report.json
```

### 3. Monitor High-Risk Projects
```bash
# Get all conflicts for high-risk project
curl -s "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}" | jq 'select(.overall_risk_level == "HIGH" or .overall_risk_level == "CRITICAL")'
```

### 4. Infrastructure Clearance Check
```bash
# Check if project conflicts with infrastructure
INFRA_CONFLICTS=$(curl -s "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}" | jq '.conflicts_by_type.infrastructure_conflicts')

if [ "$INFRA_CONFLICTS" -gt 0 ]; then
  echo "Infrastructure conflicts detected: $INFRA_CONFLICTS"
fi
```

### 5. Historical Risk Assessment
```bash
# Extract historical activity signals
curl -s "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}" | \
  jq '[.conflicts[] | select(.conflict_type == "historical_activity") | {
    description: .description,
    confidence: .confidence_score,
    recommended_action: .suggested_action
  }]'
```

## Response Time Benchmarking
```bash
# Measure API response time
time curl -s "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}" > /dev/null
```

## Error Handling Examples

### Check for 404 (Project Not Found)
```bash
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" \
  "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}")

if [ "$HTTP_CODE" -eq 404 ]; then
  echo "Project not found or no access"
fi
```

### Check for 503 (Engine Unavailable)
```bash
RESPONSE=$(curl -s "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}")

ERROR=$(echo "$RESPONSE" | jq -r '.detail // empty')
if [[ "$ERROR" == *"not available"* ]]; then
  echo "Spatial intelligence engine unavailable"
fi
```

## Integration Examples

### Python
```python
import requests

def get_spatial_intelligence(project_id, authority_id):
    url = f"http://localhost:8000/api/v1/projects/{project_id}/spatial-intelligence"
    headers = {"X-Authority-ID": authority_id}
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Failed: {response.status_code}")

# Usage
analysis = get_spatial_intelligence(
    "ec2340ff-dc5b-499f-ada4-9e36329ff904",
    "00000000-0000-0000-0000-000000000001"
)
print(f"Risk Level: {analysis['overall_risk_level']}")
print(f"Conflicts: {analysis['total_conflicts_found']}")
```

### JavaScript/Node.js
```javascript
const axios = require('axios');

async function getSpatialIntelligence(projectId, authorityId) {
  const url = `http://localhost:8000/api/v1/projects/${projectId}/spatial-intelligence`;
  const headers = { 'X-Authority-ID': authorityId };
  
  try {
    const response = await axios.get(url, { headers });
    return response.data;
  } catch (error) {
    console.error('Failed:', error.message);
    throw error;
  }
}

// Usage
getSpatialIntelligence(
  'ec2340ff-dc5b-499f-ada4-9e36329ff904',
  '00000000-0000-0000-0000-000000000001'
).then(analysis => {
  console.log('Risk Level:', analysis.overall_risk_level);
  console.log('Conflicts:', analysis.total_conflicts_found);
});
```

### Shell Script (Automated Monitoring)
```bash
#!/bin/bash
# monitor_projects.sh

API_BASE="http://localhost:8000/api/v1/projects"
AUTHORITY_ID="00000000-0000-0000-0000-000000000001"

# Get all projects (sample)
PROJECT_IDS=("project-id-1" "project-id-2" "project-id-3")

for PROJECT_ID in "${PROJECT_IDS[@]}"; do
  echo "Checking project: $PROJECT_ID"
  
  ANALYSIS=$(curl -s "$API_BASE/$PROJECT_ID/spatial-intelligence" \
    -H "X-Authority-ID: $AUTHORITY_ID")
  
  RISK=$(echo "$ANALYSIS" | jq -r '.overall_risk_level')
  CONFLICTS=$(echo "$ANALYSIS" | jq -r '.total_conflicts_found')
  
  echo "  Risk: $RISK | Conflicts: $CONFLICTS"
  
  if [ "$RISK" == "CRITICAL" ]; then
    echo "  ⚠️ CRITICAL RISK DETECTED!"
    # Send alert
  fi
  
  echo ""
done
```

## Testing Commands

### Health Check
```bash
curl http://localhost:8000/health
```

### OpenAPI Schema
```bash
curl http://localhost:8000/openapi.json | jq '.paths | keys[]' | grep spatial
```

### Full Response (Pretty Print)
```bash
curl -s "http://localhost:8000/api/v1/projects/${PROJECT_ID}/spatial-intelligence" \
  -H "X-Authority-ID: ${AUTHORITY_ID}" | jq '.'
```

---

**Quick Reference Guide - Phase 12**  
For full documentation see: [SPATIAL_INTELLIGENCE_DOCUMENTATION.md](SPATIAL_INTELLIGENCE_DOCUMENTATION.md)
