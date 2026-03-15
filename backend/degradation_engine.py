"""
============================================================================
Degradation Time-Series Analysis Engine (Phase D2-A Implementation)
============================================================================
Description: Computational engine for degradation rate calculation,
             acceleration detection, anomaly detection, and RLE estimation
Date: March 3, 2026
Phase: I1 (Implementation & System Wiring)
============================================================================
"""

import math
import statistics
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import json
import psycopg2
from psycopg2.extras import Json, DictCursor
import numpy as np
from scipy import stats


@dataclass
class DegradationObservation:
    """Single degradation measurement"""
    observation_id: str
    measurement_value: float
    measurement_timestamp: datetime
    confidence_level: str
    is_anomaly: bool = False


@dataclass
class RateCalculationResult:
    """Results from linear regression rate calculation"""
    rate: float
    rate_std_error: float
    r_squared: float
    observations_used: int
    observations_excluded: int
    anomaly_indices: List[int]


@dataclass
class AccelerationResult:
    """Results from acceleration detection"""
    is_accelerating: bool
    magnitude: float
    early_rate: float
    late_rate: float
    confidence: float
    statistically_significant: bool


@dataclass
class AnomalyResult:
    """Single anomaly detection result"""
    observation_id: str
    z_score: float
    anomaly_type: str  # 'LIKELY_ERROR', 'LIKELY_REAL', 'UNCERTAIN'
    recommendation: str  # 'EXCLUDE', 'INCLUDE', 'REVIEW'


@dataclass
class RLEResult:
    """Remaining Life Estimation result"""
    rle_min_years: Optional[float]
    rle_max_years: Optional[float]
    rle_status: str
    current_value: float
    failure_threshold: Optional[float]


@dataclass
class DegradationAnalysisResult:
    """Complete degradation analysis output"""
    asset_id: str
    degradation_type_code: str
    rate_result: Optional[RateCalculationResult]
    acceleration_result: Optional[AccelerationResult]
    anomalies: List[AnomalyResult]
    rle_result: RLEResult
    data_completeness_score: float
    time_span_days: int
    recommendations: List[Dict]


class DegradationEngine:
    """
    Core degradation analysis engine implementing D2-A algorithms
    """
    
    def __init__(self, db_connection):
        self.conn = db_connection
        self.min_observations = 3
        self.min_time_span_days = 180
        self.anomaly_z_threshold = 3.0
        self.acceleration_threshold = 1.5
        
    def compute_degradation_rate(
        self, 
        observations: List[DegradationObservation],
        measurement_direction: str
    ) -> RateCalculationResult:
        """
        Calculate degradation rate using linear regression with anomaly exclusion.
        Two-pass approach: detect anomalies in first pass, exclude in second pass.
        """
        if len(observations) < 2:
            raise ValueError("Need at least 2 observations for rate calculation")
        
        # Convert to numeric arrays (ensure float dtype to avoid compatibility issues)
        timestamps = np.array([obs.measurement_timestamp.timestamp() for obs in observations], dtype=float)
        values = np.array([float(obs.measurement_value) for obs in observations], dtype=float)
        
        # Convert timestamps to years from first observation
        time_years = (timestamps - timestamps[0]) / (365.25 * 24 * 3600)
        
        # First pass: calculate regression with all data
        slope_1, intercept_1, r_value_1, p_value_1, std_err_1 = stats.linregress(time_years, values)
        
        # Calculate residuals and z-scores
        predictions_1 = slope_1 * time_years + intercept_1
        residuals_1 = values - predictions_1
        residual_std = np.std(residuals_1)
        z_scores = np.abs(residuals_1 / residual_std) if residual_std > 0 else np.zeros(len(residuals_1))
        
        # Identify anomalies (|z-score| > threshold)
        anomaly_mask = z_scores > self.anomaly_z_threshold
        anomaly_indices = np.where(anomaly_mask)[0].tolist()
        
        # Second pass: exclude anomalies and recalculate
        if len(anomaly_indices) > 0 and np.sum(~anomaly_mask) >= 2:
            time_clean = time_years[~anomaly_mask]
            values_clean = values[~anomaly_mask]
            slope_2, intercept_2, r_value_2, p_value_2, std_err_2 = stats.linregress(time_clean, values_clean)
            
            return RateCalculationResult(
                rate=slope_2,
                rate_std_error=std_err_2,
                r_squared=r_value_2**2,
                observations_used=len(values_clean),
                observations_excluded=len(anomaly_indices),
                anomaly_indices=anomaly_indices
            )
        else:
            # No anomalies or too few remaining points
            return RateCalculationResult(
                rate=slope_1,
                rate_std_error=std_err_1,
                r_squared=r_value_1**2,
                observations_used=len(values),
                observations_excluded=0,
                anomaly_indices=[]
            )
    
    def detect_acceleration(
        self,
        observations: List[DegradationObservation],
        measurement_direction: str
    ) -> AccelerationResult:
        """
        Detect acceleration by splitting time-series and comparing rates.
        Acceleration if late_rate / early_rate > threshold.
        """
        if len(observations) < 6:
            # Need at least 6 observations (3 per period)
            return AccelerationResult(
                is_accelerating=False,
                magnitude=1.0,
                early_rate=0.0,
                late_rate=0.0,
                confidence=0.0,
                statistically_significant=False
            )
        
        # Split in half
        mid_point = len(observations) // 2
        early_obs = observations[:mid_point]
        late_obs = observations[mid_point:]
        
        # Calculate rate for each period
        try:
            early_result = self.compute_degradation_rate(early_obs, measurement_direction)
            late_result = self.compute_degradation_rate(late_obs, measurement_direction)
            
            early_rate = abs(early_result.rate)
            late_rate = abs(late_result.rate)
            
            # Calculate magnitude (cap to database limit NUMERIC(6,2) = 9999.99)
            if early_rate > 0:
                magnitude = min(9999.0, late_rate / early_rate)
            else:
                magnitude = 1.0
            
            # T-test for statistical significance
            # Pooled standard error
            pooled_se = math.sqrt(early_result.rate_std_error**2 + late_result.rate_std_error**2)
            if pooled_se > 0:
                t_stat = abs(late_result.rate - early_result.rate) / pooled_se
                statistically_significant = t_stat > 2.0
            else:
                statistically_significant = False
            
            # Confidence based on R² of both periods
            confidence = min(early_result.r_squared, late_result.r_squared)
            
            is_accelerating = magnitude > self.acceleration_threshold and statistically_significant
            
            return AccelerationResult(
                is_accelerating=is_accelerating,
                magnitude=magnitude,
                early_rate=early_result.rate,
                late_rate=late_result.rate,
                confidence=confidence,
                statistically_significant=statistically_significant
            )
        
        except Exception as e:
            return AccelerationResult(
                is_accelerating=False,
                magnitude=1.0,
                early_rate=0.0,
                late_rate=0.0,
                confidence=0.0,
                statistically_significant=False
            )
    
    def detect_anomalies(
        self,
        observations: List[DegradationObservation],
        rate_result: RateCalculationResult
    ) -> List[AnomalyResult]:
        """
        Detect anomalies using z-score method and classify them.
        """
        anomalies = []
        
        if len(observations) < 3:
            return anomalies
        
        # Get anomaly indices from rate calculation
        for idx in rate_result.anomaly_indices:
            obs = observations[idx]
            
            # Classify anomaly type
            if obs.confidence_level in ['D', 'E']:
                # Low confidence measurement → likely error
                anomaly_type = 'LIKELY_ERROR'
                recommendation = 'EXCLUDE'
            else:
                # Check if followed by continued high degradation
                # For simplicity, mark as uncertain for manual review
                anomaly_type = 'UNCERTAIN'
                recommendation = 'REVIEW'
            
            anomalies.append(AnomalyResult(
                observation_id=obs.observation_id,
                z_score=0.0,  # Would need to recalculate
                anomaly_type=anomaly_type,
                recommendation=recommendation
            ))
        
        return anomalies
    
    def calculate_rle(
        self,
        observations: List[DegradationObservation],
        rate_result: RateCalculationResult,
        acceleration_result: AccelerationResult,
        failure_threshold: Optional[float],
        data_completeness_score: float
    ) -> RLEResult:
        """
        Calculate Remaining Life Estimation with confidence modifiers.
        Always returns range [min, max], never single value.
        """
        if not observations or not rate_result:
            return RLEResult(
                rle_min_years=None,
                rle_max_years=None,
                rle_status='INSUFFICIENT_DATA',
                current_value=0.0,
                failure_threshold=failure_threshold
            )
        
        # Current value (most recent observation) - convert to float
        current_value = float(observations[-1].measurement_value)
        
        if failure_threshold is None:
            return RLEResult(
                rle_min_years=None,
                rle_max_years=None,
                rle_status='NO_THRESHOLD_DEFINED',
                current_value=current_value,
                failure_threshold=None
            )
        
        # Base RLE calculation
        rate_abs = abs(rate_result.rate)
        if rate_abs < 0.0001:
            # Rate too small, effectively infinite life
            return RLEResult(
                rle_min_years=20.0,
                rle_max_years=50.0,
                rle_status='NORMAL',
                current_value=current_value,
                failure_threshold=failure_threshold
            )
        
        # Check if already exceeded threshold
        value_diff = current_value - failure_threshold
        if (rate_result.rate < 0 and current_value <= failure_threshold) or \
           (rate_result.rate > 0 and current_value >= failure_threshold):
            return RLEResult(
                rle_min_years=0.0,
                rle_max_years=0.0,
                rle_status='ALREADY_FAILED',
                current_value=current_value,
                failure_threshold=failure_threshold
            )
        
        # Calculate base RLE
        rle_base = abs(value_diff) / rate_abs
        
        # Confidence modifier based on R² and data completeness
        if rate_result.r_squared >= 0.95 and data_completeness_score >= 0.9:
            confidence_modifier = 1.0
        elif rate_result.r_squared >= 0.85 and data_completeness_score >= 0.7:
            confidence_modifier = 0.9
        elif rate_result.r_squared >= 0.70 and data_completeness_score >= 0.6:
            confidence_modifier = 0.85
        else:
            confidence_modifier = 0.7
        
        # Apply confidence modifier
        rle_adjusted = rle_base * confidence_modifier
        
        # Calculate uncertainty range
        uncertainty_range = 1.0 - confidence_modifier
        rle_min = rle_adjusted * (1.0 - uncertainty_range)
        rle_max = rle_adjusted * (1.0 + uncertainty_range)
        
        # Apply acceleration penalty if detected
        if acceleration_result.is_accelerating:
            rle_min = rle_min / acceleration_result.magnitude
            rle_max = rle_max / math.sqrt(acceleration_result.magnitude)
        
        # Determine status
        if rle_min < 1.0:
            status = 'CRITICAL'
        elif rle_min < 2.0:
            status = 'WARNING'
        else:
            status = 'NORMAL'
        
        # Cap values to database limits (NUMERIC(6,2) max is 9999.99)
        rle_min_capped = max(0.0, min(9999.0, rle_min))
        rle_max_capped = max(rle_min_capped, min(9999.0, rle_max))
        
        return RLEResult(
            rle_min_years=rle_min_capped,
            rle_max_years=rle_max_capped,
            rle_status=status,
            current_value=current_value,
            failure_threshold=failure_threshold
        )
    
    def calculate_data_completeness_score(
        self,
        observations: List[DegradationObservation],
        time_span_days: int
    ) -> float:
        """
        Calculate data completeness score (0.0 - 1.0) based on quality factors.
        """
        score = 1.0
        
        # Penalty 1: Few observations
        if len(observations) < 5:
            score -= 0.15
        elif len(observations) < 8:
            score -= 0.05
        
        # Penalty 2: Inconsistent intervals
        if len(observations) >= 2:
            timestamps = [obs.measurement_timestamp for obs in observations]
            intervals = [(timestamps[i+1] - timestamps[i]).days for i in range(len(timestamps)-1)]
            interval_cv = statistics.stdev(intervals) / statistics.mean(intervals) if statistics.mean(intervals) > 0 else 0
            if interval_cv > 1.0:
                score -= 0.10
            elif interval_cv > 0.5:
                score -= 0.05
        
        # Penalty 3: Low confidence observations
        low_confidence_count = sum(1 for obs in observations if obs.confidence_level in ['D', 'E'])
        low_confidence_ratio = low_confidence_count / len(observations)
        if low_confidence_ratio > 0.3:
            score -= 0.15
        elif low_confidence_ratio > 0.1:
            score -= 0.05
        
        # Penalty 4: Large gaps
        if len(observations) >= 2:
            max_gap = max(intervals) if 'intervals' in locals() else 0
            if max_gap > time_span_days * 0.5:
                score -= 0.20
            elif max_gap > time_span_days * 0.3:
                score -= 0.10
        
        return max(0.0, min(1.0, score))
    
    def analyze_asset_degradation(self, asset_id: str, degradation_type_code: str) -> Optional[DegradationAnalysisResult]:
        """
        Main entry point: analyze degradation for an asset.
        """
        # Fetch observations
        observations = self.fetch_observations(asset_id, degradation_type_code)
        
        if len(observations) < self.min_observations:
            print(f"Insufficient observations for {asset_id}: {len(observations)} < {self.min_observations}")
            return None
        
        # Check time span
        time_span = observations[-1].measurement_timestamp - observations[0].measurement_timestamp
        time_span_days = time_span.days
        
        if time_span_days < self.min_time_span_days:
            print(f"Insufficient time span for {asset_id}: {time_span_days} < {self.min_time_span_days}")
            return None
        
        # Get measurement direction
        measurement_direction = self.get_measurement_direction(degradation_type_code)
        
        # Calculate data completeness
        data_completeness_score = self.calculate_data_completeness_score(observations, time_span_days)
        
        # Calculate degradation rate
        rate_result = self.compute_degradation_rate(observations, measurement_direction)
        
        # Detect acceleration
        acceleration_result = self.detect_acceleration(observations, measurement_direction)
        
        # Detect anomalies
        anomalies = self.detect_anomalies(observations, rate_result)
        
        # Get failure threshold
        failure_threshold = self.get_failure_threshold(degradation_type_code, asset_id)
        
        # Calculate RLE
        rle_result = self.calculate_rle(
            observations,
            rate_result,
            acceleration_result,
            failure_threshold,
            data_completeness_score
        )
        
        # Generate recommendations
        recommendations = self.generate_recommendations(
            rate_result,
            acceleration_result,
            rle_result,
            data_completeness_score
        )
        
        return DegradationAnalysisResult(
            asset_id=asset_id,
            degradation_type_code=degradation_type_code,
            rate_result=rate_result,
            acceleration_result=acceleration_result,
            anomalies=anomalies,
            rle_result=rle_result,
            data_completeness_score=data_completeness_score,
            time_span_days=time_span_days,
            recommendations=recommendations
        )
    
    def fetch_observations(self, asset_id: str, degradation_type_code: str) -> List[DegradationObservation]:
        """Fetch observations from database"""
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute("""
                SELECT observation_id, measurement_value, measurement_timestamp, 
                       confidence_level, is_anomaly
                FROM asset_intelligence.asset_degradation_observations
                WHERE asset_id = %s AND degradation_type_code = %s
                ORDER BY measurement_timestamp ASC
            """, (asset_id, degradation_type_code))
            
            rows = cur.fetchall()
            return [DegradationObservation(**dict(row)) for row in rows]
    
    def get_measurement_direction(self, degradation_type_code: str) -> str:
        """Get measurement direction for degradation type"""
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute("""
                SELECT measurement_direction
                FROM asset_intelligence.degradation_types
                WHERE type_code = %s
            """, (degradation_type_code,))
            row = cur.fetchone()
            return row['measurement_direction'] if row else 'DECREASING'
    
    def get_failure_threshold(self, degradation_type_code: str, asset_id: str) -> Optional[float]:
        """Get failure threshold for degradation type"""
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            cur.execute("""
                SELECT threshold_value
                FROM asset_intelligence.degradation_failure_thresholds
                WHERE degradation_type_code = %s 
                  AND severity_level = 'FAILURE'
                  AND active = TRUE
                ORDER BY created_at DESC
                LIMIT 1
            """, (degradation_type_code,))
            row = cur.fetchone()
            return float(row['threshold_value']) if row else None
    
    def generate_recommendations(
        self,
        rate_result: RateCalculationResult,
        acceleration_result: AccelerationResult,
        rle_result: RLEResult,
        data_completeness_score: float
    ) -> List[Dict]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if rle_result.rle_status == 'ALREADY_FAILED':
            recommendations.append({
                'priority': 'CRITICAL',
                'action': 'IMMEDIATE_INSPECTION',
                'description': 'Asset has exceeded failure threshold. Immediate structural assessment required within 30 days.'
            })
        elif rle_result.rle_status == 'CRITICAL' and rle_result.rle_min_years and rle_result.rle_min_years < 1.0:
            recommendations.append({
                'priority': 'HIGH',
                'action': 'URGENT_INTERVENTION',
                'description': f'RLE < 1 year (min: {rle_result.rle_min_years:.1f}yr). Schedule repair/replacement within 6 months.'
            })
        
        if acceleration_result.is_accelerating:
            recommendations.append({
                'priority': 'HIGH',
                'action': 'INVESTIGATE_ACCELERATION',
                'description': f'Degradation rate accelerating ({acceleration_result.magnitude:.2f}×). Investigate root cause (coating failure, environmental change).'
            })
        
        if data_completeness_score < 0.7:
            recommendations.append({
                'priority': 'MEDIUM',
                'action': 'IMPROVE_DATA_QUALITY',
                'description': f'Data completeness low ({data_completeness_score:.2f}). Increase inspection frequency for more reliable predictions.'
            })
        
        return recommendations
    
    def save_analysis_results(self, result: DegradationAnalysisResult) -> str:
        """Save analysis results to database"""
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO asset_intelligence.asset_degradation_analysis_results (
                    asset_id, degradation_type_code,
                    degradation_rate, rate_unit, rate_std_error, r_squared,
                    observations_used, observations_excluded,
                    is_accelerating, acceleration_magnitude,
                    early_period_rate, late_period_rate,
                    acceleration_statistically_significant, acceleration_confidence,
                    anomalies_detected, anomaly_details,
                    current_value, failure_threshold,
                    rle_min_years, rle_max_years, rle_status,
                    time_span_days, data_completeness_score, confidence_level,
                    calculation_method, recommendations,
                    is_current, computed_by, computation_trigger
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                RETURNING analysis_id
            """, (
                result.asset_id,
                result.degradation_type_code,
                result.rate_result.rate if result.rate_result else None,
                'per_year',
                result.rate_result.rate_std_error if result.rate_result else None,
                result.rate_result.r_squared if result.rate_result else None,
                result.rate_result.observations_used if result.rate_result else None,
                result.rate_result.observations_excluded if result.rate_result else None,
                bool(result.acceleration_result.is_accelerating) if result.acceleration_result else False,
                result.acceleration_result.magnitude if result.acceleration_result else None,
                result.acceleration_result.early_rate if result.acceleration_result else None,
                result.acceleration_result.late_rate if result.acceleration_result else None,
                bool(result.acceleration_result.statistically_significant) if result.acceleration_result else False,
                result.acceleration_result.confidence if result.acceleration_result else None,
                len(result.anomalies),
                Json([{'observation_id': a.observation_id, 'type': a.anomaly_type, 'recommendation': a.recommendation} for a in result.anomalies]),
                result.rle_result.current_value,
                result.rle_result.failure_threshold,
                result.rle_result.rle_min_years,
                result.rle_result.rle_max_years,
                result.rle_result.rle_status,
                result.time_span_days,
                result.data_completeness_score,
                'B',  # Default confidence
                'LINEAR_REGRESSION',
                Json(result.recommendations),
                True,
                'degradation_engine',
                'NEW_OBSERVATION'
            ))
            
            analysis_id = cur.fetchone()[0]
            self.conn.commit()
            return analysis_id


# ============================================================================
# Main execution function
# ============================================================================
def compute_degradation_for_asset(asset_id: str, degradation_type_code: str, db_conn):
    """
    Main entry point for degradation calculation.
    Called by trigger system or scheduled jobs.
    """
    engine = DegradationEngine(db_conn)
    result = engine.analyze_asset_degradation(asset_id, degradation_type_code)
    
    if result:
        analysis_id = engine.save_analysis_results(result)
        print(f"Degradation analysis completed: {analysis_id}")
        print(f"  RLE: [{result.rle_result.rle_min_years:.2f}, {result.rle_result.rle_max_years:.2f}] years")
        print(f"  Status: {result.rle_result.rle_status}")
        print(f"  Accelerating: {result.acceleration_result.is_accelerating if result.acceleration_result else False}")
        return analysis_id
    else:
        print(f"Failed to analyze asset {asset_id}")
        return None
