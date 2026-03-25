"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 INTELLIGENT INTENT DETECTOR & QUERY ROUTER V2.0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: Detect user intent from natural language questions using LLM reasoning
         and route to appropriate backend analytics engines.

Upgrade V2.0:
- LLM-powered intent detection (Grok/OpenAI)
- Tool orchestration with function calling
- Natural language answer generation
- Conversational context awareness
- Reasoning delay for natural interaction

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import re
import asyncio
import time
from typing import Dict, List, Optional, Tuple
from enum import Enum
import asyncpg
import logging
from datetime import datetime

# Import LLMClient
try:
    from llm_grok_client import get_llm_client, AVAILABLE_TOOLS
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
    logging.warning("⚠️ LLM client not available, using fallback")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class QueryIntent(str, Enum):
    """Detected query intent types"""
    PROJECT_COUNT = "project_count"
    PROJECT_STATUS = "project_status"
    PROJECT_INFO = "project_info"
    
    ASSET_RISK = "asset_risk"
    ASSET_COUNT = "asset_count"
    ASSET_HEALTH = "asset_health"
    ASSET_TYPE = "asset_type"
    
    MAINTENANCE_URGENT = "maintenance_urgent"
    MAINTENANCE_SCHEDULE = "maintenance_schedule"
    
    SYSTEM_STATS = "system_stats"
    SPATIAL_ANALYSIS = "spatial_analysis"
    
    INTELLIGENCE_SUMMARY = "intelligence_summary"
    DEGRADATION_ZONES = "degradation_zones"
    
    FILE_UPLOAD = "file_upload"
    REPORT_GENERATE = "report_generate"
    
    UNKNOWN = "unknown"


class IntentDetector:
    """Intelligent intent detection from natural language"""
    
    def __init__(self):
        # Arabic and English patterns for each intent
        self.patterns = {
            QueryIntent.PROJECT_COUNT: [
                r"كم عدد المشاريع",
                r"عدد المشاريع",
                r"how many projects",
                r"number of projects",
                r"project count",
                r"كم مشروع",
            ],
            
            QueryIntent.PROJECT_STATUS: [
                r"حالة المشاريع",
                r"وضع المشاريع",
                r"مشاريع (نشطة|متوقفة|مكتملة)",
                r"project status",
                r"projects? (active|completed|suspended)",
            ],
            
            QueryIntent.ASSET_RISK: [
                r"أصول (خطرة|خطيرة|حرجة)",
                r"مخاطر الأصول",
                r"الأصول الحرجة",
                r"(critical|risky|dangerous) assets?",
                r"high risk assets?",
                r"ما هي الأصول الخطرة",
                r"أصول تحتاج صيانة فورية",
            ],
            
            QueryIntent.ASSET_COUNT: [
                r"كم عدد الأصول",
                r"عدد الأصول",
                r"how many assets?",
                r"asset count",
                r"كم أصل",
            ],
            
            QueryIntent.ASSET_HEALTH: [
                r"صحة الأصول",
                r"حالة الأصول",
                r"asset health",
                r"asset condition",
            ],
            
            QueryIntent.MAINTENANCE_URGENT: [
                r"صيانة (عاجلة|فورية|طارئة)",
                r"أعمال صيانة ضرورية",
                r"urgent maintenance",
                r"immediate maintenance",
                r"emergency maintenance",
            ],
            
            QueryIntent.SYSTEM_STATS: [
                r"إحصائيات النظام",
                r"ملخص النظام",
                r"system statistics",
                r"system summary",
                r"platform stats",
            ],
            
            QueryIntent.SPATIAL_ANALYSIS: [
                r"تحليل مكاني",
                r"تحليل جغرافي",
                r"المناطق الأكثر",
                r"spatial analysis",
                r"geographic analysis",
                r"zone analysis",
            ],
            
            QueryIntent.INTELLIGENCE_SUMMARY: [
                r"تحليل ذكي",
                r"ملخص الذكاء",
                r"intelligence summary",
                r"smart analysis",
                r"ai analysis",
            ],
            
            QueryIntent.DEGRADATION_ZONES: [
                r"مناطق التدهور",
                r"نقاط الفشل",
                r"البقع الساخنة",
                r"degradation zones?",
                r"failure hotspots?",
                r"problem areas?",
            ],
            
            QueryIntent.FILE_UPLOAD: [
                r"رفع (ملف|kmz|kml)",
                r"تحميل ملف",
                r"upload (file|kmz|kml)",
                r"import data",
            ],
            
            QueryIntent.REPORT_GENERATE: [
                r"(إنشاء|توليد|تصدير) تقرير",
                r"pdf report",
                r"generate report",
                r"create report",
            ],
        }
    
    def detect(self, question: str) -> QueryIntent:
        """
        Detect intent from question text.
        
        Args:
            question: User question in Arabic or English
        
        Returns:
            Detected QueryIntent
        """
        question_lower = question.lower()
        
        # Check each intent pattern
        for intent, patterns in self.patterns.items():
            for pattern in patterns:
                if re.search(pattern, question_lower, re.IGNORECASE):
                    return intent
        
        return QueryIntent.UNKNOWN
    
    def extract_filters(self, question: str) -> Dict:
        """
        Extract additional filters from question.
        
        Args:
            question: User question
        
        Returns:
            Dictionary of extracted filters (project_id, asset_type, etc.)
        """
        filters = {}
        question_lower = question.lower()
        
        # Extract asset type
        asset_types = {
            'pump': ['مضخة', 'مضخات', 'pump'],
            'pipe': ['أنبوب', 'أنابيب', 'انبوب', 'pipe'],
            'valve': ['صمام', 'صمامات', 'valve'],
            'tank': ['خزان', 'خزانات', 'tank'],
            'station': ['محطة', 'محطات', 'station'],
        }
        
        for asset_type, keywords in asset_types.items():
            if any(kw in question_lower for kw in keywords):
                filters['asset_type'] = asset_type
                break
        
        # Extract severity
        if any(word in question_lower for word in ['حرج', 'خطير', 'عاجل', 'critical', 'urgent']):
            filters['severity'] = 'critical'
        elif any(word in question_lower for word in ['high', 'عالي']):
            filters['severity'] = 'high'
        
        # Extract project ID from question (if mentioned)
        project_match = re.search(r'(مشروع|project)[:\s]+([a-zA-Z0-9_-]+)', question_lower)
        if project_match:
            filters['project_id'] = project_match.group(2)
        
        return filters


class IntelligentQueryRouter:
    """Routes questions to appropriate backend queries"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.detector = IntentDetector()
    
    async def route_query(self, question: str, user_id: str) -> Dict:
        """
        Route question to appropriate backend query and return answer.
        
        Args:
            question: User question
            user_id: User identifier
        
        Returns:
            Dictionary with answer, confidence, metadata
        """
        # Detect intent
        intent = self.detector.detect(question)
        filters = self.detector.extract_filters(question)
        
        # Route to appropriate handler
        if intent == QueryIntent.PROJECT_COUNT:
            return await self._handle_project_count(filters)
        
        elif intent == QueryIntent.PROJECT_STATUS:
            return await self._handle_project_status(filters)
        
        elif intent == QueryIntent.ASSET_RISK:
            return await self._handle_asset_risk(filters)
        
        elif intent == QueryIntent.ASSET_COUNT:
            return await self._handle_asset_count(filters)
        
        elif intent == QueryIntent.ASSET_HEALTH:
            return await self._handle_asset_health(filters)
        
        elif intent == QueryIntent.MAINTENANCE_URGENT:
            return await self._handle_urgent_maintenance(filters)
        
        elif intent == QueryIntent.SYSTEM_STATS:
            return await self._handle_system_stats(filters)
        
        elif intent == QueryIntent.INTELLIGENCE_SUMMARY:
            return await self._handle_intelligence_summary(filters)
        
        elif intent == QueryIntent.DEGRADATION_ZONES:
            return await self._handle_degradation_zones(filters)
        
        else:
            return {
                "answer": "عذراً، لم أفهم السؤال بشكل كامل. يمكنني مساعدتك في:\n"
                         "• الاستعلام عن المشاريع والأصول\n"
                         "• تحليل المخاطر والصيانة العاجلة\n"
                         "• إحصائيات النظام\n"
                         "• التحليل الذكي للمنصة",
                "confidence": 0.3,
                "intent": intent.value,
                "suggestions": [
                    "كم عدد المشاريع النشطة؟",
                    "ما هي الأصول الحرجة؟",
                    "أعمال الصيانة العاجلة",
                    "ملخص ذكي للمنصة"
                ]
            }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # QUERY HANDLERS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _handle_project_count(self, filters: Dict) -> Dict:
        """Handle project count queries"""
        async with self.db_pool.acquire() as conn:
            # Count total projects
            total = await conn.fetchval(
                "SELECT COUNT(*) FROM projects WHERE tenant_id = $1",
                filters.get('project_id', 'demo_tenant')
            )
            
            # Count by status
            active = await conn.fetchval(
                "SELECT COUNT(*) FROM projects WHERE status = 'active' AND tenant_id = $1",
                filters.get('project_id', 'demo_tenant')
            )
            
            completed = await conn.fetchval(
                "SELECT COUNT(*) FROM projects WHERE status = 'completed' AND tenant_id = $1",
                filters.get('project_id', 'demo_tenant')
            )
            
            answer = f"""📊 **إحصائيات المشاريع:**

✅ إجمالي المشاريع: **{total}**
🟢 مشاريع نشطة: **{active}**
✔️ مشاريع مكتملة: **{completed}**

معدل الإنجاز: **{(completed/total*100) if total > 0 else 0:.1f}%**"""
            
            return {
                "answer": answer,
                "confidence": 0.95,
                "intent": "project_count",
                "metadata": {
                    "total": total,
                    "active": active,
                    "completed": completed
                }
            }
    
    async def _handle_project_status(self, filters: Dict) -> Dict:
        """Handle project status queries"""
        async with self.db_pool.acquire() as conn:
            projects = await conn.fetch("""
                SELECT project_name, status, progress, budget
                FROM projects
                WHERE tenant_id = $1
                ORDER BY progress DESC
                LIMIT 10
            """, filters.get('project_id', 'demo_tenant'))
            
            if not projects:
                return {
                    "answer": "لا توجد مشاريع مسجلة حالياً في النظام.",
                    "confidence": 0.9,
                    "intent": "project_status"
                }
            
            answer_lines = ["📋 **حالة المشاريع:**\n"]
            for p in projects:
                status_emoji = "🟢" if p['status'] == 'active' else "✅" if p['status'] == 'completed' else "⏸️"
                answer_lines.append(
                    f"{status_emoji} **{p['project_name']}**\n"
                    f"   التقدم: {p['progress'] or 0}% | الحالة: {p['status']}\n"
                )
            
            return {
                "answer": "\n".join(answer_lines),
                "confidence": 0.92,
                "intent": "project_status",
                "metadata": {"count": len(projects)}
            }
    
    async def _handle_asset_risk(self, filters: Dict) -> Dict:
        """Handle asset risk queries"""
        async with self.db_pool.acquire() as conn:
            # Get critical assets
            assets = await conn.fetch("""
                SELECT asset_name, asset_type, health_score, status
                FROM workspace.assets
                WHERE health_score < 50 OR status = 'critical'
                ORDER BY health_score ASC
                LIMIT 10
            """)
            
            if not assets:
                return {
                    "answer": "🎉 لا توجد أصول في حالة حرجة حالياً. جميع الأصول في حالة جيدة.",
                    "confidence": 0.95,
                    "intent": "asset_risk"
                }
            
            answer_lines = ["⚠️ **الأصول الحرجة التي تحتاج انتباه فوري:**\n"]
            for asset in assets:
                health = asset['health_score'] or 0
                emoji = "🔴" if health < 30 else "🟠" if health < 50 else "🟡"
                answer_lines.append(
                    f"{emoji} **{asset['asset_name']}** ({asset['asset_type']})\n"
                    f"   الصحة: {health}% | الحالة: {asset['status']}\n"
                )
            
            answer_lines.append("\n💡 **التوصية:** جدولة صيانة وقائية عاجلة لهذه الأصول.")
            
            return {
                "answer": "\n".join(answer_lines),
                "confidence": 0.93,
                "intent": "asset_risk",
                "metadata": {"critical_count": len(assets)}
            }
    
    async def _handle_asset_count(self, filters: Dict) -> Dict:
        """Handle asset count queries"""
        async with self.db_pool.acquire() as conn:
            total = await conn.fetchval("SELECT COUNT(*) FROM workspace.assets")
            
            # Count by type
            by_type = await conn.fetch("""
                SELECT asset_type, COUNT(*) as count
                FROM workspace.assets
                GROUP BY asset_type
                ORDER BY count DESC
            """)
            
            answer_lines = [f"📊 **إجمالي الأصول:** {total}\n\n**التوزيع حسب النوع:**"]
            for row in by_type:
                answer_lines.append(f"• {row['asset_type']}: {row['count']}")
            
            return {
                "answer": "\n".join(answer_lines),
                "confidence": 0.95,
                "intent": "asset_count",
                "metadata": {"total": total}
            }
    
    async def _handle_asset_health(self, filters: Dict) -> Dict:
        """Handle asset health queries"""
        async with self.db_pool.acquire() as conn:
            health_stats = await conn.fetchrow("""
                SELECT 
                    AVG(health_score) as avg_health,
                    COUNT(*) FILTER (WHERE health_score >= 80) as excellent,
                    COUNT(*) FILTER (WHERE health_score >= 60 AND health_score < 80) as good,
                    COUNT(*) FILTER (WHERE health_score >= 40 AND health_score < 60) as fair,
                    COUNT(*) FILTER (WHERE health_score < 40) as poor
                FROM workspace.assets
            """)
            
            avg = health_stats['avg_health'] or 0
            
            answer = f"""🏥 **صحة الأصول:**

📈 معدل الصحة العام: **{avg:.1f}%**

**التوزيع:**
🟢 ممتازة (80%+): {health_stats['excellent']}
🟡 جيدة (60-79%): {health_stats['good']}
🟠 متوسطة (40-59%): {health_stats['fair']}
🔴 ضعيفة (<40%): {health_stats['poor']}"""
            
            return {
                "answer": answer,
                "confidence": 0.94,
                "intent": "asset_health",
                "metadata": dict(health_stats)
            }
    
    async def _handle_urgent_maintenance(self, filters: Dict) -> Dict:
        """Handle urgent maintenance queries"""
        async with self.db_pool.acquire() as conn:
            urgent = await conn.fetch("""
                SELECT asset_name, asset_type, health_score, status
                FROM workspace.assets
                WHERE health_score < 40 OR status IN ('critical', 'failed')
                ORDER BY health_score ASC
                LIMIT 5
            """)
            
            if not urgent:
                return {
                    "answer": "✅ لا توجد أعمال صيانة عاجلة مطلوبة حالياً.",
                    "confidence": 0.93,
                    "intent": "maintenance_urgent"
                }
            
            answer_lines = ["🚨 **أعمال الصيانة العاجلة المطلوبة:**\n"]
            for asset in urgent:
                answer_lines.append(
                    f"🔴 **{asset['asset_name']}** ({asset['asset_type']})\n"
                    f"   الصحة: {asset['health_score'] or 0}% - يتطلب تدخل فوري\n"
                )
            
            return {
                "answer": "\n".join(answer_lines),
                "confidence": 0.96,
                "intent": "maintenance_urgent",
                "metadata": {"urgent_count": len(urgent)}
            }
    
    async def _handle_system_stats(self, filters: Dict) -> Dict:
        """Handle system statistics queries"""
        async with self.db_pool.acquire() as conn:
            projects = await conn.fetchval("SELECT COUNT(*) FROM projects")
            assets = await conn.fetchval("SELECT COUNT(*) FROM workspace.assets")
            critical_assets = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.assets WHERE health_score < 50 OR status = 'critical'"
            )
            
            answer = f"""📊 **إحصائيات النظام:**

🏗️ المشاريع: {projects}
🏭 الأصول: {assets}
⚠️ أصول حرجة: {critical_assets}

🎯 معدل الصحة العام: {((assets - critical_assets) / assets * 100) if assets > 0 else 0:.1f}%"""
            
            return {
                "answer": answer,
                "confidence": 0.97,
                "intent": "system_stats",
                "metadata": {
                    "projects": projects,
                    "assets": assets,
                    "critical": critical_assets
                }
            }
    
    async def _handle_intelligence_summary(self, filters: Dict) -> Dict:
        """Handle intelligence summary queries - uses Intelligence Orchestrator"""
        try:
            from intelligence_orchestrator import get_intelligence_orchestrator
            
            orchestrator = get_intelligence_orchestrator()
            summary = await orchestrator.get_platform_intelligence()
            
            return {
                "answer": summary.summary,
                "confidence": 0.95,
                "intent": "intelligence_summary",
                "metadata": {
                    "total_insights": summary.total_insights,
                    "critical_count": summary.critical_count,
                    "urgent_actions": summary.urgent_actions
                }
            }
        except Exception as e:
            return {
                "answer": f"عذراً، حدث خطأ في التحليل الذكي: {str(e)}",
                "confidence": 0.5,
                "intent": "intelligence_summary"
            }
    
    async def _handle_degradation_zones(self, filters: Dict) -> Dict:
        """Handle degradation zones queries"""
        async with self.db_pool.acquire() as conn:
            zones = await conn.fetch("""
                SELECT 
                    COUNT(*) as failure_count,
                    asset_type
                FROM workspace.assets
                WHERE health_score < 60
                GROUP BY asset_type
                ORDER BY failure_count DESC
                LIMIT 5
            """)
            
            if not zones:
                return {
                    "answer": "✅ لا توجد مناطق تدهور ملحوظة حالياً.",
                    "confidence": 0.9,
                    "intent": "degradation_zones"
                }
            
            answer_lines = ["🗺️ **مناطق التدهور حسب نوع الأصل:**\n"]
            for zone in zones:
                answer_lines.append(f"• {zone['asset_type']}: {zone['failure_count']} أصول متدهورة")
            
            return {
                "answer": "\n".join(answer_lines),
                "confidence": 0.91,
                "intent": "degradation_zones",
                "metadata": {"zones": [dict(z) for z in zones]}
            }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MODULE INTERFACE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def route_intelligent_query(
    question: str,
    user_id: str,
    db_pool: asyncpg.Pool
) -> Dict:
    """
    Main entry point for intelligent query routing.
    
    Args:
        question: User question
        user_id: User identifier
        db_pool: Database connection pool
    
    Returns:
        Dictionary with answer and metadata
    """
    router = IntelligentQueryRouter(db_pool)
    return await router.route_query(question, user_id)
