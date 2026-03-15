# System Integration Test - Instructions

## Overview

This test suite validates the complete integration between:
- **Identity Engine**: User management, roles, and permissions
- **Conversation Engine**: Natural language processing and intent detection
- **Event Bus**: Event publishing and processing
- **Government Operations Engine**: Infrastructure operation creation

## Prerequisites

1. **Database Running**: PostgreSQL with all required tables
2. **Connection Pool**: `db_pool.py` module available
3. **Python Packages**: `asyncio`, `asyncpg`, `faker`

## Test Components

### 1. Test Data Generator (`test_data_generator.py`)

Generates realistic test data for all system components.

**Usage:**
```bash
cd /home/alhadi/digital_employees/backend
python test_data_generator.py
```

**What it creates:**
- 2+ Tenants (municipalities)
- 50+ Users per tenant (citizens, employees, staff, etc.)
- Roles and permissions hierarchy
- 100+ Conversations with natural language queries
- 50+ Events from conversations
- Infrastructure operations from events

**Expected Output:**
```
🚀 Starting Test Data Generation...
============================================================
📋 [1/6] Generating roles and permissions...
  ✓ 6 roles created
  ✓ 14 permissions created

🏢 [2/6] Generating 2 tenants...
  ✓ 2 tenants created

📍 Processing tenant: أمانة الرياض
  👥 [3/6] Generating 50 users...
    ✓ 50 users created
  🔐 [4/6] Assigning roles to users...
    ✓ 50 role assignments
  💬 [5/6] Generating 100 conversations...
    ✓ 100 conversations created
  📡 [6/6] Generating 50 events...
    ✓ 50 events created
  🔧 [7/7] Generating operations from events...
    ✓ 50 operations created

============================================================
✅ Test Data Generation Complete!
============================================================
📊 Summary:
  • Tenants: 2
  • Users: 100
  • Roles: 6
  • Permissions: 14
  • Conversations: 200
  • Events: 100
  • Operations: 100
============================================================
```

### 2. System Integration Test (`system_integration_test.py`)

Comprehensive integration test that validates all components work together.

**Usage:**
```bash
cd /home/alhadi/digital_employees/backend
python system_integration_test.py
```

**Test Scenarios:**

#### Test 1: Identity Engine ✓
- Create test user
- Retrieve user from database
- Assign role to user
- Verify user has correct permissions

#### Test 2: Conversation Engine ✓
- Send natural language query: "هناك حفرة في الطريق في شارع النصر"
- Detect intent: `report_pothole`
- Extract entities: `issue_type=pothole`, `location=شارع النصر`
- Verify confidence score > 80%

#### Test 3: Event Bus ✓
- Publish event: `citizen_report_created`
- Verify event saved in `system_events` table
- Mark event as processed
- Check event subscribers

#### Test 4: Operations Engine ✓
- Create infrastructure operation from event
- Verify operation in `infrastructure_operations` table
- Verify operation linked to triggering event

#### Test 5: End-to-End Integration ✓
**Complete flow:**
1. User sends message → Conversation Engine
2. Conversation Engine publishes event → Event Bus
3. Event Bus triggers listener → Operations Engine
4. Operations Engine creates work order
5. Verify complete data flow chain

**Expected Output:**
```
╔════════════════════════════════════════════════════════════════════╗
║          DIGITAL GOVERNMENT SYSTEM INTEGRATION TEST                ║
║                    Full Stack Validation                           ║
╚════════════════════════════════════════════════════════════════════╝

Starting comprehensive system integration test...
Testing: Identity, Conversation, Event Bus, Operations

======================================================================
🔐 Testing Identity Engine
======================================================================

▶ Test 1: Create test user
  ✓ User created: test_user_a1b2c3d4
▶ Test 2: Retrieve test user
  ✓ User retrieved: محمد أحمد التجريبي
▶ Test 3: Assign 'citizen' role to user
  ✓ Role 'citizen' assigned to user
▶ Test 4: Verify user has correct permissions
  ✓ User has 3 permissions
  ℹ Permissions: submit_report, view_own_reports, send_messages
  ✓ Identity Engine: ALL TESTS PASSED ✓

======================================================================
💬 Testing Conversation Engine
======================================================================

▶ Test 1: Send natural language query
  ℹ Query: 'هناك حفرة في الطريق في شارع النصر'
  ✓ Conversation created: conv_x1y2z3a4b5
▶ Test 2: Process query and detect intent
  ✓ Intent detected: report_pothole
  ✓ Confidence: 92%
  ✓ Entities extracted: 2
  ℹ   - issue_type: pothole
  ℹ   - location: شارع النصر
▶ Test 3: Save message with detected intent
  ✓ Message saved: msg_m1n2o3p4q5
  ✓ Conversation Engine: ALL TESTS PASSED ✓

======================================================================
📡 Testing Event Bus
======================================================================

▶ Test 1: Publish 'citizen_report_created' event
  ✓ Event published: evt_e1f2g3h4i5
  ℹ Event type: citizen_report_created
  ℹ Report type: road_damage
  ℹ Severity: medium
▶ Test 2: Verify event saved in system_events table
  ✓ Event found in system_events table
  ℹ Status: pending
▶ Test 3: Mark event as processed
  ✓ Event marked as processed
▶ Test 4: Check event subscribers
  ✓ Found 3 event subscribers
  ℹ   - operations_listener: citizen_report_created
  ℹ   - notification_service: *
  ℹ   - analytics_collector: *
  ✓ Event Bus: ALL TESTS PASSED ✓

======================================================================
🔧 Testing Government Operations Engine
======================================================================

▶ Test 1: Create infrastructure operation from event
  ✓ Operation created: op_o1p2q3r4s5
  ℹ Type: road_repair
  ℹ Priority: 2 (medium)
  ℹ Status: pending
▶ Test 2: Verify operation in infrastructure_operations table
  ✓ Operation found in database
  ℹ Description: Repair pothole on Al Nasr Street
▶ Test 3: Verify operation linked to triggering event
  ✓ Operation correctly linked to event
  ℹ Event: citizen_report_created
  ✓ Operations Engine: ALL TESTS PASSED ✓

======================================================================
🎯 End-to-End Integration Test
======================================================================

  ℹ Testing complete flow:
  ℹ   Step 1: User sends message → Conversation Engine
  ℹ   Step 2: Conversation Engine publishes event → Event Bus
  ℹ   Step 3: Event Bus triggers listener → Operations Engine
  ℹ   Step 4: Operations Engine creates work order

▶ Step 1: User sends conversation query
  ✓ Query sent: 'هناك تسرب مياه في شارع الجمهورية'
  ℹ Conversation: conv_c1d2e3f4g5
▶ Step 2: Conversation Engine publishes event
  ✓ Event published: water_leak_reported
  ℹ Event ID: evt_w1x2y3z4a5
▶ Step 3: Event Bus processes event
  ✓ Event picked up by Event Bus
▶ Step 4: Operations Engine creates work order
  ✓ Work order created: op_w5x6y7z8a9
  ℹ Type: water_leak_repair
  ℹ Priority: 1 (high)
▶ Step 5: Verify complete data flow
  ✓ Complete flow verified ✓
  ℹ Data flow chain:
  ℹ   1. Message: 'هناك تسرب مياه في شارع الجمهورية'
  ℹ   2. Intent: report_water_leak
  ℹ   3. Event: water_leak_reported (processed)
  ℹ   4. Operation: water_leak_repair (pending)
  ✓ End-to-End Integration: ALL TESTS PASSED ✓

======================================================================
📊 SYSTEM INTEGRATION TEST REPORT
======================================================================

Test Date: 2026-03-06 14:30:45

✓ Identity Engine: PASS
    ✓ create_user
      test_user_a1b2c3d4
    ✓ retrieve_user
      Name: محمد أحمد التجريبي, Type: citizen
    ✓ assign_role
      citizen
    ✓ verify_permissions
      3 permissions

✓ Conversation Engine: PASS
    ✓ create_conversation
      conv_x1y2z3a4b5
    ✓ intent_detection
      Intent: report_pothole, Confidence: 92%
    ✓ save_message
      msg_m1n2o3p4q5

✓ Event Bus: PASS
    ✓ publish_event
      evt_e1f2g3h4i5
    ✓ verify_event_saved
      Status: pending
    ✓ process_event
    ✓ check_subscribers
      3 subscribers

✓ Operations Engine: PASS
    ✓ create_operation
      op_o1p2q3r4s5
    ✓ verify_operation
      Type: road_repair
    ✓ verify_event_link

✓ End-to-End Integration: PASS
    ✓ complete_flow
      All components integrated successfully

======================================================================
SUMMARY:
  Total Tests: 15
  Passed: 15
  Failed: 0
  Success Rate: 100.0%

🎉 ALL TESTS PASSED! System is working correctly.
======================================================================
```

## Exit Codes

- **0**: All tests passed
- **1**: Some tests failed or error occurred

## Running Tests in CI/CD

```yaml
# .github/workflows/integration-test.yml
name: Integration Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgis/postgis:15-3.3
        env:
          POSTGRES_DB: digital_employees
          POSTGRES_USER: digital
          POSTGRES_PASSWORD: secure_password
        ports:
          - 5432:5432
    
    steps:
      - uses: actions/checkout@v2
      
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
      
      - name: Apply database schema
        run: |
          cd backend
          psql -h localhost -U digital -d digital_employees < schema.sql
          psql -h localhost -U digital -d digital_employees < schema_identity_engine.sql
          # Apply all other schemas...
      
      - name: Generate test data
        run: |
          cd backend
          python test_data_generator.py
      
      - name: Run integration tests
        run: |
          cd backend
          python system_integration_test.py
```

## Troubleshooting

### Database Connection Failed

```
Error: could not connect to server: Connection refused
```

**Solution:**
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Start PostgreSQL
sudo systemctl start postgresql

# Verify credentials in db_pool.py
```

### Missing Tables

```
Error: relation "users" does not exist
```

**Solution:**
```bash
# Apply all database schemas
cd /home/alhadi/digital_employees/backend
psql -U digital -d digital_employees -f schema_identity_engine.sql
psql -U digital -d digital_employees -f schema_conversation_engine.sql
psql -U digital -d digital_employees -f schema_event_bus.sql
psql -U digital -d digital_employees -f schema_government_operations.sql
```

### Import Errors

```
ModuleNotFoundError: No module named 'faker'
```

**Solution:**
```bash
pip install faker asyncpg
```

## Test Configuration

Edit `system_integration_test.py` to customize:

```python
# Number of test iterations
test_iterations = 1

# Test data size
test_data_size = {
    "users": 10,
    "conversations": 20,
    "events": 10
}

# Database connection
db_config = {
    "host": "localhost",
    "port": 5432,
    "database": "digital_employees",
    "user": "digital",
    "password": "secure_password"
}
```

## Continuous Testing

Run tests automatically every hour:

```bash
# Add to crontab
crontab -e

# Add line:
0 * * * * cd /home/alhadi/digital_employees/backend && python system_integration_test.py >> /var/log/integration_test.log 2>&1
```

## Performance Benchmarks

Expected test execution times:
- **Identity Engine Tests**: ~2 seconds
- **Conversation Engine Tests**: ~3 seconds
- **Event Bus Tests**: ~2 seconds
- **Operations Engine Tests**: ~2 seconds
- **End-to-End Test**: ~5 seconds
- **Total**: ~15 seconds

## Support

For issues or questions:
- **Technical Support**: [email protected]
- **System Logs**: `/var/log/digital_employees/`
- **Test Logs**: `backend/test_logs/`
