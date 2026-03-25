"""
Message Normalizer - معيّر الرسائل
===================================

Normalizes messages from different channels into unified format.

Supports:
    - Telegram messages
    - WhatsApp messages
    - Web interface messages
    - Voice transcriptions
    - Email messages
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
from enum import Enum
import re
import json

logger = logging.getLogger(__name__)


class MessageSource(Enum):
    """مصادر الرسائل"""
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    WEB = "web"
    VOICE = "voice"
    EMAIL = "email"
    SMS = "sms"
    API = "api"


class MessagePriority(Enum):
    """أولوية الرسائل"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class NormalizedMessage:
    """
    صيغة موحدة للرسائل
    
    Unified message format across all channels.
    """
    
    def __init__(
        self,
        source: MessageSource,
        user_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        timestamp: Optional[datetime] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.source = source
        self.user_id = user_id
        self.message = message
        self.context = context or {}
        self.timestamp = timestamp or datetime.utcnow()
        self.priority = priority
        self.metadata = metadata or {}
        
        # Extract additional info
        self._extract_metadata()
    
    def _extract_metadata(self):
        """استخراج معلومات إضافية من الرسالة"""
        # Detect urgency keywords
        urgent_keywords = ["عاجل", "urgent", "طارئ", "emergency", "فوري", "critical"]
        if any(kw in self.message.lower() for kw in urgent_keywords):
            self.priority = MessagePriority.URGENT
        
        # Detect location mentions
        if re.search(r'lat|lon|latitude|longitude|موقع|إحداثيات', self.message, re.IGNORECASE):
            self.metadata['has_location'] = True
        
        # Detect question
        if '?' in self.message or '؟' in self.message:
            self.metadata['is_question'] = True
        
        # Detect command
        if self.message.strip().startswith('/'):
            self.metadata['is_command'] = True
            self.metadata['command'] = self.message.split()[0]
    
    def to_dict(self) -> Dict[str, Any]:
        """تحويل إلى قاموس"""
        return {
            "source": self.source.value,
            "user_id": self.user_id,
            "message": self.message,
            "context": self.context,
            "timestamp": self.timestamp.isoformat(),
            "priority": self.priority.value,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NormalizedMessage':
        """إنشاء من قاموس"""
        return cls(
            source=MessageSource(data.get("source", "web")),
            user_id=data["user_id"],
            message=data["message"],
            context=data.get("context", {}),
            timestamp=datetime.fromisoformat(data["timestamp"]) if "timestamp" in data else None,
            priority=MessagePriority(data.get("priority", "normal")),
            metadata=data.get("metadata", {})
        )


class MessageNormalizer:
    """
    معيّر الرسائل
    
    Converts messages from different channels into unified format.
    """
    
    def __init__(self):
        logger.info("📨 Message Normalizer initialized")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # TELEGRAM NORMALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def normalize_telegram(self, telegram_message: Dict[str, Any]) -> NormalizedMessage:
        """
        تطبيع رسالة Telegram
        
        Args:
            telegram_message: Telegram message object
        
        Returns:
            NormalizedMessage
        """
        logger.debug(f"📱 Normalizing Telegram message from user {telegram_message.get('from', {}).get('id')}")
        
        # Extract message text
        message_text = telegram_message.get('text', '')
        if not message_text and 'caption' in telegram_message:
            message_text = telegram_message['caption']
        
        # Extract user info
        user = telegram_message.get('from', {})
        user_id = f"telegram_{user.get('id')}"
        
        # Build context
        context = {
            "chat_id": telegram_message.get('chat', {}).get('id'),
            "username": user.get('username'),
            "first_name": user.get('first_name'),
            "last_name": user.get('last_name'),
            "language_code": user.get('language_code', 'ar')
        }
        
        # Extract location if present
        if 'location' in telegram_message:
            loc = telegram_message['location']
            context['location'] = {
                "lat": loc.get('latitude'),
                "lon": loc.get('longitude')
            }
        
        # Build metadata
        metadata = {
            "message_id": telegram_message.get('message_id'),
            "chat_type": telegram_message.get('chat', {}).get('type'),
            "date": telegram_message.get('date')
        }
        
        # Check for reply/forward
        if 'reply_to_message' in telegram_message:
            metadata['is_reply'] = True
            metadata['reply_to_message_id'] = telegram_message['reply_to_message'].get('message_id')
        
        if 'forward_from' in telegram_message:
            metadata['is_forward'] = True
        
        return NormalizedMessage(
            source=MessageSource.TELEGRAM,
            user_id=user_id,
            message=message_text,
            context=context,
            timestamp=datetime.fromtimestamp(telegram_message.get('date', 0)) if telegram_message.get('date') else None,
            metadata=metadata
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # WHATSAPP NORMALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def normalize_whatsapp(self, whatsapp_message: Dict[str, Any]) -> NormalizedMessage:
        """
        تطبيع رسالة WhatsApp
        
        Args:
            whatsapp_message: WhatsApp message object (Twilio format)
        
        Returns:
            NormalizedMessage
        """
        logger.debug(f"💬 Normalizing WhatsApp message from {whatsapp_message.get('From')}")
        
        # Extract message text
        message_text = whatsapp_message.get('Body', '')
        
        # Extract user phone
        from_number = whatsapp_message.get('From', '').replace('whatsapp:', '')
        user_id = f"whatsapp_{from_number}"
        
        # Build context
        context = {
            "phone_number": from_number,
            "to_number": whatsapp_message.get('To', '').replace('whatsapp:', ''),
            "profile_name": whatsapp_message.get('ProfileName')
        }
        
        # Extract location if present
        if 'Latitude' in whatsapp_message and 'Longitude' in whatsapp_message:
            context['location'] = {
                "lat": float(whatsapp_message['Latitude']),
                "lon": float(whatsapp_message['Longitude'])
            }
        
        # Build metadata
        metadata = {
            "message_sid": whatsapp_message.get('MessageSid'),
            "account_sid": whatsapp_message.get('AccountSid'),
            "num_media": int(whatsapp_message.get('NumMedia', 0))
        }
        
        # Check for media
        if metadata['num_media'] > 0:
            metadata['has_media'] = True
            metadata['media_url'] = whatsapp_message.get('MediaUrl0')
            metadata['media_type'] = whatsapp_message.get('MediaContentType0')
        
        return NormalizedMessage(
            source=MessageSource.WHATSAPP,
            user_id=user_id,
            message=message_text,
            context=context,
            metadata=metadata
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # WEB NORMALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def normalize_web(self, web_message: Dict[str, Any]) -> NormalizedMessage:
        """
        تطبيع رسالة Web
        
        Args:
            web_message: Web request data
        
        Returns:
            NormalizedMessage
        """
        logger.debug(f"🌐 Normalizing Web message from user {web_message.get('user_id')}")
        
        # Extract data
        user_id = f"web_{web_message.get('user_id', 'anonymous')}"
        message_text = web_message.get('question', '') or web_message.get('message', '')
        
        # Build context
        context = web_message.get('context', {})
        if 'employee_type' in web_message:
            context['employee_type'] = web_message['employee_type']
        if 'tenant_code' in web_message:
            context['tenant_code'] = web_message['tenant_code']
        
        # Build metadata
        metadata = {
            "session_id": web_message.get('session_id'),
            "ip_address": web_message.get('ip_address'),
            "user_agent": web_message.get('user_agent')
        }
        
        return NormalizedMessage(
            source=MessageSource.WEB,
            user_id=user_id,
            message=message_text,
            context=context,
            metadata=metadata
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # VOICE NORMALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def normalize_voice(self, voice_data: Dict[str, Any]) -> NormalizedMessage:
        """
        تطبيع رسالة صوتية
        
        Args:
            voice_data: Voice transcription data
        
        Returns:
            NormalizedMessage
        """
        logger.debug(f"🎤 Normalizing Voice message from user {voice_data.get('user_id')}")
        
        # Extract transcription
        message_text = voice_data.get('transcription', '')
        user_id = f"voice_{voice_data.get('user_id', 'unknown')}"
        
        # Build context
        context = {
            "language": voice_data.get('language', 'ar-SA'),
            "confidence": voice_data.get('confidence', 0.0)
        }
        
        # Build metadata
        metadata = {
            "audio_duration": voice_data.get('duration_seconds'),
            "audio_format": voice_data.get('format'),
            "transcription_engine": voice_data.get('engine', 'unknown'),
            "audio_url": voice_data.get('audio_url')
        }
        
        # Set priority based on confidence
        priority = MessagePriority.NORMAL
        if voice_data.get('confidence', 1.0) < 0.7:
            priority = MessagePriority.LOW  # Low confidence
        
        return NormalizedMessage(
            source=MessageSource.VOICE,
            user_id=user_id,
            message=message_text,
            context=context,
            priority=priority,
            metadata=metadata
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # GENERAL NORMALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def normalize(
        self,
        source: str,
        raw_message: Dict[str, Any]
    ) -> NormalizedMessage:
        """
        تطبيع رسالة حسب المصدر
        
        Args:
            source: Message source (telegram, whatsapp, web, voice)
            raw_message: Raw message data
        
        Returns:
            NormalizedMessage
        """
        try:
            source_enum = MessageSource(source.lower())
            
            if source_enum == MessageSource.TELEGRAM:
                return self.normalize_telegram(raw_message)
            
            elif source_enum == MessageSource.WHATSAPP:
                return self.normalize_whatsapp(raw_message)
            
            elif source_enum == MessageSource.WEB:
                return self.normalize_web(raw_message)
            
            elif source_enum == MessageSource.VOICE:
                return self.normalize_voice(raw_message)
            
            else:
                # Generic normalization
                logger.warning(f"⚠️ Unknown source {source}, using generic normalization")
                return NormalizedMessage(
                    source=source_enum,
                    user_id=raw_message.get('user_id', 'unknown'),
                    message=raw_message.get('message', ''),
                    context=raw_message.get('context', {}),
                    metadata=raw_message.get('metadata', {})
                )
        
        except Exception as e:
            logger.error(f"❌ Message normalization failed: {e}")
            raise
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # VALIDATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def validate_message(self, message: NormalizedMessage) -> bool:
        """
        التحقق من صحة الرسالة
        
        Returns:
            True if valid, False otherwise
        """
        # Check required fields
        if not message.user_id:
            logger.error("❌ Message missing user_id")
            return False
        
        if not message.message or not message.message.strip():
            logger.error("❌ Message text is empty")
            return False
        
        # Check message length (max 10000 chars)
        if len(message.message) > 10000:
            logger.error("❌ Message too long")
            return False
        
        return True
    
    def sanitize_message(self, message: str) -> str:
        """
        تنظيف النص
        
        Removes potentially harmful content.
        """
        # Remove excessive whitespace
        message = ' '.join(message.split())
        
        # Remove potential script tags
        message = re.sub(r'<script[^>]*>.*?</script>', '', message, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove HTML tags
        message = re.sub(r'<[^>]+>', '', message)
        
        return message.strip()


# Singleton
_normalizer = None

def get_message_normalizer() -> MessageNormalizer:
    """الحصول على نسخة واحدة من message normalizer"""
    global _normalizer
    if _normalizer is None:
        _normalizer = MessageNormalizer()
    return _normalizer
