"""
Telegram Channel Adapter
Created: March 5, 2026
Purpose: Handle Telegram bot integration
"""

import hmac
import hashlib
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import aiohttp

from interaction_gateway import (
    ChannelAdapter, ChannelType, MessageType,
    NormalizedMessage, NormalizedResponse
)

logger = logging.getLogger(__name__)


class TelegramAdapter(ChannelAdapter):
    """
    Telegram Bot API adapter
    
    Handles:
    - Webhook verification
    - Message normalization (text, photos, documents, voice, location)
    - Response formatting (keyboard buttons, inline buttons, markdown)
    - Message sending via Telegram Bot API
    """
    
    def __init__(self, bot_token: str, webhook_secret: Optional[str] = None):
        super().__init__(channel_type=ChannelType.TELEGRAM)
        self.bot_token = bot_token
        self.webhook_secret = webhook_secret
        self.api_base = f"https://api.telegram.org/bot{bot_token}"
    
    async def normalize_inbound(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """
        Normalize Telegram update to standard format
        
        Telegram update format:
        {
            "update_id": 123456789,
            "message": {
                "message_id": 1,
                "from": {"id": 123, "first_name": "Ahmed", "username": "ahmed_sa"},
                "chat": {"id": 123, "type": "private"},
                "date": 1234567890,
                "text": "Hello"
            }
        }
        """
        message = raw_message.get('message', {})
        from_user = message.get('from', {})
        chat = message.get('chat', {})
        
        # Determine message type
        message_type = MessageType.TEXT
        message_text = message.get('text')
        attachments = []
        
        # Handle different content types
        if 'photo' in message:
            message_type = MessageType.IMAGE
            photos = message['photo']
            largest_photo = max(photos, key=lambda p: p['file_size'])
            attachments.append({
                'type': 'image',
                'file_id': largest_photo['file_id'],
                'file_size': largest_photo['file_size'],
                'width': largest_photo.get('width'),
                'height': largest_photo.get('height')
            })
            message_text = message.get('caption', '')
        
        elif 'document' in message:
            message_type = MessageType.DOCUMENT
            doc = message['document']
            attachments.append({
                'type': 'document',
                'file_id': doc['file_id'],
                'file_name': doc.get('file_name'),
                'file_size': doc.get('file_size'),
                'mime_type': doc.get('mime_type')
            })
            message_text = message.get('caption', '')
        
        elif 'voice' in message:
            message_type = MessageType.VOICE_NOTE
            voice = message['voice']
            attachments.append({
                'type': 'voice',
                'file_id': voice['file_id'],
                'duration': voice.get('duration'),
                'file_size': voice.get('file_size')
            })
        
        elif 'video' in message:
            message_type = MessageType.VIDEO
            video = message['video']
            attachments.append({
                'type': 'video',
                'file_id': video['file_id'],
                'duration': video.get('duration'),
                'file_size': video.get('file_size'),
                'mime_type': video.get('mime_type')
            })
            message_text = message.get('caption', '')
        
        elif 'audio' in message:
            message_type = MessageType.AUDIO
            audio = message['audio']
            attachments.append({
                'type': 'audio',
                'file_id': audio['file_id'],
                'duration': audio.get('duration'),
                'file_size': audio.get('file_size'),
                'mime_type': audio.get('mime_type')
            })
        
        elif 'location' in message:
            message_type = MessageType.LOCATION
            location = message['location']
            attachments.append({
                'type': 'location',
                'latitude': location['latitude'],
                'longitude': location['longitude']
            })
            message_text = f"Location: {location['latitude']}, {location['longitude']}"
        
        elif 'contact' in message:
            message_type = MessageType.CONTACT
            contact = message['contact']
            attachments.append({
                'type': 'contact',
                'phone_number': contact.get('phone_number'),
                'first_name': contact.get('first_name'),
                'last_name': contact.get('last_name')
            })
            message_text = f"Contact: {contact.get('first_name', '')} {contact.get('phone_number', '')}"
        
        elif 'sticker' in message:
            message_type = MessageType.STICKER
            sticker = message['sticker']
            attachments.append({
                'type': 'sticker',
                'file_id': sticker['file_id'],
                'emoji': sticker.get('emoji')
            })
        
        return NormalizedMessage(
            channel=ChannelType.TELEGRAM,
            tenant_id="default",  # TODO: Map from chat_id or use bot config
            user_id=None,  # Will be mapped later
            message_text=message_text,
            message_type=message_type,
            attachments=attachments,
            timestamp=datetime.fromtimestamp(message.get('date', 0)),
            external_user_id=str(chat['id']),
            external_message_id=str(message.get('message_id')),
            external_username=from_user.get('username') or from_user.get('first_name'),
            metadata={
                'telegram_user_id': from_user.get('id'),
                'telegram_chat_type': chat.get('type'),
                'telegram_message_id': message.get('message_id')
            }
        )
    
    async def format_outbound(self, response: NormalizedResponse) -> Dict[str, Any]:
        """
        Format response for Telegram API
        
        Supports:
        - Plain text with markdown
        - Reply keyboard (quick replies)
        - Inline keyboard (buttons with callbacks)
        """
        formatted = {
            'text': response.message_text,
            'parse_mode': 'Markdown'
        }
        
        # Add reply keyboard (quick replies)
        if response.quick_replies:
            keyboard = [[reply] for reply in response.quick_replies]
            formatted['reply_markup'] = {
                'keyboard': keyboard,
                'resize_keyboard': True,
                'one_time_keyboard': True
            }
        
        # Add inline keyboard (buttons)
        elif response.buttons:
            inline_keyboard = []
            for button in response.buttons:
                inline_keyboard.append([{
                    'text': button.get('text', ''),
                    'callback_data': button.get('value', '')
                }])
            formatted['reply_markup'] = {
                'inline_keyboard': inline_keyboard
            }
        
        return formatted
    
    async def send_message(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """Send message via Telegram Bot API"""
        try:
            url = f"{self.api_base}/sendMessage"
            payload = {
                'chat_id': recipient_id,
                **message
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        logger.info(f"Telegram message sent to {recipient_id}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Telegram API error: {response.status} - {error_text}")
                        return False
        
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False
    
    async def verify_webhook(self, payload: Dict[str, Any], signature: str) -> bool:
        """
        Verify Telegram webhook
        
        Telegram uses a secret token in X-Telegram-Bot-Api-Secret-Token header
        """
        if not self.webhook_secret:
            return True  # No verification configured
        
        return signature == self.webhook_secret
    
    async def get_file_url(self, file_id: str) -> Optional[str]:
        """Get download URL for a file"""
        try:
            url = f"{self.api_base}/getFile"
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json={'file_id': file_id}) as response:
                    if response.status == 200:
                        data = await response.json()
                        file_path = data['result']['file_path']
                        return f"https://api.telegram.org/file/bot{self.bot_token}/{file_path}"
        except Exception as e:
            logger.error(f"Failed to get Telegram file URL: {e}")
        
        return None
