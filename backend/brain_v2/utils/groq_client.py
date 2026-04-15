"""
brain_v2/utils/groq_client.py
عميل Groq المركزي لـ brain_v2 — كل اتصال LLM يمر من هنا.
"""
from __future__ import annotations

import os
import logging
import json
from typing import Optional

import httpx

logger = logging.getLogger("brain_v2.groq")

# ── LLM Backend (switchable: Groq cloud ↔ local Ollama) ──────────────────────
# OLD Groq settings (kept for reference):
# _GROQ_API_KEY  = os.getenv("GROQ_API_KEY", "")
# _GROQ_MODEL    = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
# _GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# NEW: Ollama local (OpenAI-compatible endpoint)
_LLM_URL   = os.getenv("LLM_URL",   "http://localhost:11434/v1")
_LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-r1:1.5b")   # أسرع على CPU (بدل 7b)
_LLM_KEY   = os.getenv("LLM_KEY",   "ollama")   # Ollama ignores auth but httpx needs a value

# Aliases so rest of file keeps working
_GROQ_API_KEY  = _LLM_KEY
_GROQ_MODEL    = _LLM_MODEL
_GROQ_BASE_URL = _LLM_URL
_TIMEOUT       = float(os.getenv("GROQ_TIMEOUT", "120"))  # Ollama needs more time (CPU)


async def call_groq(
    prompt: str,
    *,
    system: str = "أنت مساعد ذكاء اصطناعي دقيق ومفيد.",
    model: Optional[str] = None,
    temperature: float = 0.1,
    max_tokens: int = 1024,
) -> str:
    """
    يرسل prompt إلى Groq ويعيد النص المُولَّد.
    يرفع RuntimeError إذا فشل الاتصال أو كانت الاستجابة فارغة.
    """
    # Ollama accepts any non-empty bearer token; only fail if truly empty
    if not _GROQ_API_KEY:
        raise RuntimeError("LLM_KEY / GROQ_API_KEY غير مضبوط في البيئة")

    payload = {
        "model": model or _GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user",   "content": prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    headers = {
        "Authorization": f"Bearer {_GROQ_API_KEY}",
        "Content-Type":  "application/json",
    }

    logger.debug(f"[llm] model={model or _GROQ_MODEL} endpoint={_GROQ_BASE_URL} prompt_len={len(prompt)}")

    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        resp = await client.post(
            f"{_GROQ_BASE_URL}/chat/completions",
            headers=headers,
            json=payload,
        )

    if resp.status_code != 200:
        logger.error(f"[llm] HTTP {resp.status_code}: {resp.text[:300]}")
        raise RuntimeError(f"LLM API error {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    text = data["choices"][0]["message"]["content"].strip()

    # DeepSeek-R1 يضع التفكير في <think>...</think> ثم الإجابة — استخرج ما بعده
    if "<think>" in text:
        import re as _re
        after_think = _re.sub(r"<think>.*?</think>", "", text, flags=_re.DOTALL).strip()
        if after_think:
            text = after_think
        # إذا لم يُغلَق <think> (hit max_tokens أثناء التفكير) → empty
        elif "</think>" not in text:
            finish_reason = data["choices"][0].get("finish_reason", "")
            logger.warning(f"[llm] thinking not complete (finish_reason={finish_reason}). Consider increasing max_tokens.")
            raise RuntimeError("LLM returned empty response (thinking truncated by max_tokens)")

    if not text:
        raise RuntimeError("LLM returned empty response")

    logger.debug(f"[llm] response_len={len(text)}")
    return text
