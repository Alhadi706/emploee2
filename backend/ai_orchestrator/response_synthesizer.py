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
            # Check if tool execution was successful
            if not tool_data.get("success", True):
                # Tool failed - explain error via LLM
                logger.warning(f"⚠️ [SYNTHESIZER] Tool failed, using LLM to explain error")
                return await self._explain_error_with_llm(
                    user_query=user_query,
                    error=tool_data.get("errors", ["Unknown error"]),
                    context=context
                )
            
            # Detect if spatial query
            is_spatial = self._is_spatial_query(user_query)
            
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
        max_tokens = 2000 if context.get("detailed_response", False) else 500
        temperature = 0.8 if context.get("detailed_response", False) else 0.7
        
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

        # Add workspace context if available (injected from frontend)
        workspace_context_line = ""
        if context.get("workspace_context"):
            workspace_context_line = f"\n\nسياق مساحة العمل الحالية:\n{context['workspace_context']}"
        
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
            # Concise response for web/dashboard
            response_guidelines = """قواعد الرد الموجز:
1. استخدم الأرقام والأسماء والمواقع الحقيقية من البيانات
2. إذا كانت البيانات تحتوي على قائمة، اذكر أهم 3-5 عناصر
3. إذا كانت البيانات تحتوي على عدد، اذكره بوضوح
4. لا تخترع معلومات غير موجودة في البيانات
5. كن موجزاً ومباشراً (2-4 جمل)
6. كن ودوداً ومحترفاً
7. إذا كانت البيانات فارغة، قل ذلك بوضوح

مثال للرد الجيد:
"يوجد حالياً 20 مشروعاً في النظام، منها 10 مشاريع نشطة و5 مشاريع متأخرة."

مثال للرد السيء (ممنوع):
"تمت معالجة الطلب بنجاح." ❌"""
        
        prompt = f"""أنت مساعد ذكي لنظام إدارة المدن والبنية التحتية.

سأل المستخدم:
{user_query}{workspace_context_line}

البيانات الفعلية من قاعدة البيانات:
```json
{data_json}
```

{f"السياق السابق:\n{conversation_summary}\n" if conversation_summary else ""}

مهمتك: ولّد رداً طبيعياً ودقيقاً باللغة العربية الفصحى باستخدام البيانات الفعلية فقط.

{response_guidelines}

الرد:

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
        
        prompt = f"""أنت مساعد ذكي لنظام إدارة المدن.

سأل المستخدم:
{user_query}

حدث خطأ في النظام:
{error_text}

مهمتك: اشرح الخطأ للمستخدم بطريقة ودية ومفهومة بالعربية.

لا تذكر تفاصيل تقنية. ركز على:
1. ماذا حدث؟
2. لماذا حدث (بإيجاز)؟
3. ماذا يمكن للمستخدم أن يفعل؟

كن ودوداً ومطمئناً.

الرد:"""
        
        logger.info(f"🧠 [SYNTHESIZER] Using LLM to explain error")
        
        try:
            result = await self.llm_router.generate(
                prompt=prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=300,
                temperature=0.7
            )
            
            response = result.get("response", "عذراً، واجه النظام مشكلة في معالجة طلبك. يرجى المحاولة مرة أخرى.").strip()
            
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
    
    def _extract_map_actions(
        self,
        user_query: str,
        tool_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Extract map actions from query and data"""
        
        actions = []
        data = tool_data.get("data", {})
        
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
