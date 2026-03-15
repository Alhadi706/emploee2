"""
============================================================================
Integration Test Scenario (End-to-End System Validation)
============================================================================
Description: Complete integration test demonstrating auto-recalculation flow
             Creates 3 sample assets and validates entire system wiring
Date: March 3, 2026
Phase: I1 (Implementation & System Wiring)
============================================================================
"""

import psycopg2
from psycopg2.extras import Json
import uuid
from datetime import datetime, timedelta
import logging
import time

from degradation_engine import compute_degradation_for_asset
from risk_engine import calculate_risk_for_asset

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IntegrationTest:
    """
    End-to-end integration test for risk management system.
    """
    
    def __init__(self, db_config: dict):
        self.db_config = db_config
        self.conn = None
        self.test_assets = []
        
    def connect(self):
        """Establish database connection"""
        self.conn = psycopg2.connect(**self.db_config)
        logger.info("✓ Database connection established")
    
    def cleanup_test_data(self):
        """Remove any existing test data"""
        logger.info("Cleaning up previous test data...")
        
        with self.conn.cursor() as cur:
            # Get test asset IDs
            cur.execute("SELECT asset_id FROM test_assets_integration")
            asset_ids = [row[0] for row in cur.fetchall()]
            
            if asset_ids:
                # Delete related records
                for table in [
                    'asset_risk_assessment',
                    'asset_degradation_analysis_results',
                    'asset_degradation_observations',
                    'asset_criticality_profiles'
                ]:
                    cur.execute(f"DELETE FROM {table} WHERE asset_id = ANY(%s)", (asset_ids,))
                
                # Delete test assets
                cur.execute("DELETE FROM test_assets_integration")
                
                self.conn.commit()
                logger.info(f"✓ Cleaned up {len(asset_ids)} test assets")
    
    def create_test_assets(self):
        """
        Create 3 sample assets with realistic scenarios:
        1. Critical pipeline with imminent failure
        2. Pump station with accelerating degradation
        3. Park irrigation in good condition
        """
        logger.info("=" * 70)
        logger.info("CREATING TEST ASSETS")
        logger.info("=" * 70)
        
        with self.conn.cursor() as cur:
            # Create temporary table for test assets
            cur.execute("""
                CREATE TABLE IF NOT EXISTS test_assets_integration (
                    asset_id UUID PRIMARY KEY,
                    asset_name TEXT,
                    asset_type TEXT,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Asset 1: Critical Pipeline - Imminent Failure
            asset1_id = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO test_assets_integration (asset_id, asset_name, asset_type, description)
                VALUES (%s, %s, %s, %s)
            """, (
                asset1_id,
                'Benghazi Main Water Pipeline - Section 7',
                'PIPELINE',
                'Critical water transmission pipeline serving 150,000 people. Advanced external corrosion detected.'
            ))
            
            # Asset 2: Pump Station - Accelerating Degradation
            asset2_id = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO test_assets_integration (asset_id, asset_name, asset_type, description)
                VALUES (%s, %s, %s, %s)
            """, (
                asset2_id,
                'Coastal Wastewater Pump Station A12',
                'PUMP_STATION',
                'Coastal wastewater pump with increasing corrosion rate due to marine environment.'
            ))
            
            # Asset 3: Park Irrigation - Good Condition
            asset3_id = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO test_assets_integration (asset_id, asset_name, asset_type, description)
                VALUES (%s, %s, %s, %s)
            """, (
                asset3_id,
                'Community Park Irrigation System',
                'IRRIGATION',
                'Low-criticality irrigation system in good condition with slow degradation.'
            ))
            
            self.conn.commit()
            
            self.test_assets = [
                {'id': asset1_id, 'name': 'Benghazi Main Water Pipeline - Section 7'},
                {'id': asset2_id, 'name': 'Coastal Wastewater Pump Station A12'},
                {'id': asset3_id, 'name': 'Community Park Irrigation System'}
            ]
            
            logger.info(f"✓ Created 3 test assets")
            for asset in self.test_assets:
                logger.info(f"  - {asset['name']}: {asset['id']}")
        
        logger.info("")
    
    def insert_criticality_profiles(self):
        """Insert criticality profiles for test assets"""
        logger.info("=" * 70)
        logger.info("INSERTING CRITICALITY PROFILES")
        logger.info("=" * 70)
        
        with self.conn.cursor() as cur:
            # Get River Authority weighting profile
            cur.execute("""
                SELECT profile_id FROM criticality_weighting_profiles
                WHERE profile_name = 'RIVER_AUTHORITY_DEFAULT'
                LIMIT 1
            """)
            weighting_profile_id = cur.fetchone()[0]
            
            # Asset 1: Critical Pipeline (High criticality)
            cur.execute("""
                INSERT INTO asset_criticality_profiles (
                    asset_id, weighting_profile_id,
                    operational_importance, service_population_impact,
                    financial_impact_level, redundancy_level,
                    safety_environmental_risk, strategic_importance,
                    justification_operational, justification_service_population,
                    justification_financial, justification_redundancy,
                    justification_safety_environmental, justification_strategic,
                    criticality_score, criticality_classification,
                    confidence_level, is_current
                ) VALUES (
                    %s, %s, 5, 5, 4, 1, 5, 4,
                    'Main transmission line, single point of failure for entire zone',
                    'Directly serves 150,000 residents, no alternative supply during outage',
                    'Repair cost ~$800k, economic losses ~$2M if prolonged outage',
                    'No redundancy, failure causes immediate service interruption',
                    'Pipeline rupture risk, potential flooding, contamination of soil',
                    'Strategic infrastructure for city water supply security',
                    94.0, 'CRITICAL', 'A', TRUE
                )
            """, (self.test_assets[0]['id'], weighting_profile_id))
            
            logger.info(f"✓ Asset 1 - Criticality: 94.0 (CRITICAL)")
            logger.info(f"    Operational:5, Service:5, Financial:4, Redundancy:1, Safety:5, Strategic:4")
            
            # Asset 2: Pump Station (Moderate-High criticality)
            cur.execute("""
                INSERT INTO asset_criticality_profiles (
                    asset_id, weighting_profile_id,
                    operational_importance, service_population_impact,
                    financial_impact_level, redundancy_level,
                    safety_environmental_risk, strategic_importance,
                    justification_operational, justification_service_population,
                    justification_financial, justification_redundancy,
                    justification_safety_environmental, justification_strategic,
                    criticality_score, criticality_classification,
                    confidence_level, is_current
                ) VALUES (
                    %s, %s, 4, 3, 3, 2, 4, 2,
                    'Critical for wastewater treatment, but short-term bypass available',
                    'Serves ~40,000 population equivalent, backup capacity limited',
                    'Replacement cost ~$250k, moderate economic impact',
                    'Limited redundancy, backup pump can handle 60% capacity',
                    'Environmental risk if failure leads to untreated discharge',
                    'Important but not strategic, standard wastewater infrastructure',
                    74.0, 'HIGH', 'B', TRUE
                )
            """, (self.test_assets[1]['id'], weighting_profile_id))
            
            logger.info(f"✓ Asset 2 - Criticality: 74.0 (HIGH)")
            logger.info(f"    Operational:4, Service:3, Financial:3, Redundancy:2, Safety:4, Strategic:2")
            
            # Asset 3: Park Irrigation (Low criticality)
            cur.execute("""
                INSERT INTO asset_criticality_profiles (
                    asset_id, weighting_profile_id,
                    operational_importance, service_population_impact,
                    financial_impact_level, redundancy_level,
                    safety_environmental_risk, strategic_importance,
                    justification_operational, justification_service_population,
                    justification_financial, justification_redundancy,
                    justification_safety_environmental, justification_strategic,
                    criticality_score, criticality_classification,
                    confidence_level, is_current
                ) VALUES (
                    %s, %s, 2, 1, 1, 4, 1, 1,
                    'Non-essential service, aesthetic purpose only, can be offline',
                    'No direct population impact, community park amenity only',
                    'Minimal financial impact, ~$5k repair cost',
                    'High redundancy, manual watering alternative always available',
                    'No safety or environmental risk from failure',
                    'Not strategic, purely aesthetic and recreational value',
                    26.0, 'LOW', 'B', TRUE
                )
            """, (self.test_assets[2]['id'], weighting_profile_id))
            
            logger.info(f"✓ Asset 3 - Criticality: 26.0 (LOW)")
            logger.info(f"    Operational:2, Service:1, Financial:1, Redundancy:4, Safety:1, Strategic:1")
            
            self.conn.commit()
        
        logger.info("")
    
    def insert_degradation_observations(self):
        """Insert degradation observations for test assets"""
        logger.info("=" * 70)
        logger.info("INSERTING DEGRADATION OBSERVATIONS")
        logger.info("=" * 70)
        
        base_date = datetime.now() - timedelta(days=720)  # 2 years ago
        
        with self.conn.cursor() as cur:
            # Asset 1: Critical Pipeline - External Corrosion (IMMINENT FAILURE)
            # Wall thickness decreasing from 6.2mm to 4.6mm over 2 years
            # Failure threshold: 4.75mm (ASME B31.3)
            logger.info("Asset 1 - External Corrosion Observations:")
            
            observations_a1 = [
                (0, 6.20, 'A'),    # 2 years ago
                (90, 6.05, 'A'),   # 21 months ago
                (180, 5.88, 'B'),  # 18 months ago
                (270, 5.70, 'A'),  # 15 months ago
                (360, 5.48, 'B'),  # 12 months ago
                (450, 5.20, 'A'),  # 9 months ago
                (540, 4.95, 'B'),  # 6 months ago
                (630, 4.72, 'A'),  # 3 months ago - BELOW THRESHOLD
                (720, 4.60, 'A'),  # Today - CRITICAL
            ]
            
            for days_offset, thickness, confidence in observations_a1:
                obs_date = base_date + timedelta(days=days_offset)
                cur.execute("""
                    INSERT INTO asset_degradation_observations (
                        asset_id, degradation_type_code,
                        measurement_value, measurement_unit, measurement_timestamp,
                        confidence_level, data_quality_score,
                        inspector_name, inspection_company
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    self.test_assets[0]['id'],
                    'EXTERNAL_CORROSION',
                    thickness,
                    'mm',
                    obs_date,
                    confidence,
                    0.95,
                    'Ahmed Hassan',
                    'NDT Solutions Libya'
                ))
                logger.info(f"  {obs_date.strftime('%Y-%m-%d')}: {thickness} mm (Confidence: {confidence})")
            
            # Asset 2: Pump Station - External Corrosion (ACCELERATING)
            # Wall thickness decreasing with acceleration
            logger.info("\nAsset 2 - External Corrosion Observations (ACCELERATING):")
            
            observations_a2 = [
                (0, 5.80, 'B'),    # Early period: slow degradation
                (120, 5.65, 'B'),
                (240, 5.48, 'A'),
                (360, 5.30, 'B'),  # Mid point
                (480, 5.05, 'A'),  # Late period: accelerating (rate ~2x)
                (600, 4.70, 'A'),
                (720, 4.35, 'B'),  # Today
            ]
            
            for days_offset, thickness, confidence in observations_a2:
                obs_date = base_date + timedelta(days=days_offset)
                cur.execute("""
                    INSERT INTO asset_degradation_observations (
                        asset_id, degradation_type_code,
                        measurement_value, measurement_unit, measurement_timestamp,
                        confidence_level, data_quality_score,
                        inspector_name, inspection_company
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    self.test_assets[1]['id'],
                    'EXTERNAL_CORROSION',
                    thickness,
                    'mm',
                    obs_date,
                    confidence,
                    0.88,
                    'Fatima Al-Mansouri',
                    'Corrosion Control Services'
                ))
                logger.info(f"  {obs_date.strftime('%Y-%m-%d')}: {thickness} mm (Confidence: {confidence})")
            
            # Asset 3: Park Irrigation - External Corrosion (GOOD CONDITION)
            # Wall thickness decreasing slowly
            logger.info("\nAsset 3 - External Corrosion Observations (GOOD CONDITION):")
            
            observations_a3 = [
                (0, 4.95, 'C'),
                (180, 4.90, 'C'),
                (360, 4.85, 'C'),
                (540, 4.80, 'B'),
                (720, 4.75, 'C'),
            ]
            
            for days_offset, thickness, confidence in observations_a3:
                obs_date = base_date + timedelta(days=days_offset)
                cur.execute("""
                    INSERT INTO asset_degradation_observations (
                        asset_id, degradation_type_code,
                        measurement_value, measurement_unit, measurement_timestamp,
                        confidence_level, data_quality_score,
                        inspector_name, inspection_company
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    self.test_assets[2]['id'],
                    'EXTERNAL_CORROSION',
                    thickness,
                    'mm',
                    obs_date,
                    confidence,
                    0.70,
                    'Maintenance Staff',
                    'Municipality Works Dept'
                ))
                logger.info(f"  {obs_date.strftime('%Y-%m-%d')}: {thickness} mm (Confidence: {confidence})")
            
            self.conn.commit()
        
        logger.info("")
    
    def run_degradation_analysis(self):
        """Run degradation analysis engine for all assets"""
        logger.info("=" * 70)
        logger.info("RUNNING DEGRADATION ANALYSIS ENGINE")
        logger.info("=" * 70)
        
        for asset in self.test_assets:
            logger.info(f"\nAnalyzing: {asset['name']}")
            
            analysis_id = compute_degradation_for_asset(
                asset_id=asset['id'],
                degradation_type_code='EXTERNAL_CORROSION',
                db_conn=self.conn
            )
            
            if analysis_id:
                # Fetch results
                with self.conn.cursor() as cur:
                    cur.execute("""
                        SELECT degradation_rate, r_squared, is_accelerating,
                               acceleration_magnitude, rle_min_years, rle_max_years,
                               rle_status, data_completeness_score
                        FROM asset_degradation_analysis_results
                        WHERE analysis_id = %s
                    """, (analysis_id,))
                    
                    result = cur.fetchone()
                    if result:
                        rate, r2, accel, accel_mag, rle_min, rle_max, status, completeness = result
                        logger.info(f"  ✓ Analysis ID: {analysis_id}")
                        logger.info(f"    Rate: {rate:.4f} mm/year (R²={r2:.3f})")
                        logger.info(f"    Accelerating: {accel}" + (f" ({accel_mag:.2f}×)" if accel else ""))
                        logger.info(f"    RLE: [{rle_min:.2f}, {rle_max:.2f}] years")
                        logger.info(f"    Status: {status}")
                        logger.info(f"    Data Quality: {completeness:.2f}")
        
        logger.info("")
    
    def run_risk_calculation(self):
        """Run risk calculation engine for all assets"""
        logger.info("=" * 70)
        logger.info("RUNNING RISK CALCULATION ENGINE")
        logger.info("=" * 70)
        
        for asset in self.test_assets:
            logger.info(f"\nCalculating risk: {asset['name']}")
            
            assessment_ids = calculate_risk_for_asset(
                asset_id=asset['id'],
                db_conn=self.conn,
                trigger_source='INTEGRATION_TEST'
            )
            
            if assessment_ids:
                # Fetch results for all horizons
                with self.conn.cursor() as cur:
                    cur.execute("""
                        SELECT time_horizon_years, risk_score, risk_classification,
                               probability_of_failure, criticality_score
                        FROM asset_risk_assessment
                        WHERE asset_id = %s AND is_current = TRUE
                        ORDER BY time_horizon_years ASC
                    """, (asset['id'],))
                    
                    results = cur.fetchall()
                    for row in results:
                        horizon, score, classification, pof, crit = row
                        logger.info(f"  {horizon}yr: Risk={score:.1f} ({classification}), PoF={pof:.2%}, Crit={crit:.1f}")
        
        logger.info("")
    
    def validate_results(self):
        """Validate that results match expectations"""
        logger.info("=" * 70)
        logger.info("VALIDATION: EXPECTED VS ACTUAL")
        logger.info("=" * 70)
        
        with self.conn.cursor() as cur:
            # Asset 1: Should be CRITICAL/EXTREME
            cur.execute("""
                SELECT risk_classification, risk_score, rle_status
                FROM asset_risk_assessment ara
                JOIN asset_degradation_analysis_results adar 
                    ON ara.asset_id = adar.asset_id
                WHERE ara.asset_id = %s 
                  AND ara.time_horizon_years = 1 
                  AND ara.is_current = TRUE
                  AND adar.is_current = TRUE
            """, (self.test_assets[0]['id'],))
            
            result = cur.fetchone()
            if result:
                risk_class, risk_score, rle_status = result
                expected = "EXTREME"
                status = "✓ PASS" if risk_class == expected else "✗ FAIL"
                logger.info(f"{status} Asset 1: Risk={risk_class} (expected {expected}), Score={risk_score:.1f}, RLE={rle_status}")
            
            # Asset 2: Should be HIGH/MODERATE
            cur.execute("""
                SELECT risk_classification, risk_score, is_accelerating
                FROM asset_risk_assessment ara
                JOIN asset_degradation_analysis_results adar 
                    ON ara.asset_id = adar.asset_id
                WHERE ara.asset_id = %s 
                  AND ara.time_horizon_years = 1 
                  AND ara.is_current = TRUE
                  AND adar.is_current = TRUE
            """, (self.test_assets[1]['id'],))
            
            result = cur.fetchone()
            if result:
                risk_class, risk_score, is_accel = result
                expected_class = "HIGH or MODERATE"
                expected_accel = True
                status_class = "✓ PASS" if risk_class in ["HIGH", "MODERATE"] else "✗ FAIL"
                status_accel = "✓ PASS" if is_accel else "✗ FAIL"
                logger.info(f"{status_class} Asset 2: Risk={risk_class} (expected {expected_class}), Score={risk_score:.1f}")
                logger.info(f"{status_accel} Asset 2: Accelerating={is_accel} (expected {expected_accel})")
            
            # Asset 3: Should be LOW
            cur.execute("""
                SELECT risk_classification, risk_score, rle_status
                FROM asset_risk_assessment ara
                JOIN asset_degradation_analysis_results adar 
                    ON ara.asset_id = adar.asset_id
                WHERE ara.asset_id = %s 
                  AND ara.time_horizon_years = 1 
                  AND ara.is_current = TRUE
                  AND adar.is_current = TRUE
            """, (self.test_assets[2]['id'],))
            
            result = cur.fetchone()
            if result:
                risk_class, risk_score, rle_status = result
                expected = "LOW"
                status = "✓ PASS" if risk_class == expected else "✗ FAIL"
                logger.info(f"{status} Asset 3: Risk={risk_class} (expected {expected}), Score={risk_score:.1f}, RLE={rle_status}")
        
        logger.info("")
    
    def run_test(self):
        """Execute complete integration test"""
        logger.info("=" * 70)
        logger.info("INTEGRATION TEST: RISK MANAGEMENT SYSTEM")
        logger.info("=" * 70)
        logger.info("")
        
        try:
            self.connect()
            self.cleanup_test_data()
            self.create_test_assets()
            self.insert_criticality_profiles()
            self.insert_degradation_observations()
            self.run_degradation_analysis()
            self.run_risk_calculation()
            self.validate_results()
            
            logger.info("=" * 70)
            logger.info("INTEGRATION TEST COMPLETED SUCCESSFULLY")
            logger.info("=" * 70)
            
        except Exception as e:
            logger.error(f"Integration test failed: {e}", exc_info=True)
        
        finally:
            if self.conn:
                self.conn.close()
                logger.info("Database connection closed")


if __name__ == "__main__":
    # Database configuration
    db_config = {
    'host': os.getenv('ASSET_DB_HOST', '127.0.0.1'),
    'database': 'digital_employees',
    'user': os.getenv('ASSET_DB_USER'),
    'password': os.getenv('ASSET_DB_PASS'),
    'port': int(os.getenv('ASSET_DB_PORT', 5433))
}
    
    # Run integration test
    test = IntegrationTest(db_config)
    test.run_test()
