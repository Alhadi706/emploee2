"""
messaging_channels/base_channel.py

Abstract base class for messaging channel adapters.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Callable, Awaitable
import asyncio
import logging

from .models import (
    IncomingMessage,
    OutgoingMessage,
    UserIdentity,
    ChannelType
)

logger = logging.getLogger(__name__)


class BaseChannel(ABC):
    """
    Abstract base class for messaging channel adapters.
    
    All channel implementations (Telegram, WhatsApp, SMS, etc.) must inherit from this
    and implement the abstract methods.
    """
    
    def __init__(self, channel_type: ChannelType, config: dict):
        self.channel_type = channel_type
        self.config = config
        self.is_running = False
        self.message_handlers: List[Callable[[IncomingMessage], Awaitable[None]]] = []
        
    @abstractmethod
    async def start(self) -> bool:
        """
        Start listening for messages on this channel.
        Returns True if started successfully.
        """
        pass
    
    @abstractmethod
    async def stop(self) -> bool:
        """
        Stop listening for messages on this channel.
        Returns True if stopped successfully.
        """
        pass
    
    @abstractmethod
    async def send_message(self, message: OutgoingMessage) -> bool:
        """
        Send a message through this channel.
        Returns True if sent successfully.
        """
        pass
    
    @abstractmethod
    async def send_text(self, channel_user_id: str, text: str, **kwargs) -> bool:
        """
        Convenience method to send plain text message.
        """
        pass
    
    @abstractmethod
    async def get_user_info(self, channel_user_id: str) -> Optional[UserIdentity]:
        """
        Get user information from the platform.
        Returns UserIdentity if found, None otherwise.
        """
        pass
    
    @abstractmethod
    async def download_attachment(self, file_id: str, destination_path: str) -> bool:
        """
        Download an attachment file from the platform.
        Returns True if download successful.
        """
        pass
    
    def register_message_handler(self, handler: Callable[[IncomingMessage], Awaitable[None]]):
        """
        Register a message handler function.
        Handler receives IncomingMessage and processes it.
        """
        self.message_handlers.append(handler)
        logger.info(f"Registered message handler for {self.channel_type.value}")
    
    async def dispatch_message(self, message: IncomingMessage):
        """
        Dispatch incoming message to all registered handlers.
        """
        logger.info(f"Dispatching message from {message.user.channel_user_id} on {self.channel_type.value}")
        
        for handler in self.message_handlers:
            try:
                await handler(message)
            except Exception as e:
                logger.error(f"Error in message handler: {e}", exc_info=True)
    
    def get_channel_type(self) -> ChannelType:
        """Get the channel type"""
        return self.channel_type
    
    def is_active(self) -> bool:
        """Check if channel is actively listening"""
        return self.is_running
