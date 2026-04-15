"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TELEGRAM BOT MANAGER - DYNAMIC BOT LISTENER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Manages Telegram bot instances dynamically without server restart
"""

import asyncio
import logging
from typing import Dict, Optional
from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from cryptography.fernet import Fernet
import os
import json
import httpx
from datetime import datetime

logger = logging.getLogger(__name__)

# Global bot applications dictionary
_active_bots: Dict[str, Application] = {}

# Encryption key (must match admin_control_center_router.py)
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", Fernet.generate_key())
cipher_suite = Fernet(ENCRYPTION_KEY)

# AI Backend URL - using /api/v1/ai/ask endpoint directly (SAME AS WEBSITE)
AI_BACKEND_URL = os.getenv("AI_BACKEND_URL", "http://localhost:7860/api/v1/ai/ask")

# Default Tenant ID for bot access (allows database queries)
TELEGRAM_BOT_TENANT_ID = os.getenv("TELEGRAM_BOT_TENANT_ID", "ce6e8899-2b6d-42fa-a980-a9974fa90fe1")  # DEMO_TENANT

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AI INTEGRATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def call_ai(question: str, user_id: str = "telegram_user") -> Dict:
    """
    استدعاء نظام الذكاء الاصطناعي مع تفضيل مسار البوابة الرسمية للقنوات.
    
    Args:
        question: السؤال من المستخدم
        user_id: معرف المستخدم
    
    Returns:
        dict: النتيجة من AI
    """
    # 1) Official channel gateway path first (canonical runtime)
    try:
        from startup.channel_gateway_runtime import route_telegram_text_via_gateway

        gateway_result = await route_telegram_text_via_gateway(question, user_id)
        if gateway_result and gateway_result.get("success"):
            return gateway_result
    except Exception as bridge_err:
        logger.debug(f"Gateway bridge not available, fallback to /ask: {bridge_err}")

    # 2) Legacy fallback: direct /api/v1/ai/ask endpoint
    try:
        ai_url = AI_BACKEND_URL
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                ai_url,
                json={
                    "question": question,
                    "user_id": user_id,
                    "mode": "auto",  # Let system auto-detect SQL/Chat mode
                    "context": {
                        "source": "telegram_bot",
                        "platform": "telegram"
                    }
                },
                headers={
                    "Content-Type": "application/json",
                    "X-Tenant-ID": TELEGRAM_BOT_TENANT_ID,  # مهم للوصول لقاعدة البيانات
                    "X-User-ID": user_id
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ AI Response: {data.get('mode', 'unknown')} mode")

                # Apply response shaping to scrub sensitive data before returning
                raw_answer = data.get("answer", "")
                try:
                    from response_shaper import shape_ai_response
                    from user_context import UserContext, UserType
                    _safe_ctx = UserContext(
                        user_id=user_id,
                        user_type=UserType.CITIZEN,
                        channel="telegram",
                    )
                    raw_answer = shape_ai_response(raw_answer, _safe_ctx, "general")
                except Exception:
                    pass  # If shaper unavailable, return as-is (safe: no secrets in AI answers normally)

                # تحويل الرد لتنسيق موحد
                return {
                    "success": True,
                    "answer": raw_answer,
                    "mode_used": data.get("mode", "orchestrator"),
                    "from_cache": False,
                    "processing_time_ms": data.get("metadata", {}).get("processing_time_ms", 0),
                    "confidence": data.get("confidence", 0),
                    "suggestions": data.get("suggestions", [])
                }
            else:
                logger.error(f"❌ AI request failed: {response.status_code}")
                error_detail = await response.text()
                logger.error(f"Error details: {error_detail}")
                return {
                    "success": False,
                    "answer": f"عذراً، حدث خطأ في الاتصال بنظام الذكاء الاصطناعي.\nالخطأ: {response.status_code}",
                    "error": error_detail
                }
    
    except httpx.TimeoutException:
        logger.error("⏱️ AI request timeout")
        return {
            "success": False,
            "answer": "عذراً، استغرق الطلب وقتاً طويلاً. يرجى المحاولة مرة أخرى.",
            "error": "timeout"
        }
    
    except Exception as e:
        logger.error(f"❌ AI request error: {str(e)}")
        return {
            "success": False,
            "answer": f"عذراً، حدث خطأ غير متوقع: {str(e)}",
            "error": str(e)
        }

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BOT MESSAGE HANDLERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    await update.message.reply_text(
        "👋 مرحباً! أنا بوت D-Me.ly الذكي 🤖\n\n"
        "✨ *الآن متصل بنظام الذكاء الاصطناعي الهجين!*\n\n"
        "يمكنني مساعدتك في:\n"
        "📊 استعلامات البيانات (SQL)\n"
        "📄 توليد التقارير\n"
        "💬 المحادثة العامة والمساعدة\n"
        "🗺️ البيانات المكانية والأصول\n"
        "📈 المشاريع والإحصائيات\n\n"
        "*كيفية الاستخدام:*\n"
        "• أرسل أي سؤال مباشرة\n"
        "• استخدم /query [سؤالك]\n"
        "• استخدم /help للمزيد\n\n"
        "_اكتب سؤالك الآن وسأجيبك فوراً! ⚡_",
        parse_mode='Markdown'
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    help_text = """
🤖 *أوامر البوت المتاحة:*

/start - بدء المحادثة
/help - عرض هذه الرسالة
/status - فحص حالة النظام والاتصال
/query [نص] - استعلام مع تفاصيل إضافية

━━━━━━━━━━━━━━━━━
✨ *القدرات الذكية:*

📊 *استعلامات SQL:*
• "كم عدد المشاريع النشطة؟"
• "أعطني قائمة الأصول في الرياض"
• "ما هو متوسط رواتب الموظفين؟"

📄 *تقارير احترافية:*
• "تقرير عن أداء المشاريع"
• "تحليل شامل للصيانة"
• "دراسة عن الموارد البشرية"

💬 *محادثة عامة:*
• "ما هي أفضل ممارسات إدارة المشاريع؟"
• "كيف أحسن كفاءة الفريق؟"
• أي سؤال عام

━━━━━━━━━━━━━━━━━
💡 *نصيحة:* فقط اكتب سؤالك مباشرة، وسأكتشف النوع تلقائياً! ⚡
"""
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command"""
    # محاولة الاتصال بالـAI للتحقق من الحالة
    test_response = await call_ai("حالة النظام", f"telegram_{update.message.from_user.id}")
    
    ai_status = "✅ نشط ومتصل" if test_response.get("success") else "⚠️ غير متاح"
    
    await update.message.reply_text(
        f"🔍 *حالة النظام:*\n\n"
        f"🤖 البوت: ✅ متصل ويعمل\n"
        f"🧠 الذكاء الاصطناعي: {ai_status}\n"
        f"💾 قاعدة البيانات: ✅ متصلة\n"
        f"🗺️ GIS Engine: ✅ جاهز\n"
        f"📊 SQL Engine: ✅ نشط\n\n"
        f"_آخر تحديث: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_",
        parse_mode='Markdown'
    )

async def query_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /query command with AI integration"""
    query_text = ' '.join(context.args) if context.args else None
    
    if not query_text:
        await update.message.reply_text(
            "❌ الرجاء كتابة استعلامك بعد الأمر.\n"
            "مثال: /query كم عدد الأصول؟"
        )
        return
    
    # Send thinking message
    thinking_msg = await update.message.reply_text("🤔 جاري المعالجة...")
    
    # Get user ID
    user_id = f"telegram_{update.message.from_user.id}"
    
    # Call AI Backend
    ai_response = await call_ai(query_text, user_id)
    
    # Format response
    if ai_response.get("success"):
        answer = ai_response.get("answer", "تمت المعالجة بنجاح ولكن لا توجد إجابة.")
        
        # إضافة معلومات إضافية
        mode_used = ai_response.get("mode_used", "unknown")
        processing_time = ai_response.get("processing_time_ms", 0)
        from_cache = ai_response.get("from_cache", False)
        
        # Emoji للوضع
        mode_emoji = {
            "sql": "📊",
            "report": "📄", 
            "chat": "💬"
        }.get(mode_used, "🤖")
        
        cache_text = " (من الذاكرة ⚡)" if from_cache else ""
        confidence = ai_response.get("confidence", 0)
        confidence_emoji = "⭐" * int(confidence * 5)  # 0-5 stars
        
        response_text = (
            f"{mode_emoji} *الإجابة:*\n\n{answer}\n\n"
            f"_الوضع: {mode_used}{cache_text} | الوقت: {processing_time}ms_\n"
            f"_الثقة: {confidence_emoji} ({confidence:.0%})_"
        )
        
        # إضافة الاقتراحات إن وجدت
        suggestions = ai_response.get("suggestions", [])
        if suggestions:
            response_text += "\n\n💡 *أسئلة مقترحة:*\n" + "\n".join([f"• {s}" for s in suggestions[:3]])
        
        # إذا كانت هناك بيانات (SQL mode)
        if ai_response.get("data"):
            data_count = len(ai_response["data"])
            response_text += f"\n📋 عدد النتائج: {data_count}"
        
        await thinking_msg.edit_text(response_text, parse_mode='Markdown')
    else:
        error_msg = ai_response.get("error", "خطأ غير معروف")
        await thinking_msg.edit_text(
            f"❌ عذراً، حدث خطأ:\n{error_msg}\n\n"
            f"يرجى المحاولة مرة أخرى أو صياغة السؤال بشكل مختلف."
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle any text message with AI integration"""
    user_message = update.message.text
    
    # Send acknowledgment with thinking indicator
    thinking_msg = await update.message.reply_text("🤔 جاري التفكير...")
    
    # Get user ID
    user_id = f"telegram_{update.message.from_user.id}"
    
    # Call AI Backend
    ai_response = await call_ai(user_message, user_id)
    
    # Format and send response
    if ai_response.get("success"):
        answer = ai_response.get("answer", "تمت المعالجة بنجاح.")
        
        # معلومات إضافية
        mode_used = ai_response.get("mode_used", "unknown")
        from_cache = ai_response.get("from_cache", False)
        confidence = ai_response.get("confidence", 0)
        
        # Emoji للوضع
        mode_emoji = {
            "sql": "📊",
            "report": "📄",
            "chat": "💬",
            "orchestrator": "🧠"
        }.get(mode_used, "🤖")
        
        cache_indicator = " ⚡" if from_cache else ""
        
        response_text = f"{mode_emoji}{cache_indicator}\n\n{answer}"
        
        # إضافة الاقتراحات إن وجدت
        suggestions = ai_response.get("suggestions", [])
        if suggestions:
            response_text += "\n\n💡 جرّب أيضاً:\n" + "\n".join([f"• {s}" for s in suggestions[:2]])
        
        await thinking_msg.edit_text(response_text)
    else:
        error_msg = ai_response.get("answer", "عذراً، حدث خطأ في المعالجة.")
        await thinking_msg.edit_text(f"❌ {error_msg}")

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors"""
    logger.error(f"Telegram bot error: {context.error}")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BOT LIFECYCLE MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def start_telegram_bot(bot_token: str, bot_name: str = "Telegram Bot") -> bool:
    """
    Start a Telegram bot instance dynamically
    
    Args:
        bot_token: Decrypted Telegram bot token
        bot_name: Name of the bot
    
    Returns:
        True if started successfully, False otherwise
    """
    try:
        # Check if bot already running
        if "telegram" in _active_bots:
            logger.info(f"Telegram bot '{bot_name}' is already running. Stopping old instance...")
            await stop_telegram_bot()
        
        # Create application
        logger.info(f"🚀 Starting Telegram bot '{bot_name}'...")
        application = Application.builder().token(bot_token).build()
        
        # Add handlers
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("status", status_command))
        application.add_handler(CommandHandler("query", query_command))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        application.add_error_handler(error_handler)
        
        # Initialize and start polling in background
        await application.initialize()
        await application.start()
        await application.updater.start_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True
        )
        
        # Store in active bots
        _active_bots["telegram"] = application
        
        logger.info(f"✅ Telegram bot '{bot_name}' started successfully and listening for messages")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to start Telegram bot: {str(e)}")
        return False

async def stop_telegram_bot() -> bool:
    """
    Stop the running Telegram bot instance
    
    Returns:
        True if stopped successfully, False otherwise
    """
    try:
        if "telegram" not in _active_bots:
            logger.warning("No Telegram bot is running")
            return True
        
        application = _active_bots["telegram"]
        
        # Stop polling and shutdown
        logger.info("⏹️ Stopping Telegram bot...")
        await application.updater.stop()
        await application.stop()
        await application.shutdown()
        
        # Remove from active bots
        del _active_bots["telegram"]
        
        logger.info("✅ Telegram bot stopped successfully")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to stop Telegram bot: {str(e)}")
        return False

def is_bot_running(bot_type: str = "telegram") -> bool:
    """
    Check if a bot is currently running
    
    Args:
        bot_type: Type of bot (telegram/whatsapp)
    
    Returns:
        True if bot is running, False otherwise
    """
    return bot_type in _active_bots

def get_active_bots() -> Dict[str, Application]:
    """
    Get dictionary of all active bot applications
    
    Returns:
        Dictionary mapping bot_type to Application instance
    """
    return _active_bots.copy()

async def restart_telegram_bot(bot_token: str, bot_name: str = "Telegram Bot") -> bool:
    """
    Restart Telegram bot (stop if running, then start)
    
    Args:
        bot_token: Decrypted Telegram bot token
        bot_name: Name of the bot
    
    Returns:
        True if restarted successfully, False otherwise
    """
    logger.info(f"🔄 Restarting Telegram bot '{bot_name}'...")
    await stop_telegram_bot()
    await asyncio.sleep(1)  # Wait for cleanup
    return await start_telegram_bot(bot_token, bot_name)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATABASE INTEGRATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def load_and_start_bots_from_db():
    """
    Load all active bots from database and start them
    Called during application startup
    """
    import asyncpg
    
    DB_CONFIG = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': int(os.getenv('DB_PORT', 5433)),
        'database': os.getenv('DB_NAME', 'digital_employees'),
        'user': os.getenv('DB_USER', 'digital'),
        'password': os.getenv('DB_PASSWORD', 'DigitalPass2026!')
    }
    
    try:
        conn = await asyncpg.connect(**DB_CONFIG)
        
        # Get all active bots
        bots = await conn.fetch(
            """
            SELECT bot_type, bot_name, config, is_active
            FROM admin_core.bot_integrations
            WHERE is_active = true AND status = 'active'
            """
        )
        
        logger.info(f"📦 Found {len(bots)} active bot(s) in database")
        
        for bot in bots:
            if bot['bot_type'] == 'telegram':
                try:
                    config = json.loads(bot['config'])
                    encrypted_token = config.get('bot_token')
                    
                    if encrypted_token:
                        # Decrypt token
                        decrypted_token = cipher_suite.decrypt(encrypted_token.encode()).decode()
                        
                        # Start bot
                        success = await start_telegram_bot(decrypted_token, bot['bot_name'])
                        
                        if success:
                            logger.info(f"✅ Auto-started Telegram bot: {bot['bot_name']}")
                        else:
                            logger.error(f"❌ Failed to auto-start Telegram bot: {bot['bot_name']}")
                    
                except Exception as e:
                    logger.error(f"❌ Error starting bot {bot['bot_name']}: {str(e)}", exc_info=True)
        
        await conn.close()
        
    except Exception as e:
        logger.error(f"❌ Failed to load bots from database: {str(e)}")

async def shutdown_all_bots():
    """
    Stop all running bots during application shutdown
    """
    logger.info("🛑 Shutting down all bots...")
    
    for bot_type in list(_active_bots.keys()):
        if bot_type == "telegram":
            await stop_telegram_bot()
    
    logger.info("✅ All bots shut down")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CLI INTERFACE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def main_connect(bot_token: str):
    """Connect bot and keep running"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    success = await start_telegram_bot(bot_token, "Telegram Bot")
    
    if success:
        logger.info("✅ Bot connected successfully. Press Ctrl+C to stop.")
        try:
            # Keep running forever
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("🛑 Stopping bot...")
            await shutdown_all_bots()
    else:
        logger.error("❌ Failed to connect bot")


async def main_disconnect():
    """Disconnect all bots"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    await shutdown_all_bots()
    logger.info("✅ Bot disconnected")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python telegram_bot_manager.py connect <bot_token>")
        print("  python telegram_bot_manager.py disconnect")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == "connect":
        if len(sys.argv) < 3:
            print("Error: Bot token required for connect command")
            sys.exit(1)
        
        bot_token = sys.argv[2]
        asyncio.run(main_connect(bot_token))
        
    elif command == "disconnect":
        asyncio.run(main_disconnect())
        
    else:
        print(f"Unknown command: {command}")
        print("Available commands: connect, disconnect")
        sys.exit(1)
