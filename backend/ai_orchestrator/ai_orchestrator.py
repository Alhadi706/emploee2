"""
AI Orchestrator - منسق الذكاء الاصطناعي المركزي
================================================

Central AI orchestration layer that coordinates all AI operations.

Flow:
    User Request
    → Intent Detection (intent_engine)
    → Task Planning (task_planner)
    → Execution (execution_engine)
    → Response Synthesis (LLM)
    → Unified Response

Features:
    - Unified request/response format
    - Multi-tool coordination
    - LLM integration (Groq/DeepSeek)
    - Error handling and recovery
    - Comprehensive logging
"""

import logging
import time
from typing import Dict, Any, Optional
import traceback

from .intent_engine import get_intent_engine, IntentType
from .task_planner import get_task_planner
from .execution_engine import get_execution_engine
from .tool_registry import get_tool_registry

logger = logging.getLogger(__name__)


class AIOrchestrator:
    """
    منسق الذكاء الاصطناعي المركزي
    
    Main coordination layer for all AI operations.
    """
    
    def __init__(self, db_pool=None, llm_router=None):
        """
        Initialize orchestrator
        
        Args:
            db_pool: Database connection pool
            llm_router: LLM router for NLG
        """
        self.db_pool = db_pool
        self.llm_router = llm_router
        
        # Initialize engines
        self.intent_engine = get_intent_engine()
        self.task_planner = get_task_planner()
        self.execution_engine = get_execution_engine(db_pool, llm_router)
        self.tool_registry = get_tool_registry()
        
        logger.info("🎭 AI Orchestrator initialized with all engines")
    
    async def process(
        self,
        question: str,
        user_id: str = "anonymous",
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        معالجة طلب المستخدم - النقطة المركزية لجميع طلبات AI
        
        Args:
            question: سؤال المستخدم
            user_id: معرف المستخدم
            context: سياق إضافي
        
        Returns:
            Dict with unified response format:
            {
                "response": str,
                "actions": List[Dict],
                "map_commands": List[Dict],
                "data": Dict,
                "metadata": Dict
            }
        """
        start_time = time.time()
        context = context or {}
        context["user_id"] = user_id
        context["question"] = question  # For LLM fallback
        
        logger.info(f"🎭 [ORCHESTRATOR] Processing request from user {user_id}: {question[:80]}")
        
        try:
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # STAGE 1: INTENT DETECTION
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            
            intent = self.intent_engine.detect(question, context)
            logger.info(f"🎯 Intent detected: {intent.intent_type.value} (confidence: {intent.confidence:.2f})")

            # Intent trace for downstream synthesizer/debug path
            context["matched_keywords"] = (intent.metadata or {}).get("matched_keywords") or [
                (intent.metadata or {}).get("match")
            ] if (intent.metadata or {}).get("match") else []
            if (intent.metadata or {}).get("unmapped_domain"):
                context["unmapped_domain"] = (intent.metadata or {}).get("unmapped_domain")
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # STAGE 2: TASK PLANNING
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            
            plan = self.task_planner.plan(intent, context)
            logger.info(f"📋 Execution plan created: {plan.strategy.value} with {len(plan.steps)} steps")
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # STAGE 3: EXECUTION WITH SYNTHESIS
            # NEW FLOW: Tool → LLM Synthesis → Natural Response
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            
            # Get or create conversation context
            from .conversation_context import get_session_manager
            session_manager = get_session_manager()
            session_id = context.get("session_id", f"session_{user_id}")
            conversation_context = session_manager.get_or_create_session(session_id)
            
            # Add conversation context to execution context
            context["conversation_context"] = conversation_context
            
            # Check if this is a follow-up query
            follow_up_resolution = conversation_context.resolve_follow_up(question)
            if follow_up_resolution["is_follow_up"]:
                logger.info(f"💬 [ORCHESTRATOR] Follow-up detected: {follow_up_resolution['suggested_intent']}")
                # Merge previous data if needed
                if follow_up_resolution["previous_data"]:
                    context["previous_data"] = follow_up_resolution["previous_data"]
            
            # Execute with synthesis (NEW)
            synthesis_result = await self.execution_engine.execute_with_synthesis(
                plan=plan,
                user_query=question,
                context=context
            )
            
            logger.info(f"⚙️ Execution & synthesis completed: success={synthesis_result.get('success')}")
            
            # Store turn in conversation context
            conversation_context.add_turn(
                query=question,
                response=synthesis_result.get("answer", ""),  # Changed from "response"
                tool_data=synthesis_result.get("data", {}),
                entities=intent.entities,
                intent=intent.intent_type.value
            )
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # STAGE 4: UNIFIED RESPONSE (SIMPLIFIED - LLM-ONLY)
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            
            total_time = (time.time() - start_time) * 1000
            
            # NEW: Simplified response format - NO templates
            unified_response = {
                "response": synthesis_result.get("answer", "عذراً، لم أتمكن من توليد رد."),
                "confidence": synthesis_result.get("confidence", 0.0),
                "source": synthesis_result.get("source", "llm"),
                "actions": synthesis_result.get("map_actions", []) or [],
                "map_commands": synthesis_result.get("map_actions", []) or [],
                "data": synthesis_result.get("data", {}),
                "metadata": {
                    "intent": intent.intent_type.value,
                    "intent_confidence": intent.confidence,
                    "matched_keywords": context.get("matched_keywords", []),
                    "execution_success": synthesis_result.get("success", True),
                    "tools_used": intent.suggested_tools,
                    "processing_time_ms": round(total_time, 2),
                    "llm_used": synthesis_result.get("metadata", {}).get("llm_used", True),
                    "template_used": False,  # Always False now
                    **plan.metadata,
                    **synthesis_result.get("metadata", {})
                }
            }
            
            logger.info(f"✅ [ORCHESTRATOR] Request complete in {total_time:.2f}ms (source: {unified_response['source']})")
            return unified_response
        
        except Exception as e:
            error_msg = f"Orchestration failed: {str(e)}"
            logger.error(f"❌ {error_msg}")
            logger.error(traceback.format_exc())
            
            return {
                "response": f"عذراً، حدث خطأ أثناء معالجة طلبك: {str(e)}",
                "actions": [],
                "map_commands": [],
                "data": {},
                "metadata": {
                    "error": error_msg,
                    "processing_time_ms": (time.time() - start_time) * 1000
                }
            }
    
    async def _synthesize_response(
        self,
        question: str,
        intent,
        plan,
        execution_result,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        تجميع الإجابة النهائية
        
        Uses:
        1. Static responses for greetings/help
        2. LLM for unknown intents (NEW: direct LLM routing)
        3. Template-based for simple queries
        4. LLM for complex synthesis
        """
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # PRIORITY 1: UNKNOWN INTENT → Direct LLM (NEW FIX)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        if intent.intent_type == IntentType.UNKNOWN:
            logger.info("🔮 [ORCHESTRATOR] Unknown intent detected → Routing to LLM")
            if self.llm_router:
                try:
                    return await self._llm_general_query(question, context)
                except Exception as e:
                    logger.error(f"❌ LLM general query failed: {e}")
                    # Fallback to suggestions
                    return {
                        "text": "عذراً، لم أتمكن من فهم سؤالك بشكل دقيق. جرب إعادة صياغته أو اختر أحد الأسئلة التالية:",
                        "actions": [],
                        "map_commands": [],
                        "llm_provider": "fallback"
                    }
            else:
                logger.warning("⚠️ LLM router not available for unknown intent")
                return {
                    "text": "عذراً، لم أتمكن من فهم سؤالك. يرجى المحاولة بطريقة مختلفة.",
                    "actions": [],
                    "map_commands": [],
                    "llm_provider": "none"
                }

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # PHASE POLICY-MEM: PROCEDURE INTENT → pass to execution
        # (policy_memory_check happens inside execute_with_synthesis)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        if intent.intent_type == IntentType.PROCEDURE:
            logger.info("📋 [ORCHESTRATOR] Procedure intent → forwarding to execution (policy_memory check)")
            # Falls through to normal execution flow below;
            # _check_policy_memory in ExecutionEngine handles the actual lookup.
        
        # Handle static responses
        if intent.intent_type == IntentType.GREETING:
            return {
                "text": "مرحباً! 👋 أنا مساعدك الذكي لنظام إدارة المدن. كيف يمكنني مساعدتك اليوم؟",
                "actions": [],
                "map_commands": [],
                "llm_provider": "static"
            }
        
        if intent.intent_type == IntentType.HELP:
            capabilities = self._get_capabilities()
            return {
                "text": f"""أنا مساعدك الذكي لنظام إدارة المدن والبنية التحتية 🏙️

يمكنني مساعدتك في:

📊 **الاستعلامات**
   • عدد المشاريع والأصول
   • حالة الصيانة الدورية
   • صحة الأصول والأنظمة

📈 **التحليلات**
   • تحليل GIS والخرائط
   • إحصائيات النظام
   • لوحات التحكم التحليلية

📄 **التقارير**
   • تقارير المشاريع
   • تقارير الأصول والمعدات
   • تقارير الصيانة

جرب أن تسألني: "كم عدد المشاريع النشطة؟" أو "ما هي الأصول الحرجة؟"
""",
                "actions": [],
                "map_commands": [],
                "llm_provider": "static"
            }
        
        # Handle execution failures
        if not execution_result.success:
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # 🔥 Check if LLM fallback was used
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            if execution_result.data and execution_result.data.get("llm_fallback"):
                logger.info("🔥 [RESPONSE_SYNTHESIS] Using LLM fallback explanation")
                print(f"🔥 RESPONSE MODE: grok_fallback")
                return {
                    "text": execution_result.data.get("explanation", "يبدو أن البيانات المطلوبة غير متاحة حالياً."),
                    "actions": [],
                    "map_commands": [],
                    "llm_provider": "groq",
                    "mode": "grok_fallback",
                    "confidence": 0.85,
                    "metadata": {
                        "tool_failed": True,
                        "llm_fallback_triggered": True
                    }
                }
            
            # Otherwise, show raw error
            error_summary = "\n".join(execution_result.errors[:3])  # Show first 3 errors
            logger.warning(f"⚠️ [RESPONSE_SYNTHESIS] Returning raw error (no fallback)")
            return {
                "text": f"عذراً، لم أتمكن من تنفيذ العملية:\n\n{error_summary}",
                "actions": [],
                "map_commands": [],
                "llm_provider": "error",
                "mode": "error"
            }
        
        # Template-based synthesis for successful queries
        if intent.intent_type == IntentType.QUERY and execution_result.success:
            return self._template_synthesis(question, execution_result.data, intent)
        
        # LLM-powered synthesis for complex cases
        if self.llm_router and plan.metadata.get("requires_llm"):
            return await self._llm_synthesis(question, execution_result.data, context)
        
        # Default: data-driven response
        return {
            "text": self._format_data_response(execution_result.data, intent),
            "actions": [],
            "map_commands": [],
            "llm_provider": "template"
        }
    
    def _template_synthesis(self, question: str, data: Dict[str, Any], intent) -> Dict[str, Any]:
        """Template-based response generation"""
        
        # Extract main data
        result_keys = list(data.keys())
        if not result_keys:
            return {
                "text": "لم أجد بيانات متاحة للإجابة على سؤالك.",
                "actions": [],
                "map_commands": []
            }
        
        main_data = data[result_keys[0]]
        
        # Format based on data type
        if isinstance(main_data, dict):
            if "total" in main_data:
                count = main_data["total"]
                entity = intent.entities.get("target", "العناصر")
                return {
                    "text": f"✅ يوجد **{count}** {entity} في النظام.",
                    "actions": [],
                    "map_commands": []
                }
            elif "message" in main_data:
                return {
                    "text": main_data["message"],
                    "actions": [],
                    "map_commands": []
                }
        
        # Fallback
        return {
            "text": f"تم العثور على النتائج: {main_data}",
            "actions": [],
            "map_commands": []
        }
    
    async def _llm_synthesis(self, question: str, data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """LLM-powered response synthesis"""
        try:
            if not self.llm_router:
                return {"text": "LLM غير متاح حالياً", "actions": [], "map_commands": []}
            
            # Use LLM router to synthesize natural response
            from ai_model_router import TaskType
            
            prompt = f"""بناءً على البيانات التالية، أجب على سؤال المستخدم بشكل طبيعي وواضح:

سؤال المستخدم: {question}

البيانات المتاحة:
{data}

قدم إجابة واضحة ومفيدة بالعربية."""
            
            llm_response = await self.llm_router.generate(
                prompt=prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=300
            )
            
            return {
                "text": llm_response.get("response", "عذراً، لم أتمكن من صياغة الإجابة"),
                "actions": [],
                "map_commands": [],
                "llm_provider": llm_response.get("provider", "unknown")
            }
        
        except Exception as e:
            logger.error(f"LLM synthesis failed: {e}")
            return {"text": self._format_data_response(data, None), "actions": [], "map_commands": []}
    
    async def _llm_general_query(self, question: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        LLM-powered general query handling (NEW)
        Used when intent is UNKNOWN - sends query directly to LLM
        """
        try:
            logger.info(f"🧠 [LLM_GENERAL] Processing query: {question[:100]}...")
            
            from ai_model_router import TaskType
            
            # Create context-aware prompt
            user_id = context.get("user_id", "anonymous")
            
            prompt = f"""أنت مساعد تحليلي تشغيلي لبلدية طرابلس، متخصص في تحليل البيانات المكانية والمالية وإدارة المشاريع.

سؤال المستخدم: {question}

قدم إجابة واضحة ومفيدة بالعربية. تحدث بأسلوب بشري مهني، وابدأ مباشرة بالمعلومة المطلوبة دون مقدمة هوية."""
            
            llm_response = await self.llm_router.generate(
                prompt=prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=500
            )
            
            answer_text = llm_response.get("response", "عذراً، لم أتمكن من معالجة سؤالك")
            provider = llm_response.get("provider", "groq")
            
            logger.info(f"✅ [LLM_GENERAL] Generated response using {provider}")
            
            return {
                "text": answer_text,
                "actions": [],
                "map_commands": [],
                "llm_provider": provider
            }
        
        except Exception as e:
            logger.error(f"❌ [LLM_GENERAL] Failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            return {
                "text": "عذراً، واجهت مشكلة في معالجة سؤالك. يرجى المحاولة مرة أخرى أو إعادة صياغة السؤال.",
                "actions": [],
                "map_commands": [],
                "llm_provider": "error"
            }
    
    def _format_data_response(self, data: Dict[str, Any], intent) -> str:
        """Format data into readable text"""
        if not data:
            return "لا توجد بيانات متاحة."
        
        # Simple JSON-like formatting
        lines = []
        for key, value in data.items():
            if isinstance(value, dict):
                lines.append(f"**{key}:**")
                for k, v in value.items():
                    lines.append(f"  • {k}: {v}")
            else:
                lines.append(f"• {key}: {value}")
        
        return "\n".join(lines)
    
    def _get_capabilities(self) -> Dict[str, Any]:
        """Get system capabilities"""
        tools = self.tool_registry.list_all()
        return {
            "total_tools": len(tools),
            "categories": list(set(t["category"] for t in tools)),
            "tools": tools
        }


# Singleton
_orchestrator = None

def get_orchestrator(db_pool=None, llm_router=None) -> AIOrchestrator:
    """الحصول على نسخة واحدة من المنسق"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AIOrchestrator(db_pool, llm_router)
    return _orchestrator
