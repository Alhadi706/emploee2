"""
Communication Gateway Router - بوابة الاتصالات
=============================================

Main gateway that routes messages between channels and AI system.

Architecture:
    Users (Telegram/WhatsApp/Voice/Web)
    → Gateway Router
    → Message Normalizer
    → AI Orchestrator
    → Response Synthesizer
    → Channel Delivery
"""

import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, Request, HTTPException, Header
from fastapi.responses import Response
import asyncio

from .message_normalizer import get_message_normalizer, NormalizedMessage, MessageSource
from .telegram_bot import get_telegram_bot
from .whatsapp_bot import get_whatsapp_bot
from .voice_interface import get_voice_interface

logger = logging.getLogger(__name__)


# FastAPI Router
router = APIRouter(prefix="/gateway", tags=["Communication Gateway"])


class CommunicationGateway:
    """
    بوابة الاتصالات الرئيسية
    
    Routes messages from all channels to AI system and back.
    """
    
    def __init__(self):
        self.normalizer = get_message_normalizer()
        self.telegram_bot = get_telegram_bot()
        self.whatsapp_bot = get_whatsapp_bot()
        self.voice_interface = get_voice_interface()
        
        # AI Orchestrator (will be injected)
        self.ai_orchestrator = None
        
        # User authentication service (will be injected)
        self.auth_service = None
        
        # Set message handlers for bots
        self.telegram_bot.set_message_handler(self.process_message)
        self.whatsapp_bot.set_message_handler(self.process_message)
        
        logger.info("🌐 Communication Gateway initialized")
    
    def set_ai_orchestrator(self, orchestrator):
        """تعيين AI Orchestrator"""
        self.ai_orchestrator = orchestrator
        logger.info("✅ AI Orchestrator connected to Gateway")
    
    def set_auth_service(self, auth_service):
        """تعيين خدمة المصادقة"""
        self.auth_service = auth_service
        logger.info("✅ Auth Service connected to Gateway")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # MESSAGE PROCESSING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def process_message(
        self,
        source: str,
        raw_message: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        معالجة رسالة من أي قناة
        
        Flow:
            1. Normalize message
            2. Authenticate user
            3. Forward to AI Orchestrator
            4. Format response for channel
            5. Return response
        
        Args:
            source: Message source (telegram, whatsapp, web, voice)
            raw_message: Raw message data
        
        Returns:
            AI response
        """
        try:
            logger.info(f"📩 Processing {source} message")
            
            # 1. Normalize message
            normalized = self.normalizer.normalize(source, raw_message)
            
            # 2. Validate message
            if not self.normalizer.validate_message(normalized):
                return {
                    "response": "عذراً، الرسالة غير صالحة.",
                    "error": "Invalid message"
                }
            
            # 3. Sanitize
            normalized.message = self.normalizer.sanitize_message(normalized.message)
            
            # 4. Authenticate user (if auth service available)
            user_context = {}
            if self.auth_service:
                user_context = await self.authenticate_user(normalized)
                if not user_context.get("authenticated"):
                    return {
                        "response": "عذراً، أنت غير مصرح بالوصول.",
                        "error": "Unauthorized"
                    }
            
            # 5. Forward to AI Orchestrator
            if not self.ai_orchestrator:
                return {
                    "response": "النظام غير متاح حالياً. الرجاء المحاولة لاحقاً.",
                    "error": "AI Orchestrator not available"
                }
            
            ai_response = await self.ai_orchestrator.process_query(
                query=normalized.message,
                user_id=normalized.user_id,
                context={**normalized.context, **user_context}
            )
            
            # 6. Format response for channel
            formatted_response = self.format_response_for_channel(
                source=normalized.source,
                ai_response=ai_response
            )
            
            logger.info(f"✅ {source} message processed successfully")
            return formatted_response
        
        except Exception as e:
            logger.error(f"❌ Message processing failed: {e}")
            return {
                "response": "عذراً، حدث خطأ أثناء معالجة رسالتك. الرجاء المحاولة مرة أخرى.",
                "error": str(e)
            }
    
    async def authenticate_user(
        self,
        message: NormalizedMessage
    ) -> Dict[str, Any]:
        """
        مصادقة المستخدم
        
        Returns:
            User context with permissions
        """
        # Placeholder - would integrate with actual auth system
        return {
            "authenticated": True,
            "user_id": message.user_id,
            "permissions": ["read", "write"],
            "tenant_code": "MAIN"
        }
    
    def format_response_for_channel(
        self,
        source: MessageSource,
        ai_response: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        تنسيق الرد حسب القناة
        
        Different channels have different limitations and features.
        """
        response_text = ai_response.get("response", "")
        
        # Telegram: up to 4096 chars
        if source == MessageSource.TELEGRAM:
            if len(response_text) > 4000:
                response_text = response_text[:4000] + "...\n\n[الرسالة مقتطعة]"
        
        # WhatsApp: up to 1600 chars per message
        elif source == MessageSource.WHATSAPP:
            if len(response_text) > 1500:
                response_text = response_text[:1500] + "...\n\n[الرسالة مقتطعة]"
        
        # Voice: keep it concise
        elif source == MessageSource.VOICE:
            if len(response_text) > 500:
                response_text = response_text[:500] + "..."
        
        return {
            **ai_response,
            "response": response_text
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # NOTIFICATION ROUTING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def send_notification(
        self,
        user_id: str,
        notification: Dict[str, Any],
        channels: Optional[list] = None
    ):
        """
        إرسال إشعار عبر قنوات متعددة
        
        Args:
            user_id: Target user ID
            notification: Notification data
            channels: List of channels (telegram, whatsapp, email, web)
                     If None, use user's preferences
        """
        logger.info(f"📢 Sending notification to {user_id}")
        
        # Get user's preferred channels
        if not channels:
            channels = await self.get_user_notification_channels(user_id)
        
        # Send to each channel
        tasks = []
        
        if "telegram" in channels:
            tasks.append(self.send_telegram_notification(user_id, notification))
        
        if "whatsapp" in channels:
            tasks.append(self.send_whatsapp_notification(user_id, notification))
        
        if "web" in channels:
            tasks.append(self.send_web_notification(user_id, notification))
        
        # Execute in parallel
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            logger.info(f"✅ Notification sent to {len(tasks)} channels")
        else:
            logger.warning(f"⚠️ No channels configured for user {user_id}")
    
    async def get_user_notification_channels(self, user_id: str) -> list:
        """الحصول على قنوات المستخدم المفضلة"""
        # Placeholder - would fetch from user preferences database
        return ["telegram", "web"]
    
    async def send_telegram_notification(
        self,
        user_id: str,
        notification: Dict[str, Any]
    ):
        """إرسال إشعار Telegram"""
        if not self.telegram_bot.enabled:
            return
        
        # Extract Telegram chat_id from user_id
        chat_id = self.extract_telegram_chat_id(user_id)
        if not chat_id:
            logger.warning(f"⚠️ No Telegram chat_id for user {user_id}")
            return
        
        try:
            await self.telegram_bot.send_alert(chat_id, notification)
        except Exception as e:
            logger.error(f"❌ Telegram notification failed: {e}")
    
    async def send_whatsapp_notification(
        self,
        user_id: str,
        notification: Dict[str, Any]
    ):
        """إرسال إشعار WhatsApp"""
        if not self.whatsapp_bot.enabled:
            return
        
        # Extract WhatsApp number from user_id
        phone_number = self.extract_whatsapp_number(user_id)
        if not phone_number:
            logger.warning(f"⚠️ No WhatsApp number for user {user_id}")
            return
        
        try:
            await self.whatsapp_bot.send_alert(phone_number, notification)
        except Exception as e:
            logger.error(f"❌ WhatsApp notification failed: {e}")
    
    async def send_web_notification(
        self,
        user_id: str,
        notification: Dict[str, Any]
    ):
        """إرسال إشعار Web (WebSocket/SSE)"""
        # Placeholder - would use WebSocket or Server-Sent Events
        logger.info(f"📱 Web notification queued for {user_id}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UTILITY METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def extract_telegram_chat_id(self, user_id: str) -> Optional[int]:
        """استخراج Telegram chat_id من user_id"""
        if user_id.startswith("telegram_"):
            try:
                return int(user_id.replace("telegram_", ""))
            except ValueError:
                return None
        return None
    
    def extract_whatsapp_number(self, user_id: str) -> Optional[str]:
        """استخراج رقم WhatsApp من user_id"""
        if user_id.startswith("whatsapp_"):
            number = user_id.replace("whatsapp_", "")
            return self.whatsapp_bot.format_whatsapp_number(number)
        return None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FASTAPI ROUTES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Global gateway instance
_gateway = None

def get_gateway() -> CommunicationGateway:
    """الحصول على نسخة واحدة من Gateway"""
    global _gateway
    if _gateway is None:
        _gateway = CommunicationGateway()
    return _gateway


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TELEGRAM ROUTES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/telegram/webhook")
async def telegram_webhook(request: Request):
    """
    Telegram Bot webhook endpoint
    
    Configure in Bot API:
    https://api.telegram.org/bot<TOKEN>/setWebhook?url=<YOUR_URL>/gateway/telegram/webhook
    """
    try:
        update_data = await request.json()
        logger.info("📱 Received Telegram webhook")
        
        # Process asynchronously
        # (Telegram bot handlers will process this)
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"❌ Telegram webhook error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# WHATSAPP ROUTES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/whatsapp/webhook")
async def whatsapp_webhook(request: Request):
    """
    WhatsApp webhook endpoint (Twilio)
    
    Configure in Twilio console.
    """
    try:
        form_data = await request.form()
        data = dict(form_data)
        
        logger.info(f"💬 Received WhatsApp webhook from {data.get('From')}")
        
        gateway = get_gateway()
        twiml_response = await gateway.whatsapp_bot.handle_webhook(data)
        
        return Response(content=twiml_response, media_type="application/xml")
    
    except Exception as e:
        logger.error(f"❌ WhatsApp webhook error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# VOICE ROUTES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/voice/transcribe")
async def transcribe_voice(request: Request):
    """
    Voice transcription endpoint
    
    Accepts audio file and returns transcription.
    """
    try:
        # Get audio file from multipart form
        form = await request.form()
        audio_file = form.get("audio")
        language = form.get("language", "ar-SA")
        
        if not audio_file:
            raise HTTPException(status_code=400, detail="No audio file provided")
        
        gateway = get_gateway()
        result = await gateway.voice_interface.transcribe_audio(
            audio_file.file,
            language=language
        )
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Voice transcription error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/voice/synthesize")
async def synthesize_voice(request: Request):
    """
    Text-to-speech endpoint
    
    Accepts text and returns audio.
    """
    try:
        data = await request.json()
        text = data.get("text")
        language = data.get("language", "ar")
        
        if not text:
            raise HTTPException(status_code=400, detail="No text provided")
        
        gateway = get_gateway()
        result = await gateway.voice_interface.synthesize_speech(
            text=text,
            language=language
        )
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Speech synthesis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# WEB/API ROUTES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/message")
async def send_message(
    request: Request,
    x_tenant_code: Optional[str] = Header(None)
):
    """
    Web/API message endpoint
    
    Accepts messages from web interface or API.
    """
    try:
        data = await request.json()
        
        # Add tenant code to context
        if x_tenant_code:
            data["tenant_code"] = x_tenant_code
        
        gateway = get_gateway()
        response = await gateway.process_message("web", data)
        
        return response
    
    except Exception as e:
        logger.error(f"❌ Web message error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/notification/send")
async def send_notification(request: Request):
    """
    Send notification to user across channels
    """
    try:
        data = await request.json()
        user_id = data.get("user_id")
        notification = data.get("notification")
        channels = data.get("channels")
        
        if not user_id or not notification:
            raise HTTPException(status_code=400, detail="Missing required fields")
        
        gateway = get_gateway()
        await gateway.send_notification(user_id, notification, channels)
        
        return {"status": "sent"}
    
    except Exception as e:
        logger.error(f"❌ Notification send error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def gateway_status():
    """Get gateway status"""
    gateway = get_gateway()
    
    return {
        "status": "operational",
        "channels": {
            "telegram": gateway.telegram_bot.enabled,
            "whatsapp": gateway.whatsapp_bot.enabled,
            "voice": True,  # Always available
            "web": True
        },
        "ai_orchestrator_connected": gateway.ai_orchestrator is not None
    }
