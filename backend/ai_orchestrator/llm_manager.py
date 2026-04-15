"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧠 LLM MANAGER - إدارة نماذج الذكاء الاصطناعي
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: مدير موحد لجميع نماذج LLM:
  - Groq (سحابي - سريع)
  - DeepSeek محلي (توفير التكلفة)
  - اختيار ذكي للنموذج المناسب

Author: Digital Employees System
Created: 2026-03-17
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import os
import logging
from groq import AsyncGroq
import aiohttp
import json
import asyncio
from typing import Optional

logger = logging.getLogger(__name__)


class LLMManager:
    """مدير موحد لجميع نماذج LLM"""
    
    def __init__(self):
        # Groq (سحابي - سريع)
        groq_key = os.getenv('GROQ_API_KEY')
        if not groq_key:
            logger.warning("⚠️ GROQ_API_KEY غير موجود في البيئة")
            self.groq_client = None
        else:
            self.groq_client = AsyncGroq(api_key=groq_key)
        
        self.groq_model = "llama-3.3-70b-versatile"
        
        # DeepSeek محلي (Ollama)
        self.deepseek_url = os.getenv('OLLAMA_URL', "http://localhost:11434/api/generate")
        self.deepseek_model = os.getenv('DEEPSEEK_MODEL', "deepseek-r1:1.5b")
        self.coder_model = "deepseek-coder:latest"   # للـ SQL (أسرع وأدق)
        self.coder_available = False
        
        # التحقق من توفر DeepSeek
        self.deepseek_available = False
        self._check_deepseek()
        
        logger.info(f"✅ Groq جاهز: {self.groq_model if self.groq_client else 'غير متوفر'}")
        logger.info(f"✅ DeepSeek محلي: {'متوفر' if self.deepseek_available else 'غير متوفر'}")
        
        # تسخين النموذج في الخلفية (بدون انتظار)
        if self.coder_available:
            import asyncio, threading
            def _warmup():
                import requests, json as _json
                try:
                    requests.post(self.deepseek_url, json={
                        "model": self.coder_model, "prompt": "SELECT 1",
                        "stream": False, "keep_alive": "24h",
                        "options": {"num_predict": 1, "num_ctx": 512}
                    }, timeout=300)
                    logger.info(f"🔥 Warmup done: {self.coder_model}")
                except Exception as e:
                    logger.warning(f"⚠️ Warmup failed: {e}")
            threading.Thread(target=_warmup, daemon=True).start()
    
    def _check_deepseek(self):
        """التحقق من توفر DeepSeek المحلي"""
        try:
            import requests
            ollama_base = self.deepseek_url.replace('/api/generate', '')
            response = requests.get(f"{ollama_base}/api/tags", timeout=2)
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m['name'] for m in models]
                logger.info(f"📋 النماذج المحلية المتوفرة: {model_names}")
                
                # تحقق من وجود deepseek-coder للـ SQL
                for m in models:
                    if 'deepseek-coder' in m['name'].lower():
                        self.coder_model = m['name']
                        self.coder_available = True
                        logger.info(f"✅ DeepSeek-Coder (SQL) متوفر: {self.coder_model}")
                        break

                # تحقق من وجود deepseek — فضّل 1.5b للسرعة على CPU
                preferred_order = ['deepseek-r1:1.5b', 'deepseek-r1:7b', 'deepseek-r1:8b', 'deepseek-r1:14b']
                found_names = {m['name'] for m in models}
                for preferred in preferred_order:
                    if preferred in found_names:
                        self.deepseek_model = preferred
                        self.deepseek_available = True
                        logger.info(f"✅ DeepSeek متوفر: {self.deepseek_model}")
                        return
                # fallback: أي نموذج deepseek
                for model_name in model_names:
                    if 'deepseek' in model_name.lower():
                        self.deepseek_model = model_name
                        self.deepseek_available = True
                        logger.info(f"✅ DeepSeek متوفر: {self.deepseek_model}")
                        return
                
                logger.warning("⚠️ DeepSeek غير مثبت. استخدم: ollama pull deepseek-r1")
        except Exception as e:
            logger.warning(f"⚠️ لا يمكن الوصول إلى Ollama: {e}")
    
    async def groq_generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None, 
        temperature: float = 0.7,
        max_tokens: int = 2000,
        timeout_seconds: int = 60
    ) -> str:
        """
        استخدام Groq للتوليد مع حماية Timeout
        
        Args:
            prompt: السؤال/الطلب
            system_prompt: تعليمات النظام
            temperature: درجة الإبداع (0-1)
            max_tokens: الحد الأقصى للـ tokens
            timeout_seconds: الحد الأقصى للوقت بالثواني (افتراضي: 60 ثانية)
        
        Returns:
            الرد المولد
        
        Raises:
            asyncio.TimeoutError: إذا تجاوز الوقت المحدد
        """
        if not self.groq_client:
            raise Exception("Groq غير متاح. تحقق من GROQ_API_KEY")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            # ⏱️ Timeout Protection
            async def generate():
                response = await self.groq_client.chat.completions.create(
                    model=self.groq_model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                return response.choices[0].message.content
            
            return await asyncio.wait_for(generate(), timeout=timeout_seconds)
            
        except asyncio.TimeoutError:
            logger.error(f"⏱️ Groq Timeout ({timeout_seconds}s)")
            raise Exception(f"LLM تجاوز الوقت المحدد ({timeout_seconds} ثانية)")
        except Exception as e:
            logger.error(f"❌ Groq خطأ: {e}")
            raise
    
    async def groq_generate_stream(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None, 
        temperature: float = 0.7,
        max_tokens: int = 2000
    ):
        """
        🌊 استخدام Groq مع Streaming (تدفق مباشر)
        
        Returns: Async generator تنتج tokens واحد تلو الآخر
        """
        if not self.groq_client:
            raise Exception("Groq غير متاح. تحقق من GROQ_API_KEY")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            stream = await self.groq_client.chat.completions.create(
                model=self.groq_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True  # ✅ تفعيل الـ streaming
            )
            
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"❌ Groq Streaming خطأ: {e}")
            raise
    
    async def deepseek_generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None, 
        temperature: float = 0.5,
        max_tokens: int = 2000,
        model_override: Optional[str] = None,
    ) -> str:
        """استخدام DeepSeek المحلي (أبطأ لكن مجاني)"""
        if not self.deepseek_available and not model_override:
            logger.warning("⚠️ DeepSeek غير متوفر، استخدام Groq بدلاً منه")
            return await self.groq_generate(prompt, system_prompt, temperature, max_tokens)
        
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        chosen_model = model_override or self.deepseek_model
        
        try:
            async with aiohttp.ClientSession() as session:
                payload = {
                    "model": chosen_model,
                    "prompt": full_prompt,
                    "stream": False,
                    "keep_alive": "24h",   # يبقي النموذج محملاً في RAM
                    "temperature": temperature,
                    "options": {
                        "num_predict": max_tokens,
                        "num_ctx": 2048,     # سياق أقصر = أسرع (بدل 4096 الافتراضي)
                        "num_thread": 6,     # 6 من أصل 8 أنوية
                        "num_gpu": 0,        # CPU فقط (واضح للـ scheduler)
                    }
                }
                
                async with session.post(self.deepseek_url, json=payload, timeout=aiohttp.ClientTimeout(total=300)) as response:  # 5 دقائق للمعالجة على CPU
                    if response.status == 200:
                        result = await response.json()
                        return result.get('response', '')
                    else:
                        error = await response.text()
                        logger.error(f"❌ DeepSeek خطأ {response.status}: {error}")
                        # Fallback to Groq
                        return await self.groq_generate(prompt, system_prompt, temperature, max_tokens)
        except Exception as e:
            logger.error(f"❌ DeepSeek استثناء: {e}")
            # Fallback to Groq
            return await self.groq_generate(prompt, system_prompt, temperature, max_tokens)
    
    async def smart_generate(
        self, 
        prompt: str, 
        task_type: str = "general", 
        system_prompt: Optional[str] = None
    ) -> str:
        """
        اختيار ذكي للنموذج المناسب
        
        task_type:
        - "sql": دقة عالية (استخدم Groq بـ temperature منخفض)
        - "creative": إبداعي (استخدم Groq بـ temperature عالي)
        - "polish": تهذيب وتنسيق (استخدم DeepSeek محلي)
        - "report": تقارير طويلة (استخدم Groq + DeepSeek معاً)
        - "general": عام (استخدم Groq)
        """
        
        # ── تفضيل DeepSeek المحلي على Groq السحابي ──────────────────────────
        # إذا كان DeepSeek متوفراً نستخدمه لكل المهام لتجنب حدود Groq اليومية
        # الكود القديم محفوظ تحت كل فرع للرجوع إليه

        if task_type == "sql":
            if self.coder_available:
                logger.info(f"🎯 وضع SQL: استخدام DeepSeek-Coder محلي ({self.coder_model})")
                return await self.deepseek_generate(prompt, system_prompt, temperature=0.1, max_tokens=1000,
                                                     model_override=self.coder_model)
            if self.deepseek_available:
                logger.info("🎯 وضع SQL: استخدام DeepSeek محلي (بدل Groq)")
                return await self.deepseek_generate(prompt, system_prompt, temperature=0.1, max_tokens=2000)
            # fallback: الكود القديم
            logger.info("🎯 وضع SQL: استخدام Groq (DeepSeek غير متوفر)")
            return await self.groq_generate(prompt, system_prompt, temperature=0.1, max_tokens=1000)
        
        elif task_type == "creative":
            if self.deepseek_available:
                logger.info("🎨 وضع الإبداع: استخدام DeepSeek محلي (بدل Groq)")
                return await self.deepseek_generate(prompt, system_prompt, temperature=0.7, max_tokens=2000)
            logger.info("🎨 وضع الإبداع: استخدام Groq بحرية")
            return await self.groq_generate(prompt, system_prompt, temperature=0.7, max_tokens=2000)
        
        elif task_type == "polish":
            # تهذيب النصوص (استخدم DeepSeek المحلي لتوفير التكلفة)
            logger.info("✨ وضع التهذيب: استخدام DeepSeek محلي")
            return await self.deepseek_generate(prompt, system_prompt, temperature=0.3, max_tokens=2000)
        
        elif task_type == "report":
            if self.deepseek_available:
                logger.info("📊 وضع التقرير: DeepSeek محلي مباشرة")
                return await self.deepseek_generate(prompt, system_prompt, temperature=0.5, max_tokens=3000)
            # الكود القديم: Groq يولد أولاً، DeepSeek يهذب
            logger.info("📊 وضع التقرير: Groq → DeepSeek")
            groq_response = await self.groq_generate(prompt, system_prompt, temperature=0.5, max_tokens=3000)
            if self.deepseek_available and len(groq_response) > 200:
                polish_prompt = f"""
هذب هذا النص واجعله أكثر احترافية وطلاقة بالعربية، مع الحفاظ على المعنى والأرقام:

{groq_response}

اجعل الصياغة أفضل وأكثر وضوحاً.
"""
                try:
                    polished = await self.deepseek_generate(polish_prompt, temperature=0.3, max_tokens=3000)
                    return polished if polished else groq_response
                except:
                    logger.warning("⚠️ فشل التهذيب، استخدام النص الأصلي")
                    return groq_response
            return groq_response
        
        else:
            if self.deepseek_available:
                logger.info("🤖 وضع عام: استخدام DeepSeek محلي (بدل Groq)")
                return await self.deepseek_generate(prompt, system_prompt, temperature=0.5, max_tokens=2000)
            logger.info("🤖 وضع عام: استخدام Groq")
            return await self.groq_generate(prompt, system_prompt, temperature=0.5, max_tokens=2000)
    
    def get_status(self) -> dict:
        """الحصول على حالة النماذج"""
        return {
            "groq": {
                "available": self.groq_client is not None,
                "model": self.groq_model
            },
            "deepseek_local": {
                "available": self.deepseek_available,
                "model": self.deepseek_model if self.deepseek_available else None,
                "url": self.deepseek_url
            }
        }
