"""
Channel Gateway Runtime Bootstrap

Purpose:
- Provide a single official runtime bootstrap for interaction gateway
- Register minimal channel adapters safely
- Register a single AI proxy handler for inbound channel text
- Offer a bridge function for legacy Telegram manager alignment
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime
from typing import Any, Callable, Dict, Optional

import httpx

from interaction_gateway import (
    ChannelType,
    MessageType,
    NormalizedMessage,
    NormalizedResponse,
)

logger = logging.getLogger(__name__)

AI_BACKEND_URL = os.getenv("AI_BACKEND_URL", "http://localhost:7860/api/v1/ai/ask")
CONVERSATION_INTERPRET_URL = os.getenv(
    "CONVERSATION_INTERPRET_URL",
    "http://localhost:7860/api/v1/conversation/interpret",
)
TELEGRAM_BOT_TENANT_ID = os.getenv(
    "TELEGRAM_BOT_TENANT_ID",
    "ce6e8899-2b6d-42fa-a980-a9974fa90fe1",
)

# Internal service key — passed in all gateway→API calls so protected endpoints allow them.
# Resolved at import time so a missing env var triggers the auto-gen warning once.
_INTERNAL_STAFF_KEY: str = os.getenv("STAFF_API_KEY", "")

# Intent values that must be routed to the conversation/case layer
_CASE_INTENTS = {"citizen_report", "complaint", "emergency"}

# Intents that are STAFF-ONLY — citizen gets a polite refusal
_STAFF_ONLY_INTENTS = {"analysis_query", "data_access", "workflow_action", "task_management", "reporting", "admin"}

# Map interaction_gateway ChannelType values to conversation router channel names
_CHANNEL_TO_CONV = {
    "telegram": "telegram",
    "whatsapp": "whatsapp",
    "webchat": "web",
    "mobile": "mobile",
    "voice": "voice",
    "sms": "sms",
}


def _handler_registered(gateway: Any, marker: str) -> bool:
    for handler in getattr(gateway, "message_handlers", []):
        if getattr(handler, "__name__", "") == marker:
            return True
    return False


def _get_db_pool_safe() -> Optional[Any]:
    """Return the live DB pool if available, else None (safe degrade)."""
    try:
        import db_pool as _dbp
        return _dbp.get_pool()
    except Exception:
        return None


def _safe_register_adapter(gateway: Any, channel_type: ChannelType, adapter: Any) -> None:
    if gateway.get_adapter(channel_type) is None:
        gateway.register_adapter(adapter)


def _build_ai_proxy_handler() -> Callable:
    async def official_ai_proxy_handler(message: NormalizedMessage) -> Optional[NormalizedResponse]:
        question = (message.message_text or "").strip()
        if not question:
            return NormalizedResponse(
                message_text="يرجى إرسال نص السؤال.",
                message_type=MessageType.TEXT,
            )

        user_id = message.user_id or f"{message.channel.value}_{message.external_user_id}"
        tenant_id = message.tenant_id or TELEGRAM_BOT_TENANT_ID
        channel_val = _CHANNEL_TO_CONV.get(message.channel.value, "telegram")

        # ── Classify user (citizen vs staff) ──────────────────────────────────
        user_ctx = None
        try:
            from user_context import classify_user
            db_pool = _get_db_pool_safe()
            user_ctx = await classify_user(
                user_id=user_id,
                channel=channel_val,
                db_pool=db_pool,
                metadata=dict(message.metadata) if message.metadata else {},
            )
            logger.debug("UserContext: %s", user_ctx)
        except Exception as exc:
            logger.debug("User classification failed, defaulting to citizen: %s", exc)

        # ── Intent bridge: classify + route case-type messages ─────────────────
        detected_intent = None
        try:
            from conversation_engine import classify_intent, detect_language
            lang = detect_language(question)
            intent, confidence = classify_intent(question, lang)
            detected_intent = intent.value

            # Check if intent is staff-only and user is a citizen
            if detected_intent in _STAFF_ONLY_INTENTS and user_ctx and not user_ctx.is_staff:
                from response_shaper import build_intent_denied_response
                return NormalizedResponse(
                    message_text=build_intent_denied_response(detected_intent, user_ctx),
                    message_type=MessageType.TEXT,
                )

            if detected_intent in _CASE_INTENTS and confidence >= 0.5:
                conv_resp = await _call_conversation_interpret(
                    question, user_id, channel_val, tenant_id
                )
                if conv_resp is not None:
                    # Shape the response text for citizen
                    if user_ctx and not user_ctx.is_staff:
                        try:
                            from response_shaper import shape_ai_response
                            conv_resp = NormalizedResponse(
                                message_text=shape_ai_response(
                                    conv_resp.message_text, user_ctx, detected_intent
                                ),
                                message_type=conv_resp.message_type,
                                quick_replies=conv_resp.quick_replies,
                                metadata=conv_resp.metadata,
                            )
                        except Exception:
                            pass
                    return conv_resp
                # conv_resp is None → fall through to ai/ask
        except Exception as exc:
            logger.debug("Intent bridge unavailable, falling back to AI ask: %s", exc)

        # ── Default path: general AI ask ──
        payload = {
            "question": question,
            "user_id": user_id,
            "mode": "auto",
            "context": {
                "source": "official_channel_gateway",
                "platform": message.channel.value,
                "external_user_id": message.external_user_id,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    AI_BACKEND_URL,
                    json=payload,
                    headers={
                        "Content-Type": "application/json",
                        "X-Tenant-ID": tenant_id,
                        "X-User-ID": str(user_id),
                        "X-Staff-Token": _INTERNAL_STAFF_KEY,
                    },
                )

            if response.status_code != 200:
                logger.error("Channel AI proxy failed: %s", response.status_code)
                return NormalizedResponse(
                    message_text="عذرا، حدث خطا في معالجة رسالتك.",
                    message_type=MessageType.TEXT,
                )

            data = response.json()
            answer = data.get("answer") or "تمت معالجة الطلب بدون محتوى رد."
            suggestions = data.get("suggestions") or []
            quick_replies = [s for s in suggestions[:3] if isinstance(s, str)]

            # Shape response text based on user type
            if user_ctx and not user_ctx.is_staff:
                try:
                    from response_shaper import shape_ai_response
                    answer = shape_ai_response(answer, user_ctx, detected_intent)
                except Exception:
                    pass

            return NormalizedResponse(
                message_text=answer,
                message_type=MessageType.TEXT,
                quick_replies=quick_replies,
                metadata={"mode_used": data.get("mode", "orchestrator")},
            )

        except Exception as exc:
            logger.error("Channel AI proxy exception: %s", exc, exc_info=True)
            return NormalizedResponse(
                message_text="عذرا، تعذر الاتصال بنظام الذكاء الاصطناعي حاليا.",
                message_type=MessageType.TEXT,
            )

    return official_ai_proxy_handler


async def _call_conversation_interpret(
    question: str,
    user_id: str,
    channel: str,
    tenant_id: str,
) -> Optional[NormalizedResponse]:
    """
    POST to /api/v1/conversation/interpret and return a channel-ready response.
    Returns None on any failure so the caller falls back to AI ask.
    """
    payload = {
        "message": question,
        "user_id": user_id,
        "channel": channel,
        "metadata": {"source": "channel_gateway_intent_bridge"},
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                CONVERSATION_INTERPRET_URL,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "X-Staff-Token": _INTERNAL_STAFF_KEY,
                },
            )
        if resp.status_code != 200:
            logger.warning("Conversation interpret returned HTTP %s", resp.status_code)
            return None
        data = resp.json()
        text = data.get("response") or "تم استلام طلبك. سيتم متابعته قريباً."
        clarifications = data.get("clarification_questions") or []
        return NormalizedResponse(
            message_text=text,
            message_type=MessageType.TEXT,
            quick_replies=clarifications[:3],
            metadata={
                "mode_used": "conversation_case_bridge",
                "intent": data.get("intent"),
                "session_id": data.get("session_id"),
            },
        )
    except Exception as exc:
        logger.warning("Conversation interpret call failed: %s", exc)
        return None


async def bootstrap_official_channel_gateway(
    *,
    initialize_interaction_gateway: Optional[Callable],
    get_interaction_gateway: Optional[Callable],
    db_pool_module: Any,
    TelegramAdapter: Optional[type] = None,
    WhatsAppAdapter: Optional[type] = None,
    WebChatAdapter: Optional[type] = None,
    MobileAdapter: Optional[type] = None,
    VoiceAdapter: Optional[type] = None,
    SMSAdapter: Optional[type] = None,
):
    """Initialize and start official interaction gateway with minimal safe wiring."""
    if not initialize_interaction_gateway or not get_interaction_gateway:
        logger.warning("Interaction gateway functions are unavailable")
        return None

    pool = db_pool_module.get_pool() if db_pool_module else None
    if pool is None:
        raise RuntimeError("Database pool is not initialized for channel gateway")

    try:
        gateway = get_interaction_gateway()
    except Exception:
        gateway = initialize_interaction_gateway(pool)

    # Register adapters only when required credentials are available.
    try:
        if TelegramAdapter and os.getenv("TELEGRAM_BOT_TOKEN"):
            _safe_register_adapter(
                gateway,
                ChannelType.TELEGRAM,
                TelegramAdapter(
                    bot_token=os.getenv("TELEGRAM_BOT_TOKEN"),
                    webhook_secret=os.getenv("TELEGRAM_WEBHOOK_SECRET"),
                ),
            )

        if WhatsAppAdapter and os.getenv("WHATSAPP_API_KEY") and os.getenv("WHATSAPP_API_SECRET") and os.getenv("WHATSAPP_PHONE_NUMBER_ID"):
            _safe_register_adapter(
                gateway,
                ChannelType.WHATSAPP,
                WhatsAppAdapter(
                    provider=os.getenv("WHATSAPP_PROVIDER", "meta"),
                    api_key=os.getenv("WHATSAPP_API_KEY"),
                    api_secret=os.getenv("WHATSAPP_API_SECRET"),
                    phone_number_id=os.getenv("WHATSAPP_PHONE_NUMBER_ID"),
                    webhook_verify_token=os.getenv("WHATSAPP_WEBHOOK_VERIFY_TOKEN"),
                ),
            )

        if WebChatAdapter:
            _safe_register_adapter(
                gateway,
                ChannelType.WEBCHAT,
                WebChatAdapter(api_key=os.getenv("WEBCHAT_API_KEY", "default")),
            )

        if MobileAdapter:
            _safe_register_adapter(
                gateway,
                ChannelType.MOBILE,
                MobileAdapter(
                    fcm_server_key=os.getenv("FCM_SERVER_KEY"),
                    apns_key=os.getenv("APNS_KEY"),
                    api_key=os.getenv("MOBILE_API_KEY"),
                ),
            )

        if VoiceAdapter and os.getenv("TWILIO_ACCOUNT_SID") and os.getenv("TWILIO_AUTH_TOKEN") and os.getenv("TWILIO_PHONE_NUMBER"):
            _safe_register_adapter(
                gateway,
                ChannelType.VOICE,
                VoiceAdapter(
                    account_sid=os.getenv("TWILIO_ACCOUNT_SID"),
                    auth_token=os.getenv("TWILIO_AUTH_TOKEN"),
                    phone_number=os.getenv("TWILIO_PHONE_NUMBER"),
                    tts_provider=os.getenv("VOICE_TTS_PROVIDER", "twilio"),
                ),
            )

        if SMSAdapter and os.getenv("TWILIO_ACCOUNT_SID") and os.getenv("TWILIO_AUTH_TOKEN") and os.getenv("TWILIO_PHONE_NUMBER"):
            _safe_register_adapter(
                gateway,
                ChannelType.SMS,
                SMSAdapter(
                    account_sid=os.getenv("TWILIO_ACCOUNT_SID"),
                    auth_token=os.getenv("TWILIO_AUTH_TOKEN"),
                    phone_number=os.getenv("TWILIO_PHONE_NUMBER"),
                    provider=os.getenv("SMS_PROVIDER", "twilio"),
                ),
            )

    except Exception as exc:
        logger.error("Failed to register one or more adapters: %s", exc, exc_info=True)

    if not _handler_registered(gateway, "official_ai_proxy_handler"):
        gateway.register_message_handler(_build_ai_proxy_handler())

    await gateway.start_background_tasks()
    return gateway


async def route_telegram_text_via_gateway(question: str, user_id: str) -> Optional[Dict[str, Any]]:
    """
    Bridge for legacy Telegram manager.
    Routes text through official gateway handlers first, without direct AI bypass.
    """
    try:
        from interaction_gateway import get_interaction_gateway

        gateway = get_interaction_gateway()
        normalized = NormalizedMessage(
            channel=ChannelType.TELEGRAM,
            tenant_id=TELEGRAM_BOT_TENANT_ID,
            user_id=user_id,
            message_text=question,
            message_type=MessageType.TEXT,
            timestamp=datetime.utcnow(),
            external_user_id=user_id,
            external_message_id=f"legacy_{int(time.time() * 1000)}",
            external_username=user_id,
            metadata={"source": "telegram_bot_manager_bridge"},
        )

        # Intentionally route through the official gateway message-handler chain.
        response = await gateway._route_to_handlers(normalized)
        if not response:
            return None

        return {
            "success": True,
            "answer": response.message_text,
            "mode_used": "channel_gateway",
            "from_cache": False,
            "processing_time_ms": 0,
            "confidence": 0.85,
            "suggestions": response.quick_replies or [],
        }

    except Exception as exc:
        logger.debug("Telegram bridge via gateway unavailable: %s", exc)
        return None
