"""
messaging_channels/models.py

Data models for conversational operations.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
import json


class ChannelType(str, Enum):
    """Messaging channel types"""
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    SMS = "sms"
    EMAIL = "email"
    WEB_CHAT = "web_chat"


class MessageType(str, Enum):
    """Message content types"""
    TEXT = "text"
    COMMAND = "command"
    IMAGE = "image"
    DOCUMENT = "document"
    LOCATION = "location"
    VOICE = "voice"
    VIDEO = "video"
    STICKER = "sticker"


class UserRole(str, Enum):
    """User roles in conversational interface"""
    CITIZEN = "citizen"
    EMPLOYEE = "employee"
    ADMIN = "admin"
    SYSTEM = "system"


@dataclass
class UserIdentity:
    """
    Unified user identity across channels.
    Links external platform IDs to internal employee/citizen records.
    """
    channel: ChannelType
    channel_user_id: str  # Platform-specific ID (Telegram chat_id, WhatsApp number, etc.)
    
    # Optional internal linking
    employee_id: Optional[int] = None  # Link to erp_core.employees
    citizen_id: Optional[int] = None  # Link to citizens table (future)
    
    # User info from platform
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone_number: Optional[str] = None
    
    # Role determination
    role: UserRole = UserRole.CITIZEN
    
    # Permissions
    permissions: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'channel': self.channel.value,
            'channel_user_id': self.channel_user_id,
            'employee_id': self.employee_id,
            'citizen_id': self.citizen_id,
            'username': self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'phone_number': self.phone_number,
            'role': self.role.value,
            'permissions': self.permissions
        }


@dataclass
class MessageAttachment:
    """
    File/media attachment in a message.
    """
    attachment_type: str  # image, document, voice, video, location
    file_id: Optional[str] = None  # Platform-specific file ID
    file_url: Optional[str] = None
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    
    # For location attachments
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'attachment_type': self.attachment_type,
            'file_id': self.file_id,
            'file_url': self.file_url,
            'file_name': self.file_name,
            'file_size': self.file_size,
            'mime_type': self.mime_type,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'location_name': self.location_name
        }


@dataclass
class MessageContext:
    """
    Conversation context and metadata.
    """
    session_id: Optional[str] = None
    conversation_id: Optional[str] = None
    thread_id: Optional[str] = None  # For threaded conversations
    
    # Request tracking
    service_request_id: Optional[int] = None  # Link to service requests
    work_order_id: Optional[int] = None  # Link to work orders
    proposal_id: Optional[int] = None  # Link to assistant proposals
    
    # State tracking
    awaiting_approval: bool = False
    approval_type: Optional[str] = None
    
    # Metadata
    language: str = "ar"  # ar, en
    timezone: str = "Asia/Riyadh"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'session_id': self.session_id,
            'conversation_id': self.conversation_id,
            'thread_id': self.thread_id,
            'service_request_id': self.service_request_id,
            'work_order_id': self.work_order_id,
            'proposal_id': self.proposal_id,
            'awaiting_approval': self.awaiting_approval,
            'approval_type': self.approval_type,
            'language': self.language,
            'timezone': self.timezone
        }


@dataclass
class IncomingMessage:
    """
    Unified incoming message from any channel.
    """
    # Core identifiers
    message_id: str  # Platform-specific message ID
    channel: ChannelType
    user: UserIdentity
    
    # Content
    text: Optional[str] = None
    message_type: MessageType = MessageType.TEXT
    attachments: List[MessageAttachment] = field(default_factory=list)
    
    # Metadata
    timestamp: datetime = field(default_factory=datetime.utcnow)
    context: MessageContext = field(default_factory=MessageContext)
    
    # Raw platform data (for debugging)
    raw_data: Dict[str, Any] = field(default_factory=dict)
    
    def is_command(self) -> bool:
        """Check if message is a command (starts with /)"""
        return self.text and self.text.strip().startswith('/')
    
    def get_command(self) -> Optional[str]:
        """Extract command name (e.g., '/my_tasks' -> 'my_tasks')"""
        if self.is_command():
            return self.text.strip().split()[0][1:]  # Remove '/' prefix
        return None
    
    def get_command_args(self) -> List[str]:
        """Extract command arguments"""
        if self.is_command():
            parts = self.text.strip().split()
            return parts[1:] if len(parts) > 1 else []
        return []
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'message_id': self.message_id,
            'channel': self.channel.value,
            'user': self.user.to_dict(),
            'text': self.text,
            'message_type': self.message_type.value,
            'attachments': [att.to_dict() for att in self.attachments],
            'timestamp': self.timestamp.isoformat(),
            'context': self.context.to_dict(),
            'raw_data': self.raw_data
        }


@dataclass
class OutgoingMessage:
    """
    Unified outgoing message to any channel.
    """
    # Target
    channel: ChannelType
    channel_user_id: str  # Where to send
    
    # Content
    text: str
    attachments: List[MessageAttachment] = field(default_factory=list)
    
    # Formatting options (platform-specific)
    parse_mode: Optional[str] = "Markdown"  # Markdown, HTML, None
    reply_to_message_id: Optional[str] = None
    
    # Interactive elements
    inline_keyboard: Optional[List[List[Dict[str, str]]]] = None  # Buttons
    
    # Context
    context: MessageContext = field(default_factory=MessageContext)
    
    # Tracking
    sent_at: Optional[datetime] = None
    delivered: bool = False
    read: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'channel': self.channel.value,
            'channel_user_id': self.channel_user_id,
            'text': self.text,
            'attachments': [att.to_dict() for att in self.attachments],
            'parse_mode': self.parse_mode,
            'reply_to_message_id': self.reply_to_message_id,
            'inline_keyboard': self.inline_keyboard,
            'context': self.context.to_dict(),
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'delivered': self.delivered,
            'read': self.read
        }
