"""
============================================================================
Risk Calculation Engine (Phase D2-B2 Implementation)
============================================================================
Description: Computational engine for probability of failure (PoF) and
             risk score calculation using exponential failure model
Date: March 3, 2026
Phase: I1 (Implementation & System Wiring)
Updated: March 3, 2026 - Added project risk summary integration
============================================================================
"""

import math
import os
from datetime import datetime
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
import psycopg2
from psycopg2.extras import Json, DictCursor
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class CriticalityProfile:
    """Asset criticality profile"""
    profile_id: str
    asset_id: str
    criticality_score: float
    criticality_classification: str
    confidence_level: str


@dataclass
class DegradationAnalysis:
    """Degradation analysis results"""
    analysis_id: str
    degradation_type_code: str
    rle_min_years: Optional[float]
    rle_max_years: Optional[float]
    rle_status: str
    is_accelerating: bool
    acceleration_magnitude: Optional[float]
    data_completeness_score: float
    confidence_level: str
    degradation_rate: Optional[float]


@dataclass
class RiskCalculationConfig:
    """Risk calculation configuration parameters"""
    pof_method: str = 'EXPONENTIAL'
    rle_cap_years: float = 20.0
    pof_min_threshold: float = 0.010
    pof_max_threshold: float = 0.980
    confidence_a_b_method: str = 'MEDIAN'
    confidence_c_weight_min: float = 0.60
    confidence_c_weight_max: float = 0.40
    confidence_d_e_method: str = 'USE_MIN'
    data_quality_threshold: float = 0.70
    data_quality_penalty_factor: float = 0.50
    acceleration_threshold: float = 1.50
    acceleration_method: str = 'SQRT_REDUCTION'
    risk_extreme_threshold: float = 70.0
    risk_high_threshold: float = 45.0
    risk_moderate_threshold: float = 20.0
    enable_criticality_pof_rules: bool = True
    criticality_extreme_threshold: float = 80.0
    pof_extreme_threshold: float = 0.50


@dataclass
class RiskAssessmentResult:
    """Complete risk assessment result"""
    asset_id: str
    time_horizon_years: int
    risk_score: float
    risk_classification: str
    criticality_score: float
    criticality_classification: str
    probability_of_failure: float
    pof_min: float
    pof_max: float
    risk_score_min: float
    risk_score_max: float
    degradation_info: Dict
    calculation_notes: str


class RiskEngine:
    """
    Core risk calculation engine implementing D2-B2 algorithms.
    Probability of Failure (PoF) = 1 - exp(-λ × t) where λ = 1/RLE
    Risk Score = Criticality × PoF (0-100 scale)
    """
    
    def __init__(self, db_connection, config: Optional[RiskCalculationConfig] = None):
        self.conn = db_connection
        self.config = config or self.load_config()
    
    def load_config(self) -> RiskCalculationConfig:
        """Load configuration from database or use defaults"""
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute("""
                SELECT * FROM asset_intelligence.risk_calculation_config
                WHERE config_name = 'DEFAULT_V1' AND active = TRUE
                LIMIT 1
            """)
            row = cur.fetchone()
            
            if row:
                return RiskCalculationConfig(**{k: v for k, v in dict(row).items() if k in RiskCalculationConfig.__annotations__})
            else:
                return RiskCalculationConfig()
    
    def calculate_probability_of_failure(
        self,
        rle_min_years: Optional[float],
        rle_max_years: Optional[float],
        rle_status: str,
        time_horizon_years: int,
        is_accelerating: bool = False,
        acceleration_magnitude: Optional[float] = None,
        confidence_level: str = 'B',
        data_completeness_score: float = 1.0
    ) -> Tuple[float, float, float, str]:
        """
        Calculate Probability of Failure using exponential failure model.
        Returns: (pof_median, pof_min, pof_max, calculation_method)
        """
        notes = []
        
        # Edge case 1: Already failed
        if rle_status == 'ALREADY_FAILED':
            return (0.95, 0.90, 0.98, 'ALREADY_FAILED')
        
        # Edge case 2: Insufficient data
        if rle_min_years is None or rle_max_years is None:
            return (0.50, 0.30, 0.70, 'INSUFFICIENT_DATA_DEFAULT')
        
        # Convert Decimal to float for arithmetic operations
        rle_min_years = float(rle_min_years)
        rle_max_years = float(rle_max_years)
        acceleration_magnitude = float(acceleration_magnitude) if acceleration_magnitude is not None else None
        
        # Edge case 3: Very long RLE (cap at max)
        rle_min_capped = min(rle_min_years, self.config.rle_cap_years)
        rle_max_capped = min(rle_max_years, self.config.rle_cap_years)
        
        if rle_min_years > self.config.rle_cap_years:
            notes.append(f'RLE capped at {self.config.rle_cap_years} years')
        
        # Edge case 4: Imminent failure (<1 year)
        if rle_min_capped < 1.0:
            return (0.90, 0.85, 0.95, 'IMMINENT_FAILURE')
        
        # Apply acceleration adjustment
        if is_accelerating and acceleration_magnitude and acceleration_magnitude > self.config.acceleration_threshold:
            if self.config.acceleration_method == 'SQRT_REDUCTION':
                rle_min_adjusted = rle_min_capped / acceleration_magnitude
                rle_max_adjusted = rle_max_capped / math.sqrt(acceleration_magnitude)
            else:
                rle_min_adjusted = rle_min_capped / acceleration_magnitude
                rle_max_adjusted = rle_max_capped / acceleration_magnitude
            notes.append(f'Acceleration adjusted: {acceleration_magnitude:.2f}×')
        else:
            rle_min_adjusted = rle_min_capped
            rle_max_adjusted = rle_max_capped
        
        # Determine RLE to use based on confidence level
        if confidence_level in ['A', 'B']:
            # High confidence: use median
            rle_median = (rle_min_adjusted + rle_max_adjusted) / 2.0
        elif confidence_level == 'C':
            # Moderate confidence: weighted toward min
            rle_median = (
                self.config.confidence_c_weight_min * rle_min_adjusted +
                self.config.confidence_c_weight_max * rle_max_adjusted
            )
        else:  # D or E
            # Low confidence: use min (conservative)
            rle_median = rle_min_adjusted
            notes.append('Low confidence: Using minimum RLE')
        
        # Calculate lambda (failure rate)
        lambda_median = 1.0 / rle_median if rle_median > 0 else 0.0
        lambda_min = 1.0 / rle_max_adjusted if rle_max_adjusted > 0 else 0.0
        lambda_max = 1.0 / rle_min_adjusted if rle_min_adjusted > 0 else 0.0
        
        # Exponential failure model: PoF(t) = 1 - exp(-λ × t)
        pof_median = 1.0 - math.exp(-lambda_median * time_horizon_years)
        pof_min = 1.0 - math.exp(-lambda_min * time_horizon_years)
        pof_max = 1.0 - math.exp(-lambda_max * time_horizon_years)
        
        # Apply data quality penalty
        if data_completeness_score < self.config.data_quality_threshold:
            penalty = 1.0 + (self.config.data_quality_threshold - data_completeness_score) * self.config.data_quality_penalty_factor
            pof_median = min(pof_median * penalty, self.config.pof_max_threshold)
            pof_max = min(pof_max * penalty, self.config.pof_max_threshold)
            notes.append(f'Data quality penalty applied: {penalty:.2f}×')
        
        # Apply min/max thresholds
        pof_median = max(self.config.pof_min_threshold, min(pof_median, self.config.pof_max_threshold))
        pof_min = max(self.config.pof_min_threshold, min(pof_min, self.config.pof_max_threshold))
        pof_max = max(self.config.pof_min_threshold, min(pof_max, self.config.pof_max_threshold))
        
        return (pof_median, pof_min, pof_max, 'EXPONENTIAL_MODEL')
    
    def classify_risk(
        self,
        risk_score: float,
        criticality_score: float,
        probability_of_failure: float
    ) -> str:
        """
        Classify risk level based on score and special rules.
        """
        # Special rule 1: Very high PoF + High criticality → Always EXTREME
        if (self.config.enable_criticality_pof_rules and
            probability_of_failure > 0.90 and criticality_score >= 60.0):
            return 'EXTREME'
        
        # Special rule 2: Very high criticality + Moderate/High PoF → Always EXTREME
        if (self.config.enable_criticality_pof_rules and
            criticality_score >= self.config.criticality_extreme_threshold and
            probability_of_failure >= self.config.pof_extreme_threshold):
            return 'EXTREME'
        
        # Standard thresholds
        if risk_score >= self.config.risk_extreme_threshold:
            return 'EXTREME'
        elif risk_score >= self.config.risk_high_threshold:
            return 'HIGH'
        elif risk_score >= self.config.risk_moderate_threshold:
            return 'MODERATE'
        else:
            return 'LOW'
    
    def compute_risk_for_asset(
        self,
        asset_id: str,
        time_horizon_years: int
    ) -> Optional[RiskAssessmentResult]:
        """
        Compute risk for a single asset at a specific time horizon.
        """
        # Fetch criticality profile
        criticality = self.fetch_current_criticality(asset_id)
        if not criticality:
            logger.warning(f"No criticality profile found for asset {asset_id}")
            return None
        
        # Fetch degradation analysis
        degradation = self.fetch_current_degradation(asset_id)
        if not degradation:
            logger.warning(f"No degradation analysis found for asset {asset_id}")
            return None
        
        # Calculate PoF
        pof_median, pof_min, pof_max, pof_method = self.calculate_probability_of_failure(
            rle_min_years=degradation.rle_min_years,
            rle_max_years=degradation.rle_max_years,
            rle_status=degradation.rle_status,
            time_horizon_years=time_horizon_years,
            is_accelerating=degradation.is_accelerating,
            acceleration_magnitude=degradation.acceleration_magnitude,
            confidence_level=degradation.confidence_level,
            data_completeness_score=degradation.data_completeness_score
        )
        
        # Calculate Risk Score = Criticality × PoF
        risk_score = criticality.criticality_score * pof_median
        risk_score_min = criticality.criticality_score * pof_min
        risk_score_max = criticality.criticality_score * pof_max
        
        # Classify risk
        risk_classification = self.classify_risk(
            risk_score,
            criticality.criticality_score,
            pof_median
        )
        
        # Build calculation notes
        notes = f"PoF Method: {pof_method}, RLE: [{degradation.rle_min_years}, {degradation.rle_max_years}] years"
        if degradation.is_accelerating:
            notes += f", Accelerating: {degradation.acceleration_magnitude:.2f}×"
        
        # Build degradation info
        degradation_info = {
            'degradation_type_code': degradation.degradation_type_code,
            'rle_min_years': degradation.rle_min_years,
            'rle_max_years': degradation.rle_max_years,
            'rle_status': degradation.rle_status,
            'is_accelerating': degradation.is_accelerating,
            'acceleration_magnitude': degradation.acceleration_magnitude,
            'degradation_rate': degradation.degradation_rate
        }
        
        return RiskAssessmentResult(
            asset_id=asset_id,
            time_horizon_years=time_horizon_years,
            risk_score=risk_score,
            risk_classification=risk_classification,
            criticality_score=criticality.criticality_score,
            criticality_classification=criticality.criticality_classification,
            probability_of_failure=pof_median,
            pof_min=pof_min,
            pof_max=pof_max,
            risk_score_min=risk_score_min,
            risk_score_max=risk_score_max,
            degradation_info=degradation_info,
            calculation_notes=notes
        )
    
    def compute_multi_horizon_risk(self, asset_id: str) -> List[RiskAssessmentResult]:
        """
        Compute risk for all three time horizons (1, 3, 5 years).
        """
        horizons = [1, 3, 5]
        results = []
        
        for horizon in horizons:
            result = self.compute_risk_for_asset(asset_id, horizon)
            if result:
                results.append(result)
        
        return results
    
    def fetch_current_criticality(self, asset_id: str) -> Optional[CriticalityProfile]:
        """Fetch current criticality profile"""
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute("""
                SELECT profile_id, asset_id, criticality_score, 
                       criticality_classification, confidence_level
                FROM asset_intelligence.asset_criticality_profiles
                WHERE asset_id = %s AND is_current = TRUE
            """, (asset_id,))
            
            row = cur.fetchone()
            if row:
                data = dict(row)
                # Convert Decimal to float for arithmetic operations
                data['criticality_score'] = float(data['criticality_score'])
                return CriticalityProfile(**data)
            return None
    
    def fetch_current_degradation(self, asset_id: str) -> Optional[DegradationAnalysis]:
        """Fetch current degradation analysis (primary type only)"""
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute("""
                SELECT analysis_id, degradation_type_code,
                       rle_min_years, rle_max_years, rle_status,
                       is_accelerating, acceleration_magnitude,
                       data_completeness_score, confidence_level, degradation_rate
                FROM asset_intelligence.asset_degradation_analysis_results
                WHERE asset_id = %s AND is_current = TRUE
                ORDER BY analysis_timestamp DESC
                LIMIT 1
            """, (asset_id,))
            
            row = cur.fetchone()
            if row:
                data = dict(row)
                # Convert Decimal to float for arithmetic operations
                for key in ['rle_min_years', 'rle_max_years', 'acceleration_magnitude', 'data_completeness_score', 'degradation_rate']:
                    if data.get(key) is not None:
                        data[key] = float(data[key])
                return DegradationAnalysis(**data)
            return None
    
    def save_risk_assessment(self, result: RiskAssessmentResult, trigger_source: str = 'MANUAL') -> str:
        """Save risk assessment to database"""
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO asset_intelligence.asset_risk_assessment (
                    asset_id, time_horizon_years,
                    risk_score, risk_classification,
                    criticality_score, criticality_classification,
                    probability_of_failure, pof_min, pof_max,
                    risk_score_min, risk_score_max,
                    degradation_type_code, rle_min_years, rle_max_years, rle_status,
                    degradation_rate, is_accelerating, acceleration_magnitude,
                    confidence_level, data_completeness_score,
                    calculation_method, calculation_notes,
                    pof_calculation_method,
                    is_current, calculated_by, calculation_trigger
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s
                )
                RETURNING assessment_id
            """, (
                result.asset_id,
                result.time_horizon_years,
                result.risk_score,
                result.risk_classification,
                result.criticality_score,
                result.criticality_classification,
                result.probability_of_failure,
                result.pof_min,
                result.pof_max,
                result.risk_score_min,
                result.risk_score_max,
                result.degradation_info['degradation_type_code'],
                result.degradation_info['rle_min_years'],
                result.degradation_info['rle_max_years'],
                result.degradation_info['rle_status'],
                result.degradation_info.get('degradation_rate'),
                result.degradation_info['is_accelerating'],
                result.degradation_info.get('acceleration_magnitude'),
                'B',  # Default confidence
                1.0,  # Placeholder data completeness
                'EXPONENTIAL_POF',
                result.calculation_notes,
                'EXPONENTIAL',
                True,
                'risk_engine',
                trigger_source
            ))
            
            assessment_id = cur.fetchone()[0]
            self.conn.commit()
            return assessment_id


# ============================================================================
# Main execution function
# ============================================================================
def calculate_risk_for_asset(asset_id: str, db_conn, trigger_source: str = 'MANUAL'):
    """
    Main entry point for risk calculation.
    Called by trigger system or scheduled jobs.
    Calculates risk for all three time horizons.
    """
    engine = RiskEngine(db_conn)
    results = engine.compute_multi_horizon_risk(asset_id)
    
    if results:
        assessment_ids = []
        for result in results:
            assessment_id = engine.save_risk_assessment(result, trigger_source)
            assessment_ids.append(assessment_id)
            logger.info(
                f"Risk assessment {assessment_id}: "
                f"{result.time_horizon_years}yr = {result.risk_score:.1f} ({result.risk_classification})"
            )
        
        logger.info(f"✓ Risk assessment completed for asset {asset_id}: {len(results)} horizons")
        
        # Update linked project risk summaries (NEW - project integration)
        try:
            update_project_risk_summaries_for_asset(asset_id)
        except Exception as e:
            logger.warning(f"Failed to update project risk summaries for asset {asset_id}: {e}")
        
        return assessment_ids
    else:
        logger.warning(f"✗ Risk assessment failed for asset {asset_id}")
        return []


# ============================================================================
# Project Risk Summary Integration
# ============================================================================
def update_project_risk_summaries_for_asset(asset_id: str):
    """
    Update project risk summaries for all projects linked to this asset.
    Called after asset risk calculation completes.
    
    Aggregates risk metrics from all assets in each linked project and
    updates the project_risk_summary table on the main database.
    """
    # Connect to main database (unified_projects tables)
    main_db_config = {
        'host': 'localhost',
        'port': 5432,
        'database': 'digital_employees',
        'user': 'admin',
        'password': os.getenv('DATABASE_PASSWORD', 'secure_password')
    }
    
    # Connect to asset intelligence database (risk data)
    asset_db_config = {
        'host': '127.0.0.1',
        'port': 5433,
        'database': 'digital_employees',
        'user': 'asset_service',
        'password': os.getenv('ASSET_DB_PASS', 'AssetIntel2026!SecurePass#AI')
    }
    
    try:
        main_conn = psycopg2.connect(**main_db_config)
        asset_conn = psycopg2.connect(**asset_db_config)
        
        with main_conn.cursor(cursor_factory=DictCursor) as main_cur:
            # Find all projects linked to this asset
            main_cur.execute("""
                SELECT DISTINCT project_id 
                FROM project_assets 
                WHERE asset_id = %s
            """, (asset_id,))
            
            linked_projects = [row['project_id'] for row in main_cur.fetchall()]
            
            if not linked_projects:
                logger.info(f"Asset {asset_id} not linked to any projects - skipping project risk update")
                return
            
            logger.info(f"Updating risk summaries for {len(linked_projects)} projects linked to asset {asset_id}")
            
            # For each linked project, aggregate risk from all its assets
            for project_id in linked_projects:
                # Get all assets linked to this project
                main_cur.execute("""
                    SELECT asset_id, relationship_type 
                    FROM project_assets 
                    WHERE project_id = %s
                """, (project_id,))
                
                project_assets = main_cur.fetchall()
                asset_ids = [str(row['asset_id']) for row in project_assets]
                
                if not asset_ids:
                    continue
                
                # Query risk data from asset intelligence database
                with asset_conn.cursor(cursor_factory=DictCursor) as asset_cur:
                    # Get current risk assessments for all project assets (1-year horizon)
                    placeholders = ','.join(['%s'] * len(asset_ids))
                    asset_cur.execute(f"""
                        SELECT 
                            asset_id,
                            risk_score,
                            risk_classification,
                            criticality_score,
                            probability_of_failure,
                            degradation_rate,
                            is_accelerating
                        FROM asset_intelligence.asset_risk_assessment
                        WHERE asset_id IN ({placeholders})
                          AND is_current = TRUE
                          AND time_horizon_years = 1
                    """, asset_ids)
                    
                    risk_data = asset_cur.fetchall()
                
                if not risk_data:
                    logger.warning(f"No risk data found for project {project_id} assets")
                    continue
                
                # Calculate aggregated metrics
                risk_scores = [float(row['risk_score']) for row in risk_data]
                aggregated_risk_score = sum(risk_scores) / len(risk_scores) if risk_scores else 0.0
                
                # Count assets by risk classification
                critical_count = sum(1 for row in risk_data if row['risk_classification'] == 'CRITICAL')
                high_count = sum(1 for row in risk_data if row['risk_classification'] == 'HIGH')
                medium_count = sum(1 for row in risk_data if row['risk_classification'] == 'MEDIUM')
                low_count = sum(1 for row in risk_data if row['risk_classification'] == 'LOW')
                
                # Determine highest risk classification
                if critical_count > 0:
                    highest_risk = 'critical'
                elif high_count > 0:
                    highest_risk = 'high'
                elif medium_count > 0:
                    highest_risk = 'medium'
                elif low_count > 0:
                    highest_risk = 'low'
                else:
                    highest_risk = 'unknown'
                
                # Get accelerating degradation count
                accelerating_count = sum(1 for row in risk_data if row.get('is_accelerating'))
                
                # Update project_risk_summary table
                main_cur.execute("""
                    INSERT INTO project_risk_summary (
                        project_id,
                        aggregated_risk_score,
                        critical_assets_count,
                        high_risk_assets_count,
                        medium_risk_assets_count,
                        low_risk_assets_count,
                        highest_risk_classification,
                        last_calculated_at,
                        calculation_method
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, NOW(), 'weighted_average'
                    )
                    ON CONFLICT (project_id) 
                    DO UPDATE SET
                        aggregated_risk_score = EXCLUDED.aggregated_risk_score,
                        critical_assets_count = EXCLUDED.critical_assets_count,
                        high_risk_assets_count = EXCLUDED.high_risk_assets_count,
                        medium_risk_assets_count = EXCLUDED.medium_risk_assets_count,
                        low_risk_assets_count = EXCLUDED.low_risk_assets_count,
                        highest_risk_classification = EXCLUDED.highest_risk_classification,
                        last_calculated_at = NOW()
                """, (
                    project_id,
                    round(aggregated_risk_score, 2),
                    critical_count,
                    high_count,
                    medium_count,
                    low_count,
                    highest_risk
                ))
                
                logger.info(
                    f"Updated project {project_id} risk summary: "
                    f"score={aggregated_risk_score:.2f}, "
                    f"critical={critical_count}, high={high_count}, "
                    f"classification={highest_risk}"
                )
            
            main_conn.commit()
            logger.info(f"✓ Successfully updated {len(linked_projects)} project risk summaries")
            
    except Exception as e:
        logger.error(f"Error updating project risk summaries: {e}", exc_info=True)
        raise
    finally:
        if 'main_conn' in locals():
            main_conn.close()
        if 'asset_conn' in locals():
            asset_conn.close()
