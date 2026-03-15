# 🎯 AI Strategic Advisor Engine - Quick Start

> **AI-powered strategic recommendations for government infrastructure management**

---

## 📌 What Is This?

The **Strategic Advisor Engine** analyzes your infrastructure, operations, and service data to generate actionable strategic recommendations for executives and decision-makers.

### Key Features

✅ **Infrastructure Risk Analysis** - Predict asset failures before they happen  
✅ **Investment Opportunity Detection** - Find high-ROI investments (15%+ returns)  
✅ **Service Demand Forecasting** - Plan capacity up to 5 years ahead  
✅ **Strategic Recommendations** - AI-scored recommendations with confidence levels  
✅ **Executive Alerts** - Critical notifications for immediate attention  

---

## 🚀 Quick Start

### 1. Deploy Database Schema

```bash
cd /home/alhadi/digital_employees/backend
psql -h localhost -U digital -d digital_employees -f schema_strategic_advisor.sql
```

This creates 6 tables, 28 indexes, and 3 views.

---

### 2. Initialize Engine (Already Done)

The Strategic Advisor Engine is automatically initialized during application startup via `main.py` and loaded through `core/router_loader.py`.

**Router already registered** in `core/router_loader.py`:
```python
{
    "name": "Strategic Advisor Engine",
    "import_path": "routers.strategic_router",
    "router_var": "router",
    "description": "Phase 19 - AI-powered strategic recommendations"
}
```

---

### 3. Access API

**Base URL:** `/api/v1/strategic`

**Interactive Documentation:**
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## 🔥 Most Common Use Cases

### Use Case 1: Get Top Priority Recommendations

```bash
curl -X GET "http://localhost:8000/api/v1/strategic/top-priorities?limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Returns:** Top 10 critical/high priority recommendations requiring immediate attention.

---

### Use Case 2: Trigger Full Strategic Analysis

```bash
curl -X POST "http://localhost:8000/api/v1/strategic/analyze" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "analysis_types": ["risk", "investment", "demand"],
    "scope": "city-wide",
    "time_period": "last_90_days"
  }'
```

**Returns:** Complete analysis with risks, opportunities, demand predictions, and recommendations.

---

### Use Case 3: Find High-ROI Investment Opportunities

```bash
curl -X GET "http://localhost:8000/api/v1/strategic/investment-opportunities?min_roi=30&max_risk=medium" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Returns:** Investment opportunities with 30%+ ROI and medium or lower risk.

---

### Use Case 4: Check Critical Infrastructure Risks

```bash
curl -X GET "http://localhost:8000/api/v1/strategic/risks?risk_level=critical&status=active" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Returns:** All active critical infrastructure risks requiring immediate mitigation.

---

### Use Case 5: Forecast Service Demand

```bash
curl -X GET "http://localhost:8000/api/v1/strategic/demand-predictions?service_type=water&capacity_sufficiency=insufficient" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Returns:** Water service demand predictions showing capacity shortfalls.

---

## 📊 Python Usage Examples

### Example 1: Run Strategic Analysis Programmatically

```python
from strategic_advisor_engine import get_strategic_advisor

# Get engine instance
advisor = get_strategic_advisor()

# Run comprehensive analysis
results = await advisor.generate_strategic_recommendations(
    tenant_id="city_council",
    recommendation_types=["risk_mitigation", "investment", "capacity_planning"],
    priority_filter="high"
)

print(f"Total recommendations: {results['total_recommendations']}")
print(f"Critical priorities: {results['summary']['critical_priority']}")
```

---

### Example 2: Analyze Infrastructure Risks

```python
# Run risk analysis
risk_results = await advisor.analyze_infrastructure_risks(
    tenant_id="city_council",
    scope="city-wide",
    time_period="last_90_days"
)

# Print critical risks
for risk in risk_results['risks']:
    if risk['risk_level'] == 'critical':
        print(f"⚠️ {risk['title']}")
        print(f"   Risk Score: {risk['risk_score']}")
        print(f"   Mitigation Cost: ${risk['mitigation_cost']:,.2f}")
```

---

### Example 3: Find Investment Opportunities

```python
# Find opportunities with 30%+ ROI
investment_results = await advisor.detect_investment_opportunities(
    tenant_id="city_council",
    min_roi=30.0,
    max_risk_level="medium"
)

# Display top opportunities
for opp in investment_results['opportunities'][:5]:
    print(f"💰 {opp['title']}")
    print(f"   ROI: {opp['roi_percentage']:.1f}%")
    print(f"   Investment: ${opp['investment_amount']:,.2f}")
```

---

## 📖 API Endpoints Reference

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/recommendations` | GET | List all recommendations |
| `/recommendations/{id}` | GET | Get recommendation details |
| `/top-priorities` | GET | Get top priority recommendations |
| `/recommendations/{id}/status` | PUT | Update recommendation status |
| `/investment-opportunities` | GET | List investment opportunities |
| `/risks` | GET | List infrastructure risks |
| `/demand-predictions` | GET | List service demand forecasts |
| `/analyze` | POST | Trigger strategic analysis |
| `/analysis-history` | GET | Get analysis execution history |
| `/alerts` | GET | List strategic alerts |
| `/alerts/{id}/acknowledge` | PUT | Acknowledge alert |
| `/statistics` | GET | Get aggregate statistics |

---

## 🗄️ Database Tables

| Table | Purpose |
|-------|---------|
| `strategic_recommendations` | All strategic recommendations |
| `investment_opportunities` | Investment tracking and ROI analysis |
| `infrastructure_risk_predictions` | Infrastructure risk forecasts |
| `service_demand_predictions` | Service demand forecasts |
| `strategic_analysis_history` | Analysis execution audit trail |
| `strategic_advisor_alerts` | Executive alerts |

---

## 🔗 Integration with Other Engines

The Strategic Advisor integrates with:

1. **Digital Twin Engine** - Infrastructure asset state and condition
2. **Data Lake Engine** - Historical analytics and performance trends
3. **IoT Sensor Engine** - Real-time monitoring and anomaly detection
4. **Executive Command Center** - Dashboard integration and visualization
5. **Workflow Engine** - Automated task creation for implementations

---

## 📈 Understanding Scoring

### Impact Score (0-100)
Higher = More significant impact on operations/services

**Factors:**
- Affected population size (30%)
- Financial impact (30%)
- Service criticality (25%)
- Geographic scope (15%)

---

### Confidence Score (0-100)
Higher = More reliable prediction

**Factors:**
- Data completeness (40%)
- Model accuracy (30%)
- Evidence strength (20%)
- Expert validation (10%)

---

### Priority Levels

| Priority | Criteria |
|----------|----------|
| **Critical** | Impact ≥75 + Critical urgency OR Critical risk |
| **High** | Impact ≥60 OR High urgency OR High risk |
| **Medium** | Impact ≥40 OR Medium urgency |
| **Low** | Impact <40 AND Low urgency |

---

## 🛠️ Configuration

### Environment Variables

```bash
# .env file
STRATEGIC_ADVISOR_ENABLED=true
STRATEGIC_ADVISOR_AUTO_ANALYSIS=true
STRATEGIC_ADVISOR_ANALYSIS_INTERVAL=86400  # 24 hours
STRATEGIC_ADVISOR_MIN_ROI=15.0
STRATEGIC_ADVISOR_MAX_RISK_LEVEL=medium
```

---

## 🔍 Troubleshooting

### Issue: "Strategic Advisor not available"

**Solution:**
```python
from strategic_advisor_engine import get_strategic_advisor

advisor = get_strategic_advisor()
if not advisor:
    print("Engine not initialized - check startup logs")
```

---

### Issue: No recommendations generated

**Solution:**
1. Verify database schema is deployed
2. Check data exists in source tables (assets, metrics, etc.)
3. Lower thresholds temporarily:
   ```python
   results = await advisor.detect_investment_opportunities(
       tenant_id=tenant_id,
       min_roi=10.0,  # Lower threshold
       max_risk_level="high"
   )
   ```

---

### Issue: Low confidence scores

**Solution:**
- Ensure all engine integrations are active
- Verify IoT sensors are connected
- Increase historical data availability
- Validate data completeness

---

## 📚 Full Documentation

For comprehensive documentation, see:
**[STRATEGIC_ADVISOR_DOCUMENTATION.md](STRATEGIC_ADVISOR_DOCUMENTATION.md)**

Includes:
- Complete architecture diagrams
- Detailed API reference (all 12 endpoints)
- Scoring algorithm details
- Integration guide
- Performance optimization
- Deployment guide
- Usage examples

---

## ✅ Files Included

| File | Purpose | Lines |
|------|---------|-------|
| `strategic_advisor_engine.py` | Core engine and analysis functions | 1,115 |
| `routers/strategic_router.py` | REST API endpoints | 842 |
| `schema_strategic_advisor.sql` | Database schema | 471 |
| `STRATEGIC_ADVISOR_DOCUMENTATION.md` | Complete documentation | ~2,500 |
| `README.md` | This quick start guide | ~250 |

**Total:** ~5,178 lines of production-ready code and documentation

---

## 🎯 Success Metrics

After deployment, monitor these KPIs:

| Metric | Target |
|--------|--------|
| **Recommendations Generated** | 50-150 per week |
| **Critical Risks Identified** | 5-15 per month |
| **Investment Opportunities** | 10-25 active |
| **Average ROI** | 30%+ |
| **Average Impact Score** | 65+ |
| **Average Confidence Score** | 75+ |
| **Analysis Execution Time** | <20 seconds |
| **Recommendation Approval Rate** | 40%+ |

---

## 🚀 Next Steps

1. ✅ **Deploy Database Schema** - Run `schema_strategic_advisor.sql`
2. ✅ **Verify Engine Loaded** - Check startup logs for "Strategic Advisor Engine initialized"
3. ✅ **Test API Endpoints** - Use Swagger UI at `/docs`
4. ✅ **Run First Analysis** - POST to `/api/v1/strategic/analyze`
5. ✅ **Review Recommendations** - GET `/api/v1/strategic/top-priorities`
6. ✅ **Configure Executive Alerts** - Enable notifications for critical recommendations
7. ✅ **Schedule Automated Analysis** - Set up daily/weekly analysis runs

---

## 📞 Support

- **Documentation**: [STRATEGIC_ADVISOR_DOCUMENTATION.md](STRATEGIC_ADVISOR_DOCUMENTATION.md)
- **API Docs**: http://localhost:8000/docs
- **Issues**: Check application logs in `logs/strategic_advisor.log`

---

**Version:** 1.0  
**Status:** ✅ Production Ready  
**Last Updated:** March 6, 2026
