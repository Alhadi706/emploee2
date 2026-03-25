"""
Communication Gateway Module - وحدة بوابة الاتصالات
=================================================

Multi-channel communication gateway for AI system.

Supported Channels:
    - Telegram Bot
    - WhatsApp (via Twilio)
    - Voice Interface (Speech-to-Text / Text-to-Speech)
    - Web/API

Usage:
    from backend.communication_gateway import get_gateway, router
    
    # Get gateway instance
    gateway = get_gateway()
    
    # Connect to AI Orchestrator
    gateway.set_ai_orchestrator(orchestrator)
    
    # Send notification
    await gateway.send_notification(
        user_id="telegram_123456",
        notification={"title": "Alert", "message": "..."},
        channels=["telegram", "whatsapp"]
    )
    
    # In FastAPI app
    app.include_router(router)
"""

from .gateway_router import (
    get_gateway,
    CommunicationGateway,
    router
)
from .message_normalizer import (
    get_message_normalizer,
    MessageNormalizer,
    NormalizedMessage,
    MessageSource,
    MessagePriority
)
from .telegram_bot import get_telegram_bot, TelegramBot
from .whatsapp_bot import get_whatsapp_bot, WhatsAppBot
from .voice_interface import get_voice_interface, VoiceInterface

__all__ = [
    # Main Gateway
    'get_gateway',
    'CommunicationGateway',
    'router',
    
    # Message Normalizer
    'get_message_normalizer',
    'MessageNormalizer',
    'NormalizedMessage',
    'MessageSource',
    'MessagePriority',
    
    # Channel Integrations
    'get_telegram_bot',
    'TelegramBot',
    'get_whatsapp_bot',
    'WhatsAppBot',
    'get_voice_interface',
    'VoiceInterface',
]

__version__ = "1.0.0"
