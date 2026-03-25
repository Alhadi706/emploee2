"""
WhatsApp Bot Integration - تكامل بوت واتساب
==========================================

WhatsApp Business API integration via Twilio.

Features:
    - Send/receive WhatsApp messages
    - Send alerts and notifications
    - Rich media support (images, documents)
    - Interactive buttons
    - Location sharing
"""

import logging
import os
from typing import Dict, Any, Optional, List
import json

logger = logging.getLogger(__name__)

# Twilio imports (pip install twilio)
try:
    from twilio.rest import Client
    from twilio.twiml.messaging_response import MessagingResponse
    TWILIO_AVAILABLE = True
except ImportError:
    logger.warning("⚠️ twilio not installed. WhatsApp integration disabled.")
    TWILIO_AVAILABLE = False


class WhatsAppBot:
    """
    بوت واتساب
    
    Integrates WhatsApp Business API via Twilio.
    """
    
    def __init__(
        self,
        account_sid: Optional[str] = None,
        auth_token: Optional[str] = None,
        whatsapp_number: Optional[str] = None
    ):
        """
        تهيئة بوت واتساب
        
        Args:
            account_sid: Twilio Account SID (or from env)
            auth_token: Twilio Auth Token (or from env)
            whatsapp_number: WhatsApp-enabled Twilio number
        """
        self.account_sid = account_sid or os.getenv('TWILIO_ACCOUNT_SID')
        self.auth_token = auth_token or os.getenv('TWILIO_AUTH_TOKEN')
        self.whatsapp_number = whatsapp_number or os.getenv('TWILIO_WHATSAPP_NUMBER', 'whatsapp:+14155238886')
        
        self.client: Optional[Client] = None
        self.message_handler = None  # Will be set by gateway
        
        if not self.account_sid or not self.auth_token:
            logger.warning("⚠️ No Twilio credentials provided. WhatsApp bot disabled.")
            self.enabled = False
        else:
            self.enabled = TWILIO_AVAILABLE
            if self.enabled:
                try:
                    self.client = Client(self.account_sid, self.auth_token)
                    logger.info("💬 WhatsApp Bot initialized")
                except Exception as e:
                    logger.error(f"❌ Failed to initialize Twilio client: {e}")
                    self.enabled = False
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # INBOUND MESSAGES (Webhook Handler)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def handle_webhook(self, request_data: Dict[str, Any]) -> str:
        """
        معالجة webhook من Twilio
        
        Args:
            request_data: Twilio webhook data (form data)
        
        Returns:
            TwiML response
        """
        logger.info(f"💬 Received WhatsApp webhook: {request_data.get('From')}")
        
        # Create TwiML response
        response = MessagingResponse()
        
        try:
            # Extract message
            from_number = request_data.get('From', '')
            message_body = request_data.get('Body', '')
            
            # Send typing indicator (not supported in WhatsApp via Twilio)
            
            # Forward to message handler
            if self.message_handler:
                try:
                    ai_response = await self.message_handler(
                        source="whatsapp",
                        raw_message=request_data
                    )
                    
                    # Add response to TwiML
                    response_text = ai_response.get("response", "شكراً على رسالتك")
                    response.message(response_text[:1600])  # WhatsApp limit
                    
                    # If there are map commands, send link
                    if ai_response.get("map_commands"):
                        map_url = "https://your-app.com/map"  # Replace with actual URL
                        response.message(f"🗺️ عرض على الخريطة: {map_url}")
                
                except Exception as e:
                    logger.error(f"❌ Error processing WhatsApp message: {e}")
                    response.message("عذراً، حدث خطأ أثناء معالجة رسالتك.")
            else:
                response.message("البوت غير جاهز حالياً. الرجاء المحاولة لاحقاً.")
        
        except Exception as e:
            logger.error(f"❌ Webhook handling failed: {e}")
            response.message("حدث خطأ غير متوقع.")
        
        return str(response)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # OUTBOUND MESSAGES
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def send_message(
        self,
        to_number: str,
        message: str,
        media_url: Optional[str] = None
    ) -> bool:
        """
        إرسال رسالة WhatsApp
        
        Args:
            to_number: Recipient WhatsApp number (format: whatsapp:+1234567890)
            message: Message text
            media_url: Optional media URL (image, document, etc.)
        
        Returns:
            True if successful
        """
        if not self.client:
            logger.warning("⚠️ WhatsApp client not initialized")
            return False
        
        try:
            # Ensure number format
            if not to_number.startswith('whatsapp:'):
                to_number = f'whatsapp:{to_number}'
            
            # Send message
            msg_params = {
                'from_': self.whatsapp_number,
                'to': to_number,
                'body': message
            }
            
            if media_url:
                msg_params['media_url'] = [media_url]
            
            message_obj = self.client.messages.create(**msg_params)
            
            logger.info(f"✅ WhatsApp message sent to {to_number}: {message_obj.sid}")
            return True
        
        except Exception as e:
            logger.error(f"❌ Failed to send WhatsApp message: {e}")
            return False
    
    async def send_alert(
        self,
        to_number: str,
        alert: Dict[str, Any]
    ) -> bool:
        """
        إرسال تنبيه عبر WhatsApp
        
        Args:
            to_number: Recipient WhatsApp number
            alert: Alert data
        
        Returns:
            True if successful
        """
        # Format alert
        severity = alert.get("severity", "medium")
        icon = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}.get(severity, "⚠️")
        
        alert_text = f"""
{icon} *تنبيه جديد*

*{alert.get('title', 'تنبيه')}*

{alert.get('message', '')}

الأولوية: {severity}
الوقت: {alert.get('timestamp', 'الآن')}
"""
        
        # Add action URL if available
        if alert.get("action_url"):
            alert_text += f"\n\n🔗 التفاصيل: {alert['action_url']}"
        
        return await self.send_message(to_number, alert_text)
    
    async def send_location(
        self,
        to_number: str,
        latitude: float,
        longitude: float,
        name: Optional[str] = None,
        address: Optional[str] = None
    ) -> bool:
        """
        إرسال موقع جغرافي
        
        Args:
            to_number: Recipient WhatsApp number
            latitude: Latitude
            longitude: Longitude
            name: Location name
            address: Location address
        
        Returns:
            True if successful
        """
        # WhatsApp location format via Twilio requires different approach
        # For now, send Google Maps link
        
        maps_url = f"https://www.google.com/maps?q={latitude},{longitude}"
        
        message = f"📍 {name or 'موقع'}\n"
        if address:
            message += f"{address}\n"
        message += f"\n🗺️ عرض على الخريطة: {maps_url}"
        
        return await self.send_message(to_number, message)
    
    async def send_template(
        self,
        to_number: str,
        template_name: str,
        template_params: List[str]
    ) -> bool:
        """
        إرسال رسالة template معتمدة
        
        Args:
            to_number: Recipient WhatsApp number
            template_name: WhatsApp approved template name
            template_params: Template parameters
        
        Returns:
            True if successful
        """
        if not self.client:
            return False
        
        try:
            # Ensure number format
            if not to_number.startswith('whatsapp:'):
                to_number = f'whatsapp:{to_number}'
            
            # Send using content template
            message = self.client.messages.create(
                from_=self.whatsapp_number,
                to=to_number,
                content_sid=template_name,  # WhatsApp template SID
                content_variables=json.dumps(dict(enumerate(template_params, 1)))
            )
            
            logger.info(f"✅ WhatsApp template sent: {message.sid}")
            return True
        
        except Exception as e:
            logger.error(f"❌ Failed to send WhatsApp template: {e}")
            return False
    
    async def send_interactive_buttons(
        self,
        to_number: str,
        message: str,
        buttons: List[Dict[str, str]]
    ) -> bool:
        """
        إرسال رسالة مع أزرار تفاعلية
        
        Note: Interactive buttons require WhatsApp Business API (not Twilio sandbox)
        
        Args:
            to_number: Recipient WhatsApp number
            message: Message text
            buttons: List of buttons [{"id": "btn1", "title": "Button 1"}, ...]
        
        Returns:
            True if successful
        """
        # Interactive messages require direct WhatsApp Business API
        # This is a simplified version using quick replies
        
        message_with_buttons = message + "\n\n"
        for i, btn in enumerate(buttons, 1):
            message_with_buttons += f"{i}. {btn.get('title')}\n"
        
        message_with_buttons += "\nالرجاء الرد برقم الخيار."
        
        return await self.send_message(to_number, message_with_buttons)
    
    def set_message_handler(self, handler):
        """تعيين معالج الرسائل (من Gateway)"""
        self.message_handler = handler
        logger.info("✅ Message handler set for WhatsApp bot")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UTILITY METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def format_whatsapp_number(self, number: str) -> str:
        """
        تنسيق رقم WhatsApp
        
        Args:
            number: Phone number (various formats)
        
        Returns:
            Formatted WhatsApp number (whatsapp:+1234567890)
        """
        # Remove spaces, dashes, etc.
        clean_number = ''.join(filter(str.isdigit, number))
        
        # Add + if missing
        if not clean_number.startswith('+'):
            # Assume Libya (+218) if no country code
            if len(clean_number) == 10:
                clean_number = f'+218{clean_number}'
            else:
                clean_number = f'+{clean_number}'
        
        return f'whatsapp:{clean_number}'
    
    async def get_delivery_status(self, message_sid: str) -> Dict[str, Any]:
        """
        الحصول على حالة التسليم
        
        Args:
            message_sid: Twilio message SID
        
        Returns:
            Message status
        """
        if not self.client:
            return {"status": "unknown"}
        
        try:
            message = self.client.messages(message_sid).fetch()
            return {
                "status": message.status,
                "date_sent": message.date_sent,
                "date_updated": message.date_updated,
                "error_code": message.error_code,
                "error_message": message.error_message
            }
        except Exception as e:
            logger.error(f"❌ Failed to fetch message status: {e}")
            return {"status": "error", "message": str(e)}


# Singleton
_whatsapp_bot = None

def get_whatsapp_bot(
    account_sid: Optional[str] = None,
    auth_token: Optional[str] = None,
    whatsapp_number: Optional[str] = None
) -> WhatsAppBot:
    """الحصول على نسخة واحدة من WhatsApp bot"""
    global _whatsapp_bot
    if _whatsapp_bot is None:
        _whatsapp_bot = WhatsAppBot(account_sid, auth_token, whatsapp_number)
    return _whatsapp_bot
