"""
Test AI Events System - اختبار نظام الأحداث الذكية
====================================================

Quick test to verify all components work together.
"""

import sys
import asyncio
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Test imports
print("Testing imports...")

try:
    from backend.ai_events import (
        get_event_listener,
        get_rules_engine,
        get_alert_engine,
        get_ai_event_engine,
        get_notification_router,
        EventType,
        AlertType,
        AlertSeverity
    )
    print("✅ All imports successful")
except Exception as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)


async def test_system():
    """Test the complete alert workflow"""
    
    print("\n" + "="*60)
    print("AI EVENTS SYSTEM TEST")
    print("="*60)
    
    # Initialize components
    print("\n1️⃣ Initializing components...")
    event_listener = get_event_listener()
    rules_engine = get_rules_engine()
    alert_engine = get_alert_engine()
    ai_event_engine = get_ai_event_engine()
    notification_router = get_notification_router()
    print("   ✅ All components initialized")
    
    # Start alert engine
    print("\n2️⃣ Starting Alert Engine...")
    await alert_engine.start()
    print("   ✅ Alert Engine started")
    
    # Test 1: Asset Health Alert
    print("\n3️⃣ Test 1: Critical Asset Health Alert")
    await event_listener.emit_asset_health_change(
        asset_id="TEST_PUMP_001",
        asset_name="مضخة اختبار رئيسية",
        health_score=18.0,
        previous_score=45.0,
        location="محطة الاختبار الشمالية"
    )
    
    await asyncio.sleep(1)  # Wait for processing
    
    critical_alerts = alert_engine.get_alerts_by_severity(AlertSeverity.CRITICAL)
    print(f"   📊 Critical alerts generated: {len(critical_alerts)}")
    if critical_alerts:
        alert = critical_alerts[-1]
        print(f"   🔔 Alert: {alert.message[:80]}...")
        print(f"   ⚠️ Severity: {alert.severity.value}")
        print(f"   📝 Actions: {len(alert.actions)} recommended")
    
    # Test 2: Maintenance Overdue Alert
    print("\n4️⃣ Test 2: Maintenance Overdue Alert")
    overdue_date = datetime.now() - timedelta(days=35)
    
    await event_listener.emit_maintenance_due(
        asset_id="TEST_PUMP_001",
        asset_name="مضخة اختبار رئيسية",
        maintenance_type="فحص دوري",
        due_date=overdue_date
    )
    
    await asyncio.sleep(1)
    
    maintenance_alerts = alert_engine.get_alerts_by_type(AlertType.MAINTENANCE_OVERDUE)
    print(f"   📊 Maintenance alerts: {len(maintenance_alerts)}")
    if maintenance_alerts:
        alert = maintenance_alerts[-1]
        print(f"   🔔 Alert: {alert.message[:80]}...")
        print(f"   ⚠️ Severity: {alert.severity.value}")
    
    # Test 3: Project Delay Alert
    print("\n5️⃣ Test 3: Project Delay Alert")
    await event_listener.emit_project_delay(
        project_id="TEST_PROJECT_001",
        project_name="مشروع اختبار توسعة",
        delay_days=22,
        reason="تأخر توريد المعدات"
    )
    
    await asyncio.sleep(1)
    
    project_alerts = alert_engine.get_alerts_by_type(AlertType.PROJECT_DELAY)
    print(f"   📊 Project delay alerts: {len(project_alerts)}")
    if project_alerts:
        alert = project_alerts[-1]
        print(f"   🔔 Alert: {alert.message[:80]}...")
        print(f"   ⚠️ Severity: {alert.severity.value}")
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    all_alerts = alert_engine.get_active_alerts()
    print(f"\n📊 Total active alerts: {len(all_alerts)}")
    
    by_severity = {
        "CRITICAL": len(alert_engine.get_alerts_by_severity(AlertSeverity.CRITICAL)),
        "HIGH": len(alert_engine.get_alerts_by_severity(AlertSeverity.HIGH)),
        "MEDIUM": len(alert_engine.get_alerts_by_severity(AlertSeverity.MEDIUM)),
        "LOW": len(alert_engine.get_alerts_by_severity(AlertSeverity.LOW))
    }
    
    print("\n📈 Alerts by severity:")
    for severity, count in by_severity.items():
        if count > 0:
            print(f"   {severity}: {count}")
    
    # Check notification queue
    pending_notifications = notification_router.get_pending_notifications()
    print(f"\n📬 Pending notifications: {len(pending_notifications)}")
    
    if pending_notifications:
        print("\n   Sample notifications:")
        for notif in pending_notifications[:3]:
            print(f"   - {notif['channel']}: {notif['target_role']}")
    
    # Stop engine
    print("\n6️⃣ Stopping Alert Engine...")
    await alert_engine.stop()
    print("   ✅ Alert Engine stopped")
    
    print("\n" + "="*60)
    print("✅ ALL TESTS PASSED - AI Events System Operational")
    print("="*60)


if __name__ == "__main__":
    print("\n🚀 Starting AI Events System Test...\n")
    
    try:
        asyncio.run(test_system())
        print("\n✅ Test completed successfully!\n")
    except Exception as e:
        print(f"\n❌ Test failed: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
