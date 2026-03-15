"""
WhatsApp Channel Adapter
Created: March 5, 2026
Purpose: Handle WhatsApp Business API integration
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


class WhatsAppAdapter(ChannelAdapter):
    """
    WhatsApp Business API adapter
    
    Supports:
    - WhatsApp Cloud API (Meta)
    - Twilio WhatsApp API
    - Message types: text, image, video, audio, document, location
    - Templates and interactive messages
    """
    
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        phone_number_id: str,
        webhook_verify_token: Optional[str] = None,
        provider: str = "meta"  # "meta" or "twilio"
    ):
        super().__init__(channel_type=ChannelType.WHATSAPP)
        self.api_key = api_key
        self.api_secret = api_secret
        self.phone_number_id = phone_number_id
        self.webhook_verify_token = webhook_verify_token
        self.provider = provider
        
        # API endpoints
        if provider == "meta":
            self.api_base = f"https://graph.facebook.com/v18.0/{phone_number_id}"
        else:  # twilio
            self.api_base = f"https://api.twilio.com/2010-04-01/Accounts/{api_key}/Messages.json"
    
    async def normalize_inbound(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """
        Normalize WhatsApp webhook to standard format
        
        WhatsApp Cloud API format:
        {
            "object": "whatsapp_business_account",
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "from": "966501234567",
                            "id": "wamid.xxx",
                            "timestamp": "1234567890",
                            "type": "text",
                            "text": {"body": "Hello"}
                        }],
                        "contacts": [{
                            "profile": {"name": "Ahmed"}
                        }]
                    }
                }]
            }]
        }
        """
        if self.provider == "meta":
            return await self._normalize_meta_message(raw_message)
        else:
            return await self._normalize_twilio_message(raw_message)
    
    async def _normalize_meta_message(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """Normalize Meta WhatsApp Cloud API message"""
        entry = raw_message.get('entry', [{}])[0]
        changes = entry.get('changes', [{}])[0]
        value = changes.get('value', {})
        
        messages = value.get('messages', [])
        if not messages:
            raise ValueError("No messages in webhook payload")
        
        message = messages[0]
        contacts = value.get('contacts', [{}])
        contact = contacts[0] if contacts else {}
        
        # Parse message type and content
        msg_type = message.get('type', 'text')
        message_text = None
        message_type = MessageType.TEXT
        attachments = []
        
        if msg_type == 'text':
            message_text = message['text']['body']
        
        elif msg_type == 'image':
            message_type = MessageType.IMAGE
            image = message['image']
            attachments.append({
                'type': 'image',
                'id': image.get('id'),
                'mime_type': image.get('mime_type'),
                'sha256': image.get('sha256')
            })
            message_text = image.get('caption', '')
        
        elif msg_type == 'video':
            message_type = MessageType.VIDEO
            video = message['video']
            attachments.append({
                'type': 'video',
                'id': video.get('id'),
                'mime_type': video.get('mime_type'),
                'sha256': video.get('sha256')
            })
            message_text = video.get('caption', '')
        
        elif msg_type == 'audio':
            message_type = MessageType.AUDIO
            audio = message['audio']
            attachments.append({
                'type': 'audio',
                'id': audio.get('id'),
                'mime_type': audio.get('mime_type'),
                'voice': audio.get('voice', False)
            })
        
        elif msg_type == 'document':
            message_type = MessageType.DOCUMENT
            doc = message['document']
            attachments.append({
                'type': 'document',
                'id': doc.get('id'),
                'filename': doc.get('filename'),
                'mime_type': doc.get('mime_type'),
                'sha256': doc.get('sha256')
            })
            message_text = doc.get('caption', '')
        
        elif msg_type == 'location':
            message_type = MessageType.LOCATION
            location = message['location']
            attachments.append({
                'type': 'location',
                'latitude': location['latitude'],
                'longitude': location['longitude'],
                'name': location.get('name'),
                'address': location.get('address')
            })
            message_text = f"Location: {location.get('name', '')} ({location['latitude']}, {location['longitude']})"
        
        elif msg_type == 'contacts':
            message_type = MessageType.CONTACT
            contacts_data = message['contacts']
            for contact_item in contacts_data:
                attachments.append({
                    'type': 'contact',
                    'name': contact_item.get('name', {}).get('formatted_name'),
                    'phones': [p.get('phone') for p in contact_item.get('phones', [])]
                })
            message_text = f"Contact: {attachments[0].get('name', '')}"
        
        return NormalizedMessage(
            channel=ChannelType.WHATSAPP,
            tenant_id="default",  # TODO: Map from business account
            user_id=None,
            message_text=message_text,
            message_type=message_type,
            attachments=attachments,
            timestamp=datetime.fromtimestamp(int(message.get('timestamp', 0))),
            external_user_id=message['from'],
            external_message_id=message['id'],
            external_username=contact.get('profile', {}).get('name'),
            metadata={
                'whatsapp_message_type': msg_type,
                'whatsapp_message_id': message['id']
            }
        )
    
    async def _normalize_twilio_message(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """Normalize Twilio WhatsApp message"""
        # Twilio format is simpler
        message_text = raw_message.get('Body', '')
        from_number = raw_message.get('From', '').replace('whatsapp:', '')
        
        # Handle media
        attachments = []
        media_count = int(raw_message.get('NumMedia', 0))
        message_type = MessageType.TEXT
        
        if media_count > 0:
            for i in range(media_count):
                media_url = raw_message.get(f'MediaUrl{i}')
                media_type = raw_message.get(f'MediaContentType{i}', '')
                
                if media_type.startswith('image/'):
                    message_type = MessageType.IMAGE
                    attachments.append({'type': 'image', 'url': media_url, 'mime_type': media_type})
                elif media_type.startswith('video/'):
                    message_type = MessageType.VIDEO
                    attachments.append({'type': 'video', 'url': media_url, 'mime_type': media_type})
                elif media_type.startswith('audio/'):
                    message_type = MessageType.AUDIO
                    attachments.append({'type': 'audio', 'url': media_url, 'mime_type': media_type})
                else:
                    message_type = MessageType.DOCUMENT
                    attachments.append({'type': 'document', 'url': media_url, 'mime_type': media_type})
        
        return NormalizedMessage(
            channel=ChannelType.WHATSAPP,
            tenant_id="default",
            user_id=None,
            message_text=message_text,
            message_type=message_type,
            attachments=attachments,
            timestamp=datetime.utcnow(),
            external_user_id=from_number,
            external_message_id=raw_message.get('MessageSid'),
            external_username=raw_message.get('ProfileName'),
            metadata={'provider': 'twilio'}
        )
    
    async def format_outbound(self, response: NormalizedResponse) -> Dict[str, Any]:
        """Format response for WhatsApp API"""
        if self.provider == "meta":
            formatted = {
                'messaging_product': 'whatsapp',
                'type': 'text',
                'text': {'body': response.message_text}
            }
            
            # Add interactive buttons
            if response.buttons:
                formatted['type'] = 'interactive'
                formatted['interactive'] = {
                    'type': 'button',
                    'body': {'text': response.message_text},
                    'action': {
                        'buttons': [
                            {
                                'type': 'reply',
                                'reply': {
                                    'id': btn.get('value', ''),
                                    'title': btn.get('text', '')[:20]  # Max 20 chars
                                }
                            }
                            for btn in response.buttons[:3]  # Max 3 buttons
                        ]
                    }
                }
            
            return formatted
        
        else:  # Twilio
            return {
                'Body': response.message_text
            }
    
    async def send_message(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """Send message via WhatsApp API"""
        try:
            if self.provider == "meta":
                url = f"{self.api_base}/messages"
                headers = {
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json'
                }
                payload = {
                    'to': recipient_id,
                    **message
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(url, json=payload, headers=headers) as response:
                        if response.status == 200:
                            logger.info(f"WhatsApp message sent to {recipient_id}")
                            return True
                        else:
                            error_text = await response.text()
                            logger.error(f"WhatsApp API error: {response.status} - {error_text}")
                            return False
            
            else:  # Twilio
                url = self.api_base
                auth = aiohttp.BasicAuth(self.api_key, self.api_secret)
                payload = {
                    'To': f'whatsapp:{recipient_id}',
                    'From': f'whatsapp:{self.phone_number_id}',
                    **message
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(url, data=payload, auth=auth) as response:
                        if response.status == 201:
                            logger.info(f"WhatsApp message sent (Twilio) to {recipient_id}")
                            return True
                        else:
                            error_text = await response.text()
                            logger.error(f"Twilio API error: {response.status} - {error_text}")
                            return False
        
        except Exception as e:
            logger.error(f"Failed to send WhatsApp message: {e}")
            return False
    
    async def verify_webhook(self, payload: Dict[str, Any], signature: str) -> bool:
        """
        Verify WhatsApp webhook signature
        
        Meta uses X-Hub-Signature-256 header
        Twilio uses X-Twilio-Signature header
        """
        if not self.webhook_verify_token:
            return True
        
        if self.provider == "meta":
            # Meta verification
            expected_signature = hmac.new(
                self.webhook_verify_token.encode(),
                payload.encode() if isinstance(payload, str) else str(payload).encode(),
                hashlib.sha256
            ).hexdigest()
            
            # Signature format: sha256=<hash>
            provided_hash = signature.split('=')[1] if '=' in signature else signature
            return hmac.compare_digest(expected_signature, provided_hash)
        
        else:  # Twilio
            # Twilio uses different verification method
            return True  # TODO: Implement Twilio signature verification
