"""
messaging_channels/telegram_adapter.py

Telegram Bot adapter for conversational operations.

Requires: python-telegram-bot>=20.0
Install: pip install python-telegram-bot
"""

import asyncio
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime

try:
    from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
    from telegram.constants import ParseMode
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    logging.warning("⚠️ python-telegram-bot not installed. Telegram adapter will not work.")

from .base_channel import BaseChannel
from .models import (
    IncomingMessage,
    OutgoingMessage,
    UserIdentity,
    MessageAttachment,
    MessageContext,
    ChannelType,
    MessageType,
    UserRole
)

logger = logging.getLogger(__name__)


class TelegramAdapter(BaseChannel):
    """
    Telegram Bot adapter.
    
    Configuration:
    {
        'bot_token': 'YOUR_BOT_TOKEN_FROM_BOTFATHER',
        'allowed_chat_ids': [],  # Optional: Restrict to specific chats
        'webhook_url': None,  # Optional: For webhook mode (production)
        'webhook_port': 8443
    }
    """
    
    def __init__(self, config: dict):
        super().__init__(ChannelType.TELEGRAM, config)
        
        if not TELEGRAM_AVAILABLE:
            raise ImportError("python-telegram-bot is not installed. Install with: pip install python-telegram-bot")
        
        self.bot_token = config.get('bot_token')
        if not self.bot_token:
            raise ValueError("bot_token is required in Telegram adapter configuration")
        
        self.allowed_chat_ids = config.get('allowed_chat_ids', [])
        self.webhook_url = config.get('webhook_url')
        self.webhook_port = config.get('webhook_port', 8443)
        
        # Telegram Application (bot instance)
        self.application: Optional[Application] = None
        
        logger.info(f"Telegram adapter initialized (webhook: {bool(self.webhook_url)})")
    
    async def start(self) -> bool:
        """Start the Telegram bot"""
        try:
            # Create application
            self.application = Application.builder().token(self.bot_token).build()
            
            # Register handlers
            self.application.add_handler(CommandHandler("start", self._handle_start))
            self.application.add_handler(CommandHandler("help", self._handle_help))
            self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_text_message))
            self.application.add_handler(MessageHandler(filters.PHOTO, self._handle_photo))
            self.application.add_handler(MessageHandler(filters.Document.ALL, self._handle_document))
            self.application.add_handler(MessageHandler(filters.LOCATION, self._handle_location))
            self.application.add_handler(MessageHandler(filters.VOICE, self._handle_voice))
            
            # Add command handlers (will be registered dynamically)
            self.application.add_handler(MessageHandler(filters.COMMAND, self._handle_command))
            
            # Start bot
            if self.webhook_url:
                # Webhook mode (production)
                await self.application.initialize()
                await self.application.bot.set_webhook(url=self.webhook_url)
                await self.application.start()
                logger.info(f"✓ Telegram bot started in WEBHOOK mode: {self.webhook_url}")
            else:
                # Polling mode (development)
                await self.application.initialize()
                await self.application.start()
                await self.application.updater.start_polling()
                logger.info("✓ Telegram bot started in POLLING mode")
            
            self.is_running = True
            return True
            
        except Exception as e:
            logger.error(f"Failed to start Telegram bot: {e}", exc_info=True)
            return False
    
    async def stop(self) -> bool:
        """Stop the Telegram bot"""
        try:
            if self.application:
                await self.application.stop()
                await self.application.shutdown()
                logger.info("✓ Telegram bot stopped")
            
            self.is_running = False
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop Telegram bot: {e}", exc_info=True)
            return False
    
    async def send_message(self, message: OutgoingMessage) -> bool:
        """Send message via Telegram"""
        try:
            chat_id = int(message.channel_user_id)
            
            # Build inline keyboard if provided
            reply_markup = None
            if message.inline_keyboard:
                keyboard = []
                for row in message.inline_keyboard:
                    button_row = [
                        InlineKeyboardButton(
                            text=btn.get('text', ''),
                            callback_data=btn.get('callback_data'),
                            url=btn.get('url')
                        ) for btn in row
                    ]
                    keyboard.append(button_row)
                reply_markup = InlineKeyboardMarkup(keyboard)
            
            # Parse mode
            parse_mode = None
            if message.parse_mode == 'Markdown':
                parse_mode = ParseMode.MARKDOWN_V2
            elif message.parse_mode == 'HTML':
                parse_mode = ParseMode.HTML
            
            # Send message
            sent_msg = await self.application.bot.send_message(
                chat_id=chat_id,
                text=message.text,
                parse_mode=parse_mode,
                reply_markup=reply_markup,
                reply_to_message_id=message.reply_to_message_id
            )
            
            message.sent_at = datetime.utcnow()
            message.delivered = True
            
            logger.info(f"✓ Sent Telegram message to {chat_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}", exc_info=True)
            return False
    
    async def send_text(self, channel_user_id: str, text: str, **kwargs) -> bool:
        """Send plain text message"""
        message = OutgoingMessage(
            channel=ChannelType.TELEGRAM,
            channel_user_id=channel_user_id,
            text=text,
            parse_mode=kwargs.get('parse_mode', 'Markdown')
        )
        return await self.send_message(message)
    
    async def get_user_info(self, channel_user_id: str) -> Optional[UserIdentity]:
        """Get Telegram user information"""
        try:
            chat_id = int(channel_user_id)
            chat = await self.application.bot.get_chat(chat_id)
            
            user_identity = UserIdentity(
                channel=ChannelType.TELEGRAM,
                channel_user_id=str(chat_id),
                username=chat.username,
                first_name=chat.first_name,
                last_name=chat.last_name,
                role=UserRole.CITIZEN  # Default, will be updated later
            )
            
            return user_identity
            
        except Exception as e:
            logger.error(f"Failed to get Telegram user info: {e}", exc_info=True)
            return None
    
    async def download_attachment(self, file_id: str, destination_path: str) -> bool:
        """Download file from Telegram"""
        try:
            file = await self.application.bot.get_file(file_id)
            await file.download_to_drive(destination_path)
            logger.info(f"✓ Downloaded Telegram file: {file_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download Telegram file: {e}", exc_info=True)
            return False
    
    # ========================================================================
    # MESSAGE HANDLERS (convert Telegram updates to IncomingMessage)
    # ========================================================================
    
    async def _handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="🤖 مرحباً بك في نظام الموظف الرقمي\n\n"
                 "أنا هنا لمساعدتك في:\n"
                 "• تقديم البلاغات والشكاوى\n"
                 "• متابعة الطلبات\n"
                 "• إدارة المهام (للموظفين)\n\n"
                 "استخدم /help لمعرفة الأوامر المتاحة"
        )
    
    async def _handle_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="📋 الأوامر المتاحة:\n\n"
                 "للموظفين:\n"
                 "/my_tasks - عرض مهامك\n"
                 "/approve <رقم> - الموافقة على طلب\n"
                 "/status <رقم> - حالة الطلب\n\n"
                 "للمواطنين:\n"
                 "/track <رقم> - تتبع طلبك\n"
                 "/new_request - طلب جديد\n\n"
                 "يمكنك أيضاً إرسال رسالة نصية مباشرة لتقديم بلاغ"
        )
    
    async def _handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle regular text messages"""
        message = await self._telegram_to_incoming_message(update, MessageType.TEXT)
        await self.dispatch_message(message)
    
    async def _handle_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle custom commands"""
        message = await self._telegram_to_incoming_message(update, MessageType.COMMAND)
        await self.dispatch_message(message)
    
    async def _handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle photo messages"""
        message = await self._telegram_to_incoming_message(update, MessageType.IMAGE)
        
        # Extract largest photo
        if update.message.photo:
            photo = update.message.photo[-1]  # Largest size
            attachment = MessageAttachment(
                attachment_type='image',
                file_id=photo.file_id,
                file_size=photo.file_size,
                mime_type='image/jpeg'
            )
            message.attachments.append(attachment)
        
        await self.dispatch_message(message)
    
    async def _handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle document messages"""
        message = await self._telegram_to_incoming_message(update, MessageType.DOCUMENT)
        
        if update.message.document:
            doc = update.message.document
            attachment = MessageAttachment(
                attachment_type='document',
                file_id=doc.file_id,
                file_name=doc.file_name,
                file_size=doc.file_size,
                mime_type=doc.mime_type
            )
            message.attachments.append(attachment)
        
        await self.dispatch_message(message)
    
    async def _handle_location(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle location messages"""
        message = await self._telegram_to_incoming_message(update, MessageType.LOCATION)
        
        if update.message.location:
            loc = update.message.location
            attachment = MessageAttachment(
                attachment_type='location',
                latitude=loc.latitude,
                longitude=loc.longitude
            )
            message.attachments.append(attachment)
        
        await self.dispatch_message(message)
    
    async def _handle_voice(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle voice messages"""
        message = await self._telegram_to_incoming_message(update, MessageType.VOICE)
        
        if update.message.voice:
            voice = update.message.voice
            attachment = MessageAttachment(
                attachment_type='voice',
                file_id=voice.file_id,
                file_size=voice.file_size,
                mime_type=voice.mime_type
            )
            message.attachments.append(attachment)
        
        await self.dispatch_message(message)
    
    async def _telegram_to_incoming_message(
        self, 
        update: Update, 
        message_type: MessageType
    ) -> IncomingMessage:
        """Convert Telegram Update to IncomingMessage"""
        
        # Extract user info
        user = update.effective_user
        user_identity = UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id=str(user.id),
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            role=UserRole.CITIZEN  # Default
        )
        
        # Create message context
        context = MessageContext(
            session_id=f"telegram_{user.id}",
            conversation_id=f"chat_{update.effective_chat.id}",
            language='ar'
        )
        
        # Create incoming message
        incoming_message = IncomingMessage(
            message_id=str(update.message.message_id),
            channel=ChannelType.TELEGRAM,
            user=user_identity,
            text=update.message.text or update.message.caption,
            message_type=message_type,
            timestamp=update.message.date,
            context=context,
            raw_data=update.to_dict()
        )
        
        return incoming_message
