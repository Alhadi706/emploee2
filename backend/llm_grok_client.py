"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧠 LLM CLIENT - GROK & OPENAI INTEGRATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Real LLM integration with function calling and tool orchestration

Supports:
- Grok (xAI) - Primary
- OpenAI GPT-4 - Fallback
- Function calling for tool orchestration
- Streaming responses
- Conversation context

Environment Variables:
- GROK_API_KEY or XAI_API_KEY
- OPENAI_API_KEY (fallback)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import os
import json
import logging
import asyncio
from typing import Dict, List, Optional, Any, AsyncIterator
from enum import Enum
import httpx
from datetime import datetime

logger = logging.getLogger(__name__)


class LLMProvider(str, Enum):
    """Available LLM providers"""
    GROK = "grok"
    OPENAI = "openai"
    NONE = "none"


class LLMClient:
    """
    Universal LLM client with function calling support
    """
    
    def __init__(self):
        self.grok_api_key = os.getenv("GROK_API_KEY") or os.getenv("XAI_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        
        # Determine active provider
        if self.grok_api_key:
            self.provider = LLMProvider.GROK
            self.api_key = self.grok_api_key
            self.base_url = "https://api.x.ai/v1"
            self.model = "grok-beta"
            logger.info("✅ LLM Client initialized with Grok")
        elif self.openai_api_key:
            self.provider = LLMProvider.OPENAI
            self.api_key = self.openai_api_key
            self.base_url = "https://api.openai.com/v1"
            self.model = "gpt-4-turbo-preview"
            logger.info("✅ LLM Client initialized with OpenAI")
        else:
            self.provider = LLMProvider.NONE
            logger.warning("⚠️ LLM Client: No API keys found, running in FALLBACK mode")
        
        self.client = httpx.AsyncClient(timeout=60.0)
        self.max_tokens = 2000
        self.temperature = 0.7
    
    def is_available(self) -> bool:
        """Check if LLM is available"""
        return self.provider != LLMProvider.NONE
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Send chat completion request with optional function calling
        
        Args:
            messages: Conversation messages
            tools: Available tools for function calling
            temperature: Sampling temperature
            max_tokens: Max response tokens
            stream: Stream response
        
        Returns:
            LLM response with optional function calls
        """
        if not self.is_available():
            return self._fallback_response(messages)
        
        try:
            request_body = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature or self.temperature,
                "max_tokens": max_tokens or self.max_tokens
            }
            
            # Add tools if provided
            if tools:
                request_body["tools"] = tools
                request_body["tool_choice"] = "auto"
            
            if stream:
                return await self._stream_completion(request_body)
            
            # Standard completion
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json=request_body
            )
            
            if response.status_code != 200:
                logger.error(f"LLM API error {response.status_code}: {response.text}")
                return self._fallback_response(messages)
            
            result = response.json()
            logger.info(f"✅ LLM response received ({self.provider.value})")
            
            return result
        
        except Exception as e:
            logger.error(f"❌ LLM completion error: {e}")
            return self._fallback_response(messages)
    
    async def _stream_completion(self, request_body: Dict) -> AsyncIterator[str]:
        """Stream completion tokens"""
        request_body["stream"] = True
        
        try:
            async with self.client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json=request_body
            ) as response:
                async for line in response.aiter_lines():
                    if line.strip():
                        if line.startswith("data: "):
                            data = line[6:]
                            if data != "[DONE]":
                                try:
                                    chunk = json.loads(data)
                                    if "choices" in chunk:
                                        delta = chunk["choices"][0].get("delta", {})
                                        content = delta.get("content", "")
                                        if content:
                                            yield content
                                except json.JSONDecodeError:
                                    continue
        
        except Exception as e:
            logger.error(f"❌ Stream error: {e}")
            yield "[Error streaming response]"
    
    def _fallback_response(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        """Fallback response when LLM unavailable"""
        user_message = messages[-1].get("content", "") if messages else ""
        
        return {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": (
                        "🤖 **نظام المساعد الذكي**\n\n"
                        "⚠️ خدمة LLM غير متاحة حالياً (لم يتم تكوين مفتاح API).\n\n"
                        "يمكنني مساعدتك في:\n"
                        "• الاستعلام عن المشاريع والأصول\n"
                        "• تحليل المخاطر والأولويات\n"
                        "• إحصائيات النظام\n\n"
                        f"سؤالك: {user_message[:100]}..."
                    )
                },
                "finish_reason": "stop"
            }],
            "usage": {"total_tokens": 0},
            "model": "fallback"
        }
    
    async def analyze_intent(
        self,
        question: str,
        available_tools: List[str]
    ) -> Dict[str, Any]:
        """
        Analyze user intent and determine which tools to use
        
        Args:
            question: User question
            available_tools: List of available tool names
        
        Returns:
            Dict with intent, confidence, tool_to_use, parameters
        """
        if not self.is_available():
            return {
                "intent": "unknown",
                "confidence": 0.3,
                "tool_to_use": None,
                "reasoning": "LLM unavailable"
            }
        
        system_prompt = f"""You are an AI assistant analyzing user questions to determine intent and select appropriate tools.

Available Tools:
{chr(10).join(['- ' + tool for tool in available_tools])}

Analyze the user's question and respond with JSON:
{{
  "intent": "describe_intent",
  "confidence": 0.0-1.0,
  "tool_to_use": "tool_name or null",
  "parameters": {{}},
  "reasoning": "why you chose this"
}}"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ]
        
        response = await self.chat_completion(messages, temperature=0.3)
        
        try:
            content = response["choices"][0]["message"]["content"]
            # Extract JSON from response
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            result = json.loads(content)
            return result
        
        except Exception as e:
            logger.error(f"Failed to parse intent: {e}")
            return {
                "intent": "unknown",
                "confidence": 0.2,
                "tool_to_use": None,
                "reasoning": f"Parse error: {e}"
            }
    
    async def generate_answer_with_data(
        self,
        question: str,
        data_context: Dict[str, Any],
        language: str = "ar"
    ) -> str:
        """
        Generate natural language answer based on data
        
        Args:
            question: User question
            data_context: Retrieved data to answer question
            language: Response language
        
        Returns:
            Natural language answer
        """
        if not self.is_available():
            # Basic formatting of data
            if isinstance(data_context, dict):
                items = []
                for key, value in data_context.items():
                    items.append(f"• {key}: {value}")
                return "\n".join(items)
            return str(data_context)
        
        system_prompt = f"""You are a helpful AI assistant for a municipal digital system.
Answer questions based ONLY on the provided data context.
Use {'Arabic' if language == 'ar' else 'English'} language.
Be concise, professional, and data-driven.
If data shows concerning metrics, highlight them."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Question: {question}\n\nData Context:\n{json.dumps(data_context, ensure_ascii=False, indent=2)}"}
        ]
        
        response = await self.chat_completion(messages)
        answer = response["choices"][0]["message"]["content"]
        
        return answer
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SINGLETON INSTANCE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """Get or create LLM client singleton"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client


async def llm_chat(
    question: str,
    context: Optional[str] = None,
    tools: Optional[List[Dict]] = None
) -> str:
    """
    Simple chat interface
    
    Args:
        question: User question
        context: Additional context
        tools: Available tools
    
    Returns:
        Answer string
    """
    client = get_llm_client()
    
    messages = []
    if context:
        messages.append({"role": "system", "content": context})
    messages.append({"role": "user", "content": question})
    
    response = await client.chat_completion(messages, tools=tools)
    return response["choices"][0]["message"]["content"]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TOOL DEFINITIONS FOR FUNCTION CALLING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

AVAILABLE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_projects",
            "description": "Get list of projects with optional filtering",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["active", "completed", "suspended"],
                        "description": "Filter by project status"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_high_risk_assets",
            "description": "Get assets with high risk scores",
            "parameters": {
                "type": "object",
                "properties": {
                    "threshold": {
                        "type": "number",
                        "description": "Risk threshold (0.0-1.0)",
                        "default": 0.7
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_urgent_maintenance",
            "description": "Get assets requiring urgent maintenance",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_report",
            "description": "Generate system report",
            "parameters": {
                "type": "object",
                "properties": {
                    "report_type": {
                        "type": "string",
                        "enum": ["intelligence_summary", "asset_analysis", "system_status"],
                        "description": "Type of report to generate"
                    }
                },
                "required": ["report_type"]
            }
        }
    }
]
