"""
Causal Chain Engine
===================
Purpose: Analyze cause-effect relationships in project contexts
         Build causal chains with confidence propagation and time lags
         
Features:
    - Multi-step causal chain construction (max 5 steps)
    - Confidence propagation through chain steps
    - Time lag estimation between causes and effects
    - Evidence-based reasoning from project data

Author: Digital Employees Platform
Date: March 3, 2026
Phase: Causal Chain Engine Integration
"""

import asyncpg
import math
import logging
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =====================================================
# DATA MODELS
# =====================================================

@dataclass
class ChainStep:
    """Single step in a causal chain"""
    step: int
    cause: str
    effect: str
    confidence: float
    evidence: List[str]
    mechanism: Optional[str] = None

@dataclass
class TimeLag:
    """Time lag between causal steps"""
    from_step: int
    to_step: int
    estimated_lag_months: int
    lag_confidence: float

@dataclass
class ConfidencePropagation:
    """Confidence decay through chain"""
    step: int
    initial_confidence: float
    propagated_confidence: float

@dataclass
class CausalChainResult:
    """Complete causal chain analysis result"""
    chain_steps: List[ChainStep]
    time_lags: List[TimeLag]
    confidence_propagation: List[ConfidencePropagation]
    chain_depth: int
    root_cause: str
    final_effect: str
    overall_confidence: float
    trigger_source: str

# =====================================================
# CAUSAL CHAIN ENGINE
# =====================================================

class CausalChainEngine:
    """
    Causal Chain Analysis Engine
    
    Builds cause-effect chains from project data including:
    - Asset risk relationships
    - Degradation patterns
    - Financial impacts
    - Workflow dependencies
    """
    
    # Configuration
    MAX_CHAIN_DEPTH = 5
    CONFIDENCE_DECAY_RATE = 0.95  # 5% decay per step
    MIN_CONFIDENCE_THRESHOLD = 0.30  # Stop chain if confidence drops below 30%
    
    def __init__(self, main_db_pool: asyncpg.Pool, asset_db_pool: asyncpg.Pool):
        self.main_pool = main_db_pool
        self.asset_pool = asset_db_pool
    
    async def analyze_project_causal_chain(
        self,
        project_id: str,
        trigger_source: str = 'manual',
        max_depth: Optional[int] = None
    ) -> CausalChainResult:
        """
        Analyze causal chain for a project
        
        Args:
            project_id: UUID of the project
            trigger_source: Source that triggered analysis (project_create, project_update, manual, scheduled)
            max_depth: Maximum chain depth (default: MAX_CHAIN_DEPTH)
        
        Returns:
            CausalChainResult with complete chain analysis
        """
        max_depth = min(max_depth or self.MAX_CHAIN_DEPTH, self.MAX_CHAIN_DEPTH)
        
        logger.info(f"Starting causal chain analysis for project {project_id}, max_depth={max_depth}")
        
        # Step 1: Gather project context
        project_context = await self._gather_project_context(project_id)
        
        if not project_context:
            logger.warning(f"No context available for project {project_id}")
            return self._create_minimal_chain(project_id, trigger_source)
        
        # Step 2: Build causal chain
        chain_steps = await self._build_causal_chain(project_context, max_depth)
        
        if not chain_steps:
            logger.warning(f"No causal chain could be built for project {project_id}")
            return self._create_minimal_chain(project_id, trigger_source)
        
        # Step 3: Calculate time lags
        time_lags = self._calculate_time_lags(chain_steps)
        
        # Step 4: Calculate confidence propagation
        confidence_propagation = self._calculate_confidence_propagation(chain_steps)
        
        # Step 5: Extract metadata
        root_cause = chain_steps[0].cause if chain_steps else "Unknown"
        final_effect = chain_steps[-1].effect if chain_steps else "Unknown"
        overall_confidence = confidence_propagation[-1].propagated_confidence if confidence_propagation else 0.0
        
        result = CausalChainResult(
            chain_steps=chain_steps,
            time_lags=time_lags,
            confidence_propagation=confidence_propagation,
            chain_depth=len(chain_steps),
            root_cause=root_cause,
            final_effect=final_effect,
            overall_confidence=round(overall_confidence, 3),
            trigger_source=trigger_source
        )
        
        logger.info(f"Causal chain analysis complete: {len(chain_steps)} steps, confidence={overall_confidence:.3f}")
        
        return result
    
    async def _gather_project_context(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Gather all relevant context for causal analysis"""
        
        context = {
            'project_id': project_id,
            'assets': [],
            'risk_data': None,
            'workflows': [],
            'financial_data': None,
            'asset_risks': []
        }
        
        async with self.main_pool.acquire() as conn:
            # Get project basic info
            project = await conn.fetchrow(
                "SELECT project_id, project_name, project_status, priority FROM unified_projects WHERE project_id = $1::UUID",
                project_id
            )
            
            if not project:
                return None
            
            context['project_name'] = project['project_name']
            context['project_status'] = project['project_status']
            context['priority'] = project['priority']
            
            # Get linked assets
            assets = await conn.fetch(
                "SELECT asset_id, relationship_type, asset_type FROM project_assets WHERE project_id = $1::UUID",
                project_id
            )
            context['assets'] = [dict(a) for a in assets]
            
            # Get project risk summary
            risk_summary = await conn.fetchrow(
                """SELECT aggregated_risk_score, critical_assets_count, 
                   highest_risk_classification, last_calculated_at 
                   FROM project_risk_summary WHERE project_id = $1::UUID""",
                project_id
            )
            if risk_summary:
                context['risk_data'] = dict(risk_summary)
            
            # Get workflows
            workflows = await conn.fetch(
                "SELECT workflow_instance_id, workflow_type, workflow_status FROM project_workflows WHERE project_id = $1::UUID",
                project_id
            )
            context['workflows'] = [dict(w) for w in workflows]
        
        # Get detailed asset risk data from Asset Intelligence DB
        if context['assets']:
            async with self.asset_pool.acquire() as asset_conn:
                asset_ids = [str(a['asset_id']) for a in context['assets']]
                
                asset_risks = await asset_conn.fetch("""
                    SELECT 
                        asset_id,
                        risk_score,
                        risk_classification,
                        probability_of_failure,
                        degradation_rate,
                        is_accelerating,
                        confidence_level,
                        calculated_at
                    FROM asset_risk_assessment
                    WHERE asset_id = ANY($1::UUID[]) AND is_current = TRUE
                    ORDER BY risk_score DESC
                """, asset_ids)
                
                context['asset_risks'] = [dict(r) for r in asset_risks]
        
        return context
    
    async def _build_causal_chain(
        self,
        context: Dict[str, Any],
        max_depth: int
    ) -> List[ChainStep]:
        """Build multi-step causal chain from project context"""
        
        chain = []
        propagated_confidence = 1.0
        
        # Step 1: Asset degradation → Risk increase
        if context.get('asset_risks') and len(context['asset_risks']) > 0:
            high_risk_assets = [a for a in context['asset_risks'] if a['risk_score'] > 60]
            degrading_assets = [a for a in context['asset_risks'] if a.get('degradation_rate', 0) > 0]
            
            if high_risk_assets or degrading_assets:
                asset_count = len(context['assets'])
                high_risk_count = len(high_risk_assets)
                
                # Confidence based on data availability
                step_confidence = 0.85 if high_risk_count >= 2 else 0.70
                propagated_confidence *= step_confidence
                
                evidence = [str(a['asset_id']) for a in high_risk_assets[:3]]
                
                chain.append(ChainStep(
                    step=1,
                    cause=f"Asset degradation ({high_risk_count}/{asset_count} assets at high risk)",
                    effect="Elevated project risk score",
                    confidence=step_confidence,
                    evidence=evidence,
                    mechanism="Physical deterioration increases failure probability"
                ))
        
        # Step 2: Risk increase → Financial impact
        if len(chain) > 0 and context.get('risk_data'):
            risk_score = context['risk_data'].get('aggregated_risk_score', 0)
            critical_count = context['risk_data'].get('critical_assets_count', 0)
            
            if risk_score > 50 or critical_count > 0:
                step_confidence = 0.80
                propagated_confidence *= step_confidence
                
                # Estimate financial impact based on risk level
                if risk_score > 70:
                    impact_desc = "Major budget overrun risk (>30%)"
                elif risk_score > 50:
                    impact_desc = "Moderate budget impact (10-30%)"
                else:
                    impact_desc = "Minor budget adjustment"
                
                chain.append(ChainStep(
                    step=len(chain) + 1,
                    cause="Elevated project risk score",
                    effect=impact_desc,
                    confidence=step_confidence,
                    evidence=[f"risk_score:{risk_score:.1f}"],
                    mechanism="High-risk projects require additional maintenance and emergency interventions"
                ))
        
        # Step 3: Financial impact → Resource allocation pressure
        if len(chain) >= 2 and len(chain) < max_depth:
            step_confidence = 0.75
            propagated_confidence *= step_confidence
            
            priority = context.get('priority', 'medium')
            
            chain.append(ChainStep(
                step=len(chain) + 1,
                cause=chain[-1].effect,
                effect=f"Resource allocation pressure (priority: {priority})",
                confidence=step_confidence,
                evidence=[f"project_priority:{priority}"],
                mechanism="Budget constraints force prioritization and resource reallocation"
            ))
        
        # Step 4: Resource pressure → Workflow delays
        if len(chain) >= 3 and len(chain) < max_depth and context.get('workflows'):
            workflow_count = len(context['workflows'])
            pending_workflows = [w for w in context['workflows'] if w.get('workflow_status') in ['pending', 'active']]
            
            if pending_workflows:
                step_confidence = 0.70
                propagated_confidence *= step_confidence
                
                chain.append(ChainStep(
                    step=len(chain) + 1,
                    cause="Resource allocation pressure",
                    effect=f"Workflow execution delays ({len(pending_workflows)} pending workflows)",
                    confidence=step_confidence,
                    evidence=[str(w['workflow_instance_id']) for w in pending_workflows[:2]],
                    mechanism="Resource constraints cause approval and execution bottlenecks"
                ))
        
        # Step 5: Workflow delays → Project timeline slippage
        if len(chain) >= 4 and len(chain) < max_depth:
            step_confidence = 0.68
            propagated_confidence *= step_confidence
            
            chain.append(ChainStep(
                step=len(chain) + 1,
                cause=chain[-1].effect,
                effect="Project timeline slippage and schedule overrun",
                confidence=step_confidence,
                evidence=[f"project_status:{context.get('project_status', 'unknown')}"],
                mechanism="Cascading delays accumulate and push back project completion"
            ))
        
        # Stop chain if confidence drops below threshold
        chain = [step for step in chain if step.confidence >= self.MIN_CONFIDENCE_THRESHOLD]
        
        # Limit to max_depth
        return chain[:max_depth]
    
    def _calculate_time_lags(self, chain_steps: List[ChainStep]) -> List[TimeLag]:
        """Calculate estimated time lags between chain steps"""
        
        time_lags = []
        
        for i in range(len(chain_steps) - 1):
            from_step = chain_steps[i].step
            to_step = chain_steps[i + 1].step
            
            # Estimate lag based on step types (simplified heuristic)
            if "degradation" in chain_steps[i].effect.lower():
                estimated_lag = 12  # Asset degradation to risk: ~12 months
                lag_confidence = 0.75
            elif "risk" in chain_steps[i].effect.lower() and "budget" in chain_steps[i + 1].effect.lower():
                estimated_lag = 6   # Risk to budget impact: ~6 months
                lag_confidence = 0.80
            elif "budget" in chain_steps[i].effect.lower() and "resource" in chain_steps[i + 1].effect.lower():
                estimated_lag = 3   # Budget to resource pressure: ~3 months
                lag_confidence = 0.85
            elif "resource" in chain_steps[i].effect.lower() and "workflow" in chain_steps[i + 1].effect.lower():
                estimated_lag = 2   # Resource to workflow delay: ~2 months
                lag_confidence = 0.80
            else:
                estimated_lag = 4   # Default: 4 months
                lag_confidence = 0.65
            
            time_lags.append(TimeLag(
                from_step=from_step,
                to_step=to_step,
                estimated_lag_months=estimated_lag,
                lag_confidence=lag_confidence
            ))
        
        return time_lags
    
    def _calculate_confidence_propagation(self, chain_steps: List[ChainStep]) -> List[ConfidencePropagation]:
        """Calculate confidence propagation through the chain"""
        
        propagation = []
        cumulative_confidence = 1.0
        
        for step in chain_steps:
            initial_confidence = step.confidence
            propagated_confidence = cumulative_confidence * initial_confidence
            
            propagation.append(ConfidencePropagation(
                step=step.step,
                initial_confidence=round(initial_confidence, 3),
                propagated_confidence=round(propagated_confidence, 3)
            ))
            
            cumulative_confidence = propagated_confidence
        
        return propagation
    
    def _create_minimal_chain(self, project_id: str, trigger_source: str) -> CausalChainResult:
        """Create minimal chain when insufficient data"""
        
        minimal_step = ChainStep(
            step=1,
            cause="Insufficient project data",
            effect="Unable to construct causal chain",
            confidence=0.50,
            evidence=[],
            mechanism="Requires linked assets, risk data, or workflow information"
        )
        
        minimal_propagation = ConfidencePropagation(
            step=1,
            initial_confidence=0.50,
            propagated_confidence=0.50
        )
        
        return CausalChainResult(
            chain_steps=[minimal_step],
            time_lags=[],
            confidence_propagation=[minimal_propagation],
            chain_depth=1,
            root_cause="Insufficient data",
            final_effect="Unable to construct causal chain",
            overall_confidence=0.50,
            trigger_source=trigger_source
        )

# =====================================================
# PERSISTENCE FUNCTIONS
# =====================================================

async def save_causal_analysis(
    project_id: str,
    analysis: CausalChainResult,
    db_pool: asyncpg.Pool
) -> str:
    """
    Save causal analysis results to database
    
    Returns:
        analysis_id (UUID string)
    """
    
    # Convert dataclasses to JSONB-compatible dicts
    chain_steps_json = [
        {
            'step': step.step,
            'cause': step.cause,
            'effect': step.effect,
            'confidence': step.confidence,
            'evidence': step.evidence,
            'mechanism': step.mechanism
        }
        for step in analysis.chain_steps
    ]
    
    time_lags_json = [
        {
            'from_step': lag.from_step,
            'to_step': lag.to_step,
            'estimated_lag_months': lag.estimated_lag_months,
            'lag_confidence': lag.lag_confidence
        }
        for lag in analysis.time_lags
    ]
    
    confidence_propagation_json = [
        {
            'step': prop.step,
            'initial_confidence': prop.initial_confidence,
            'propagated_confidence': prop.propagated_confidence
        }
        for prop in analysis.confidence_propagation
    ]
    
    async with db_pool.acquire() as conn:
        result = await conn.fetchrow("""
            INSERT INTO project_causal_analysis (
                project_id,
                chain_steps,
                time_lags,
                confidence_propagation,
                chain_depth,
                root_cause,
                final_effect,
                overall_confidence,
                trigger_source
            ) VALUES (
                $1::UUID, $2::JSONB, $3::JSONB, $4::JSONB,
                $5, $6, $7, $8, $9
            )
            RETURNING analysis_id
        """, project_id, chain_steps_json, time_lags_json, confidence_propagation_json,
            analysis.chain_depth, analysis.root_cause, analysis.final_effect,
            analysis.overall_confidence, analysis.trigger_source)
        
        analysis_id = str(result['analysis_id'])
        logger.info(f"Saved causal analysis {analysis_id} for project {project_id}")
        
        return analysis_id

async def get_latest_causal_analysis(
    project_id: str,
    db_pool: asyncpg.Pool
) -> Optional[Dict[str, Any]]:
    """Get latest causal analysis for a project"""
    
    async with db_pool.acquire() as conn:
        result = await conn.fetchrow("""
            SELECT 
                analysis_id,
                project_id,
                chain_steps,
                time_lags,
                confidence_propagation,
                chain_depth,
                root_cause,
                final_effect,
                overall_confidence,
                trigger_source,
                analyzed_at
            FROM project_causal_analysis
            WHERE project_id = $1::UUID
            ORDER BY analyzed_at DESC
            LIMIT 1
        """, project_id)
        
        return dict(result) if result else None
