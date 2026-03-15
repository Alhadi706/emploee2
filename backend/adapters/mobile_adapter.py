"""
Mobile App Channel Adapter
Created: March 5, 2026
Purpose: Handle mobile application (iOS/Android) integration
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


class MobileAdapter(ChannelAdapter):
    """
    Mobile Application adapter
    
    Supports:
    - iOS and Android apps
    - Push notifications (FCM, APNS)
    - In-app messaging
    - Rich media messages
    """
    
    def __init__(
        self,
        fcm_server_key: Optional[str] = None,
        apns_key: Optional[str] = None,
        api_key: Optional[str] = None
    ):
        super().__init__(channel_type=ChannelType.MOBILE)
        self.fcm_server_key = fcm_server_key  # Firebase Cloud Messaging
        self.apns_key = apns_key  # Apple Push Notification Service
        self.api_key = api_key
    
    async def normalize_inbound(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """
        Normalize mobile app message to standard format
        
        Mobile message format:
        {
            "user_id": "user_xxx",
            "device_id": "device_xxx",
            "device_type": "ios" or "android",
            "message": "Hello",
            "message_type": "text",
            "attachments": [],
            "location": {"lat": 24.7136, "lng": 46.6753},
            "metadata": {"app_version": "2.1.0", "os_version": "iOS 17.0"}
        }
        """
        message_text = raw_message.get('message', '')
        message_type_str = raw_message.get('message_type', 'text')
        
        # Map message type
        message_type_map = {
            'text': MessageType.TEXT,
            'image': MessageType.IMAGE,
            'video': MessageType.VIDEO,
            'audio': MessageType.AUDIO,
            'document': MessageType.DOCUMENT,
            'location': MessageType.LOCATION,
            'voice': MessageType.VOICE_NOTE
        }
        message_type = message_type_map.get(message_type_str, MessageType.TEXT)
        
        # Handle attachments
        attachments = raw_message.get('attachments', [])
        
        # Handle location
        if 'location' in raw_message:
            location = raw_message['location']
            attachments.append({
                'type': 'location',
                'latitude': location.get('lat'),
                'longitude': location.get('lng'),
                'accuracy': location.get('accuracy')
            })
            if message_type_str == 'location':
                message_type = MessageType.LOCATION
                message_text = f"Location: {location.get('lat')}, {location.get('lng')}"
        
        return NormalizedMessage(
            channel=ChannelType.MOBILE,
            tenant_id=raw_message.get('tenant_id', 'default'),
            user_id=raw_message.get('user_id'),
            message_text=message_text,
            message_type=message_type,
            attachments=attachments,
            timestamp=datetime.utcnow(),
            external_user_id=raw_message.get('device_id') or raw_message.get('user_id'),
            external_message_id=raw_message.get('message_id'),
            external_username=raw_message.get('username', 'Mobile User'),
            metadata={
                'device_id': raw_message.get('device_id'),
                'device_type': raw_message.get('device_type'),
                'app_version': raw_message.get('metadata', {}).get('app_version'),
                'os_version': raw_message.get('metadata', {}).get('os_version'),
                'push_token': raw_message.get('push_token')
            }
        )
    
    async def format_outbound(self, response: NormalizedResponse) -> Dict[str, Any]:
        """
        Format response for mobile app
        
        Supports:
        - In-app messages
        - Push notifications
        - Rich cards
        - Action buttons
        """
        formatted = {
            'message': response.message_text,
            'message_type': response.message_type.value,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Add attachments
        if response.attachments:
            formatted['attachments'] = response.attachments
        
        # Add quick replies
        if response.quick_replies:
            formatted['quick_replies'] = response.quick_replies
        
        # Add buttons
        if response.buttons:
            formatted['actions'] = response.buttons
        
        # Add push notification data
        formatted['notification'] = {
            'title': response.metadata.get('title', 'رسالة جديدة'),
            'body': response.message_text[:100],  # Truncate for notification
            'badge': response.metadata.get('badge', 1),
            'sound': response.metadata.get('sound', 'default')
        }
        
        return formatted
    
    async def send_message(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """
        Send message to mobile app via push notification
        
        Supports both FCM (Android + iOS) and APNS (iOS)
        """
        try:
            # Send via FCM (supports both Android and iOS)
            if self.fcm_server_key:
                success = await self._send_fcm(recipient_id, message)
                if success:
                    return True
            
            # Fallback: Send via APNS if it's an iOS device
            if self.apns_key:
                success = await self._send_apns(recipient_id, message)
                if success:
                    return True
            
            # If no push service configured, just log
            logger.info(f"Mobile message to {recipient_id}: {message}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to send mobile message: {e}")
            return False
    
    async def _send_fcm(self, device_token: str, message: Dict[str, Any]) -> bool:
        """Send via Firebase Cloud Messaging"""
        try:
            url = "https://fcm.googleapis.com/fcm/send"
            headers = {
                'Authorization': f'key={self.fcm_server_key}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                'to': device_token,
                'notification': message.get('notification', {}),
                'data': {
                    'message': message.get('message'),
                    'message_type': message.get('message_type'),
                    'attachments': message.get('attachments', [])
                },
                'priority': 'high'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        logger.info(f"FCM notification sent to {device_token}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"FCM error: {response.status} - {error_text}")
                        return False
        
        except Exception as e:
            logger.error(f"FCM send failed: {e}")
            return False
    
    async def _send_apns(self, device_token: str, message: Dict[str, Any]) -> bool:
        """Send via Apple Push Notification Service"""
        # TODO: Implement APNS sending
        # Requires certificates and more complex authentication
        logger.info(f"APNS sending not yet implemented for {device_token}")
        return False
    
    async def verify_webhook(self, payload: Dict[str, Any], signature: str) -> bool:
        """Verify mobile API request"""
        if not self.api_key:
            return True
        
        return signature == self.api_key
