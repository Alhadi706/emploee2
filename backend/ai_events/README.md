# AI Events & Alerts System

نظام الأحداث والتنبيهات الذكي - Autonomous Event Monitoring & Alert Generation

## 🚀 Quick Start

```python
from backend.ai_events import get_alert_engine

# Start the system
alert_engine = get_alert_engine()
await alert_engine.start()

# Emit events from your code
from backend.ai_events import get_event_listener

listener = get_event_listener()
await listener.emit_asset_health_change(
    asset_id="PUMP_001",
    asset_name="Main Water Pump",
    health_score=25.0,
    location="North Station"
)
```

## 📦 Components

- **EventListener**: Monitors 15 types of system events
- **AlertRulesEngine**: Evaluates 10+ predefined rules
- **AlertEngine**: Coordinates alert workflow
- **AIEventEngine**: Provides AI-powered enrichment
- **NotificationRouter**: Routes to appropriate users

## 🎯 Alert Types

- Asset Health (CRITICAL/HIGH/MEDIUM)
- Maintenance Due/Overdue
- Project Delays
- Risk Detection
- Budget Exceeded
- Spatial Anomalies

## 📊 Severity Levels

- 🔴 **CRITICAL**: Requires immediate action
- 🟠 **HIGH**: Urgent attention needed
- 🟡 **MEDIUM**: Schedule within normal timeframe
- 🟢 **LOW**: Monitor only

## 🧪 Testing

```bash
python3 backend/ai_events/test_ai_events.py
```

## 📖 Documentation

See [AI_EVENTS_ARCHITECTURE_REPORT_AR.md](../../AI_EVENTS_ARCHITECTURE_REPORT_AR.md) for complete architecture and usage guide.

## ✅ Status

**Phase 3 Complete** - All core components implemented and tested.
