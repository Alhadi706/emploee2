"""
Multi-Channel Interaction Gateway
Created: March 5, 2026
Purpose: Central hub for all external communication channels
"""

import asyncio
import uuid
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum


# Configure logging
logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class ChannelType(str, Enum):
    """Supported communication channels"""
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    WEBCHAT = "webchat"
    MOBILE = "mobile"
    VOICE = "voice"
    SMS = "sms"


class MessageType(str, Enum):
    """Message content types"""
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    LOCATION = "location"
    CONTACT = "contact"
    STICKER = "sticker"
    VOICE_NOTE = "voice_note"


class MessageDirection(str, Enum):
    """Message direction"""
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class DeliveryStatus(str, Enum):
    """Message delivery status"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class NormalizedMessage:
    """Normalized message format across all channels"""
    channel: ChannelType
    tenant_id: str
    user_id: Optional[str] = None
    message_text: Optional[str] = None
    message_type: MessageType = MessageType.TEXT
    attachments: List[Dict[str, Any]] = field(default_factory=list)
    timestamp: Optional[datetime] = None
    
    # Channel-specific metadata
    external_user_id: Optional[str] = None
    external_message_id: Optional[str] = None
    external_username: Optional[str] = None
    
    # Context
    conversation_id: Optional[str] = None
    session_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class NormalizedResponse:
    """Normalized response format to be sent to channels"""
    message_text: str
    message_type: MessageType = MessageType.TEXT
    attachments: List[Dict[str, Any]] = field(default_factory=list)
    quick_replies: List[str] = field(default_factory=list)
    buttons: List[Dict[str, str]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ChannelAdapter:
    """Base channel adapter interface"""
    channel_type: ChannelType
    is_enabled: bool = True
    
    async def normalize_inbound(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """Convert platform-specific message to normalized format"""
        raise NotImplementedError
    
    async def format_outbound(self, response: NormalizedResponse) -> Dict[str, Any]:
        """Convert normalized response to platform-specific format"""
        raise NotImplementedError
    
    async def send_message(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """Send message through channel"""
        raise NotImplementedError
    
    async def verify_webhook(self, payload: Dict[str, Any], signature: str) -> bool:
        """Verify webhook authenticity"""
        raise NotImplementedError


# ============================================================================
# INTERACTION GATEWAY
# ============================================================================

class InteractionGateway:
    """
    Central gateway for all external communication channels.
    Responsibilities:
    - Receive messages from all channels
    - Normalize message format
    - Route to conversation engine
    - Format and send responses
    """
    
    def __init__(self, db_pool):
        """
        Initialize interaction gateway
        
        Args:
            db_pool: AsyncPG database connection pool
        """
        self.db_pool = db_pool
        self.adapters: Dict[ChannelType, ChannelAdapter] = {}
        self.message_handlers: List[Callable] = []
        self.is_running = False
        
        logger.info("Interaction Gateway initialized")
    
    # ========================================================================
    # ADAPTER REGISTRATION
    # ========================================================================
    
    def register_adapter(self, adapter: ChannelAdapter):
        """
        Register a channel adapter
        
        Args:
            adapter: Channel adapter instance
        """
        self.adapters[adapter.channel_type] = adapter
        logger.info(f"Registered adapter: {adapter.channel_type.value}")
    
    def get_adapter(self, channel_type: ChannelType) -> Optional[ChannelAdapter]:
        """Get adapter for channel type"""
        return self.adapters.get(channel_type)
    
    # ========================================================================
    # MESSAGE HANDLERS
    # ========================================================================
    
    def register_message_handler(self, handler: Callable):
        """
        Register a message handler function
        
        Args:
            handler: Async function that takes NormalizedMessage and returns NormalizedResponse
        
        Example:
            async def my_handler(message: NormalizedMessage) -> NormalizedResponse:
                # Process message
                return NormalizedResponse(message_text="Response")
            
            gateway.register_message_handler(my_handler)
        """
        self.message_handlers.append(handler)
        logger.info(f"Registered message handler: {handler.__name__}")
    
    # ========================================================================
    # INBOUND MESSAGE PROCESSING
    # ========================================================================
    
    async def process_inbound_message(
        self,
        channel_type: ChannelType,
        raw_message: Dict[str, Any]
    ) -> Optional[NormalizedResponse]:
        """
        Process an inbound message from any channel
        
        Args:
            channel_type: Source channel
            raw_message: Raw message data from channel
        
        Returns:
            Response to send back to user
        """
        try:
            # Get adapter
            adapter = self.get_adapter(channel_type)
            if not adapter:
                logger.error(f"No adapter registered for channel: {channel_type.value}")
                return None
            
            # Normalize message
            normalized_message = await adapter.normalize_inbound(raw_message)
            logger.info(f"Received message from {channel_type.value}: {normalized_message.external_user_id}")
            
            # Register/update channel
            channel_id = await self._register_channel(normalized_message)
            
            # Get or create session
            session_id = await self._get_or_create_session(channel_id, normalized_message)
            normalized_message.session_id = str(session_id)
            
            # Record inbound message
            message_id = await self._record_message(
                channel_id=channel_id,
                conversation_id=normalized_message.conversation_id,
                direction=MessageDirection.INBOUND,
                message=normalized_message
            )
            
            # Route to message handlers
            response = await self._route_to_handlers(normalized_message)
            
            if response:
                # Record outbound message
                await self._record_message(
                    channel_id=channel_id,
                    conversation_id=normalized_message.conversation_id,
                    direction=MessageDirection.OUTBOUND,
                    message=response
                )
                
                # Send response
                await self.send_message(
                    channel_type=channel_type,
                    recipient_id=normalized_message.external_user_id,
                    response=response
                )
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to process inbound message: {e}", exc_info=True)
            # Return error message to user
            return NormalizedResponse(
                message_text="عذراً، حدث خطأ في معالجة رسالتك. يرجى المحاولة مرة أخرى.",
                message_type=MessageType.TEXT
            )
    
    async def _route_to_handlers(
        self,
        message: NormalizedMessage
    ) -> Optional[NormalizedResponse]:
        """Route message to registered handlers"""
        for handler in self.message_handlers:
            try:
                response = await handler(message)
                if response:
                    return response
            except Exception as e:
                logger.error(f"Message handler {handler.__name__} failed: {e}")
        
        # Default response if no handler processed the message
        return NormalizedResponse(
            message_text="تم استلام رسالتك. سيتم الرد عليك قريباً.",
            message_type=MessageType.TEXT
        )
    
    # ========================================================================
    # OUTBOUND MESSAGE SENDING
    # ========================================================================
    
    async def send_message(
        self,
        channel_type: ChannelType,
        recipient_id: str,
        response: NormalizedResponse
    ) -> bool:
        """
        Send a message through a specific channel
        
        Args:
            channel_type: Target channel
            recipient_id: External user ID
            response: Normalized response to send
        
        Returns:
            True if sent successfully
        """
        try:
            # Get adapter
            adapter = self.get_adapter(channel_type)
            if not adapter:
                logger.error(f"No adapter for channel: {channel_type.value}")
                return False
            
            # Format message for channel
            formatted_message = await adapter.format_outbound(response)
            
            # Send through adapter
            success = await adapter.send_message(recipient_id, formatted_message)
            
            if success:
                logger.info(f"Message sent to {channel_type.value}:{recipient_id}")
            else:
                logger.warning(f"Failed to send message to {channel_type.value}:{recipient_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to send message: {e}", exc_info=True)
            return False
    
    async def broadcast_message(
        self,
        tenant_id: str,
        channel_type: Optional[ChannelType],
        response: NormalizedResponse,
        filter_func: Optional[Callable] = None
    ) -> Dict[str, int]:
        """
        Broadcast message to multiple users
        
        Args:
            tenant_id: Tenant ID
            channel_type: Target channel (None for all channels)
            response: Message to broadcast
            filter_func: Optional filter function for recipients
        
        Returns:
            Statistics: {sent: count, failed: count}
        """
        stats = {"sent": 0, "failed": 0}
        
        try:
            # Get recipients
            async with self.db_pool.acquire() as conn:
                query = """
                    SELECT channel_id, channel_type, external_user_id
                    FROM communication_channels
                    WHERE tenant_id = $1
                    AND channel_status = 'active'
                """
                params = [uuid.UUID(tenant_id)]
                
                if channel_type:
                    query += " AND channel_type = $2"
                    params.append(channel_type.value)
                
                recipients = await conn.fetch(query, *params)
            
            # Send to each recipient
            for recipient in recipients:
                # Apply filter if provided
                if filter_func and not filter_func(recipient):
                    continue
                
                success = await self.send_message(
                    channel_type=ChannelType(recipient['channel_type']),
                    recipient_id=recipient['external_user_id'],
                    response=response
                )
                
                if success:
                    stats["sent"] += 1
                else:
                    stats["failed"] += 1
                
                # Rate limiting - wait between messages
                await asyncio.sleep(0.1)
            
            logger.info(f"Broadcast complete: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Broadcast failed: {e}", exc_info=True)
            return stats
    
    # ========================================================================
    # DATABASE OPERATIONS
    # ========================================================================
    
    async def _register_channel(self, message: NormalizedMessage) -> uuid.UUID:
        """Register or update a channel"""
        async with self.db_pool.acquire() as conn:
            channel_id = await conn.fetchval("""
                SELECT register_channel(
                    $1::UUID, $2::UUID, $3, $4, $5, $6::JSONB
                )
            """,
                uuid.UUID(message.tenant_id),
                uuid.UUID(message.user_id) if message.user_id else None,
                message.channel.value,
                message.external_user_id,
                message.external_username,
                message.metadata
            )
            return channel_id
    
    async def _get_or_create_session(
        self,
        channel_id: uuid.UUID,
        message: NormalizedMessage
    ) -> uuid.UUID:
        """Get or create active session"""
        async with self.db_pool.acquire() as conn:
            session_id = await conn.fetchval("""
                SELECT get_or_create_session($1::UUID, $2::UUID)
            """,
                channel_id,
                uuid.UUID(message.conversation_id) if message.conversation_id else None
            )
            return session_id
    
    async def _record_message(
        self,
        channel_id: uuid.UUID,
        conversation_id: Optional[str],
        direction: MessageDirection,
        message: Any
    ) -> uuid.UUID:
        """Record a message in database"""
        async with self.db_pool.acquire() as conn:
            # Prepare message data
            if isinstance(message, NormalizedMessage):
                message_text = message.message_text
                message_type = message.message_type.value
                attachments = message.attachments
                external_message_id = message.external_message_id
            elif isinstance(message, NormalizedResponse):
                message_text = message.message_text
                message_type = message.message_type.value
                attachments = message.attachments
                external_message_id = None
            else:
                message_text = str(message)
                message_type = MessageType.TEXT.value
                attachments = []
                external_message_id = None
            
            # Record message
            message_id = await conn.fetchval("""
                SELECT record_channel_message(
                    $1::UUID, $2::UUID, $3, $4, $5, $6::JSONB, $7::JSONB, $8
                )
            """,
                channel_id,
                uuid.UUID(conversation_id) if conversation_id else None,
                direction.value,
                message_type,
                message_text,
                {},  # message_data
                attachments,
                external_message_id
            )
            
            return message_id
    
    async def get_channel_history(
        self,
        channel_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get message history for a channel"""
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    message_id,
                    direction,
                    message_type,
                    message_text,
                    attachments,
                    delivery_status,
                    timestamp
                FROM channel_messages
                WHERE channel_id = $1
                ORDER BY timestamp DESC
                LIMIT $2
            """, uuid.UUID(channel_id), limit)
            
            return [dict(row) for row in rows]
    
    async def get_active_sessions(
        self,
        tenant_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get all active sessions"""
        async with self.db_pool.acquire() as conn:
            query = """
                SELECT 
                    s.session_id,
                    s.channel_id,
                    s.conversation_id,
                    s.last_message_at,
                    c.channel_type,
                    c.external_username
                FROM channel_sessions s
                JOIN communication_channels c ON s.channel_id = c.channel_id
                WHERE s.session_status = 'active'
            """
            params = []
            
            if tenant_id:
                query += " AND c.tenant_id = $1"
                params.append(uuid.UUID(tenant_id))
            
            query += " ORDER BY s.last_message_at DESC"
            
            rows = await conn.fetch(query, *params)
            return [dict(row) for row in rows]
    
    # ========================================================================
    # WEBHOOK VERIFICATION
    # ========================================================================
    
    async def verify_webhook(
        self,
        channel_type: ChannelType,
        payload: Dict[str, Any],
        signature: str
    ) -> bool:
        """
        Verify webhook authenticity
        
        Args:
            channel_type: Source channel
            payload: Webhook payload
            signature: Signature from webhook header
        
        Returns:
            True if signature is valid
        """
        adapter = self.get_adapter(channel_type)
        if not adapter:
            return False
        
        try:
            is_valid = await adapter.verify_webhook(payload, signature)
            
            # Log webhook event
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO channel_webhooks (
                        channel_type, webhook_event, payload, signature,
                        verification_status
                    ) VALUES ($1, $2, $3, $4, $5)
                """,
                    channel_type.value,
                    payload.get('event_type', 'unknown'),
                    payload,
                    signature,
                    'verified' if is_valid else 'failed'
                )
            
            return is_valid
            
        except Exception as e:
            logger.error(f"Webhook verification failed: {e}")
            return False
    
    # ========================================================================
    # BACKGROUND TASKS
    # ========================================================================
    
    async def start_background_tasks(self):
        """Start background maintenance tasks"""
        self.is_running = True
        logger.info("Starting background tasks")
        
        # Start session cleanup task
        asyncio.create_task(self._session_cleanup_task())
    
    async def _session_cleanup_task(self):
        """Close idle sessions periodically"""
        while self.is_running:
            try:
                async with self.db_pool.acquire() as conn:
                    closed_count = await conn.fetchval("""
                        SELECT close_idle_sessions(24)
                    """)
                    
                    if closed_count > 0:
                        logger.info(f"Closed {closed_count} idle sessions")
                
                # Run every hour
                await asyncio.sleep(3600)
                
            except Exception as e:
                logger.error(f"Session cleanup task failed: {e}")
                await asyncio.sleep(3600)
    
    def stop_background_tasks(self):
        """Stop background tasks"""
        self.is_running = False
        logger.info("Stopping background tasks")
    
    # ========================================================================
    # STATISTICS
    # ========================================================================
    
    async def get_channel_statistics(
        self,
        tenant_id: str,
        channel_type: Optional[ChannelType] = None,
        hours_back: int = 24
    ) -> List[Dict[str, Any]]:
        """Get channel statistics"""
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT * FROM get_channel_statistics($1::UUID, $2, $3)
            """,
                uuid.UUID(tenant_id),
                channel_type.value if channel_type else None,
                hours_back
            )
            
            return [dict(row) for row in rows]


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

_interaction_gateway: Optional[InteractionGateway] = None


def initialize_interaction_gateway(db_pool) -> InteractionGateway:
    """Initialize global interaction gateway instance"""
    global _interaction_gateway
    _interaction_gateway = InteractionGateway(db_pool)
    logger.info("Global interaction gateway initialized")
    return _interaction_gateway


def get_interaction_gateway() -> InteractionGateway:
    """Get global interaction gateway instance"""
    if _interaction_gateway is None:
        raise RuntimeError("Interaction gateway not initialized. Call initialize_interaction_gateway() first.")
    return _interaction_gateway
