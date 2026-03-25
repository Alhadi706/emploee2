"""
Voice Interface - الواجهة الصوتية
===================================

Speech-to-Text and Text-to-Speech integration.

Supports:
    - Speech recognition (multiple engines)
    - Text synthesis (multiple voices)
    - Real-time audio streaming
    - Multiple Arabic dialects
"""

import logging
import os
from typing import Dict, Any, Optional, List, BinaryIO
import io
import base64

logger = logging.getLogger(__name__)

# Speech recognition imports
try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    logger.warning("⚠️ speech_recognition not installed. Voice recognition disabled.")
    SR_AVAILABLE = False

# Google Cloud Speech (optional, more accurate)
try:
    from google.cloud import speech_v1 as google_speech
    from google.cloud import texttospeech
    GOOGLE_SPEECH_AVAILABLE = True
except ImportError:
    GOOGLE_SPEECH_AVAILABLE = False
    logger.info("ℹ️ google-cloud-speech not installed. Using basic recognition.")

# AWS Polly (optional)
try:
    import boto3
    AWS_POLLY_AVAILABLE = True
except ImportError:
    AWS_POLLY_AVAILABLE = False


class SpeechEngine(str):
    """محركات التعرف على الصوت"""
    GOOGLE = "google"
    GOOGLE_CLOUD = "google_cloud"
    SPHINX = "sphinx"
    WHISPER = "whisper"  # OpenAI Whisper


class TTSEngine(str):
    """محركات تحويل النص إلى صوت"""
    GTTS = "gtts"  # Google Text-to-Speech (free)
    GOOGLE_CLOUD = "google_cloud"
    AWS_POLLY = "aws_polly"
    AZURE = "azure"


class VoiceInterface:
    """
    الواجهة الصوتية
    
    Handles speech-to-text and text-to-speech operations.
    """
    
    def __init__(
        self,
        speech_engine: str = SpeechEngine.GOOGLE,
        tts_engine: str = TTSEngine.GTTS
    ):
        """
        تهيئة الواجهة الصوتية
        
        Args:
            speech_engine: Speech recognition engine
            tts_engine: Text-to-speech engine
        """
        self.speech_engine = speech_engine
        self.tts_engine = tts_engine
        
        # Initialize recognizer
        if SR_AVAILABLE:
            self.recognizer = sr.Recognizer()
            logger.info("🎤 Speech recognizer initialized")
        else:
            self.recognizer = None
            logger.warning("⚠️ Speech recognition not available")
        
        # Initialize Google Cloud clients
        self.google_speech_client = None
        self.google_tts_client = None
        
        if GOOGLE_SPEECH_AVAILABLE and os.getenv('GOOGLE_APPLICATION_CREDENTIALS'):
            try:
                self.google_speech_client = google_speech.SpeechClient()
                self.google_tts_client = texttospeech.TextToSpeechClient()
                logger.info("✅ Google Cloud Speech initialized")
            except Exception as e:
                logger.warning(f"⚠️ Google Cloud Speech init failed: {e}")
        
        # Initialize AWS Polly client
        self.polly_client = None
        if AWS_POLLY_AVAILABLE:
            try:
                self.polly_client = boto3.client('polly')
                logger.info("✅ AWS Polly initialized")
            except Exception as e:
                logger.warning(f"⚠️ AWS Polly init failed: {e}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # SPEECH-TO-TEXT
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def transcribe_audio(
        self,
        audio_file: BinaryIO,
        language: str = "ar-SA",
        format: str = "wav"
    ) -> Dict[str, Any]:
        """
        تحويل الصوت إلى نص
        
        Args:
            audio_file: Audio file (binary)
            language: Language code (ar-SA, ar-EG, en-US, etc.)
            format: Audio format (wav, mp3, ogg, etc.)
        
        Returns:
            {
                "transcription": "...",
                "confidence": 0.95,
                "language": "ar-SA",
                "duration_seconds": 12.5
            }
        """
        logger.info(f"🎤 Transcribing audio (language: {language})")
        
        try:
            if self.speech_engine == SpeechEngine.GOOGLE_CLOUD and self.google_speech_client:
                return await self._transcribe_google_cloud(audio_file, language)
            
            elif self.speech_engine == SpeechEngine.GOOGLE and self.recognizer:
                return await self._transcribe_google_basic(audio_file, language)
            
            elif self.speech_engine == SpeechEngine.WHISPER:
                return await self._transcribe_whisper(audio_file, language)
            
            else:
                raise ValueError(f"Speech engine {self.speech_engine} not available")
        
        except Exception as e:
            logger.error(f"❌ Transcription failed: {e}")
            return {
                "transcription": "",
                "confidence": 0.0,
                "error": str(e)
            }
    
    async def _transcribe_google_cloud(
        self,
        audio_file: BinaryIO,
        language: str
    ) -> Dict[str, Any]:
        """تحويل باستخدام Google Cloud Speech"""
        content = audio_file.read()
        
        audio = google_speech.RecognitionAudio(content=content)
        config = google_speech.RecognitionConfig(
            encoding=google_speech.RecognitionConfig.AudioEncoding.LINEAR16,
            language_code=language,
            enable_automatic_punctuation=True,
            model="default"  # or "phone_call", "video"
        )
        
        response = self.google_speech_client.recognize(config=config, audio=audio)
        
        if response.results:
            result = response.results[0]
            alternative = result.alternatives[0]
            
            return {
                "transcription": alternative.transcript,
                "confidence": alternative.confidence,
                "language": language,
                "engine": "google_cloud"
            }
        else:
            return {
                "transcription": "",
                "confidence": 0.0,
                "error": "No speech detected"
            }
    
    async def _transcribe_google_basic(
        self,
        audio_file: BinaryIO,
        language: str
    ) -> Dict[str, Any]:
        """تحويل باستخدام Google Speech Recognition (مجاني)"""
        audio_file.seek(0)
        
        with sr.AudioFile(audio_file) as source:
            audio_data = self.recognizer.record(source)
        
        try:
            text = self.recognizer.recognize_google(audio_data, language=language)
            return {
                "transcription": text,
                "confidence": 1.0,  # Not available in basic version
                "language": language,
                "engine": "google_basic"
            }
        except sr.UnknownValueError:
            return {
                "transcription": "",
                "confidence": 0.0,
                "error": "Could not understand audio"
            }
        except sr.RequestError as e:
            return {
                "transcription": "",
                "confidence": 0.0,
                "error": f"Service error: {e}"
            }
    
    async def _transcribe_whisper(
        self,
        audio_file: BinaryIO,
        language: str
    ) -> Dict[str, Any]:
        """تحويل باستخدام OpenAI Whisper"""
        # Placeholder for Whisper integration
        # Would require: pip install openai-whisper
        
        logger.warning("⚠️ Whisper transcription not yet implemented")
        return {
            "transcription": "",
            "confidence": 0.0,
            "error": "Whisper engine not implemented"
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # TEXT-TO-SPEECH
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def synthesize_speech(
        self,
        text: str,
        language: str = "ar",
        voice_name: Optional[str] = None,
        format: str = "mp3"
    ) -> Dict[str, Any]:
        """
        تحويل النص إلى صوت
        
        Args:
            text: Text to synthesize
            language: Language code (ar, en, etc.)
            voice_name: Specific voice name (engine-dependent)
            format: Output format (mp3, wav, ogg)
        
        Returns:
            {
                "audio_data": b"...",  # Binary audio
                "audio_base64": "...",  # Base64 encoded
                "format": "mp3",
                "duration_seconds": 5.2
            }
        """
        logger.info(f"🔊 Synthesizing speech (language: {language})")
        
        try:
            if self.tts_engine == TTSEngine.GOOGLE_CLOUD and self.google_tts_client:
                return await self._synthesize_google_cloud(text, language, voice_name)
            
            elif self.tts_engine == TTSEngine.AWS_POLLY and self.polly_client:
                return await self._synthesize_aws_polly(text, language, voice_name)
            
            elif self.tts_engine == TTSEngine.GTTS:
                return await self._synthesize_gtts(text, language)
            
            else:
                raise ValueError(f"TTS engine {self.tts_engine} not available")
        
        except Exception as e:
            logger.error(f"❌ Speech synthesis failed: {e}")
            return {
                "audio_data": b"",
                "error": str(e)
            }
    
    async def _synthesize_google_cloud(
        self,
        text: str,
        language: str,
        voice_name: Optional[str]
    ) -> Dict[str, Any]:
        """تركيب الصوت باستخدام Google Cloud TTS"""
        # Set voice
        voice_params = texttospeech.VoiceSelectionParams(
            language_code=f"{language}-SA" if language == "ar" else language,
            name=voice_name if voice_name else None,
            ssml_gender=texttospeech.SsmlVoiceGender.FEMALE
        )
        
        # Set audio config
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3
        )
        
        # Synthesize
        synthesis_input = texttospeech.SynthesisInput(text=text)
        response = self.google_tts_client.synthesize_speech(
            input=synthesis_input,
            voice=voice_params,
            audio_config=audio_config
        )
        
        audio_data = response.audio_content
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        
        return {
            "audio_data": audio_data,
            "audio_base64": audio_base64,
            "format": "mp3",
            "engine": "google_cloud"
        }
    
    async def _synthesize_aws_polly(
        self,
        text: str,
        language: str,
        voice_name: Optional[str]
    ) -> Dict[str, Any]:
        """تركيب الصوت باستخدام AWS Polly"""
        # Arabic voices: Zeina (female)
        if not voice_name:
            voice_name = "Zeina" if language == "ar" else "Joanna"
        
        response = self.polly_client.synthesize_speech(
            Text=text,
            OutputFormat='mp3',
            VoiceId=voice_name,
            Engine='neural' if voice_name == "Zeina" else 'standard'
        )
        
        audio_data = response['AudioStream'].read()
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        
        return {
            "audio_data": audio_data,
            "audio_base64": audio_base64,
            "format": "mp3",
            "engine": "aws_polly"
        }
    
    async def _synthesize_gtts(
        self,
        text: str,
        language: str
    ) -> Dict[str, Any]:
        """تركيب الصوت باستخدام gTTS (مجاني)"""
        try:
            from gtts import gTTS
            
            # Create TTS
            tts = gTTS(text=text, lang=language, slow=False)
            
            # Save to BytesIO
            audio_fp = io.BytesIO()
            tts.write_to_fp(audio_fp)
            audio_fp.seek(0)
            
            audio_data = audio_fp.read()
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')
            
            return {
                "audio_data": audio_data,
                "audio_base64": audio_base64,
                "format": "mp3",
                "engine": "gtts"
            }
        
        except ImportError:
            logger.error("❌ gTTS not installed")
            return {"audio_data": b"", "error": "gTTS not available"}
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UTILITY METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def detect_language(self, audio_file: BinaryIO) -> str:
        """
        كشف اللغة من الصوت
        
        Returns:
            Language code (ar, en, etc.)
        """
        # Placeholder - would use language detection ML model
        return "ar"
    
    def get_available_voices(self, language: str) -> List[Dict[str, str]]:
        """
        الحصول على الأصوات المتاحة
        
        Args:
            language: Language code
        
        Returns:
            List of available voices
        """
        if self.tts_engine == TTSEngine.GOOGLE_CLOUD and self.google_tts_client:
            response = self.google_tts_client.list_voices(language_code=language)
            return [
                {"name": voice.name, "gender": voice.ssml_gender.name}
                for voice in response.voices
            ]
        
        elif self.tts_engine == TTSEngine.AWS_POLLY and self.polly_client:
            response = self.polly_client.describe_voices(LanguageCode=language)
            return [
                {"name": voice['Id'], "gender": voice['Gender']}
                for voice in response['Voices']
            ]
        
        else:
            return []


# Singleton
_voice_interface = None

def get_voice_interface(
    speech_engine: str = SpeechEngine.GOOGLE,
    tts_engine: str = TTSEngine.GTTS
) -> VoiceInterface:
    """الحصول على نسخة واحدة من Voice Interface"""
    global _voice_interface
    if _voice_interface is None:
        _voice_interface = VoiceInterface(speech_engine, tts_engine)
    return _voice_interface
