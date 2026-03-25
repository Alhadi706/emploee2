"""
Telegram Bot Integration - تكامل بوت تليجرام
===========================================

Telegram Bot for AI system interaction.

Features:
    - Send/receive messages
    - Send alerts and notifications
    - Receive commands
    - Share location
    - Send map links
    - Query AI system
"""

import logging
import os
from typing import Dict, Any, Optional, List
import asyncio

logger = logging.getLogger(__name__)

# Telegram Bot API imports (pip install python-telegram-bot)
try:
    from telegram import Update, Bot, InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.ext import (
        Application,
        CommandHandler,
        MessageHandler,
        CallbackQueryHandler,
        filters,
        ContextTypes
    )
    TELEGRAM_AVAILABLE = True
except ImportError:
    logger.warning("⚠️ python-telegram-bot not installed. Telegram integration disabled.")
    TELEGRAM_AVAILABLE = False


class TelegramBot:
    """
    بوت تليجرام
    
    Integrates Telegram Bot API with AI system.
    """
    
    def __init__(self, token: Optional[str] = None):
        """
        تهيئة بوت تليجرام
        
        Args:
            token: Telegram Bot API token (or from env TELEGRAM_BOT_TOKEN)
        """
        self.token = token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.bot: Optional[Bot] = None
        self.app: Optional[Application] = None
        self.message_handler = None  # Will be set by gateway
        
        if not self.token:
            logger.warning("⚠️ No Telegram bot token provided. Bot disabled.")
            self.enabled = False
        else:
            self.enabled = TELEGRAM_AVAILABLE
            if self.enabled:
                logger.info("🤖 Telegram Bot initialized")
    
    async def start(self):
        """بدء تشغيل البوت"""
        if not self.enabled:
            logger.warning("⚠️ Telegram bot is disabled")
            return
        
        try:
            # Build application
            self.app = Application.builder().token(self.token).build()
            self.bot = self.app.bot
            
            # Register handlers
            self._register_handlers()
            
            # Start bot
            await self.app.initialize()
            await self.app.start()
            logger.info("✅ Telegram bot started successfully")
        
        except Exception as e:
            logger.error(f"❌ Failed to start Telegram bot: {e}")
            self.enabled = False
    
    async def stop(self):
        """إيقاف البوت"""
        if self.app:
            await self.app.stop()
            await self.app.shutdown()
            logger.info("🛑 Telegram bot stopped")
    
    def _register_handlers(self):
        """تسجيل معالجات الأوامر"""
        # Command handlers
        self.app.add_handler(CommandHandler("start", self._cmd_start))
        self.app.add_handler(CommandHandler("help", self._cmd_help))
        self.app.add_handler(CommandHandler("status", self._cmd_status))
        self.app.add_handler(CommandHandler("alerts", self._cmd_alerts))
        self.app.add_handler(CommandHandler("map", self._cmd_map))
        
        # Message handler (text messages)
        self.app.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            self._handle_text_message
        ))
        
        # Location handler
        self.app.add_handler(MessageHandler(
            filters.LOCATION,
            self._handle_location
        ))
        
        # Callback query handler (inline buttons)
        self.app.add_handler(CallbackQueryHandler(self._handle_callback))
        
        logger.info("📝 Telegram handlers registered")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # COMMAND HANDLERS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """أمر /start"""
        user = update.effective_user
        welcome_message = f"""
مرحباً {user.first_name}! 👋

أنا مساعد AI للموظفين الرقميين.
يمكنني مساعدتك في:

📊 الاستعلام عن البيانات
🗺️ المعلومات الجغرافية
⚠️ التنبيهات والإشعارات
📈 التقارير والإحصائيات

استخدم /help لرؤية جميع الأوامر.
"""
        
        # Create inline keyboard
        keyboard = [
            [
                InlineKeyboardButton("📊 حالة النظام", callback_data="status"),
                InlineKeyboardButton("🗺️ عرض الخريطة", callback_data="map")
            ],
            [
                InlineKeyboardButton("⚠️ التنبيهات", callback_data="alerts"),
                InlineKeyboardButton("❓ المساعدة", callback_data="help")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            welcome_message,
            reply_markup=reply_markup
        )
        
        logger.info(f"📱 User {user.id} started bot")
    
    async def _cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """أمر /help"""
        help_text = """
الأوامر المتاحة:

/start - بدء المحادثة
/help - عرض المساعدة
/status - حالة النظام
/alerts - عرض التنبيهات النشطة
/map - عرض الخريطة التفاعلية

يمكنك أيضاً:
• إرسال أي سؤال مباشرة
• مشاركة موقعك لتحليل جغرافي
• الرد على التنبيهات

مثال:
"ما هي أقرب محطة ضخ من موقعي؟"
"""
        await update.message.reply_text(help_text)
    
    async def _cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """أمر /status"""
        # Fetch system status (mock)
        status_text = """
📊 حالة النظام

✅ النظام: نشط
✅ قاعدة البيانات: متصلة
✅ AI Engine: جاهز
✅ Map Services: متاح

📈 الإحصائيات:
• المشاريع النشطة: 89
• الأصول المسجلة: 2,403
• التنبيهات النشطة: 12
"""
        await update.message.reply_text(status_text)
    
    async def _cmd_alerts(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """أمر /alerts"""
        # Fetch active alerts (mock)
        alerts_text = """
⚠️ التنبيهات النشطة (12)

🔴 حرجة (3):
• أصل PUMP_001 - صحة منخفضة: 25%
• محطة الزاوية - انقطاع الكهرباء
• خط أنابيب B12 - تسرب محتمل

🟠 عالية (5):
• صيانة عاجلة مطلوبة لـ 3 محولات
• تجاوز ميزانية مشروع PROJ_045

🟡 متوسطة (4):
• صيانة دورية مستحقة لـ 4 أصول
"""
        
        # Add action buttons
        keyboard = [
            [InlineKeyboardButton("🔍 عرض التفاصيل", callback_data="alerts_detail")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            alerts_text,
            reply_markup=reply_markup
        )
    
    async def _cmd_map(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """أمر /map"""
        # Generate map link
        map_url = "https://your-app.com/map"  # Replace with actual URL
        
        map_text = f"""
🗺️ الخريطة التفاعلية

افتح الخريطة لعرض:
• مواقع الأصول
• المشاريع الجارية
• مناطق الخطر
• طرق الوصول

🔗 [افتح الخريطة]({map_url})
"""
        await update.message.reply_text(
            map_text,
            parse_mode='Markdown',
            disable_web_page_preview=False
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # MESSAGE HANDLERS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """معالجة الرسائل النصية"""
        user = update.effective_user
        message_text = update.message.text
        
        logger.info(f"📨 Received message from {user.id}: {message_text[:50]}...")
        
        # Send typing indicator
        await update.message.chat.send_action(action="typing")
        
        # Forward to message handler (set by gateway)
        if self.message_handler:
            try:
                # Create message dict in Telegram format
                telegram_message = {
                    "message_id": update.message.message_id,
                    "from": {
                        "id": user.id,
                        "username": user.username,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "language_code": user.language_code
                    },
                    "chat": {
                        "id": update.effective_chat.id,
                        "type": update.effective_chat.type
                    },
                    "date": int(update.message.date.timestamp()),
                    "text": message_text
                }
                
                # Process through gateway
                response = await self.message_handler(
                    source="telegram",
                    raw_message=telegram_message
                )
                
                # Send response
                await self._send_response(update, response)
            
            except Exception as e:
                logger.error(f"❌ Error processing message: {e}")
                await update.message.reply_text(
                    "عذراً، حدث خطأ أثناء معالجة رسالتك. الرجاء المحاولة مرة أخرى."
                )
        else:
            await update.message.reply_text(
                "البوت غير جاهز حالياً. الرجاء المحاولة لاحقاً."
            )
    
    async def _handle_location(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """معالجة مشاركة الموقع"""
        user = update.effective_user
        location = update.message.location
        
        logger.info(f"📍 Received location from {user.id}: {location.latitude}, {location.longitude}")
        
        # Create location query
        query = f"تحليل الموقع: lat={location.latitude}, lon={location.longitude}"
        
        # Forward with location context
        if self.message_handler:
            telegram_message = {
                "message_id": update.message.message_id,
                "from": {
                    "id": user.id,
                    "username": user.username,
                    "first_name": user.first_name
                },
                "chat": {"id": update.effective_chat.id},
                "date": int(update.message.date.timestamp()),
                "text": "ما هي أقرب الأصول من موقعي؟",
                "location": {
                    "latitude": location.latitude,
                    "longitude": location.longitude
                }
            }
            
            response = await self.message_handler("telegram", telegram_message)
            await self._send_response(update, response)
        else:
            await update.message.reply_text("شكراً على مشاركة موقعك!")
    
    async def _handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """معالجة أزرار الإجراءات"""
        query = update.callback_query
        await query.answer()
        
        callback_data = query.data
        
        if callback_data == "status":
            await self._cmd_status(update, context)
        elif callback_data == "alerts":
            await self._cmd_alerts(update, context)
        elif callback_data == "map":
            await self._cmd_map(update, context)
        elif callback_data == "help":
            await self._cmd_help(update, context)
        elif callback_data == "alerts_detail":
            await query.edit_message_text("جاري تحميل التفاصيل...")
    
    async def _send_response(self, update: Update, response: Dict[str, Any]):
        """إرسال رد AI"""
        # Extract response text
        response_text = response.get("response", "لا يوجد رد")
        
        # Check for map commands
        map_commands = response.get("map_commands", [])
        if map_commands:
            response_text += "\n\n🗺️ يمكنك عرض النتائج على الخريطة التفاعلية."
        
        # Send response
        await update.message.reply_text(response_text[:4000])  # Telegram limit
        
        # If there's additional data, offer to show it
        if response.get("data"):
            keyboard = [[InlineKeyboardButton("📊 عرض التفاصيل", callback_data="show_details")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                "هل تريد رؤية المزيد من التفاصيل؟",
                reply_markup=reply_markup
            )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # OUTBOUND MESSAGES (Alerts, Notifications)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def send_message(
        self,
        chat_id: int,
        message: str,
        parse_mode: Optional[str] = None,
        reply_markup: Optional[InlineKeyboardMarkup] = None
    ):
        """
        إرسال رسالة إلى مستخدم
        
        Args:
            chat_id: Telegram chat ID
            message: Message text
            parse_mode: 'Markdown' or 'HTML'
            reply_markup: Inline keyboard
        """
        if not self.bot:
            logger.warning("⚠️ Bot not initialized")
            return
        
        try:
            await self.bot.send_message(
                chat_id=chat_id,
                text=message,
                parse_mode=parse_mode,
                reply_markup=reply_markup
            )
            logger.info(f"✅ Message sent to {chat_id}")
        except Exception as e:
            logger.error(f"❌ Failed to send message: {e}")
    
    async def send_alert(
        self,
        chat_id: int,
        alert: Dict[str, Any]
    ):
        """
        إرسال تنبيه
        
        Args:
            chat_id: Telegram chat ID
            alert: Alert data
        """
        # Format alert
        severity = alert.get("severity", "medium")
        icon = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}.get(severity, "⚠️")
        
        alert_text = f"""
{icon} تنبيه جديد

{alert.get('title', 'تنبيه')}

{alert.get('message', '')}

الأولوية: {severity}
الوقت: {alert.get('timestamp', 'الآن')}
"""
        
        # Add action buttons if available
        keyboard = []
        if alert.get("action_url"):
            keyboard.append([InlineKeyboardButton("🔗 عرض التفاصيل", url=alert["action_url"])])
        
        if alert.get("acknowledge"):
            keyboard.append([InlineKeyboardButton("✅ تأكيد الاستلام", callback_data=f"ack_{alert.get('id')}")])
        
        reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
        
        await self.send_message(chat_id, alert_text, reply_markup=reply_markup)
    
    async def send_location(
        self,
        chat_id: int,
        latitude: float,
        longitude: float,
        title: Optional[str] = None
    ):
        """
        إرسال موقع جغرافي
        
        Args:
            chat_id: Telegram chat ID
            latitude: Latitude
            longitude: Longitude
            title: Location title
        """
        if not self.bot:
            return
        
        try:
            await self.bot.send_location(
                chat_id=chat_id,
                latitude=latitude,
                longitude=longitude
            )
            
            if title:
                await self.bot.send_message(chat_id=chat_id, text=f"📍 {title}")
            
            logger.info(f"📍 Location sent to {chat_id}")
        except Exception as e:
            logger.error(f"❌ Failed to send location: {e}")
    
    def set_message_handler(self, handler):
        """تعيين معالج الرسائل (من Gateway)"""
        self.message_handler = handler
        logger.info("✅ Message handler set for Telegram bot")


# Singleton
_telegram_bot = None

def get_telegram_bot(token: Optional[str] = None) -> TelegramBot:
    """الحصول على نسخة واحدة من Telegram bot"""
    global _telegram_bot
    if _telegram_bot is None:
        _telegram_bot = TelegramBot(token)
    return _telegram_bot
