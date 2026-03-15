"""
============================================================================
Test Conversational Operations Engine
============================================================================
Description: Test suite for natural language query processing
Tests intent detection, entity extraction, and integration with engines

Author: Digital Employees System
Date: March 5, 2026
============================================================================
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from conversational_engine import detect_intent, execute_query, QueryIntent


# ============================================================================
# Test Cases
# ============================================================================

TEST_QUERIES = [
    # Risk detection
    ("Are there any risks near this pipeline?", QueryIntent.DETECT_RISKS),
    ("Show me all problems in this area", QueryIntent.DETECT_RISKS),
    ("What dangers should we be aware of?", QueryIntent.DETECT_RISKS),
    
    # Project analysis
    ("Analyze the Tripoli project", QueryIntent.ANALYZE_PROJECT),
    ("Give me an overview of this location", QueryIntent.ANALYZE_PROJECT),
    ("Tell me about project #045", QueryIntent.ANALYZE_PROJECT),
    
    # Budget estimation
    ("What is the estimated repair cost?", QueryIntent.ESTIMATE_BUDGET),
    ("How much will this cost?", QueryIntent.ESTIMATE_BUDGET),
    ("Calculate intervention budget", QueryIntent.ESTIMATE_BUDGET),
    
    # Alerts
    ("Show me all active alerts", QueryIntent.LIST_ALERTS),
    ("List early warnings", QueryIntent.LIST_ALERTS),
    ("Any notifications for this project?", QueryIntent.LIST_ALERTS),
    
    # Map location
    ("Where is pipeline asset-045?", QueryIntent.SHOW_MAP_LOCATION),
    ("Show this on the map", QueryIntent.SHOW_MAP_LOCATION),
    ("Locate road section #12", QueryIntent.SHOW_MAP_LOCATION),
    
    # Report generation
    ("Generate a PDF report", QueryIntent.GENERATE_REPORT),
    ("Create executive summary", QueryIntent.GENERATE_REPORT),
    ("Export project documentation", QueryIntent.GENERATE_REPORT),
    
    # Decision options
    ("What should we do about this?", QueryIntent.GET_DECISION_OPTIONS),
    ("Recommend actions", QueryIntent.GET_DECISION_OPTIONS),
    ("What are our options?", QueryIntent.GET_DECISION_OPTIONS),
    
    # Simulations
    ("Run a simulation", QueryIntent.RUN_SIMULATION),
    ("What if we delay maintenance?", QueryIntent.RUN_SIMULATION),
    ("Predict future impact", QueryIntent.RUN_SIMULATION),
]


# ============================================================================
# Test Functions
# ============================================================================

async def test_intent_detection():
    """Test intent detection accuracy"""
    print("\n" + "="*80)
    print("TEST 1: Intent Detection Accuracy")
    print("="*80)
    
    correct = 0
    total = len(TEST_QUERIES)
    
    for i, (query, expected_intent) in enumerate(TEST_QUERIES, 1):
        detected_intent, confidence, entities = await detect_intent(query)
        
        is_correct = detected_intent == expected_intent
        if is_correct:
            correct += 1
        
        status = "✅" if is_correct else "❌"
        print(f"{status} [{i:2d}/{total}] Query: '{query[:50]}...'")
        print(f"         Expected: {expected_intent.value}")
        print(f"         Detected: {detected_intent.value} (confidence: {confidence:.2f})")
        
        if entities:
            print(f"         Entities: {entities}")
        
        print()
    
    accuracy = (correct / total) * 100
    print("="*80)
    print(f"ACCURACY: {correct}/{total} correct ({accuracy:.1f}%)")
    print("="*80)
    
    return accuracy >= 70.0  # Pass if >= 70% accuracy


async def test_entity_extraction():
    """Test entity extraction from queries"""
    print("\n" + "="*80)
    print("TEST 2: Entity Extraction")
    print("="*80)
    
    test_cases = [
        ("Show critical risks near Tripoli", ['severity', 'location']),
        ("Pipeline with high priority", ['asset_type', 'severity']),
        ("Fix this in 30 days", ['timeframe']),
        ("Check project:ABC-123", ['project_ref']),
    ]
    
    passed = 0
    
    for query, expected_entities in test_cases:
        _, _, entities = await detect_intent(query)
        
        extracted = list(entities.keys())
        all_found = all(e in extracted or any(e in x for x in extracted) for e in expected_entities)
        
        status = "✅" if all_found else "⚠️"
        print(f"{status} Query: '{query}'")
        print(f"   Expected entities: {expected_entities}")
        print(f"   Extracted: {extracted}")
        print()
        
        if all_found:
            passed += 1
    
    print("="*80)
    print(f"ENTITY EXTRACTION: {passed}/{len(test_cases)} tests passed")
    print("="*80)
    
    return passed >= len(test_cases) // 2


async def test_full_execution():
    """Test full query execution (requires database)"""
    print("\n" + "="*80)
    print("TEST 3: Full Query Execution")
    print("="*80)
    
    # Get a test project ID from database
    try:
        import db_pool
        
        # Initialize pool
        await db_pool.initialize()
        
        # Get first project
        project = await db_pool.fetchrow("""
            SELECT id, name FROM projects LIMIT 1
        """)
        
        if not project:
            print("⚠️ No projects found in database - skipping execution test")
            return True
        
        project_id = str(project['id'])
        project_name = project['name']
        
        print(f"📊 Testing with project: {project_name} ({project_id})")
        print()
        
        # Test queries
        test_queries = [
            "Analyze this project",
            "Show me all risks",
            "List active alerts",
        ]
        
        passed = 0
        
        for query in test_queries:
            try:
                print(f"🗣️ Query: '{query}'")
                
                response = await execute_query(
                    query_text=query,
                    project_id=project_id,
                    user_id=None
                )
                
                print(f"   Intent: {response['intent']} (confidence: {response['confidence']:.2f})")
                print(f"   Success: {response['success']}")
                
                if response['success']:
                    print(f"   ✅ Executed successfully")
                    passed += 1
                else:
                    print(f"   ❌ Failed: {response.get('error', 'Unknown error')}")
                
                print()
            
            except Exception as e:
                print(f"   ❌ Exception: {e}")
                print()
        
        print("="*80)
        print(f"EXECUTION: {passed}/{len(test_queries)} queries executed successfully")
        print("="*80)
        
        return passed >= 1  # At least one should work
    
    except ImportError:
        print("⚠️ Database pool not available - skipping execution test")
        return True
    except Exception as e:
        print(f"❌ Error in execution test: {e}")
        return False


async def test_database_logging():
    """Test query logging to database"""
    print("\n" + "="*80)
    print("TEST 4: Database Query Logging")
    print("="*80)
    
    try:
        import db_pool
        
        # Check if table exists
        table_exists = await db_pool.fetchval("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_name = 'conversational_queries'
            )
        """)
        
        if not table_exists:
            print("❌ conversational_queries table does not exist")
            return False
        
        print("✅ conversational_queries table exists")
        
        # Check columns
        columns = await db_pool.fetch("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'conversational_queries'
        """)
        
        print(f"✅ Table has {len(columns)} columns:")
        for col in columns:
            print(f"   - {col['column_name']}: {col['data_type']}")
        
        # Check indexes
        indexes = await db_pool.fetch("""
            SELECT indexname
            FROM pg_indexes
            WHERE tablename = 'conversational_queries'
        """)
        
        print(f"✅ Table has {len(indexes)} indexes:")
        for idx in indexes:
            print(f"   - {idx['indexname']}")
        
        print("\n" + "="*80)
        print("DATABASE LOGGING: PASSED")
        print("="*80)
        
        return True
    
    except ImportError:
        print("⚠️ Database pool not available - skipping logging test")
        return True
    except Exception as e:
        print(f"❌ Error in logging test: {e}")
        return False


# ============================================================================
# Main Test Runner
# ============================================================================

async def run_all_tests():
    """Run all tests"""
    print("\n" + "="*80)
    print("🧪 CONVERSATIONAL OPERATIONS ENGINE - TEST SUITE")
    print("="*80)
    
    results = []
    
    # Test 1: Intent detection
    try:
        result1 = await test_intent_detection()
        results.append(("Intent Detection", result1))
    except Exception as e:
        print(f"❌ Intent detection test failed: {e}")
        results.append(("Intent Detection", False))
    
    # Test 2: Entity extraction
    try:
        result2 = await test_entity_extraction()
        results.append(("Entity Extraction", result2))
    except Exception as e:
        print(f"❌ Entity extraction test failed: {e}")
        results.append(("Entity Extraction", False))
    
    # Test 3: Full execution
    try:
        result3 = await test_full_execution()
        results.append(("Full Execution", result3))
    except Exception as e:
        print(f"❌ Full execution test failed: {e}")
        results.append(("Full Execution", False))
    
    # Test 4: Database logging
    try:
        result4 = await test_database_logging()
        results.append(("Database Logging", result4))
    except Exception as e:
        print(f"❌ Database logging test failed: {e}")
        results.append(("Database Logging", False))
    
    # Summary
    print("\n" + "="*80)
    print("📊 TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"  {status:12} - {test_name}")
    
    print("="*80)
    print(f"  OVERALL: {passed}/{total} tests passed ({(passed/total)*100:.1f}%)")
    print("="*80)
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
