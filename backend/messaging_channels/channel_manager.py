"""
messaging_channels/channel_manager.py

Unified channel manager to coordinate multiple messaging platforms.
"""

import asyncio
import asyncpg
import logging
from typing import Dict, List, Optional, Callable, Awaitable

from .base_channel import BaseChannel, ChannelType
from .models import IncomingMessage, OutgoingMessage
from conversational_core import (
    get_or_create_conversational_user,
    log_command_execution
)

logger = logging.getLogger(__name__)


class ChannelManager:
    """
    Manages multiple messaging channels (Telegram, WhatsApp, SMS, etc.)
    Routes messages, handles authentication, sends notifications.
    """
    
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool
        self.channels: Dict[ChannelType, BaseChannel] = {}
        self.message_handler: Optional[Callable[[IncomingMessage, asyncpg.Pool], Awaitable[None]]] = None
        
        logger.info("Channel Manager initialized")
    
    def register_channel(self, channel: BaseChannel):
        """Register a messaging channel"""
        channel_type = channel.get_channel_type()
        self.channels[channel_type] = channel
        
        # Register ourselves as message handler for this channel
        channel.register_message_handler(self._handle_incoming_message)
        
        logger.info(f"Registered channel: {channel_type.value}")
    
    def set_message_handler(self, handler: Callable[[IncomingMessage, asyncpg.Pool], Awaitable[None]]):
        """Set the global message handler (command router)"""
        self.message_handler = handler
        logger.info("Message handler registered")
    
    async def start_all_channels(self) -> Dict[ChannelType, bool]:
        """Start all registered channels"""
        results = {}
        for channel_type, channel in self.channels.items():
            try:
                success = await channel.start()
                results[channel_type] = success
                logger.info(f"{'✓' if success else '✗'} {channel_type.value} channel started")
            except Exception as e:
                logger.error(f"Failed to start {channel_type.value}: {e}", exc_info=True)
                results[channel_type] = False
        
        return results
    
    async def stop_all_channels(self) -> Dict[ChannelType, bool]:
        """Stop all registered channels"""
        results = {}
        for channel_type, channel in self.channels.items():
            try:
                success = await channel.stop()
                results[channel_type] = success
                logger.info(f"{'✓' if success else '✗'} {channel_type.value} channel stopped")
            except Exception as e:
                logger.error(f"Failed to stop {channel_type.value}: {e}", exc_info=True)
                results[channel_type] = False
        
        return results
    
    async def send_message(self, message: OutgoingMessage) -> bool:
        """Send message through appropriate channel"""
        channel = self.channels.get(message.channel)
        if not channel:
            logger.error(f"Channel {message.channel.value} not registered")
            return False
        
        return await channel.send_message(message)
    
    async def send_notification_to_employee(
        self,
        employee_id: int,
        text: str,
        **kwargs
    ) -> bool:
        """
        Send notification to employee via their registered channel.
        Returns True if sent successfully.
        """
        try:
            # Find employee's conversational user
            async with self.pool.acquire() as conn:
                user = await conn.fetchrow("""
                    SELECT channel, channel_user_id
                    FROM conversational_core.users
                    WHERE employee_id = $1 AND is_active = TRUE AND notifications_enabled = TRUE
                    LIMIT 1
                """, employee_id)
                
                if not user:
                    logger.warning(f"No active conversational user for employee {employee_id}")
                    return False
                
                # Send via appropriate channel
                channel_type = ChannelType(user['channel'])
                channel = self.channels.get(channel_type)
                
                if not channel:
                    logger.error(f"Channel {channel_type.value} not registered")
                    return False
                
                return await channel.send_text(
                    user['channel_user_id'],
                    text,
                    **kwargs
                )
        
        except Exception as e:
            logger.error(f"Failed to send notification to employee {employee_id}: {e}", exc_info=True)
            return False
    
    async def _handle_incoming_message(self, message: IncomingMessage):
        """Handle incoming message from any channel"""
        try:
            # 1. Get or create conversational user
            user_record = await get_or_create_conversational_user(
                self.pool,
                message.channel.value,
                message.user.channel_user_id,
                message.user.username,
                message.user.first_name,
                message.user.last_name,
                message.user.phone_number
            )
            
            # 2. Update message user with database ID
            message.user.employee_id = user_record.get('employee_id')
            message.user.citizen_id = user_record.get('citizen_id')
            message.user.role = user_record.get('role', 'citizen')
            
            # 3. Store message in database
            async with self.pool.acquire() as conn:
                message_id = await conn.fetchval("""
                    INSERT INTO conversational_core.messages (
                        message_id, channel, direction, user_id, channel_user_id,
                        message_text, message_type, attachments, is_command,
                        command_name, command_args, session_id, conversation_id,
                        timestamp, raw_data
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                    RETURNING id
                """,
                    message.message_id,
                    message.channel.value,
                    'incoming',
                    user_record['id'],
                    message.user.channel_user_id,
                    message.text,
                    message.message_type.value,
                    [att.to_dict() for att in message.attachments],
                    message.is_command(),
                    message.get_command(),
                    message.get_command_args(),
                    message.context.session_id,
                    message.context.conversation_id,
                    message.timestamp,
                    message.raw_data
                )
                
                message.context.conversation_id = str(message_id)
            
            logger.info(f"Stored incoming message {message_id} from user {user_record['id']}")
            
            # 4. Dispatch to message handler (command router)
            if self.message_handler:
                await self.message_handler(message, self.pool)
            else:
                logger.warning("No message handler registered - message not processed")
        
        except Exception as e:
            logger.error(f"Error handling incoming message: {e}", exc_info=True)
    
    def get_active_channels(self) -> List[ChannelType]:
        """Get list of active channels"""
        return [ct for ct, ch in self.channels.items() if ch.is_active()]
