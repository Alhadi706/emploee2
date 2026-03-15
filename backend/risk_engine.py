"""
============================================================================
Risk Calculation Engine - Fully Async Architecture
============================================================================
Description: Deterministic risk engine with asyncpg for high-performance operations
Date: March 4, 2026
Last Updated: Async migration complete
Schema: Asset Intelligence DB (degradation_analysis, criticality_profiles, asset_risk_assessment)
============================================================================
"""

import math
import os
import asyncio
from datetime import datetime
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
import logging

# Import async connection pool
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Connection pool not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class CriticalityProfile:
    """Asset criticality profile - aligned with actual schema"""
    asset_id: str
    asset_type: Optional[str]
    consequence_of_failure: float
    probability_of_failure: float
    criticality_score: float
    criticality_category: Optional[str]
    last_assessed_at: datetime


@dataclass
class DegradationAnalysis:
    """Degradation analysis results - aligned with actual schema"""
    asset_id: str
    asset_type: Optional[str]
    current_age_years: float
    design_life_years: int
    utilization_factor: float
    remaining_life_estimate_years: float
    degradation_rate: float
    confidence_score: float
    analysis_timestamp: datetime
    updated_at: datetime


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
    degradation_rate: float
    remaining_life_years: float
    current_age_years: float
    confidence: float
    calculation_notes: str


class RiskEngine:
    """
    Schema-aligned risk calculation engine with async operations.
    Probability of Failure (PoF) = 1 - exp(-λ × t) where λ = 1/RLE
    Risk Score = Criticality × PoF (0-100 scale)
    """
    
    def __init__(self):
        """Initialize async risk engine (no connection needed)"""
        pass
        
    def calculate_probability_of_failure(
        self,
        remaining_life_years: float,
        time_horizon_years: int,
        degradation_rate: float,
        confidence_score: float
    ) -> Tuple[float, float, float, str]:
        """
        Calculate PoF using exponential failure model.
        Returns: (pof_median, pof_min, pof_max, method)
        """
        notes = []
        
        # Cap RLE at 20 years max
        rle_capped = min(remaining_life_years, 20.0)
        
        # Handle edge cases
        if rle_capped < 0.1:
            return (0.98, 0.95, 0.99, 'IMMINENT_FAILURE')
        
        if rle_capped < 1.0:
            return (0.90, 0.85, 0.95, 'IMMINENT_FAILURE')
        
        # Calculate lambda (failure rate)
        lambda_rate = 1.0 / rle_capped if rle_capped > 0 else 0.0
        
        # Apply degradation rate adjustment if significant
        if degradation_rate > 0.05:  # > 5% per year
            lambda_rate *= (1.0 + degradation_rate)
            notes.append(f'Degradation rate adjustment: {degradation_rate*100:.1f}%')
        
        # Exponential failure model: PoF(t) = 1 - exp(-λ × t)
        pof_median = 1.0 - math.exp(-lambda_rate * time_horizon_years)
        
        # Calculate uncertainty range based on confidence score
        confidence_factor = confidence_score / 100.0 if confidence_score > 0 else 0.75
        uncertainty = (1.0 - confidence_factor) * pof_median * 0.3  # 30% max uncertainty
        
        pof_min = max(0.01, pof_median - uncertainty)
        pof_max = min(0.98, pof_median + uncertainty)
        
        # Apply confidence-based penalty
        if confidence_score < 70.0:
            penalty = 1.0 + (70.0 - confidence_score) / 200.0  # Max 35% increase
            pof_median = min(pof_median * penalty, 0.98)
            pof_max = min(pof_max * penalty, 0.98)
            notes.append(f'Low confidence penalty: {penalty:.2f}×')
        
        # Apply min/max thresholds
        pof_median = max(0.01, min(pof_median, 0.98))
        pof_min = max(0.01, min(pof_min, 0.98))
        pof_max = max(0.01, min(pof_max, 0.98))
        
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
        if probability_of_failure > 0.90 and criticality_score >= 60.0:
            return 'EXTREME'
        
        # Special rule 2: Very high criticality + High PoF → EXTREME
        if criticality_score >= 80.0 and probability_of_failure >= 0.50:
            return 'EXTREME'
        
        # Standard thresholds
        if risk_score >= 70.0:
            return 'EXTREME'
        elif risk_score >= 45.0:
            return 'HIGH'
        elif risk_score >= 20.0:
            return 'MODERATE'
        else:
            return 'LOW'
    
    async def compute_risk_for_asset(
        self,
        asset_id: str,
        time_horizon_years: int
    ) -> Optional[RiskAssessmentResult]:
        """
        Compute risk for a single asset at a specific time horizon.
        """
        # Fetch criticality profile
        criticality = await self.fetch_criticality(asset_id)
        if not criticality:
            logger.warning(f"No criticality profile found for asset {asset_id}")
            return None
        
        # Fetch degradation analysis
        degradation = await self.fetch_degradation(asset_id)
        if not degradation:
            logger.warning(f"No degradation analysis found for asset {asset_id}")
            return None
        
        # Calculate PoF
        pof_median, pof_min, pof_max, pof_method = self.calculate_probability_of_failure(
            remaining_life_years=degradation.remaining_life_estimate_years,
            time_horizon_years=time_horizon_years,
            degradation_rate=degradation.degradation_rate,
            confidence_score=degradation.confidence_score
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
        notes = f"PoF Method: {pof_method}, RLE: {degradation.remaining_life_estimate_years:.1f} years, "
        notes += f"Age: {degradation.current_age_years:.1f}y, "
        notes += f"Degradation Rate: {degradation.degradation_rate*100:.1f}%/yr"
        
        # Log structured output
        logger.info(
            f"Risk Calculation | Asset: {asset_id[:8]}... | "
            f"Horizon: {time_horizon_years}y | RLE: {degradation.remaining_life_estimate_years:.1f}y | "
            f"Criticality: {criticality.criticality_score:.1f} | PoF: {pof_median:.3f} | "
            f"Risk: {risk_score:.1f} ({risk_classification})"
        )
        
        return RiskAssessmentResult(
            asset_id=asset_id,
            time_horizon_years=time_horizon_years,
            risk_score=risk_score,
            risk_classification=risk_classification,
            criticality_score=criticality.criticality_score,
            criticality_classification=criticality.criticality_category or 'UNKNOWN',
            probability_of_failure=pof_median,
            pof_min=pof_min,
            pof_max=pof_max,
            risk_score_min=risk_score_min,
            risk_score_max=risk_score_max,
            degradation_rate=degradation.degradation_rate,
            remaining_life_years=degradation.remaining_life_estimate_years,
            current_age_years=degradation.current_age_years,
            confidence=degradation.confidence_score / 100.0,
            calculation_notes=notes
        )
    
    async def compute_multi_horizon_risk(self, asset_id: str) -> List[RiskAssessmentResult]:
        """
        Compute risk for all three time horizons (1, 3, 5 years).
        """
        horizons = [1, 3, 5]
        results = []
        
        for horizon in horizons:
            result = await self.compute_risk_for_asset(asset_id, horizon)
            if result:
                results.append(result)
        
        return results
    
    async def fetch_criticality(self, asset_id: str) -> Optional[CriticalityProfile]:
        """Fetch criticality profile from actual schema"""
        row = await db_pool.fetchrow("""
            SELECT 
                asset_id, asset_type, consequence_of_failure,
                probability_of_failure, criticality_score,
                criticality_category, last_assessed_at
            FROM criticality_profiles
            WHERE asset_id = $1
            ORDER BY last_assessed_at DESC
            LIMIT 1
        """, asset_id)
        
        if row:
            data = dict(row)
            # Convert Decimal to float
            for key in ['consequence_of_failure', 'probability_of_failure', 'criticality_score']:
                if data.get(key) is not None:
                    data[key] = float(data[key])
            return CriticalityProfile(**data)
        return None
    
    async def fetch_degradation(self, asset_id: str) -> Optional[DegradationAnalysis]:
        """Fetch degradation analysis from actual schema"""
        row = await db_pool.fetchrow("""
            SELECT 
                asset_id, asset_type, current_age_years,
                design_life_years, utilization_factor,
                remaining_life_estimate_years, degradation_rate,
                confidence_score, analysis_timestamp, updated_at
            FROM degradation_analysis
            WHERE asset_id = $1
            ORDER BY analysis_timestamp DESC
            LIMIT 1
        """, asset_id)
        
        if row:
            data = dict(row)
            # Convert Decimal to float
            for key in ['current_age_years', 'utilization_factor', 'remaining_life_estimate_years', 
                       'degradation_rate', 'confidence_score']:
                if data.get(key) is not None:
                    data[key] = float(data[key])
            return DegradationAnalysis(**data)
        return None
    
    async def save_risk_assessment(self, result: RiskAssessmentResult, trigger_source: str = 'MANUAL') -> str:
        """Save risk assessment to database with actual schema"""
        # Convert any numpy booleans to Python bool
        is_current_val = bool(True)
        
        assessment_id = await db_pool.fetchval("""
            INSERT INTO asset_intelligence.asset_risk_assessment (
                asset_id, time_horizon_years,
                risk_score, risk_classification,
                criticality_score, criticality_classification,
                probability_of_failure, pof_min, pof_max,
                risk_score_min, risk_score_max,
                degradation_rate, rle_min_years, rle_max_years,
                calculation_method, calculation_notes,
                pof_calculation_method,
                is_current, calculated_by, calculation_trigger
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9,
                $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20
            )
            RETURNING assessment_id
        """,
            result.asset_id,
            result.time_horizon_years,
            float(result.risk_score),
            result.risk_classification,
            float(result.criticality_score),
            result.criticality_classification,
            float(result.probability_of_failure),
            float(result.pof_min),
            float(result.pof_max),
            float(result.risk_score_min),
            float(result.risk_score_max),
            float(result.degradation_rate),
            float(result.remaining_life_years * 0.9),  # Conservative min
            float(result.remaining_life_years * 1.1),  # Conservative max
            'EXPONENTIAL_POF',
            result.calculation_notes,
            'EXPONENTIAL',
            is_current_val,
            'risk_engine_v3_async',
            trigger_source
        )
        
        logger.info(f"✓ Risk assessment saved: {assessment_id} for asset {result.asset_id[:8]}...")
        
        return str(assessment_id)


# ============================================================================
# Main execution function
# ============================================================================
async def calculate_risk_for_asset(asset_id: str, db_conn=None, trigger_source: str = 'MANUAL'):
    """
    Main entry point for risk calculation (fully async).
    Called by trigger system or scheduled jobs.
    Calculates risk for all three time horizons.
    
    Args:
        asset_id: UUID of asset to calculate risk for
        db_conn: Ignored (kept for backward compatibility)
        trigger_source: Source of calculation trigger (MANUAL, SCHEDULED, EVENT, etc.)
    
    Returns:
        List of RiskAssessmentResult objects, one per time horizon
    """
    if not POOL_AVAILABLE:
        raise RuntimeError("Connection pool not available - async operations require db_pool")
    
    try:
        engine = RiskEngine()
        results = await engine.compute_multi_horizon_risk(asset_id)
        
        if not results:
            logger.warning(f"✗ Risk assessment failed for asset {asset_id} - no results generated")
            return []
        
        assessment_ids = []
        for result in results:
            assessment_id = await engine.save_risk_assessment(result, trigger_source)
            assessment_ids.append(assessment_id)
            logger.info(
                f"✓ Risk assessment {assessment_id}: "
                f"{result.time_horizon_years}yr = {result.risk_score:.1f} ({result.risk_classification}), "
                f"PoF={result.probability_of_failure:.3f}, Crit={result.criticality_score:.1f}"
            )
        
        # Update project risk summary if asset is linked to projects
        try:
            await update_project_risk_summary(asset_id)
        except Exception as e:
            logger.warning(f"Failed to update project risk summary for {asset_id}: {e}")
        
        return results
        
    except Exception as e:
        logger.error(f"✗ Risk calculation failed for asset {asset_id}: {e}", exc_info=True)
        raise


async def update_project_risk_summary(asset_id: str):
    """
    Update project_risk_summary table for all projects linked to this asset.
    Uses Main DB (port 5432) for project data via connection pool.
    """
    try:
        # Find all projects linked to this asset
        projects = await db_pool.fetch("""
            SELECT DISTINCT project_id
            FROM project_assets
            WHERE asset_id = $1
        """, asset_id)
        
        for project_row in projects:
            project_id = project_row['project_id']
            
            # Get all assets for this project
            project_assets_rows = await db_pool.fetch("""
                SELECT asset_id
                FROM project_assets
                WHERE project_id = $1
            """, project_id)
            
            project_assets = [str(row['asset_id']) for row in project_assets_rows]
            
            # Get risk assessments for all project assets
            risk_data = await db_pool.fetch("""
                SELECT 
                    asset_id::text,
                    MAX(risk_score) as max_risk_score,
                    MAX(risk_classification) as risk_classification
                FROM asset_intelligence.asset_risk_assessment
                WHERE asset_id::text = ANY($1)
                  AND is_current = TRUE
                  AND time_horizon_years = 5
                GROUP BY asset_id
            """, project_assets)
            
            if risk_data:
                # Aggregate risk across all assets
                highest_risk = max(float(r['max_risk_score']) for r in risk_data)
                highest_risk_category = max(risk_data, key=lambda x: float(x['max_risk_score']))['risk_classification']
                high_crit_count = sum(1 for r in risk_data if float(r['max_risk_score']) >= 45.0)
                avg_confidence = 0.85  # Default confidence since column doesn't exist
                
                # UPSERT into project_risk_summary
                await db_pool.execute("""
                    INSERT INTO project_risk_summary (
                        project_id, highest_risk_score, highest_risk_category,
                        total_high_criticality_assets, average_confidence,
                        last_calculated_at, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, NOW(), NOW())
                    ON CONFLICT (project_id) DO UPDATE SET
                        highest_risk_score = EXCLUDED.highest_risk_score,
                        highest_risk_category = EXCLUDED.highest_risk_category,
                        total_high_criticality_assets = EXCLUDED.total_high_criticality_assets,
                        average_confidence = EXCLUDED.average_confidence,
                        last_calculated_at = NOW(),
                        updated_at = NOW()
                """, project_id, highest_risk, highest_risk_category, high_crit_count, avg_confidence)
                
                logger.info(f"✓ Updated project risk summary for project {project_id}: Risk={highest_risk:.1f} ({highest_risk_category})")
        
        # Auto-trigger downstream analyses (causal, narrative, decisions)
        for project_row in projects:
            project_id = str(project_row['project_id'])
            
            # Trigger causal chain analysis
            try:
                from causal_engine import generate_project_causal_chain
                await generate_project_causal_chain(project_id, trigger_source='risk_update')
                logger.info(f"✓ Generated causal chain for project {project_id}")
            except Exception as e:
                logger.warning(f"⚠ Causal chain generation failed for project {project_id}: {e}")
            
            # Trigger narrative generation
            try:
                from narrative_engine import generate_project_narrative
                narrative_result = generate_project_narrative(project_id, source='risk_update')
                if asyncio.iscoroutinefunction(generate_project_narrative):
                    narrative_result = await narrative_result
                logger.info(f"✓ Generated narrative for project {project_id}")
            except Exception as e:
                logger.warning(f"⚠ Narrative generation failed for project {project_id}: {e}")
            
            # Trigger decision options generation
            try:
                from decision_engine import generate_decision_options
                decision_result = generate_decision_options(project_id)
                if asyncio.iscoroutinefunction(generate_decision_options):
                    decision_result = await decision_result
                logger.info(f"✓ Generated decision options for project {project_id}")
            except Exception as e:
                logger.warning(f"⚠ Decision options generation failed for project {project_id}: {e}")
            
    except Exception as e:
        logger.error(f"✗ Failed to update project risk summary: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    # Test execution (async)
    import sys
    if len(sys.argv) > 1:
        test_asset_id = sys.argv[1]
        print(f"Testing risk calculation for asset: {test_asset_id}")
        results = asyncio.run(calculate_risk_for_asset(test_asset_id))
        print(f"Generated {len(results)} risk assessments")
