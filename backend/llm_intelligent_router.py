"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧠 LLM-POWERED INTELLIGENT QUERY ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Routes user questions through LLM reasoning → Tool selection → API execution → Answer synthesis

Workflow:
1. User question → LLM analyzes intent
2. LLM selects appropriate tool(s)
3. Execute API calls to fetch real data
4. LLM synthesizes natural language answer from data
5. Add thinking delay (2-4 seconds) for natural interaction
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import random
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import asyncpg

try:
    from llm_grok_client import get_llm_client, AVAILABLE_TOOLS
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False

try:
    from ai_model_router import get_ai_router, TaskType
    AI_ROUTER_AVAILABLE = True
except ImportError:
    AI_ROUTER_AVAILABLE = False

logger = logging.getLogger(__name__)


class LLMIntelligentRouter:
    """
    LLM-powered query router with tool orchestration
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.llm_client = get_llm_client() if LLM_AVAILABLE else None
        self.ai_router = get_ai_router() if AI_ROUTER_AVAILABLE else None
    
    async def route_with_llm_reasoning(
        self,
        question: str,
        user_id: str,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Route question using LLM reasoning
        
        Workflow:
        1. Add thinking delay (2-4 sec)
        2. LLM analyzes intent and selects tool
        3. Execute tool (API call)
        4. LLM generates natural answer from data
        
        Args:
            question: User question
            user_id: User ID
            context: Optional conversation context
        
        Returns:
            Dict with answer, metadata, tool_used, processing_time
        """
        start_time = datetime.now()
        
        # Step 1: Thinking delay (2-4 seconds for natural interaction)
        thinking_delay = random.uniform(2.0, 4.0)
        logger.info(f"🤔 Thinking for {thinking_delay:.2f}s...")
        await asyncio.sleep(thinking_delay)
        
        # Step 2: Check if LLM is available
        if not self.llm_client or not self.llm_client.is_available():
            logger.warning("⚠️ LLM not available, falling back to static routing")
            # Fallback to pattern-based routing
            from intelligent_query_router import IntelligentQueryRouter
            router = IntelligentQueryRouter(self.db_pool)
            return await router.route_query(question, user_id)
        
        # Step 3: LLM analyzes intent and selects tool
        logger.info(f"🧠 LLM analyzing question: {question[:100]}...")
        
        tool_names = [t["function"]["name"] for t in AVAILABLE_TOOLS]
        intent_analysis = await self.llm_client.analyze_intent(question, tool_names)
        
        logger.info(f"📋 Intent: {intent_analysis.get('intent')}, "
                   f"Tool: {intent_analysis.get('tool_to_use')}, "
                   f"Confidence: {intent_analysis.get('confidence')}")
        
        # Step 4: Execute tool if selected
        tool_name = intent_analysis.get("tool_to_use")
        tool_result = None
        
        if tool_name:
            logger.info(f"🔧 Executing tool: {tool_name}")
            tool_result = await self._execute_tool(tool_name, intent_analysis.get("parameters", {}))
        else:
            # No specific tool, try to answer from general knowledge
            logger.info("💬 No specific tool needed, generating conversational response")
            tool_result = {"message": "عام - لا يحتاج أداة محددة"}
        
        # Step 5: LLM generates natural language answer from data
        if tool_result:
            logger.info("🎨 LLM synthesizing answer from data...")
            answer = await self.llm_client.generate_answer_with_data(
                question=question,
                data_context=tool_result,
                language="ar"
            )
        else:
            answer = (
                "عذراً، لم أتمكن من الحصول على البيانات المطلوبة. "
                "يرجى المحاولة مرة أخرى أو إعادة صياغة السؤال."
            )
        
        # Calculate processing time
        processing_time_ms = (datetime.now() - start_time).total_seconds() * 1000
        
        logger.info(f"✅ Response generated in {processing_time_ms:.0f}ms")
        
        return {
            "answer": answer,
            "confidence": intent_analysis.get("confidence", 0.7),
            "intent": intent_analysis.get("intent", "unknown"),
            "tool_used": tool_name,
            "tool_result": tool_result,
            "processing_time_ms": processing_time_ms,
            "llm_provider": self.llm_client.provider.value if self.llm_client else "none",
            "metadata": {
                "user_id": user_id,
                "timestamp": datetime.now().isoformat(),
                "reasoning": intent_analysis.get("reasoning", "")
            }
        }
    
    async def _execute_tool(self, tool_name: str, parameters: Dict) -> Optional[Dict]:
        """
        Execute tool (make real API call or database query)
        
        Args:
            tool_name: Name of tool to execute
            parameters: Tool parameters
        
        Returns:
            Tool result data
        """
        try:
            if tool_name == "get_projects":
                return await self._tool_get_projects(parameters)
            
            elif tool_name == "get_high_risk_assets":
                return await self._tool_get_high_risk_assets(parameters)
            
            elif tool_name == "get_urgent_maintenance":
                return await self._tool_get_urgent_maintenance(parameters)
            
            elif tool_name == "generate_report":
                return await self._tool_generate_report(parameters)
            
            else:
                logger.warning(f"⚠️ Unknown tool: {tool_name}")
                return {"error": f"Unknown tool: {tool_name}"}
        
        except Exception as e:
            logger.error(f"❌ Tool execution error ({tool_name}): {e}")
            return {"error": str(e)}
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # TOOL IMPLEMENTATIONS (Real API calls)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _tool_get_projects(self, params: Dict) -> Dict:
        """Get projects from database"""
        status_filter = params.get("status")
        
        async with self.db_pool.acquire() as conn:
            query = "SELECT project_id, project_name, status, created_at FROM workspace.projects"
            
            if status_filter:
                query += f" WHERE status = '{status_filter}'"
            
            query += " ORDER BY created_at DESC LIMIT 20"
            
            rows = await conn.fetch(query)
            
            projects = [dict(row) for row in rows]
            
            return {
                "count": len(projects),
                "projects": projects,
                "filter": status_filter
            }
    
    async def _tool_get_high_risk_assets(self, params: Dict) -> Dict:
        """Get high-risk assets"""
        threshold = params.get("threshold", 0.7)
        
        async with self.db_pool.acquire() as conn:
            # Try intelligence_insights first
            query = """
                SELECT DISTINCT ON (entity_id)
                    entity_id as asset_id,
                    entity_name as asset_name,
                    priority_score,
                    insight_message,
                    detected_at
                FROM intelligence_core.intelligence_insights
                WHERE entity_type = 'asset'
                  AND priority_score >= $1
                  AND status = 'active'
                ORDER BY entity_id, detected_at DESC
                LIMIT 10
            """
            
            rows = await conn.fetch(query, threshold)
            
            if rows:
                assets = [dict(row) for row in rows]
                return {
                    "count": len(assets),
                    "threshold": threshold,
                    "high_risk_assets": assets
                }
            
            # Fallback to workspace.assets
            fallback_query = """
                SELECT asset_id, asset_name, asset_type, status, created_at
                FROM workspace.assets
                WHERE status IN ('critical', 'degraded', 'needs_maintenance')
                ORDER BY created_at DESC
                LIMIT 10
            """
            
            rows = await conn.fetch(fallback_query)
            assets = [dict(row) for row in rows]
            
            return {
                "count": len(assets),
                "message": "عرض الأصول بحاجة لصيانة (لا توجد بيانات مخاطر متقدمة)",
                "assets": assets
            }
    
    async def _tool_get_urgent_maintenance(self, params: Dict) -> Dict:
        """Get urgent maintenance items"""
        async with self.db_pool.acquire() as conn:
            # Check work_orders table
            query = """
                SELECT work_order_number, title, asset_id, priority, status, scheduled_date
                FROM workspace.work_orders
                WHERE priority IN ('high', 'critical')
                  AND status IN ('pending', 'assigned', 'in_progress')
                ORDER BY 
                    CASE priority 
                        WHEN 'critical' THEN 1
                        WHEN 'high' THEN 2
                        ELSE 3
                    END,
                    scheduled_date ASC
                LIMIT 15
            """
            
            rows = await conn.fetch(query)
            
            if rows:
                work_orders = [dict(row) for row in rows]
                return {
                    "count": len(work_orders),
                    "urgent_work_orders": work_orders
                }
            
            # No work orders, return empty state
            return {
                "count": 0,
                "message": "لا توجد أعمال صيانة عاجلة مسجلة حالياً"
            }
    
    async def _tool_generate_report(self, params: Dict) -> Dict:
        """Generate report (simulated - would call actual report API)"""
        report_type = params.get("report_type", "intelligence_summary")
        
        return {
            "report_type": report_type,
            "status": "تم الإنشاء",
            "message": f"تقرير {report_type} جاهز للتحميل",
            "report_id": f"RPT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "download_url": f"/api/v1/reports/{report_type}/latest"
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN ENTRY POINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def route_with_llm(
    question: str,
    user_id: str,
    db_pool: asyncpg.Pool,
    context: Optional[Dict] = None
) -> Dict[str, Any]:
    """
    Main entry point for LLM-powered routing
    
    Args:
        question: User question
        user_id: User ID
        db_pool: Database connection pool
        context: Optional conversation context
    
    Returns:
        Response dict with answer and metadata
    """
    router = LLMIntelligentRouter(db_pool)
    return await router.route_with_llm_reasoning(question, user_id, context)
