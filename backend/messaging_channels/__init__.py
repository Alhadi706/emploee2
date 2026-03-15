"""
messaging_channels/

Phase 8.5: Conversational Operations Layer

Unified abstraction for Telegram, WhatsApp, and future messaging platforms.
Enables employees and citizens to interact with the system via chat interfaces.
"""

from .base_channel import BaseChannel, ChannelType
from .models import (
    IncomingMessage,
    OutgoingMessage,
    UserIdentity,
    MessageAttachment,
    MessageContext
)
from .channel_manager import ChannelManager

__all__ = [
    'BaseChannel',
    'ChannelType',
    'IncomingMessage',
    'OutgoingMessage',
    'UserIdentity',
    'MessageAttachment',
    'MessageContext',
    'ChannelManager'
]

__version__ = '8.5.0'
