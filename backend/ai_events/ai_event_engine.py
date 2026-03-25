"""
AI Event Engine - محرك الأحداث الذكي
=====================================

Integrates alert generation with AI Orchestrator for intelligent analysis.

Capabilities:
    - Enrich alert context with historical data
    - Predict impact and urgency
    - Suggest intelligent actions
    - Learn from alert patterns
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class AlertEnrichment:
    """إثراء التنبيه بمعلومات إضافية"""
    
    def __init__(
        self,
        original_alert: Dict[str, Any],
        enriched_context: Dict[str, Any],
        ai_recommendations: List[str],
        impact_prediction: str,
        urgency_score: float,
        related_alerts: List[str],
        analyzed_at: datetime
    ):
        self.original_alert = original_alert
        self.enriched_context = enriched_context
        self.ai_recommendations = ai_recommendations
        self.impact_prediction = impact_prediction
        self.urgency_score = urgency_score
        self.related_alerts = related_alerts
        self.analyzed_at = analyzed_at
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "original_alert": self.original_alert,
            "enriched_context": self.enriched_context,
            "ai_recommendations": self.ai_recommendations,
            "impact_prediction": self.impact_prediction,
            "urgency_score": self.urgency_score,
            "related_alerts": self.related_alerts,
            "analyzed_at": self.analyzed_at.isoformat()
        }


class AIEventEngine:
    """
    محرك التحليل الذكي للأحداث
    
    Uses AI Orchestrator to provide intelligent analysis of alerts.
    """
    
    def __init__(self):
        self.ai_orchestrator = None  # Will be injected
        self.analysis_cache: Dict[str, AlertEnrichment] = {}
        logger.info("🤖 AI Event Engine initialized")
    
    def set_orchestrator(self, orchestrator):
        """تعيين AI Orchestrator"""
        self.ai_orchestrator = orchestrator
        logger.info("✅ AI Orchestrator connected to Event Engine")
    
    async def analyze_alert(
        self,
        alert: Dict[str, Any],
        event_data: Dict[str, Any]
    ) -> AlertEnrichment:
        """
        تحليل تنبيه بواسطة الذكاء الاصطناعي
        
        Args:
            alert: بيانات التنبيه الأساسية
            event_data: بيانات الحدث الذي أثار التنبيه
        
        Returns:
            AlertEnrichment: تحليل مُثرى بالمعلومات الذكية
        """
        logger.info(f"🔍 Analyzing alert: {alert.get('alert_type')}")
        
        try:
            # Build analysis context
            context = self._build_analysis_context(alert, event_data)
            
            # Enrich context with historical data
            enriched_context = await self._enrich_context(context)
            
            # Get AI recommendations
            ai_recommendations = await self._get_ai_recommendations(alert, enriched_context)
            
            # Predict impact
            impact_prediction = await self._predict_impact(alert, enriched_context)
            
            # Calculate urgency score
            urgency_score = self._calculate_urgency(alert, enriched_context)
            
            # Find related alerts
            related_alerts = self._find_related_alerts(alert)
            
            # Create enrichment object
            enrichment = AlertEnrichment(
                original_alert=alert,
                enriched_context=enriched_context,
                ai_recommendations=ai_recommendations,
                impact_prediction=impact_prediction,
                urgency_score=urgency_score,
                related_alerts=related_alerts,
                analyzed_at=datetime.now()
            )
            
            # Cache analysis
            self.analysis_cache[alert["alert_id"]] = enrichment
            
            logger.info(f"✅ Alert analysis complete: urgency={urgency_score:.2f}")
            return enrichment
        
        except Exception as e:
            logger.error(f"❌ Error analyzing alert: {e}")
            # Return basic enrichment on failure
            return self._create_fallback_enrichment(alert)
    
    def _build_analysis_context(
        self,
        alert: Dict[str, Any],
        event_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """بناء سياق التحليل"""
        return {
            "alert_type": alert.get("alert_type"),
            "severity": alert.get("severity"),
            "message": alert.get("message"),
            "event_type": event_data.get("event_type"),
            "event_source": event_data.get("source"),
            "timestamp": datetime.now().isoformat(),
            "metadata": {**alert.get("metadata", {}), **event_data}
        }
    
    async def _enrich_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        إثراء السياق ببيانات تاريخية
        
        Queries historical data to provide context.
        """
        enriched = context.copy()
        
        # Add historical patterns
        if "asset_id" in context.get("metadata", {}):
            asset_id = context["metadata"]["asset_id"]
            enriched["asset_history"] = await self._get_asset_history(asset_id)
        
        if "project_id" in context.get("metadata", {}):
            project_id = context["metadata"]["project_id"]
            enriched["project_history"] = await self._get_project_history(project_id)
        
        # Add similar incidents
        enriched["similar_incidents"] = await self._find_similar_incidents(context)
        
        return enriched
    
    async def _get_ai_recommendations(
        self,
        alert: Dict[str, Any],
        enriched_context: Dict[str, Any]
    ) -> List[str]:
        """
        الحصول على توصيات ذكية
        
        Uses AI Orchestrator to generate intelligent recommendations.
        """
        # If orchestrator not available, use rule-based recommendations
        if self.ai_orchestrator is None:
            return alert.get("actions", [])
        
        try:
            # Build query for AI Orchestrator
            query = self._build_ai_query(alert, enriched_context)
            
            # Get AI response (using orchestrator would be done here)
            # For now, enhance the existing actions with context
            base_actions = alert.get("actions", [])
            
            # Add context-aware actions
            enhanced_actions = self._enhance_actions_with_context(
                base_actions,
                enriched_context
            )
            
            return enhanced_actions
        
        except Exception as e:
            logger.error(f"Error getting AI recommendations: {e}")
            return alert.get("actions", [])
    
    def _build_ai_query(
        self,
        alert: Dict[str, Any],
        context: Dict[str, Any]
    ) -> str:
        """بناء استعلام للذكاء الاصطناعي"""
        alert_type = alert.get("alert_type", "unknown")
        severity = alert.get("severity", "unknown")
        message = alert.get("message", "")
        
        query = f"""
        Alert Analysis Request:
        
        Type: {alert_type}
        Severity: {severity}
        Message: {message}
        
        Context: {context.get('metadata', {})}
        
        Please provide:
        1. Impact assessment
        2. Recommended actions
        3. Risk mitigation strategies
        """
        
        return query
    
    def _enhance_actions_with_context(
        self,
        base_actions: List[str],
        context: Dict[str, Any]
    ) -> List[str]:
        """تحسين الإجراءات بناء على السياق"""
        enhanced = base_actions.copy()
        
        # Add context-specific actions
        if "asset_history" in context:
            history = context["asset_history"]
            if history.get("past_failures", 0) > 2:
                enhanced.append("⚠️ Review recurring failure pattern")
        
        if "similar_incidents" in context:
            incidents = context["similar_incidents"]
            if len(incidents) > 3:
                enhanced.append("📊 Analyze similar incidents for root cause")
        
        # Add urgency-based actions
        severity = context.get("severity", "")
        if severity == "CRITICAL":
            enhanced.insert(0, "🚨 Immediate action required - escalate to supervisor")
        
        return enhanced
    
    async def _predict_impact(
        self,
        alert: Dict[str, Any],
        context: Dict[str, Any]
    ) -> str:
        """
        التنبؤ بالتأثير
        
        Predicts the potential impact if alert is not addressed.
        """
        severity = alert.get("severity", "").upper()
        alert_type = alert.get("alert_type", "")
        
        # Rule-based impact prediction
        if severity == "CRITICAL":
            if "asset_health" in alert_type:
                return "High risk of equipment failure, potential operational downtime"
            elif "maintenance" in alert_type:
                return "Risk of safety incident, compliance violations possible"
            elif "project" in alert_type:
                return "Significant project delay, cost overruns likely"
            elif "risk" in alert_type:
                return "Critical risk exposure, immediate mitigation required"
            else:
                return "Critical situation requiring immediate attention"
        
        elif severity == "HIGH":
            return "Moderate impact on operations, prompt attention needed"
        
        elif severity == "MEDIUM":
            return "Limited impact, schedule for review within normal timeframe"
        
        else:
            return "Minimal immediate impact, monitor for changes"
    
    def _calculate_urgency(
        self,
        alert: Dict[str, Any],
        context: Dict[str, Any]
    ) -> float:
        """
        حساب درجة الاستعجال (0-1)
        
        Factors:
            - Severity (40%)
            - Recurrence (20%)
            - Impact scope (20%)
            - Time sensitivity (20%)
        """
        score = 0.0
        
        # Severity weight (40%)
        severity = alert.get("severity", "").upper()
        severity_scores = {
            "CRITICAL": 1.0,
            "HIGH": 0.75,
            "MEDIUM": 0.5,
            "LOW": 0.25
        }
        score += severity_scores.get(severity, 0.5) * 0.4
        
        # Recurrence weight (20%)
        similar = len(context.get("similar_incidents", []))
        if similar > 3:
            score += 0.2  # Recurring issue = more urgent
        elif similar > 0:
            score += 0.1
        
        # Impact scope weight (20%)
        if "project_id" in context.get("metadata", {}):
            score += 0.15  # Project alerts affect multiple people
        if "asset_id" in context.get("metadata", {}):
            score += 0.1  # Asset alerts affect operations
        
        # Time sensitivity weight (20%)
        alert_type = alert.get("alert_type", "")
        if "overdue" in alert_type:
            score += 0.2  # Already late
        elif "due" in alert_type:
            score += 0.15  # Due soon
        
        return min(score, 1.0)
    
    def _find_related_alerts(self, alert: Dict[str, Any]) -> List[str]:
        """البحث عن تنبيهات مرتبطة"""
        related = []
        
        # Check cache for similar alerts
        alert_type = alert.get("alert_type")
        metadata = alert.get("metadata", {})
        
        for cached_id, enrichment in self.analysis_cache.items():
            if cached_id == alert.get("alert_id"):
                continue
            
            cached_alert = enrichment.original_alert
            
            # Same type and related entity
            if cached_alert.get("alert_type") == alert_type:
                cached_meta = cached_alert.get("metadata", {})
                
                if ("asset_id" in metadata and 
                    metadata.get("asset_id") == cached_meta.get("asset_id")):
                    related.append(cached_id)
                
                elif ("project_id" in metadata and 
                      metadata.get("project_id") == cached_meta.get("project_id")):
                    related.append(cached_id)
        
        return related[:5]  # Limit to 5 most recent
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HISTORICAL DATA QUERIES (Placeholders)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _get_asset_history(self, asset_id: str) -> Dict[str, Any]:
        """الحصول على تاريخ الأصل"""
        # Placeholder - would query database
        return {
            "asset_id": asset_id,
            "past_failures": 0,
            "maintenance_history": [],
            "health_trend": "stable"
        }
    
    async def _get_project_history(self, project_id: str) -> Dict[str, Any]:
        """الحصول على تاريخ المشروع"""
        # Placeholder - would query database
        return {
            "project_id": project_id,
            "delay_history": [],
            "completion_percentage": 0,
            "risk_level": "low"
        }
    
    async def _find_similar_incidents(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """البحث عن حوادث مماثلة"""
        # Placeholder - would query incident database
        return []
    
    def _create_fallback_enrichment(self, alert: Dict[str, Any]) -> AlertEnrichment:
        """إنشاء إثراء احتياطي عند الفشل"""
        return AlertEnrichment(
            original_alert=alert,
            enriched_context={"error": "Analysis failed"},
            ai_recommendations=alert.get("actions", []),
            impact_prediction="Unable to predict impact",
            urgency_score=0.5,
            related_alerts=[],
            analyzed_at=datetime.now()
        )


# Singleton
_ai_event_engine = None

def get_ai_event_engine() -> AIEventEngine:
    """الحصول على نسخة واحدة من محرك الأحداث الذكي"""
    global _ai_event_engine
    if _ai_event_engine is None:
        _ai_event_engine = AIEventEngine()
    return _ai_event_engine
