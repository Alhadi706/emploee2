#!/usr/bin/env python3
"""
Quick test of Early Warning & Budget Intelligence Engine
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_early_warning_system():
    """Test the early warning system end-to-end."""
    print("="*80)
    print("🚨 Early Warning & Budget Intelligence Engine - Quick Test")
    print("="*80)
    
    try:
        # Import modules
        print("\n📦 Importing modules...")
        import db_pool
        from early_warning_engine import generate_early_warnings, save_warning_to_database
        from routers.early_warning_router import get_active_alerts
        
        # Initialize database pool
        print("🔌 Initializing database connection pool...")
        await db_pool.create_pool()
        
        # Get a test project with risk data
        print("🔍 Finding test project...")
        project = await db_pool.fetchrow("""
            SELECT id, name 
            FROM projects 
            WHERE id IN (
                SELECT project_id 
                FROM project_risk_summary 
                WHERE highest_risk_score > 20
                LIMIT 1
            )
        """)
        
        if not project:
            print("⚠️  No suitable test project found (need project_risk_summary data)")
            print("   Creating a test project for demonstration...")
            
            # Check if projects table exists
            projects_count = await db_pool.fetchval("SELECT COUNT(*) FROM projects")
            print(f"   Found {projects_count} projects in database")
            
            if projects_count > 0:
                # Use any project
                project = await db_pool.fetchrow("SELECT id, name FROM projects LIMIT 1")
            else:
                print("   ❌ No projects available for testing")
                await db_pool.close_pool()
                return False
        
        project_id = str(project['id'])
        project_name = project.get('name', 'Unnamed Project')
        print(f"✅ Test Project: {project_name} ({project_id})")
        
        # Generate early warnings
        print(f"\n🚨 Generating early warnings...")
        warnings = await generate_early_warnings(
            project_id=project_id,
            confidence_threshold=0.3  # Lower threshold for testing
        )
        
        print(f"✅ Generated {len(warnings)} warnings")
        
        if warnings:
            # Display first warning
            warning = warnings[0]
            print(f"\n{'─'*80}")
            print(f"📊 Sample Warning:")
            print(f"  Type: {warning['warning_type']}")
            print(f"  Severity: {warning['severity']}")
            print(f"  Confidence: {warning['confidence_score']:.1%}")
            print(f"  Time to Impact: {warning['estimated_time_to_impact']}")
            print(f"  Budget Range: ${warning['estimated_budget_min']:,.0f} - ${warning['estimated_budget_max']:,.0f}")
            
            # Save first warning to database
            print(f"\n💾 Saving warning to database...")
            try:
                alert_id = await save_warning_to_database(warning)
                print(f"✅ Saved with alert_id: {alert_id}")
                
                # Retrieve saved alerts
                print(f"\n📥 Retrieving active alerts...")
                active_alerts = await get_active_alerts(project_id=project_id, limit=5)
                print(f"✅ Found {len(active_alerts)} active alerts for this project")
                
            except Exception as e:
                print(f"⚠️  Could not save warning: {e}")
        else:
            print("\n⚠️  No warnings generated (project may have low risk scores)")
            print("   This is normal if the project doesn't have significant risk indicators")
        
        # Show system status
        print(f"\n{'═'*80}")
        print("📊 System Status:")
        
        # Count total alerts
        alert_count = await db_pool.fetchval("""
            SELECT COUNT(*) FROM early_warning_alerts WHERE resolved_at IS NULL
        """)
        print(f"  Total Active Alerts: {alert_count}")
        
        # Count by severity
        severity_counts = await db_pool.fetch("""
            SELECT severity, COUNT(*) as count
            FROM early_warning_alerts
            WHERE resolved_at IS NULL
            GROUP BY severity
            ORDER BY 
                CASE severity
                    WHEN 'CRITICAL' THEN 1
                    WHEN 'HIGH' THEN 2
                    WHEN 'MODERATE' THEN 3
                    WHEN 'LOW' THEN 4
                END
        """)
        
        for row in severity_counts:
            print(f"    - {row['severity']}: {row['count']}")
        
        # Close pool
        await db_pool.close_pool()
        
        print(f"\n{'═'*80}")
        print("✅ Early Warning System Test Complete")
        print("="*80)
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_early_warning_system())
    sys.exit(0 if success else 1)
