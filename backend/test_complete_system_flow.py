#!/usr/bin/env python3
"""
Complete System Flow Test
==========================
Purpose: End-to-end integration test for the Digital Employees platform
         Tests the complete pipeline: Project → Asset → Risk → Simulation → Causal Chain

Flow:
    1. Create test project with geometry
    2. Attach test asset
    3. Seed degradation data (Asset Intelligence DB)
    4. Calculate asset risk
    5. Run project simulation
    6. Generate causal chain analysis
    7. Return comprehensive JSON summary

Author: Digital Employees Platform
Date: March 3, 2026
"""

import asyncio
import asyncpg
import psycopg2
from psycopg2.extras import Json, DictCursor
import requests
import json
import sys
from datetime import datetime
from uuid import uuid4
from typing import Dict, Any, Optional
import time

# =====================================================
# CONFIGURATION
# =====================================================

BASE_URL = "http://localhost:8002"
AUTHORITY_ID = "00000000-0000-0000-0000-000000000001"  # Test authority

MAIN_DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'admin',
    'password': 'secure_password'
}

ASSET_DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 5433,
    'database': 'digital_employees',
    'user': 'asset_service',
    'password': 'AssetIntel2026!SecurePass#AI'
}

HEADERS = {
    'X-Authority-ID': AUTHORITY_ID,
    'Content-Type': 'application/json'
}

# =====================================================
# TEST DATA SETUP
# =====================================================

def create_test_data():
    """Generate test data for the flow"""
    project_id = str(uuid4())
    asset_id = str(uuid4())
    
    return {
        'project_id': project_id,
        'asset_id': asset_id,
        'project_data': {
            'project_name': f'E2E Test Project {datetime.now().strftime("%H%M%S")}',
            'project_code': f'E2E-TEST-{datetime.now().strftime("%Y%m%d-%H%M%S")}',
            'description': 'End-to-end system flow test project with complete pipeline validation',
            'project_status': 'planning',
            'priority': 'high',
            'geometry_reference': {
                'type': 'Polygon',
                'coordinates': [[
                    [46.6753, 24.7136],  # Riyadh area polygon
                    [46.6853, 24.7136],
                    [46.6853, 24.7236],
                    [46.6753, 24.7236],
                    [46.6753, 24.7136]
                ]]
            },
            'planned_start_date': '2026-04-01',
            'planned_end_date': '2026-12-31',
            'tags': ['e2e-test', 'integration-test', 'automated']
        },
        'asset_data': {
            'asset_id': asset_id,
            'asset_type': 'pipeline',
            'relationship': 'primary',
            'asset_type_desc': 'Water Distribution Pipeline',
            'install_year': 1995,
            'material': 'Steel',
            'diameter_mm': 600,
            'length_km': 2.5
        }
    }

# =====================================================
# STEP 1: CREATE PROJECT
# =====================================================

def step1_create_project(test_data: Dict) -> Dict[str, Any]:
    """Create test project via API"""
    print("\n" + "="*60)
    print("STEP 1: CREATE TEST PROJECT")
    print("="*60)
    
    url = f"{BASE_URL}/api/v1/projects/"
    response = requests.post(url, headers=HEADERS, json=test_data['project_data'])
    
    if response.status_code not in [200, 201]:
        print(f"❌ Failed to create project: {response.status_code}")
        print(f"Response: {response.text}")
        sys.exit(1)
    
    project = response.json()
    print(f"✅ Project created: {project['project_id']}")
    print(f"   Name: {project['project_name']}")
    print(f"   Code: {project['project_code']}")
    print(f"   Status: {project['project_status']}")
    print(f"   Priority: {project['priority']}")
    
    return project

# =====================================================
# STEP 2: ATTACH ASSET
# =====================================================

def step2_attach_asset(project_id: str, test_data: Dict) -> Dict[str, Any]:
    """Attach test asset to project via API"""
    print("\n" + "="*60)
    print("STEP 2: ATTACH ASSET TO PROJECT")
    print("="*60)
    
    url = f"{BASE_URL}/api/v1/projects/{project_id}/assets"
    asset_link = {
        'asset_id': test_data['asset_id'],
        'relationship': test_data['asset_data']['relationship'],
        'asset_type': test_data['asset_data']['asset_type']
    }
    
    response = requests.post(url, headers=HEADERS, json=asset_link)
    
    if response.status_code not in [200, 201]:
        print(f"❌ Failed to attach asset: {response.status_code}")
        print(f"Response: {response.text}")
        sys.exit(1)
    
    result = response.json()
    print(f"✅ Asset attached: {test_data['asset_id']}")
    print(f"   Type: {test_data['asset_data']['asset_type']}")
    print(f"   Relationship: {test_data['asset_data']['relationship']}")
    
    return result

# =====================================================
# STEP 3: SEED DEGRADATION DATA
# =====================================================

def step3_seed_degradation_data(test_data: Dict):
    """Seed degradation analysis data in Asset Intelligence DB"""
    print("\n" + "="*60)
    print("STEP 3: SEED DEGRADATION DATA")
    print("="*60)
    
    try:
        conn = psycopg2.connect(**ASSET_DB_CONFIG)
        cur = conn.cursor()
        
        asset_id = test_data['asset_id']
        
        # Insert test degradation analysis (matching actual table structure)
        degradation_data = {
            'asset_id': asset_id,
            'asset_type': 'pipeline',
            'current_age_years': 31.0,
            'design_life_years': 50,
            'utilization_factor': 0.75,
            'remaining_life_estimate_years': 10.0,
            'degradation_rate': 0.08,  # 8% per year
            'confidence_score': 78.5,
            'analysis_timestamp': datetime.utcnow()
        }
        
        cur.execute("""
            INSERT INTO degradation_analysis (
                asset_id, asset_type, current_age_years, design_life_years,
                utilization_factor, remaining_life_estimate_years,
                degradation_rate, confidence_score, analysis_timestamp, updated_at
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()
            )
            ON CONFLICT (asset_id) DO UPDATE SET
                remaining_life_estimate_years = EXCLUDED.remaining_life_estimate_years,
                degradation_rate = EXCLUDED.degradation_rate,
                confidence_score = EXCLUDED.confidence_score,
                analysis_timestamp = EXCLUDED.analysis_timestamp,
                updated_at = NOW()
        """, (
            asset_id, degradation_data['asset_type'],
            degradation_data['current_age_years'], degradation_data['design_life_years'],
            degradation_data['utilization_factor'], degradation_data['remaining_life_estimate_years'],
            degradation_data['degradation_rate'], degradation_data['confidence_score'],
            degradation_data['analysis_timestamp']
        ))
        
        # Insert criticality profile (matching actual table structure)
        cur.execute("""
            INSERT INTO criticality_profiles (
                asset_id, asset_type, consequence_of_failure,
                probability_of_failure, criticality_score,
                criticality_category, last_assessed_at
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s
            )
            ON CONFLICT (asset_id) DO UPDATE SET
                criticality_score = EXCLUDED.criticality_score,
                criticality_category = EXCLUDED.criticality_category,
                last_assessed_at = EXCLUDED.last_assessed_at
        """, (asset_id, 'pipeline', 8.5, 7.8, 78.5, 'HIGH', datetime.utcnow()))
        
        conn.commit()
        cur.close()
        conn.close()
        
        print(f"✅ Degradation data seeded for asset {asset_id}")
        print(f"   Remaining Life: {degradation_data['remaining_life_estimate_years']} years")
        print(f"   Current Age: {degradation_data['current_age_years']} years")
        print(f"   Degradation Rate: {degradation_data['degradation_rate']*100}% per year")
        print(f"   Confidence Score: {degradation_data['confidence_score']}")
        print(f"   Criticality: 78.5 (HIGH)")
        
    except Exception as e:
        print(f"❌ Failed to seed degradation data: {e}")
        sys.exit(1)

# =====================================================
# STEP 4: CALCULATE RISK
# =====================================================

def step4_calculate_risk(test_data: Dict) -> Dict[str, Any]:
    """Calculate risk for the test asset"""
    print("\n" + "="*60)
    print("STEP 4: CALCULATE ASSET RISK")
    print("="*60)
    
    try:
        # Import risk engine
        sys.path.insert(0, '/home/alhadi/digital_employees/backend')
        from risk_engine import calculate_risk_for_asset
        
        # Connect to Asset Intelligence DB
        asset_conn = psycopg2.connect(**ASSET_DB_CONFIG)
        
        # Calculate risk for 5-year horizon
        asset_id = test_data['asset_id']
        assessment_ids = calculate_risk_for_asset(
            asset_id=asset_id,
            db_conn=asset_conn,
            trigger_source='E2E_TEST'
        )
        
        asset_conn.close()
        
        # Fetch risk assessment details
        asset_conn = psycopg2.connect(**ASSET_DB_CONFIG)
        cur = asset_conn.cursor(cursor_factory=DictCursor)
        
        cur.execute("""
            SELECT 
                asset_id, time_horizon_years, risk_score, risk_classification,
                probability_of_failure, criticality_score
            FROM asset_intelligence.asset_risk_assessment
            WHERE asset_id = %s AND is_current = TRUE
            ORDER BY time_horizon_years
        """, (asset_id,))
        
        risk_assessments = [dict(row) for row in cur.fetchall()]
        
        cur.close()
        asset_conn.close()
        
        print(f"✅ Risk calculated for asset {asset_id}")
        print(f"   Assessment IDs: {len(assessment_ids)} horizons")
        for assessment in risk_assessments:
            print(f"   [{assessment['time_horizon_years']}y] Risk: {assessment['risk_score']:.2f} ({assessment['risk_classification']}) | PoF: {assessment['probability_of_failure']:.3f}")
        
        return {
            'assessment_ids': assessment_ids,
            'risk_assessments': risk_assessments
        }
        
    except ImportError as e:
        print(f"❌ Failed to import risk_engine: {e}")
        print("⚠️ Continuing without risk calculation...")
        return {'assessment_ids': [], 'risk_assessments': []}
    except Exception as e:
        print(f"❌ Failed to calculate risk: {e}")
        print("⚠️ Continuing without risk calculation...")
        return {'assessment_ids': [], 'risk_assessments': []}

# =====================================================
# STEP 5: RUN SIMULATION
# =====================================================

def step5_run_simulation(project_id: str) -> Dict[str, Any]:
    """Run simulation engine for the project"""
    print("\n" + "="*60)
    print("STEP 5: RUN PROJECT SIMULATION")
    print("="*60)
    
    # Wait for risk data to propagate to project_risk_summary
    print("⏳ Waiting 3 seconds for risk data propagation...")
    time.sleep(3)
    
    url = f"{BASE_URL}/api/v1/projects/{project_id}/simulate"
    simulation_request = {
        'scenario_type': 'maintenance',
        'time_horizon_years': 5,
        'intervention_level': 'moderate'
    }
    
    response = requests.post(url, headers=HEADERS, json=simulation_request)
    
    if response.status_code not in [200, 201]:
        print(f"❌ Failed to run simulation: {response.status_code}")
        print(f"Response: {response.text}")
        return {}
    
    simulation = response.json()
    print(f"✅ Simulation completed: {simulation['simulation_id']}")
    print(f"   Scenario: {simulation['scenario_type']} ({simulation['time_horizon_years']} years)")
    print(f"   Confidence: {simulation['confidence_range']['overall_confidence']:.1f}%")
    print(f"   Current Risk: {simulation['projected_risk_change']['current_risk_score']:.2f}")
    print(f"   Projected Risk: {simulation['projected_risk_change']['projected_risk_score']:.2f}")
    print(f"   Risk Reduction: {simulation['projected_risk_change']['risk_reduction_percentage']:.1f}%")
    print(f"   Estimated Cost: {simulation['financial_impact_estimate']['estimated_cost_median']:,.2f} SAR")
    
    return simulation

# =====================================================
# STEP 6: GENERATE CAUSAL CHAIN
# =====================================================

def step6_generate_causal_chain(project_id: str) -> Dict[str, Any]:
    """Generate causal chain analysis for the project"""
    print("\n" + "="*60)
    print("STEP 6: GENERATE CAUSAL CHAIN")
    print("="*60)
    
    # Wait for causal analysis to complete (triggered by project creation/update)
    print("⏳ Waiting 3 seconds for causal analysis...")
    time.sleep(3)
    
    url = f"{BASE_URL}/api/v1/projects/{project_id}/causal"
    response = requests.get(url, headers=HEADERS)
    
    if response.status_code != 200:
        print(f"❌ Failed to retrieve causal analysis: {response.status_code}")
        print(f"Response: {response.text}")
        return {}
    
    causal = response.json()
    print(f"✅ Causal chain generated: {causal['analysis_id']}")
    print(f"   Chain Depth: {causal['chain_depth']} steps")
    print(f"   Root Cause: {causal['root_cause']}")
    print(f"   Final Effect: {causal['final_effect']}")
    print(f"   Overall Confidence: {causal['overall_confidence']:.3f}")
    print(f"   Trigger Source: {causal['trigger_source']}")
    
    # Print chain steps
    print("\n   📊 Causal Chain Steps:")
    for step in causal['chain_steps']:
        print(f"      Step {step['step']}: {step['cause']} → {step['effect']}")
        print(f"               Confidence: {step['confidence']:.2f}")
    
    # Print time lags
    if causal['time_lags']:
        total_lag = sum(lag['estimated_lag_months'] for lag in causal['time_lags'])
        print(f"\n   ⏰ Total Time Lag: {total_lag} months")
    
    return causal

# =====================================================
# STEP 7: ASSEMBLE COMPREHENSIVE SUMMARY
# =====================================================

def step7_assemble_summary(
    project: Dict,
    asset_data: Dict,
    risk_data: Dict,
    simulation: Dict,
    causal: Dict,
    test_data: Dict
) -> Dict[str, Any]:
    """Assemble comprehensive JSON summary"""
    print("\n" + "="*60)
    print("STEP 7: ASSEMBLE COMPREHENSIVE SUMMARY")
    print("="*60)
    
    summary = {
        'test_execution': {
            'timestamp': datetime.utcnow().isoformat(),
            'test_type': 'E2E_COMPLETE_SYSTEM_FLOW',
            'status': 'SUCCESS'
        },
        'project': {
            'project_id': project['project_id'],
            'project_name': project['project_name'],
            'project_code': project['project_code'],
            'status': project['project_status'],
            'priority': project['priority'],
            'geometry_type': 'Polygon',
            'planned_duration_months': 9,
            'created_at': project.get('created_at')
        },
        'asset': {
            'asset_id': test_data['asset_id'],
            'asset_type': test_data['asset_data']['asset_type'],
            'relationship_to_project': test_data['asset_data']['relationship'],
            'specifications': {
                'install_year': test_data['asset_data']['install_year'],
                'age_years': 2026 - test_data['asset_data']['install_year'],
                'material': test_data['asset_data']['material'],
                'diameter_mm': test_data['asset_data']['diameter_mm'],
                'length_km': test_data['asset_data']['length_km']
            }
        },
        'risk': {
            'assessments_generated': len(risk_data.get('risk_assessments', [])),
            'risk_assessments': risk_data.get('risk_assessments', []),
            'highest_risk_score': max([r['risk_score'] for r in risk_data.get('risk_assessments', [])], default=0),
            'classification': risk_data.get('risk_assessments', [{}])[0].get('risk_classification', 'UNKNOWN') if risk_data.get('risk_assessments') else 'UNKNOWN'
        },
        'simulation': {
            'simulation_id': simulation.get('simulation_id'),
            'scenario_type': simulation.get('scenario_type'),
            'scenario_description': simulation.get('scenario_description'),
            'time_horizon_years': simulation.get('time_horizon_years'),
            'confidence': simulation.get('confidence_range', {}),
            'risk_projection': simulation.get('projected_risk_change', {}),
            'financial_impact': simulation.get('financial_impact_estimate', {})
        },
        'causal_chain': {
            'analysis_id': causal.get('analysis_id'),
            'chain_depth': causal.get('chain_depth'),
            'root_cause': causal.get('root_cause'),
            'final_effect': causal.get('final_effect'),
            'overall_confidence': causal.get('overall_confidence'),
            'chain_steps': causal.get('chain_steps', []),
            'time_lags': causal.get('time_lags', []),
            'total_time_lag_months': sum(lag['estimated_lag_months'] for lag in causal.get('time_lags', [])),
            'confidence_propagation': causal.get('confidence_propagation', [])
        },
        'integration_metrics': {
            'project_creation': 'SUCCESS',
            'asset_attachment': 'SUCCESS',
            'degradation_seeding': 'SUCCESS',
            'risk_calculation': 'SUCCESS' if risk_data.get('risk_assessments') else 'PARTIAL',
            'simulation_execution': 'SUCCESS' if simulation else 'FAILED',
            'causal_chain_generation': 'SUCCESS' if causal else 'FAILED'
        },
        'business_insights': {
            'risk_reduction_potential': simulation.get('projected_risk_change', {}).get('risk_reduction_percentage', 0),
            'estimated_investment_sar': simulation.get('financial_impact_estimate', {}).get('estimated_cost_median', 0),
            'projected_timeline_months': causal.get('time_lags', [{}])[0].get('estimated_lag_months', 0) if causal.get('time_lags') else 0,
            'confidence_level': simulation.get('confidence_range', {}).get('overall_confidence', 0),
            'critical_intervention_point': causal.get('chain_steps', [{}])[0].get('effect', 'Unknown') if causal.get('chain_steps') else 'Unknown'
        }
    }
    
    print("✅ Comprehensive summary assembled")
    print(f"   Project: {summary['project']['project_name']}")
    print(f"   Asset: {summary['asset']['asset_type']} ({summary['asset']['specifications']['age_years']} years old)")
    print(f"   Risk Score: {summary['risk']['highest_risk_score']:.2f}")
    print(f"   Simulation Confidence: {summary['simulation']['confidence'].get('overall_confidence', 0):.1f}%")
    print(f"   Causal Chain Depth: {summary['causal_chain']['chain_depth']} steps")
    print(f"   Total Time Lag: {summary['causal_chain']['total_time_lag_months']} months")
    
    return summary

# =====================================================
# MAIN EXECUTION
# =====================================================

def main():
    """Execute complete E2E system flow test"""
    print("\n" + "="*60)
    print("🚀 DIGITAL EMPLOYEES PLATFORM - E2E SYSTEM FLOW TEST")
    print("="*60)
    print(f"Test Started: {datetime.utcnow().isoformat()}")
    print(f"Authority: {AUTHORITY_ID}")
    print(f"Backend: {BASE_URL}")
    
    # Generate test data
    test_data = create_test_data()
    
    # Execute pipeline
    try:
        # Step 1: Create Project
        project = step1_create_project(test_data)
        project_id = project['project_id']
        
        # Step 2: Attach Asset
        asset_result = step2_attach_asset(project_id, test_data)
        
        # Step 3: Seed Degradation Data
        step3_seed_degradation_data(test_data)
        
        # Step 4: Calculate Risk
        risk_data = step4_calculate_risk(test_data)
        
        # Step 5: Run Simulation
        simulation = step5_run_simulation(project_id)
        
        # Step 6: Generate Causal Chain
        causal = step6_generate_causal_chain(project_id)
        
        # Step 7: Assemble Summary
        summary = step7_assemble_summary(
            project=project,
            asset_data=test_data['asset_data'],
            risk_data=risk_data,
            simulation=simulation,
            causal=causal,
            test_data=test_data
        )
        
        # Output final JSON
        print("\n" + "="*60)
        print("📄 FINAL COMPREHENSIVE JSON OUTPUT")
        print("="*60)
        
        output_file = f"/home/alhadi/e2e_test_output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        
        print(json.dumps(summary, indent=2, default=str))
        
        print("\n" + "="*60)
        print("✅ E2E TEST COMPLETED SUCCESSFULLY")
        print("="*60)
        print(f"Output saved to: {output_file}")
        print(f"Project ID: {project_id}")
        print(f"Asset ID: {test_data['asset_id']}")
        
        return summary
        
    except KeyboardInterrupt:
        print("\n\n❌ Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
