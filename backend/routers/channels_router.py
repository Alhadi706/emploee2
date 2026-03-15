"""
Multi-Channel Communication Router
Created: March 5, 2026
Purpose: Webhook endpoints for all communication channels
"""

from fastapi import APIRouter, Request, HTTPException, Header, Query, Form
from fastapi.responses import JSONResponse, PlainTextResponse
from typing import Optional, Dict, Any
import logging

from interaction_gateway import (
    get_interaction_gateway, ChannelType,
    NormalizedMessage, NormalizedResponse, MessageType
)

logger = logging.getLogger(__name__)


# ============================================================================
# ROUTER
# ============================================================================

router = APIRouter(
    prefix="/api/v1/channels",
    tags=["multi-channel", "communication"]
)


# ============================================================================
# TELEGRAM WEBHOOKS
# ============================================================================

@router.post("/telegram/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: Optional[str] = Header(None)
):
    """
    Telegram bot webhook endpoint
    
    Receives updates from Telegram Bot API.
    Configure webhook: https://api.telegram.org/bot<TOKEN>/setWebhook
    """
    try:
        gateway = get_interaction_gateway()
        payload = await request.json()
        
        # Verify webhook
        is_valid = await gateway.verify_webhook(
            ChannelType.TELEGRAM,
            payload,
            x_telegram_bot_api_secret_token or ""
        )
        
        if not is_valid:
            raise HTTPException(status_code=403, detail="Invalid webhook signature")
        
        # Process message
        if 'message' in payload:
            response = await gateway.process_inbound_message(
                ChannelType.TELEGRAM,
                payload
            )
            
            logger.info(f"Telegram message processed: {payload.get('message', {}).get('message_id')}")
        
        return {"ok": True}
    
    except Exception as e:
        logger.error(f"Telegram webhook error: {e}", exc_info=True)
        return {"ok": False, "error": str(e)}


# ============================================================================
# WHATSAPP WEBHOOKS
# ============================================================================

@router.get("/whatsapp/webhook")
async def whatsapp_webhook_verify(
    hub_mode: str = Query(..., alias="hub.mode"),
    hub_verify_token: str = Query(..., alias="hub.verify_token"),
    hub_challenge: str = Query(..., alias="hub.challenge")
):
    """
    WhatsApp webhook verification (Meta Cloud API)
    
    Meta sends a GET request to verify the webhook endpoint.
    """
    # TODO: Verify token against configured value
    if hub_mode == "subscribe":
        logger.info(f"WhatsApp webhook verified: {hub_verify_token}")
        return PlainTextResponse(hub_challenge)
    
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/whatsapp/webhook")
async def whatsapp_webhook(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(None)
):
    """
    WhatsApp message webhook endpoint (Meta Cloud API)
    
    Receives incoming messages and status updates.
    """
    try:
        gateway = get_interaction_gateway()
        payload = await request.json()
        
        # Verify webhook signature
        is_valid = await gateway.verify_webhook(
            ChannelType.WHATSAPP,
            payload,
            x_hub_signature_256 or ""
        )
        
        if not is_valid:
            raise HTTPException(status_code=403, detail="Invalid webhook signature")
        
        # Process message
        entry = payload.get('entry', [])
        if entry:
            for item in entry:
                changes = item.get('changes', [])
                for change in changes:
                    value = change.get('value', {})
                    if 'messages' in value:
                        response = await gateway.process_inbound_message(
                            ChannelType.WHATSAPP,
                            payload
                        )
                        
                        logger.info(f"WhatsApp message processed")
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"WhatsApp webhook error: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}


# ============================================================================
# WEBCHAT WEBHOOKS
# ============================================================================

@router.post("/webchat/message")
async def webchat_message(
    request: Request,
    authorization: Optional[str] = Header(None)
):
    """
    Web chat message endpoint
    
    Receives messages from web chat widget.
    """
    try:
        gateway = get_interaction_gateway()
        payload = await request.json()
        
        # Verify API key
        api_key = authorization.replace('Bearer ', '') if authorization else ''
        is_valid = await gateway.verify_webhook(
            ChannelType.WEBCHAT,
            payload,
            api_key
        )
        
        if not is_valid:
            raise HTTPException(status_code=403, detail="Invalid API key")
        
        # Process message
        response = await gateway.process_inbound_message(
            ChannelType.WEBCHAT,
            payload
        )
        
        # Return response immediately for synchronous web chat
        if response:
            return {
                "status": "success",
                "message": response.message_text,
                "message_type": response.message_type.value,
                "quick_replies": response.quick_replies,
                "buttons": response.buttons,
                "attachments": response.attachments
            }
        
        return {"status": "success", "message": "تم استلام رسالتك"}
    
    except Exception as e:
        logger.error(f"Web chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/webchat/history/{session_id}")
async def webchat_history(
    session_id: str,
    authorization: Optional[str] = Header(None)
):
    """Get web chat conversation history"""
    try:
        gateway = get_interaction_gateway()
        
        # Verify API key
        api_key = authorization.replace('Bearer ', '') if authorization else ''
        # TODO: Verify API key
        
        # Get session messages
        history = await gateway.get_channel_history(session_id, limit=100)
        
        return {
            "status": "success",
            "session_id": session_id,
            "messages": history
        }
    
    except Exception as e:
        logger.error(f"Web chat history error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# MOBILE APP WEBHOOKS
# ============================================================================

@router.post("/mobile/message")
async def mobile_message(
    request: Request,
    authorization: Optional[str] = Header(None)
):
    """
    Mobile app message endpoint
    
    Receives messages from iOS/Android apps.
    """
    try:
        gateway = get_interaction_gateway()
        payload = await request.json()
        
        # Verify API key
        api_key = authorization.replace('Bearer ', '') if authorization else ''
        is_valid = await gateway.verify_webhook(
            ChannelType.MOBILE,
            payload,
            api_key
        )
        
        if not is_valid:
            raise HTTPException(status_code=403, detail="Invalid API key")
        
        # Process message
        response = await gateway.process_inbound_message(
            ChannelType.MOBILE,
            payload
        )
        
        # Return response
        if response:
            return {
                "status": "success",
                "message": response.message_text,
                "message_type": response.message_type.value,
                "quick_replies": response.quick_replies,
                "actions": response.buttons,
                "attachments": response.attachments,
                "notification": {
                    "title": "رسالة جديدة",
                    "body": response.message_text[:100]
                }
            }
        
        return {"status": "success", "message": "تم استلام رسالتك"}
    
    except Exception as e:
        logger.error(f"Mobile app error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mobile/register")
async def mobile_register_device(
    request: Request,
    authorization: Optional[str] = Header(None)
):
    """
    Register mobile device for push notifications
    
    Request:
    {
        "user_id": "user_xxx",
        "device_id": "device_xxx",
        "device_type": "ios" or "android",
        "push_token": "fcm_token_xxx",
        "app_version": "2.1.0",
        "os_version": "iOS 17.0"
    }
    """
    try:
        payload = await request.json()
        
        # TODO: Store device registration in database
        # This would link user_id to device_id and push_token
        
        logger.info(f"Device registered: {payload.get('device_id')} ({payload.get('device_type')})")
        
        return {
            "status": "success",
            "message": "تم تسجيل الجهاز بنجاح"
        }
    
    except Exception as e:
        logger.error(f"Device registration error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# VOICE/IVR WEBHOOKS
# ============================================================================

@router.post("/voice/input")
async def voice_input(
    request: Request,
    CallSid: str = Form(None),
    From: str = Form(None),
    SpeechResult: Optional[str] = Form(None),
    Digits: Optional[str] = Form(None)
):
    """
    Voice/IVR input endpoint (Twilio)
    
    Receives speech recognition results or DTMF digits.
    Returns TwiML for next action.
    """
    try:
        gateway = get_interaction_gateway()
        
        # Build payload from form data
        form_data = await request.form()
        payload = dict(form_data)
        
        # Process voice input
        response = await gateway.process_inbound_message(
            ChannelType.VOICE,
            payload
        )
        
        # Get voice adapter to generate TwiML
        adapter = gateway.get_adapter(ChannelType.VOICE)
        
        if response and adapter:
            # Generate TwiML response
            twiml = adapter.generate_twiml(
                response.message_text,
                gather_input=bool(response.quick_replies)
            )
            
            return PlainTextResponse(twiml, media_type="application/xml")
        
        # Default TwiML
        return Plain TextResponse(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Response>'
            '<Say language="ar-SA">شكراً لك. سيتم التواصل معك قريباً</Say>'
            '</Response>',
            media_type="application/xml"
        )
    
    except Exception as e:
        logger.error(f"Voice input error: {e}", exc_info=True)
        # Return error TwiML
        return PlainTextResponse(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Response>'
            '<Say language="ar-SA">عذراً، حدث خطأ. يرجى المحاولة مرة أخرى</Say>'
            '</Response>',
            media_type="application/xml"
        )


@router.post("/voice/recording")
async def voice_recording(
    request: Request,
    CallSid: str = Form(None),
    RecordingUrl: str = Form(None),
    RecordingDuration: Optional[int] = Form(None)
):
    """
    Voice recording callback (Twilio)
    
    Receives URL of recorded audio after user speaks.
    """
    try:
        gateway = get_interaction_gateway()
        
        # Build payload
        form_data = await request.form()
        payload = dict(form_data)
        
        # Process recording
        response = await gateway.process_inbound_message(
            ChannelType.VOICE,
            payload
        )
        
        # Return TwiML confirmation
        return PlainTextResponse(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Response>'
            '<Say language="ar-SA">شكراً. تم استلام رسالتك الصوتية</Say>'
            '</Response>',
            media_type="application/xml"
        )
    
    except Exception as e:
        logger.error(f"Voice recording error: {e}", exc_info=True)
        return PlainTextResponse(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Response><Say language="ar-SA">عذراً، حدث خطأ</Say></Response>',
            media_type="application/xml"
        )


# ============================================================================
# SMS WEBHOOKS
# ============================================================================

@router.post("/sms/message")
async def sms_message(
    request: Request,
    MessageSid: Optional[str] = Form(None),
    Body: Optional[str] = Form(None),
    From: Optional[str] = Form(None)
):
    """
    SMS message webhook (Twilio)
    
    Receives incoming SMS messages.
    """
    try:
        gateway = get_interaction_gateway()
        
        # Build payload from form data
        form_data = await request.form()
        payload = dict(form_data)
        
        # Process SMS
        response = await gateway.process_inbound_message(
            ChannelType.SMS,
            payload
        )
        
        logger.info(f"SMS processed from {From}: {Body[:50]}")
        
        # Twilio expects empty response or TwiML
        return PlainTextResponse("", status_code=200)
    
    except Exception as e:
        logger.error(f"SMS webhook error: {e}", exc_info=True)
        return PlainTextResponse("", status_code=200)


@router.post("/sms/status")
async def sms_status(
    request: Request,
    MessageSid: str = Form(...),
    MessageStatus: str = Form(...)
):
    """
    SMS delivery status callback (Twilio)
    
    Receives delivery status updates.
    """
    try:
        form_data = await request.form()
        logger.info(f"SMS {MessageSid} status: {MessageStatus}")
        
        # TODO: Update message delivery status in database
        
        return PlainTextResponse("", status_code=200)
    
    except Exception as e:
        logger.error(f"SMS status error: {e}", exc_info=True)
        return PlainTextResponse("", status_code=200)


# ============================================================================
# ADMIN/MANAGEMENT ENDPOINTS
# ============================================================================

@router.get("/statistics")
async def channel_statistics(
    request: Request,
    tenant_id: str = Query(...),
    channel_type: Optional[str] = Query(None),
    hours_back: int = Query(24)
):
    """
    Get channel statistics
    
    Returns message counts, active users, delivery rates.
    """
    try:
        gateway = get_interaction_gateway()
        
        channel_type_enum = ChannelType(channel_type) if channel_type else None
        
        stats = await gateway.get_channel_statistics(
            tenant_id=tenant_id,
            channel_type=channel_type_enum,
            hours_back=hours_back
        )
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "time_range_hours": hours_back,
            "statistics": stats
        }
    
    except Exception as e:
        logger.error(f"Statistics error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/active")
async def active_sessions(
    request: Request,
    tenant_id: Optional[str] = Query(None)
):
    """Get all active conversation sessions"""
    try:
        gateway = get_interaction_gateway()
        
        sessions = await gateway.get_active_sessions(tenant_id=tenant_id)
        
        return {
            "status": "success",
            "active_sessions": len(sessions),
            "sessions": sessions
        }
    
    except Exception as e:
        logger.error(f"Active sessions error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/broadcast")
async def broadcast_message(
    request: Request,
    authorization: Optional[str] = Header(None)
):
    """
    Broadcast message to multiple users
    
    Request:
    {
        "tenant_id": "tenant_xxx",
        "channel_type": "telegram" (optional, null for all channels),
        "message": "Important announcement",
        "filter": {"user_role": "citizen"}
    }
    """
    try:
        gateway = get_interaction_gateway()
        payload = await request.json()
        
        # Verify admin authorization
        # TODO: Check admin permissions
        
        tenant_id = payload.get('tenant_id')
        channel_type = payload.get('channel_type')
        message_text = payload.get('message')
        filter_criteria = payload.get('filter', {})
        
        # Create response
        response = NormalizedResponse(
            message_text=message_text,
            message_type=MessageType.TEXT
        )
        
        # Broadcast
        channel_type_enum = ChannelType(channel_type) if channel_type else None
        stats = await gateway.broadcast_message(
            tenant_id=tenant_id,
            channel_type=channel_type_enum,
            response=response
        )
        
        return {
            "status": "success",
            "broadcast_stats": stats
        }
    
    except Exception as e:
        logger.error(f"Broadcast error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
