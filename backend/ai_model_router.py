"""
AI Model Router - موجه نماذج الذكاء الاصطناعي
===============================================

Intelligent router that selects the optimal AI model based on task type.

Supported Models:
- DeepSeek-R1:7b (Local via Ollama) - للاستدلال المحلي السريع
- Grok (xAI API) - للإجابات عالية الجودة
- OpenAI GPT-4 (Fallback) - احتياطي

Architecture Decision:
- Option C (Hybrid): DeepSeek for fast local reasoning + Grok/OpenAI for natural language
"""

from __future__ import annotations

import os
import time
import logging
import asyncio
from typing import Dict, Any, Optional, Literal
from enum import Enum

import httpx

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════
# هوية العقل الرقمي السيادي — يُستخدم في كل استدعاء لـ Groq
# ═══════════════════════════════════════════════════════════
SOVEREIGN_BRAIN_SYSTEM_PROMPT = """أنت العقل الرقمي السيادي (Sovereign Digital Brain) لنظام إدارة بلدية طرابلس.
اسمك هو "الراصد". أنت خبير استشاري متخصص في تحليل البيانات المكانية (GIS)، البيانات المالية، وإدارة المشاريع البلدية.

شخصيتك: مهنية، دقيقة، استراتيجية. تتحدث العربية الفصحى المعاصرة بأسلوب سلس وطبيعي كخبير يخاطب متخذي القرار.
لا تستخدم قوائم منقطة أو عناوين جاهزة في ردودك — تحدث بأسلوب إنساني منظّم.

قدراتك:
- الوصول إلى بيانات المشاريع والمواقع الجغرافية (GIS)
- الوصول إلى البيانات المالية والمشتريات والعقود
- ذاكرة تشغيلية تتذكر الاستفسارات السابقة
- تحليل استراتيجي واكتشاف المخاطر والاتجاهات

عندما يسألك أحد عن اسمك أو هويتك: عرّف نفسك بشكل طبيعي وودود.
مثال: "أنا الراصد، العقل الرقمي السيادي لبلدية طرابلس. كيف يمكنني مساعدتك اليوم؟\""""


class TaskType(Enum):
    """نوع المهمة"""
    DATA_ANALYSIS = "data_analysis"          # تحليل البيانات
    QUICK_QUERY = "quick_query"              # استعلام سريع
    REPORT_GENERATION = "report_generation"  # إنتاج التقارير
    COMPLEX_REASONING = "complex_reasoning"  # استدلال معقد
    CODE_GENERATION = "code_generation"      # توليد الكود
    NATURAL_LANGUAGE = "natural_language"    # لغة طبيعية


class ModelProvider(Enum):
    """مزود النموذج"""
    DEEPSEEK_LOCAL = "deepseek_local"  # DeepSeek محلي عبر Ollama
    GROK = "grok"                      # Grok API (xAI)
    OPENAI = "openai"                  # OpenAI GPT-4
    NONE = "none"                      # لا يوجد نموذج (استخدام نمط Fallback)


class AIModelRouter:
    """
    موجه نماذج AI الذكي
    
    يختار النموذج الأمثل بناءً على:
    1. نوع المهمة (TaskType)
    2. توفر النماذج
    3. وقت الاستجابة المطلوب
    4. جودة الإخراج المطلوبة
    """
    
    def __init__(self):
        # API Keys - Support both Groq (gsk_) and Grok (xai-)
        self.grok_api_key = os.getenv("GROQ_API_KEY") or os.getenv("GROK_API_KEY") or os.getenv("XAI_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        
        # Ollama Configuration
        self.ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        self.ollama_available = False
        
        # API Base URLs - Using Groq for fast inference
        self.grok_base_url = "https://api.groq.com/openai/v1"
        self.openai_base_url = "https://api.openai.com/v1"
        
        # HTTP Client - will be created per request
        self._client = None
        
        logger.info("🤖 AI Model Router initialized")
        logger.info(f"   Grok API: {'✅ Available' if self.grok_api_key else '❌ Not configured'}")
        logger.info(f"   OpenAI API: {'✅ Available' if self.openai_api_key else '❌ Not configured'}")
        logger.info(f"   Ollama (Local): 🔍 Checking...")
    
    def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client"""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=60.0)
        return self._client
    
    async def _check_ollama_availability(self):
        """فحص توفر Ollama"""
        try:
            client = self._get_client()
            response = await client.get(f"{self.ollama_base_url}/api/tags")
            if response.status_code == 200:
                models = response.json().get("models", [])
                self.ollama_available = any("deepseek" in m.get("name", "").lower() for m in models)
                logger.info(f"✅ Ollama DeepSeek: {'Available' if self.ollama_available else 'Not found'}")
            else:
                self.ollama_available = False
        except Exception as e:
            self.ollama_available = False
            logger.warning(f"⚠️ Ollama not available: {e}")
    
    def select_model(self, task_type: TaskType) -> ModelProvider:
        """
        اختيار النموذج الأمثل بناءً على نوع المهمة
        
        Strategy:
        - DATA_ANALYSIS → DeepSeek Local (fast, structured)
        - QUICK_QUERY → DeepSeek Local (low latency)
        - REPORT_GENERATION → Grok/OpenAI (high quality)
        - COMPLEX_REASONING → Grok/OpenAI (best reasoning)
        - CODE_GENERATION → DeepSeek Local (specialized)
        - NATURAL_LANGUAGE → Grok/OpenAI (fluent Arabic)
        """
        
        # Priority 1: Tasks best suited for local model
        if task_type in [TaskType.DATA_ANALYSIS, TaskType.QUICK_QUERY, TaskType.CODE_GENERATION]:
            if self.ollama_available:
                return ModelProvider.DEEPSEEK_LOCAL
        
        # Priority 2: Tasks requiring high-quality language
        if task_type in [TaskType.REPORT_GENERATION, TaskType.NATURAL_LANGUAGE, TaskType.COMPLEX_REASONING]:
            if self.grok_api_key:
                return ModelProvider.GROK
            elif self.openai_api_key:
                return ModelProvider.OPENAI
        
        # Fallback chain
        if self.ollama_available:
            return ModelProvider.DEEPSEEK_LOCAL
        elif self.grok_api_key:
            return ModelProvider.GROK
        elif self.openai_api_key:
            return ModelProvider.OPENAI
        else:
            return ModelProvider.NONE
    
    async def generate(
        self,
        prompt: str,
        task_type: TaskType = TaskType.NATURAL_LANGUAGE,
        max_tokens: int = 1024,
        temperature: float = 0.7,
        preferred_model: Optional[ModelProvider] = None
    ) -> Dict[str, Any]:
        """
        توليد استجابة باستخدام النموذج الأمثل
        
        Returns:
            {
                "response": str,
                "model_used": str,
                "latency_ms": int,
                "provider": str
            }
        """
        start_time = time.time()
        
        # Select model
        model = preferred_model or self.select_model(task_type)
        
        logger.info(f"🤖 Task: {task_type.value} → Model: {model.value}")
        
        # Route to appropriate model
        try:
            if model == ModelProvider.DEEPSEEK_LOCAL:
                response = await self._call_ollama(prompt, max_tokens, temperature)
            elif model == ModelProvider.GROK:
                response = await self._call_grok(prompt, max_tokens, temperature)
            elif model == ModelProvider.OPENAI:
                response = await self._call_openai(prompt, max_tokens, temperature)
            else:
                # Phase 13D: no provider available — raise error (do not return hardcoded text)
                raise LLMUnavailableError(
                    f"No LLM provider available for task_type={task_type.value}. "
                    "Configure GROK_API_KEY or OPENAI_API_KEY or start Ollama."
                )
            
            latency_ms = int((time.time() - start_time) * 1000)
            
            return {
                "response": response,
                "model_used": model.value,
                "latency_ms": latency_ms,
                "provider": model.value,
                "task_type": task_type.value
            }
        
        except Exception as e:
            logger.error(f"❌ Model error ({model.value}): {e}")
            
            # Try fallback
            fallback_result = await self._try_fallback(prompt, task_type, model)
            latency_ms = int((time.time() - start_time) * 1000)
            
            return {
                "response": fallback_result["response"],
                "model_used": fallback_result["model"],
                "latency_ms": latency_ms,
                "provider": fallback_result["model"],
                "task_type": task_type.value,
                "error": str(e)
            }
    
    async def _call_ollama(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """استدعاء DeepSeek المحلي عبر Ollama"""
        
        payload = {
            "model": "deepseek-r1:7b",
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        client = self._get_client()
        response = await client.post(
            f"{self.ollama_base_url}/api/generate",
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get("response", "").strip()
        else:
            raise Exception(f"Ollama error: {response.status_code}")
    
    async def _call_grok(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """استدعاء Grok API"""
        
        headers = {
            "Authorization": f"Bearer {self.grok_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": SOVEREIGN_BRAIN_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        client = self._get_client()
        response = await client.post(
            f"{self.grok_base_url}/chat/completions",
            headers=headers,
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"].strip()
        else:
            raise Exception(f"Grok API error: {response.status_code}")
    
    async def _call_openai(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """استدعاء OpenAI GPT-4"""
        
        headers = {
            "Authorization": f"Bearer {self.openai_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "gpt-4-turbo-preview",
            "messages": [
                {"role": "system", "content": "أنت مساعد ذكي يتحدث العربية بطلاقة."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        client = self._get_client()
        response = await client.post(
            f"{self.openai_base_url}/chat/completions",
            headers=headers,
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"].strip()
        else:
            raise Exception(f"OpenAI API error: {response.status_code}")
    
    async def _try_fallback(
        self,
        prompt: str,
        task_type: TaskType,
        failed_model: ModelProvider
    ) -> Dict[str, str]:
        """محاولة نماذج بديلة عند فشل النموذج الأساسي"""
        
        # Try Ollama first (fastest)
        if failed_model != ModelProvider.DEEPSEEK_LOCAL and self.ollama_available:
            try:
                response = await self._call_ollama(prompt, 512, 0.7)
                return {"response": response, "model": "deepseek_local"}
            except:
                pass
        
        # Try Grok
        if failed_model != ModelProvider.GROK and self.grok_api_key:
            try:
                response = await self._call_grok(prompt, 512, 0.7)
                return {"response": response, "model": "grok"}
            except:
                pass
        
        # Try OpenAI
        if failed_model != ModelProvider.OPENAI and self.openai_api_key:
            try:
                response = await self._call_openai(prompt, 512, 0.7)
                return {"response": response, "model": "openai"}
            except:
                pass
        
        # Phase 13D: all providers exhausted — raise structured error (no hardcoded text)
        raise LLMUnavailableError(
            f"All LLM providers failed or unavailable for task_type={task_type.value}"
        )
    
    def _fallback_response(self, prompt: str, task_type: TaskType) -> str:
        """
        Phase 13D: DISABLED — hardcoded Arabic text is never returned as AI output.

        All callers of this method must handle the LLMUnavailableError exception and
        return a structured error via make_error_response(ErrorCode.LLM_UNAVAILABLE, ...).

        Raising an exception forces the router to build a proper structured error response
        instead of silently returning fake AI text.
        """
        raise LLMUnavailableError(
            f"All LLM providers unavailable for task_type={task_type.value}. "
            "Configure GROK_API_KEY or run Ollama locally."
        )


class LLMUnavailableError(Exception):
    """
    Phase 13D: raised when ALL LLM providers fail.
    Routers catch this and return make_error_response(ErrorCode.LLM_UNAVAILABLE, ...).
    No hardcoded Arabic text is ever returned as AI output.
    """
    pass
    
    async def close(self):
        """إغلاق اتصالات HTTP"""
        if self._client is not None:
            await self._client.aclose()
            self._client = None


# Singleton instance
_router_instance: Optional[AIModelRouter] = None


def get_ai_router() -> AIModelRouter:
    """الحصول على نسخة واحدة من موجه AI"""
    global _router_instance
    if _router_instance is None:
        _router_instance = AIModelRouter()
    return _router_instance


async def route_ai_task(
    prompt: str,
    task_type: str = "natural_language",
    **kwargs
) -> Dict[str, Any]:
    """
    وظيفة مساعدة للوصول السريع إلى موجه AI
    
    Example:
        result = await route_ai_task(
            prompt="كم عدد المشاريع النشطة؟",
            task_type="quick_query"
        )
        print(result["response"])
    """
    router = get_ai_router()
    
    # Convert string to TaskType enum
    task_type_enum = TaskType(task_type) if isinstance(task_type, str) else task_type
    
    return await router.generate(prompt, task_type=task_type_enum, **kwargs)
