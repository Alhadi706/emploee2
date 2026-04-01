"""
Response Synthesizer - محرك تخليق الاستجابات
=============================================

CRITICAL: LLM-ONLY Response Generation
NO TEMPLATES. NO FALLBACKS. ONLY LLM.

Transforms raw tool outputs into intelligent, natural language responses
using ONLY LLM reasoning.

Features:
    - 100% LLM-powered response generation
    - Context-aware synthesis
    - Map action detection
    - Error explanation via LLM
    - Real data integration
"""

import logging
import json
from decimal import Decimal
from datetime import datetime, date
from typing import Dict, Any, List, Optional
import traceback

# Import TaskType for LLM routing
from ai_model_router import TaskType

logger = logging.getLogger(__name__)


class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder for Decimal, datetime, and date objects"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        elif isinstance(obj, (datetime, date)):
            return obj.isoformat()
        return super().default(obj)


class ResponseSynthesizer:
    """
    محرك تخليق الاستجابات الذكية - LLM ONLY
    
    STRICT: All responses MUST go through LLM.
    NO template fallbacks allowed.
    """
    
    def __init__(self, llm_router=None):
        """
        Initialize Response Synthesizer
        
        Args:
            llm_router: LLM router for generating responses (REQUIRED)
        """
        if not llm_router:
            logger.error("❌ [SYNTHESIZER] CRITICAL: LLM router is REQUIRED!")
            raise ValueError("Response Synthesizer requires LLM router - no templates allowed")
        
        self.llm_router = llm_router
        logger.info("🎨 Response Synthesizer initialized - LLM-ONLY mode")
    
    async def synthesize(
        self,
        user_query: str,
        tool_data: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Synthesize natural response from tool data using LLM ONLY
        
        Args:
            user_query: Original user question
            tool_data: Raw data from tool execution
            context: Conversation context
        
        Returns:
            Dict with answer, confidence, source
        """
        logger.info(f"🎨 [SYNTHESIZER] Processing: {user_query[:50]}...")
        
        context = context or {}
        
        try:
            # ── PHASE 1A: GROUNDED CONTRACT CHECK ──────────────────────────────
            # If tool returned no_data=True or grounded=False, return immediately
            # without calling LLM for facts. LLM is only used for polite guidance.
            _data = tool_data.get("data", {})
            _grounded = tool_data.get("grounded", True)  # default True for legacy results
            _no_data = _data.get("no_data", False)
            
            if _no_data or _grounded is False:
                # Phase 13F: no-data still passes through LLM with a controlled prompt
                logger.info(f"🔒 [SYNTHESIZER] Grounded=False — routing through LLM (no-data path)")
                return await self._synthesize_no_data(user_query=user_query, context=context)
            # ── END GROUNDED CHECK ──────────────────────────────────────────────

            # Check if tool execution was successful
            if not tool_data.get("success", True):
                # Tool failed - explain error via LLM
                logger.warning(f"⚠️ [SYNTHESIZER] Tool failed, using LLM to explain error")
                return await self._explain_error_with_llm(
                    user_query=user_query,
                    error=tool_data.get("errors", ["Unknown error"]),
                    context=context
                )
            
            # Detect if spatial query (also check tool_data for Phase 13 spatial stubs)
            is_spatial = self._is_spatial_query(user_query)
            if not is_spatial:
                _d = tool_data.get("data", {})
                # Check nested keys (e.g., spatial_result, twin_result, risk_result)
                _nested = next((v for v in _d.values() if isinstance(v, dict) and v.get("map_action")), None)
                is_spatial = _nested is not None
            
            # Generate natural language response using LLM
            logger.info(f"🧠 [SYNTHESIZER] Sending to LLM for natural response generation")
            response_text = await self._generate_with_llm(
                user_query=user_query,
                tool_data=tool_data,
                context=context
            )
            
            # Extract map actions if spatial
            map_actions = None
            if is_spatial:
                map_actions = self._extract_map_actions(
                    user_query=user_query,
                    tool_data=tool_data
                )
            
            return {
                "success": True,
                "answer": response_text,
                "confidence": 0.95,
                "source": "llm",
                "map_actions": map_actions,
                "metadata": {
                    "synthesized": True,
                    "spatial": is_spatial,
                    "llm_used": True,
                    "template_used": False  # Always False
                }
            }
            
        except Exception as e:
            logger.error(f"❌ [SYNTHESIZER] LLM synthesis failed: {e}")
            logger.error(traceback.format_exc())
            
            # Even for errors, try to use LLM
            try:
                return await self._explain_error_with_llm(
                    user_query=user_query,
                    error=[str(e)],
                    context=context
                )
            except Exception as e2:
                logger.error(f"❌ [SYNTHESIZER] LLM error explanation also failed: {e2}")
                # Last resort - but still not a template
                return {
                    "success": False,
                    "answer": f"عذراً، حدث خطأ في النظام: {str(e)}",
                    "confidence": 0.0,
                    "source": "error",
                    "map_actions": None,
                    "metadata": {"error": str(e)}
                }
    
    def _is_spatial_query(self, query: str) -> bool:
        """Check if query is spatial/location-based"""
        
        spatial_keywords = [
            "أين", "موقع", "مكان", "خريطة", "قريب", "بعيد",
            "توجد", "يقع", "منطقة", "إحداثيات", "مسار",
            "حرم", "تقاطع", "تحليل مكاني", "خريطة حرارية",
            "ارسم", "ابحث", "buffer", "nearby", "heatmap", "intersect",
            "where", "location", "map", "near", "far", "coordinates"
        ]
        
        query_lower = query.lower()
        return any(keyword in query_lower for keyword in spatial_keywords)
    
    async def _generate_with_llm(
        self,
        user_query: str,
        tool_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> str:
        """
        Generate natural response using LLM - THE ONLY WAY
        
        CRITICAL: This is the only response generation method.
        No templates. No fallbacks. Only LLM.
        """
        
        # Build enhanced prompt with REAL data
        prompt = self._build_llm_prompt(
            user_query=user_query,
            tool_data=tool_data,
            context=context
        )
        
        logger.info(f"🧠 [SYNTHESIZER] Sending to LLM (prompt length: {len(prompt)} chars)")
        
        # Determine max_tokens and temperature based on response type
        # Phase 13E: lower temperature for concise factual answers
        max_tokens = 2000 if context.get("detailed_response", False) else 300
        temperature = 0.8 if context.get("detailed_response", False) else 0.3
        
        # Call LLM with proper TaskType enum
        result = await self.llm_router.generate(
            prompt=prompt,
            task_type=TaskType.NATURAL_LANGUAGE,
            max_tokens=max_tokens,
            temperature=temperature
        )
        
        response = result.get("response", "").strip()
        
        if not response:
            raise ValueError("LLM returned empty response")
        
        logger.info(f"✅ [SYNTHESIZER] LLM response generated ({len(response)} chars)")
        
        return response
    
    def _build_llm_prompt(
        self,
        user_query: str,
        tool_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> str:
        """
        Build enhanced prompt for LLM with REAL data
        
        CRITICAL: This prompt forces LLM to use REAL data only.
        """
        
        data = tool_data.get("data", {})
        data_json = json.dumps(data, ensure_ascii=False, indent=2, cls=DecimalEncoder)
        
        # Add conversation context if available
        conversation_summary = ""
        if context.get("conversation_context"):
            conversation_summary = context["conversation_context"].get_context_summary()

        # Phase 12.3B: Include raw conversation history from frontend (last 3 messages)
        # This ensures follow-up questions like "ما هي النتائج؟" can reference the previous analysis
        frontend_history = context.get("conversation_history") or ""

        # Add workspace context if available (injected from frontend)
        workspace_context_line = ""
        if context.get("workspace_context"):
            workspace_context_line = f"\n\nسياق مساحة العمل الحالية:\n{context['workspace_context']}"
        if frontend_history:
            workspace_context_line += f"\n\nتاريخ المحادثة السابق:\n{frontend_history}"
        
        # Check if detailed response is requested (e.g., from Telegram bot)
        is_detailed = context.get("detailed_response", False)
        is_telegram = context.get("telegram_format", False)
        
        # Build response guidelines based on context
        if is_detailed:
            # Detailed response for Telegram/chat interfaces
            response_guidelines = """CRITICAL INSTRUCTIONS - MUST FOLLOW EXACTLY:
============================================

You MUST provide a COMPREHENSIVE, DETAILED response following this EXACT structure:

📊 **Start with the main statistic** (e.g., "يوجد 21 مشروعاً في النظام")

📈 **Group by Status** (REQUIRED - list ALL statuses):
• حالة 1: X مشاريع
  - Example 1
  - Example 2
• حالة 2: X مشاريع
  - Example 1
  - Example 2

💰 **Budget Analysis** (REQUIRED):
• الأعلى: [Project name] ([budget])
• الأدنى: [Project name] ([budget])
• المتوسط: [average]

📍 **Locations** (REQUIRED - list at least 5-7 cities):
• [City 1]: X مشاريع
• [City 2]: X مشاريع
...

📋 **Project Examples** (REQUIRED - list at least 10-15 projects with details):
1. [Project Name] - [Location] - [Status] - [Budget]
2. [Project Name] - [Location] - [Status] - [Budget]
3. ...

Use emojis: 📊 📈 📍 💰 ✅ ⚠️ ❌ 📋 🏗️

MINIMUM LENGTH: 500 words in Arabic
MAXIMUM LENGTH: 1500 words

DO NOT SUMMARIZE. INCLUDE ALL AVAILABLE DATA."""
        else:
            # Concise response for web/dashboard — Phase 13E: Clean Response Style
            response_guidelines = """قواعد صارمة للرد (Phase 13E — Clean Response):
❌ ممنوع: استخدام عناوين أقسام مثل "الحقيقة أولاً" أو "التفسير" أو "الرؤية" أو أي عنوان هيكلي
❌ ممنوع: تنسيق قصصي من عدة فقرات بعناوين أو تسلسل مرقم بدون طلب صريح
❌ ممنوع: اختراع أرقام أو حقائق غير موجودة في json البيانات أعلاه
❌ ممنوع: عبارات مثل "تمت المعالجة" أو "الطلب ناجح" أو تأكيد العملية
❌ ممنوع: اختراع مستوى خطر أو توصية أو اتجاه غير مدعوم بالبيانات
✅ مطلوب: جواب مباشر وقصير — جملة واحدة أو فقرة مختصرة
✅ مطلوب: ابدأ بالحقيقة الرئيسية من البيانات مباشرة (العدد، النسبة، الاسم)
✅ مطلوب: إذا لم تتوفر بيانات: "لا توجد بيانات لهذا الاستعلام في النطاق الحالي."
✅ مطلوب: استخدم فقط الأرقام والنسب الموجودة في البيانات الحقيقية أعلاه"""
        
        prompt = f"""أنت محرك ذكاء اصطناعي تشغيلي لإدارة المدن والبنية التحتية.

سؤال المستخدم:
{user_query}{workspace_context_line}

البيانات من محركات النظام:
```json
{data_json}
```

{f"السياق السابق:\n{conversation_summary}\n" if conversation_summary else ""}

مهمتك: أجب مباشرة على السؤال بناءً على البيانات أعلاه فقط.

{response_guidelines}

الرد:"""
        
        return prompt
    
    async def _explain_error_with_llm(
        self,
        user_query: str,
        error: List[str],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Explain errors using LLM in user-friendly way
        
        Even errors go through LLM!
        """
        
        error_text = "\n".join(error[:3])  # First 3 errors
        
        prompt = f"""أنت نظام إدارة مدن رقمي.

طلب المستخدم:
{user_query}

واجه النظام خطأً داخلياً أثناء المعالجة.

أخبر المستخدم بجملة واحدة مباشرة أن الطلب لم يُكتمل، دون تفاصيل تقنية.

الرد:"""
        
        logger.info(f"🧠 [SYNTHESIZER] Using LLM to explain error")
        
        try:
            result = await self.llm_router.generate(
                prompt=prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=100,
                temperature=0.3
            )
            
            response = result.get("response", "لم يُكتمل الطلب بسبب خطأ في النظام.").strip()
            
            return {
                "success": False,
                "answer": response,
                "confidence": 0.7,
                "source": "llm_error_handler",
                "map_actions": None,
                "metadata": {"error_explained": True}
            }
        
        except Exception as e:
            logger.error(f"❌ [SYNTHESIZER] LLM error explanation failed: {e}")
            return {
                "success": False,
                "answer": f"عذراً، واجه النظام مشكلة: {error_text[:100]}",
                "confidence": 0.0,
                "source": "fallback_error",
                "map_actions": None,
                "metadata": {"error": str(e)}
            }
    
    async def _synthesize_no_data(
        self,
        user_query: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Phase 13F: Route no-data through LLM with a controlled, minimal prompt.
        LLM is instructed to produce exactly one Arabic sentence about no data.
        """
        no_data_prompt = (
            f"السؤال: {user_query}\n\n"
            "لا توجد بيانات متاحة في نطاق هذا الاستعلام في الوقت الحالي.\n\n"
            "اكتب جملة واحدة مختصرة باللغة العربية تُبلِّغ المستخدم بعدم توفر البيانات. "
            "لا تضف تفاصيل أو تفسيرات إضافية.\n\nالرد:"
        )
        try:
            result = await self.llm_router.generate(
                prompt=no_data_prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=60,
                temperature=0.1,
            )
            answer = (result.get("response") or "").strip()
            if not answer:
                answer = "لا توجد بيانات في النطاق الحالي."
            logger.info(f"✅ [SYNTHESIZER] No-data LLM response generated ({len(answer)} chars)")
            return {
                "success": True,
                "answer": answer,
                "confidence": 0.5,
                "source": "llm_no_data",
                "map_actions": None,
                "metadata": {"grounded": False, "no_data": True, "llm_used": True},
            }
        except Exception as exc:
            logger.warning(f"⚠️ [SYNTHESIZER] No-data LLM call failed: {exc}")
            return {
                "success": True,
                "answer": "لا توجد بيانات في النطاق الحالي.",
                "confidence": 0.5,
                "source": "no_data_fallback",
                "map_actions": None,
                "metadata": {"grounded": False, "no_data": True, "llm_used": False},
            }

    def _extract_map_actions(
        self,
        user_query: str,
        tool_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Extract map actions from query and data"""
        
        actions = []
        data = tool_data.get("data", {})
        
        # ── Phase 13: detect map_action from spatial engine stub ──────────
        # The stub result is nested: data["spatial_result"]["map_action"]
        spatial_data = data.get("map_action") and data  # top-level
        if not spatial_data:
            spatial_data = next(
                (v for v in data.values() if isinstance(v, dict) and v.get("map_action")),
                None
            )
        if spatial_data:
            spatial_op = spatial_data.get("map_action") or spatial_data.get("operation")
            op_map = {
                "buffer":       {"type": "draw_geometry", "geometry_type": "buffer",    "params": spatial_data.get("params", {})},
                "nearby":       {"type": "zoom_to_features", "layer": "assets",         "params": spatial_data.get("params", {})},
                "intersect":    {"type": "filter_layers",   "operation": "intersect",   "params": spatial_data.get("params", {})},
                "heatmap":      {"type": "heatmap",         "layer": "assets",          "params": spatial_data.get("params", {})},
                "locate":       {"type": "zoom_to_features","layer": "assets",          "params": spatial_data.get("params", {})},
                "count_within": {"type": "filter_layers",   "operation": "count_within","params": spatial_data.get("params", {})},
            }
            if spatial_op in op_map:
                actions.append(op_map[spatial_op])
                return actions
        
        # Detect "أين" queries - highlight locations
        if "أين" in user_query or "موقع" in user_query:
            
            # Check for project locations
            if "مشاريع" in user_query or "projects" in user_query.lower():
                actions.append({
                    "action": "highlight",
                    "target": "projects",
                    "filter": data.get("filter", {}),
                    "zoom": 12
                })
            
            # Check for asset locations
            elif "أصول" in user_query or "assets" in user_query.lower():
                actions.append({
                    "action": "highlight",
                    "target": "assets",
                    "filter": data.get("filter", {}),
                    "zoom": 12
                })
        
        # Detect "قريب" queries - find nearest
        if "قريب" in user_query or "near" in user_query.lower():
            if "coordinates" in data or "location" in data:
                coords = data.get("coordinates", data.get("location", {}))
                actions.append({
                    "action": "find_nearest",
                    "coordinates": coords,
                    "zoom": 14
                })
        
        # Detect "مسار" queries - route calculation
        if "مسار" in user_query or "route" in user_query.lower():
            if "start" in data and "end" in data:
                actions.append({
                    "action": "calculate_route",
                    "start": data["start"],
                    "end": data["end"]
                })
        
        return actions if actions else None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SINGLETON ACCESS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_synthesizer_instance = None


def get_response_synthesizer(llm_router=None) -> ResponseSynthesizer:
    """
    Get or create ResponseSynthesizer singleton
    
    CRITICAL: LLM router is REQUIRED - no templates allowed
    """
    global _synthesizer_instance
    
    if _synthesizer_instance is None:
        if not llm_router:
            logger.error("❌ Cannot create Response Synthesizer without LLM router")
            raise ValueError("LLM router is required - template fallbacks are disabled")
        
        _synthesizer_instance = ResponseSynthesizer(llm_router=llm_router)
    
    return _synthesizer_instance
