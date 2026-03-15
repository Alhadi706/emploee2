# Event-Driven Architecture - Integration Testing Guide

## Quick Start Testing

### 1. Deploy Database Schema

```bash
# Connect to PostgreSQL
psql -h localhost -U digital -d digital_employees

# Execute schema
\i schema_event_driven_architecture.sql

# Verify tables created
\dt system_events
\dt event_types
\dt event_listeners
\dt event_executions

# Check predefined event types
SELECT event_type, category, description FROM event_types;
```

### 2. Start Application

```bash
cd /home/alhadi/digital_employees/backend
python main.py
```

**Expected Startup Output:**
```
✅ Event-Driven Architecture (Event Bus & Listeners) loaded
...
🔄 [6/6] Initializing Event-Driven Architecture...
  ✓ Event bus initialized
  ✓ Event listeners registered
  ✓ Background event processor started
  ✅ Event-Driven Architecture ready
```

### 3. Test Event Publishing

**Test 1: Publish citizen report event**

```python
import asyncpg
import asyncio
from event_bus import initialize_event_bus, publish_event, EventPriority

async def test_citizen_report():
    # Connect to database
    pool = await asyncpg.create_pool(
        host='localhost',
        database='digital_employees',
        user='digital',
        password='your_password'
    )
    
    # Initialize event bus
    event_bus = initialize_event_bus(pool)
    
    # Register listeners
    from event_listeners import register_all_listeners
    register_all_listeners(event_bus)
    
    # Publish event
    event_id = await publish_event(
        event_type="citizen_report_created",
        payload={
            "report_id": "test-report-001",
            "report_type": "pothole",
            "location": {"lat": 24.7, "lon": 46.7},
            "urgency": "high",
            "description": "Large pothole on King Fahd Road"
        },
        source="test_script",
        tenant_id="00000000-0000-0000-0000-000000000001",
        priority=EventPriority.HIGH
    )
    
    print(f"✅ Event published: {event_id}")
    
    # Wait for processing
    await asyncio.sleep(2)
    
    # Check event status
    event = await event_bus.get_event(event_id)
    print(f"Event status: {event['status']}")
    
    # Check executions
    executions = await event_bus.get_event_executions(event_id)
    print(f"Listener executions: {len(executions)}")
    for exec in executions:
        print(f"  - {exec['listener_name']}: {exec['status']}")
    
    await pool.close()

# Run test
asyncio.run(test_citizen_report())
```

**Expected Output:**
```
✅ Event published: 123e4567-e89b-12d3-a456-426614174000
Event status: completed
Listener executions: 3
  - operations_engine_citizen_reports: completed
  - analytics_engine_citizen_reports: completed
  - notification_citizen_reports: completed
```

### 4. Query Event Data

**Check system events:**
```sql
-- Recent events
SELECT event_id, event_type, source, status, created_at
FROM system_events
ORDER BY created_at DESC
LIMIT 10;

-- Events by tenant
SELECT event_type, COUNT(*) as count
FROM system_events
WHERE tenant_id = '00000000-0000-0000-0000-000000000001'
GROUP BY event_type;

-- Failed events
SELECT * FROM v_failed_events;

-- Listener performance
SELECT * FROM v_listener_performance;
```

### 5. Test Event Cascade

```python
async def test_event_cascade():
    """Test that events trigger follow-up events"""
    
    # Publish operation_created event
    event_id = await publish_event(
        event_type="operation_created",
        payload={
            "operation_id": "op-test-001",
            "operation_type": "resolve_pothole",
            "location": {"lat": 24.7, "lon": 46.7},
            "priority": "high"
        },
        source="test_script",
        tenant_id="00000000-0000-0000-0000-000000000001"
    )
    
    # Wait for cascade
    await asyncio.sleep(3)
    
    # Check for forecast_generated event (should be triggered by listener)
    async with pool.acquire() as conn:
        forecast_events = await conn.fetch("""
            SELECT * FROM system_events
            WHERE causation_id = $1
            AND event_type = 'forecast_generated'
        """, event_id)
        
        if forecast_events:
            print("✅ Event cascade successful - forecast event created")
        else:
            print("❌ Event cascade failed - no forecast event")
```

### 6. Test Error Handling and Retries

```python
# Simulate failing listener
async def failing_handler(event):
    raise Exception("Simulated failure")

# Register failing listener
event_bus.register_listener(
    event_type="test_event",
    handler=failing_handler,
    listener_name="failing_test_listener",
    max_retries=3
)

# Publish event
await publish_event(
    event_type="test_event",
    payload={"test": "data"},
    source="test",
    tenant_id="test-tenant"
)

# Wait for retries
await asyncio.sleep(20)

# Check execution attempts
async with pool.acquire() as conn:
    attempts = await conn.fetch("""
        SELECT attempt_number, status, error_message
        FROM event_executions
        WHERE listener_name = 'failing_test_listener'
        ORDER BY attempt_number
    """)
    
    print(f"Retry attempts: {len(attempts)}")
    for attempt in attempts:
        print(f"  Attempt {attempt['attempt_number']}: {attempt['status']}")
```

### 7. Monitor Performance

```python
async def get_metrics(tenant_id):
    """Get event bus performance metrics"""
    
    event_bus = get_event_bus()
    
    # Get statistics
    stats = await event_bus.get_event_stats(
        tenant_id=tenant_id,
        hours_back=24
    )
    
    print("\n📊 Event Statistics (Last 24 hours)")
    print("="*60)
    for stat in stats:
        print(f"\nEvent Type: {stat['event_type']}")
        print(f"  Total: {stat['total_events']}")
        print(f"  Completed: {stat['completed_events']}")
        print(f"  Failed: {stat['failed_events']}")
        print(f"  Success Rate: {stat['success_rate_percent']}%")
        print(f"  Avg Processing: {stat['avg_processing_seconds']}s")
```

---

## Integration Checklist

### Pre-Deployment

- [ ] Database schema deployed (`schema_event_driven_architecture.sql`)
- [ ] Event bus module accessible (`event_bus.py`)
- [ ] Event listeners module accessible (`event_listeners.py`)
- [ ] Main app imports event bus correctly
- [ ] Connection pool available (`db_pool`)

### Startup Verification

- [ ] "Event-Driven Architecture loaded" message appears
- [ ] Event bus initializes without errors
- [ ] Event listeners register successfully
- [ ] Background processor starts

### Functional Testing

- [ ] Can publish events via `publish_event()`
- [ ] Events persisted to `system_events` table
- [ ] Listeners execute for published events
- [ ] Event status updates correctly (pending → processing → completed)
- [ ] Failed events retry correctly
- [ ] Event cascade works (listeners publish follow-up events)

### Performance Testing

- [ ] Events process within acceptable time (<1s for normal, <100ms for critical)
- [ ] No memory leaks during high-volume event processing
- [ ] Database connection pool doesn't exhaust
- [ ] Background processor handles pending events correctly

### Monitoring Setup

- [ ] Event statistics dashboard working
- [ ] Failed events alerts configured
- [ ] Listener performance tracking enabled
- [ ] Event correlation queries functional

---

## Common Issues

### Issue: "Event bus not initialized"

**Cause**: Event bus initialization failed during startup

**Solution**:
1. Check database connection pool is available
2. Verify `EVENT_BUS_AVAILABLE = True` in main.py
3. Check startup logs for event bus errors
4. Ensure `db_pool.pool` is valid AsyncPG pool

### Issue: Events stuck in "pending" status

**Cause**: Background processor not running or listeners failing

**Solution**:
```sql
-- Check pending events
SELECT * FROM system_events WHERE status = 'pending';

-- Check listener executions
SELECT * FROM event_executions 
WHERE event_id IN (SELECT event_id FROM system_events WHERE status = 'pending');

-- Manually trigger processing
SELECT * FROM get_pending_events(100);
```

### Issue: Listener execution timeout

**Cause**: Listener handler taking too long

**Solution**:
1. Increase timeout: `event_bus.register_listener(..., timeout_seconds=60)`
2. Optimize handler code
3. Move slow operations to separate background task

### Issue: Event cascade not working

**Cause**: Listener not publishing follow-up events

**Solution**:
1. Check listener returned success: `{"success": True}`
2. Verify `causation_id` set correctly in follow-up event
3. Check listener logs for errors
4. Verify follow-up event type is valid

---

## API Endpoints for Testing

### Publish Event via API (if integrated)

```bash
curl -X POST http://localhost:8002/api/v1/events/publish \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: test-tenant" \
  -d '{
    "event_type": "citizen_report_created",
    "payload": {
      "report_id": "report-123",
      "report_type": "pothole",
      "urgency": "high"
    },
    "source": "api_test"
  }'
```

### Query Event Status

```bash
curl http://localhost:8002/api/v1/events/{event_id} \
  -H "X-Tenant-ID: test-tenant"
```

### Get Event Statistics

```bash
curl http://localhost:8002/api/v1/events/stats?hours=24 \
  -H "X-Tenant-ID: test-tenant"
```

---

## Performance Benchmarks

**Target Performance:**
- Event publish: <10ms
- Event persistence: <50ms
- Listener execution: <500ms (normal), <100ms (critical)
- End-to-end (publish → all listeners complete): <2s
- Background processor poll: Every 10s
- Events processed per second: 100+

**Load Testing:**
```python
async def load_test(num_events=1000):
    """Publish 1000 events and measure performance"""
    
    start = time.time()
    
    tasks = []
    for i in range(num_events):
        task = publish_event(
            event_type="test_event",
            payload={"test_id": i},
            source="load_test",
            tenant_id="test-tenant"
        )
        tasks.append(task)
    
    event_ids = await asyncio.gather(*tasks)
    
    end = time.time()
    duration = end - start
    
    print(f"Published {num_events} events in {duration:.2f}s")
    print(f"Rate: {num_events/duration:.2f} events/sec")
```

---

## Next Steps

1. **Deploy to staging** - Test with real data
2. **Monitor metrics** - Track performance over time
3. **Configure alerts** - Set up failed event notifications
4. **Integrate systems** - Connect forecasting, operations, ontology engines
5. **Load test** - Verify performance under production load
6. **Document workflows** - Create runbooks for operations team

---

*Testing Guide Version: 1.0*  
*Last Updated: March 5, 2026*
