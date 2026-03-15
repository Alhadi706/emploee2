"""
SMS Channel Adapter
Created: March 5, 2026
Purpose: Handle SMS messaging integration
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import aiohttp

from interaction_gateway import (
    ChannelAdapter, ChannelType, MessageType,
    NormalizedMessage, NormalizedResponse
)

logger = logging.getLogger(__name__)


class SMSAdapter(ChannelAdapter):
    """
    SMS Channel adapter
    
    Supports:
    - Twilio SMS
    - AWS SNS
    - Vonage (Nexmo)
    - Local SMS gateways
    """
    
    def __init__(
        self,
        account_sid: str,
        auth_token: str,
        phone_number: str,
        provider: str = "twilio"  # twilio, aws, vonage
    ):
        super().__init__(channel_type=ChannelType.SMS)
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.phone_number = phone_number
        self.provider = provider
        
        # API endpoints
        if provider == "twilio":
            self.api_base = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
        elif provider == "vonage":
            self.api_base = "https://rest.nexmo.com/sms/json"
        # AWS SNS uses boto3, not REST API
    
    async def normalize_inbound(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """
        Normalize SMS to standard format
        
        Twilio SMS format:
        {
            "MessageSid": "SMxxxx",
            "Body": "I want to report an issue",
            "From": "+966501234567",
            "To": "+966501234568",
            "FromCountry": "SA",
            "FromCity": "Riyadh"
        }
        
        Vonage format:
        {
            "messageId": "xxx",
            "msisdn": "966501234567",
            "text": "I want to report an issue",
            "to": "966501234568",
            "timestamp": "2026-03-05 10:30:00"
        }
        """
        if self.provider == "twilio":
            return await self._normalize_twilio_sms(raw_message)
        elif self.provider == "vonage":
            return await self._normalize_vonage_sms(raw_message)
        else:
            return await self._normalize_generic_sms(raw_message)
    
    async def _normalize_twilio_sms(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """Normalize Twilio SMS"""
        message_text = raw_message.get('Body', '')
        from_number = raw_message.get('From', '')
        
        # Handle media (MMS)
        media_count = int(raw_message.get('NumMedia', 0))
        attachments = []
        message_type = MessageType.TEXT
        
        if media_count > 0:
            for i in range(media_count):
                media_url = raw_message.get(f'MediaUrl{i}')
                media_type = raw_message.get(f'MediaContentType{i}', '')
                
                if media_type.startswith('image/'):
                    message_type = MessageType.IMAGE
                    att_type = 'image'
                elif media_type.startswith('video/'):
                    message_type = MessageType.VIDEO
                    att_type = 'video'
                elif media_type.startswith('audio/'):
                    message_type = MessageType.AUDIO
                    att_type = 'audio'
                else:
                    message_type = MessageType.DOCUMENT
                    att_type = 'document'
                
                attachments.append({
                    'type': att_type,
                    'url': media_url,
                    'mime_type': media_type
                })
        
        return NormalizedMessage(
            channel=ChannelType.SMS,
            tenant_id=raw_message.get('tenant_id', 'default'),
            user_id=None,
            message_text=message_text,
            message_type=message_type,
            attachments=attachments,
            timestamp=datetime.utcnow(),
            external_user_id=from_number.replace('sms:', '').replace('+', ''),
            external_message_id=raw_message.get('MessageSid'),
            external_username=from_number,
            metadata={
                'from_country': raw_message.get('FromCountry'),
                'from_city': raw_message.get('FromCity'),
                'to_number': raw_message.get('To')
            }
        )
    
    async def _normalize_vonage_sms(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """Normalize Vonage (Nexmo) SMS"""
        message_text = raw_message.get('text', '')
        from_number = raw_message.get('msisdn', '')
        
        return NormalizedMessage(
            channel=ChannelType.SMS,
            tenant_id=raw_message.get('tenant_id', 'default'),
            user_id=None,
            message_text=message_text,
            message_type=MessageType.TEXT,
            attachments=[],
            timestamp=datetime.utcnow(),
            external_user_id=from_number,
            external_message_id=raw_message.get('messageId'),
            external_username=from_number,
            metadata={
                'to_number': raw_message.get('to'),
                'timestamp': raw_message.get('timestamp')
            }
        )
    
    async def _normalize_generic_sms(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """Normalize generic SMS format"""
        return NormalizedMessage(
            channel=ChannelType.SMS,
            tenant_id=raw_message.get('tenant_id', 'default'),
            user_id=None,
            message_text=raw_message.get('message', ''),
            message_type=MessageType.TEXT,
            attachments=[],
            timestamp=datetime.utcnow(),
            external_user_id=raw_message.get('from_number', ''),
            external_message_id=raw_message.get('message_id'),
            external_username=raw_message.get('from_number', '')
        )
    
    async def format_outbound(self, response: NormalizedResponse) -> Dict[str, Any]:
        """
        Format response for SMS
        
        SMS has character limits:
        - 160 characters for GSM-7
        - 70 characters for Unicode (Arabic)
        - Multiple parts for longer messages
        """
        message_text = response.message_text
        
        # Truncate if too long (or split into multiple messages)
        max_length = 1000  # Allow long messages (will be split by provider)
        if len(message_text) > max_length:
            message_text = message_text[:max_length-3] + '...'
        
        # Format based on provider
        if self.provider == "twilio":
            formatted = {
                'Body': message_text
            }
            # Add media for MMS
            if response.attachments:
                media_urls = [
                    att.get('url') for att in response.attachments
                    if att.get('url')
                ]
                if media_urls:
                    formatted['MediaUrl'] = media_urls
        
        elif self.provider == "vonage":
            formatted = {
                'text': message_text,
                'type': 'text'
            }
        
        else:
            formatted = {
                'message': message_text
            }
        
        return formatted
    
    async def send_message(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """Send SMS via provider API"""
        try:
            if self.provider == "twilio":
                return await self._send_twilio_sms(recipient_id, message)
            elif self.provider == "vonage":
                return await self._send_vonage_sms(recipient_id, message)
            else:
                logger.error(f"Unknown SMS provider: {self.provider}")
                return False
        
        except Exception as e:
            logger.error(f"Failed to send SMS: {e}")
            return False
    
    async def _send_twilio_sms(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """Send SMS via Twilio"""
        try:
            # Ensure recipient has country code
            if not recipient_id.startswith('+'):
                recipient_id = '+' + recipient_id
            
            url = self.api_base
            auth = aiohttp.BasicAuth(self.account_sid, self.auth_token)
            
            payload = {
                'To': recipient_id,
                'From': self.phone_number,
                **message
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=payload, auth=auth) as response:
                    if response.status == 201:
                        logger.info(f"SMS sent (Twilio) to {recipient_id}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Twilio SMS error: {response.status} - {error_text}")
                        return False
        
        except Exception as e:
            logger.error(f"Twilio SMS send failed: {e}")
            return False
    
    async def _send_vonage_sms(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """Send SMS via Vonage (Nexmo)"""
        try:
            url = self.api_base
            
            payload = {
                'api_key': self.account_sid,
                'api_secret': self.auth_token,
                'to': recipient_id,
                'from': self.phone_number,
                **message
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data['messages'][0]['status'] == '0':
                            logger.info(f"SMS sent (Vonage) to {recipient_id}")
                            return True
                        else:
                            logger.error(f"Vonage SMS error: {data['messages'][0]['error-text']}")
                            return False
                    else:
                        error_text = await response.text()
                        logger.error(f"Vonage API error: {response.status} - {error_text}")
                        return False
        
        except Exception as e:
            logger.error(f"Vonage SMS send failed: {e}")
            return False
    
    async def verify_webhook(self, payload: Dict[str, Any], signature: str) -> bool:
        """
        Verify SMS webhook signature
        
        Each provider has different signature methods
        """
        if self.provider == "twilio":
            # TODO: Implement Twilio signature verification
            # Requires: URL, POST params, auth token
            return True
        
        elif self.provider == "vonage":
            # Vonage doesn't use signature verification by default
            return True
        
        return True
