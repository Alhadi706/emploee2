"""
Voice Channel Adapter
Created: March 5, 2026
Purpose: Handle voice call integration (IVR, speech-to-text)
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import aiohttp

from interaction_gateway import (
    ChannelAdapter, ChannelType, MessageType,
    NormalizedMessage, NormalizedResponse
)

logger = logging.getLogger(__name__)


class VoiceAdapter(ChannelAdapter):
    """
    Voice/IVR Channel adapter
    
    Supports:
    - Twilio Voice
    - Speech-to-text (STT)
    - Text-to-speech (TTS)
    - DTMF input
    - Call recording
    """
    
    def __init__(
        self,
        account_sid: str,
        auth_token: str,
        phone_number: str,
        tts_provider: str = "twilio"  # twilio, google, aws
    ):
        super().__init__(channel_type=ChannelType.VOICE)
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.phone_number = phone_number
        self.tts_provider = tts_provider
        self.api_base = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}"
    
    async def normalize_inbound(self, raw_message: Dict[str, Any]) -> NormalizedMessage:
        """
        Normalize voice input to standard format
        
        Voice input format (from STT or DTMF):
        {
            "call_sid": "CAxxxx",
            "from": "+966501234567",
            "to": "+966501234568",
            "transcription": "I want to report a pothole",
            "speech_result": "I want to report a pothole",
            "digits": "1",
            "recording_url": "https://...",
            "call_status": "in-progress"
        }
        """
        # Get transcribed text or DTMF digits
        message_text = (
            raw_message.get('transcription') or
            raw_message.get('speech_result') or
            raw_message.get('SpeechResult') or
            raw_message.get('digits') or
            raw_message.get('Digits') or
            ""
        )
        
        # Determine message type
        message_type = MessageType.TEXT
        attachments = []
        
        # Handle recording
        recording_url = raw_message.get('recording_url') or raw_message.get('RecordingUrl')
        if recording_url:
            message_type = MessageType.AUDIO
            attachments.append({
                'type': 'audio',
                'url': recording_url,
                'format': 'wav'
            })
        
        # Get caller information
        from_number = raw_message.get('from') or raw_message.get('From', '')
        caller_name = raw_message.get('caller_name') or raw_message.get('CallerName')
        
        return NormalizedMessage(
            channel=ChannelType.VOICE,
            tenant_id=raw_message.get('tenant_id', 'default'),
            user_id=None,  # Will be mapped later
            message_text=message_text,
            message_type=message_type,
            attachments=attachments,
            timestamp=datetime.utcnow(),
            external_user_id=from_number.replace('whatsapp:', '').replace('sms:', ''),
            external_message_id=raw_message.get('call_sid') or raw_message.get('CallSid'),
            external_username=caller_name or from_number,
            metadata={
                'call_sid': raw_message.get('call_sid') or raw_message.get('CallSid'),
                'call_status': raw_message.get('call_status') or raw_message.get('CallStatus'),
                'call_duration': raw_message.get('call_duration') or raw_message.get('CallDuration'),
                'from_country': raw_message.get('from_country') or raw_message.get('FromCountry'),
                'to_number': raw_message.get('to') or raw_message.get('To')
            }
        )
    
    async def format_outbound(self, response: NormalizedResponse) -> Dict[str, Any]:
        """
        Format response for voice/TTS output
        
        Returns TwiML (Twilio Markup Language) or equivalent
        """
        # Create TwiML response
        twiml = []
        
        # Add main message (will be spoken via TTS)
        twiml.append({
            'Say': {
                'message': response.message_text,
                'language': 'ar-SA',  # Arabic
                'voice': 'Polly.Zeina'  # AWS Polly Arabic voice
            }
        })
        
        # Add gather for user input (quick replies as menu)
        if response.quick_replies:
            gather = {
                'Gather': {
                    'input': 'speech dtmf',
                    'timeout': 5,
                    'num_digits': 1,
                    'action': '/api/v1/channels/voice/input',
                    'say': {
                        'message': 'اختر من الخيارات التالية: ' + ', '.join([
                            f"{i+1} {reply}" for i, reply in enumerate(response.quick_replies)
                        ]),
                        'language': 'ar-SA'
                    }
                }
            }
            twiml.append(gather)
        
        # Add recording option for free-form input
        elif response.metadata.get('record_response'):
            twiml.append({
                'Record': {
                    'action': '/api/v1/channels/voice/recording',
                    'maxLength': 60,
                    'playBeep': True,
                    'transcribe': True
                }
            })
        
        return {
            'twiml': twiml,
            'content_type': 'application/json'
        }
    
    async def send_message(self, recipient_id: str, message: Dict[str, Any]) -> bool:
        """
        Initiate outbound call with message
        
        Creates an outbound call and plays the message via TTS
        """
        try:
            # For active calls, return TwiML
            # For new calls, initiate outbound call
            
            url = f"{self.api_base}/Calls.json"
            auth = aiohttp.BasicAuth(self.account_sid, self.auth_token)
            
            # Create TwiML URL (would be hosted endpoint)
            twiml_url = f"https://your-domain.com/api/v1/channels/voice/twiml/{recipient_id}"
            
            # Initiate call
            payload = {
                'To': recipient_id,
                'From': self.phone_number,
                'Url': twiml_url,
                'Method': 'POST'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=payload, auth=auth) as response:
                    if response.status == 201:
                        logger.info(f"Voice call initiated to {recipient_id}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Twilio call error: {response.status} - {error_text}")
                        return False
        
        except Exception as e:
            logger.error(f"Failed to send voice message: {e}")
            return False
    
    async def verify_webhook(self, payload: Dict[str, Any], signature: str) -> bool:
        """
        Verify Twilio webhook signature
        
        Twilio signs webhooks with X-Twilio-Signature header
        """
        # TODO: Implement Twilio signature verification
        # Requires: URL, POST params, auth token
        return True
    
    def generate_twiml(self, message_text: str, gather_input: bool = False) -> str:
        """
        Generate TwiML XML for voice response
        
        Args:
            message_text: Text to speak
            gather_input: Whether to gather user input
        """
        twiml = '<?xml version="1.0" encoding="UTF-8"?><Response>'
        
        # Say message
        twiml += f'<Say language="ar-SA" voice="Polly.Zeina">{message_text}</Say>'
        
        # Gather input if requested
        if gather_input:
            twiml += '<Gather input="speech dtmf" timeout="5" numDigits="1">'
            twiml += '<Say language="ar-SA">اضغط رقم أو تحدث</Say>'
            twiml += '</Gather>'
        
        twiml += '</Response>'
        
        return twiml
