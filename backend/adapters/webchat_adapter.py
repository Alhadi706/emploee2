"""
Web Chat Channel Adapter
Created: March 5, 2026
Purpose: Handle web-based chat widget integration
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import uuid as uuid_lib

from interaction_gateway import (
    ChannelAdapter, ChannelType, MessageType,
    NormalizedMessage, NormalizedResponse
)

logger = logging.getLogger(__name__)


class WebChatAdapter(ChannelAdapter):
    """
    Web Chat Widget adapter
    
    Supports:
    - WebSocket real-time messaging
    - HTTP REST API
    - File uploads
    - Typing indicators
    - Read receipts
    """
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(channel_type=ChannelType.WEBCHAT)
        self.api_key = api_key
    
    async def normalize_inbound(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """
        Normalize web chat message to standard format
        
        Web chat format:
        {
            "session_id": "session_xxx",
            "user_id": "user_xxx",
            "message": "Hello",
            "message_type": "text",
            "attachments": [],
            "metadata": {"user_agent": "Mozilla/5.0...", "ip": "1.2.3.4"}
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
            'file': MessageType.DOCUMENT
        }
        message_type = message_type_map.get(message_type_str, MessageType.TEXT)
        
        # Handle attachments
        attachments = raw_message.get('attachments', [])
        
        # Generate unique external user ID if not provided
        session_id = raw_message.get('session_id')
        user_id = raw_message.get('user_id')
        external_user_id = user_id or session_id or str(uuid_lib.uuid4())
        
        return NormalizedMessage(
            channel=ChannelType.WEBCHAT,
            tenant_id=raw_message.get('tenant_id', 'default'),
            user_id=user_id,
            message_text=message_text,
            message_type=message_type,
            attachments=attachments,
            timestamp=datetime.utcnow(),
            external_user_id=external_user_id,
            external_message_id=raw_message.get('message_id'),
            external_username=raw_message.get('username', 'Anonymous'),
            metadata={
                'session_id': session_id,
                'user_agent': raw_message.get('metadata', {}).get('user_agent'),
                'ip_address': raw_message.get('metadata', {}).get('ip'),
                'page_url': raw_message.get('metadata', {}).get('page_url')
            }
        )
    
    async def format_outbound(self, response: NormalizedResponse) -> Dict[str, Any]:
        """
        Format response for web chat widget
        
        Supports rich UI elements:
        - Text with markdown
        - Quick reply buttons
        - Action buttons
        - Cards
        - Carousels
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
            formatted['buttons'] = response.buttons
        
        # Add metadata
        if response.metadata:
            formatted['metadata'] = response.metadata
        
        return formatted
    
    async def send_message(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """
        Send message to web chat widget
        
        In a real implementation, this would:
        1. Look up active WebSocket connection
        2. Send message through WebSocket
        3. Or queue for HTTP long-polling
        """
        try:
            # For now, log the message
            # In production, integrate with WebSocket server or message queue
            logger.info(f"Web chat message to {recipient_id}: {message}")
            
            # TODO: Implement actual WebSocket/HTTP delivery
            # Example:
            # await websocket_manager.send_to_session(recipient_id, message)
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to send web chat message: {e}")
            return False
    
    async def verify_webhook(self, payload: Dict[str, Any], signature: str) -> bool:
        """
        Verify web chat API request
        
        Simple API key verification
        """
        if not self.api_key:
            return True  # No verification configured
        
        # Check API key in signature
        return signature == self.api_key
