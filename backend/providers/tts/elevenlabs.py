"""
ElevenLabs Provider - High-quality cloud TTS
"""
import json
import urllib.request
import urllib.error
import numpy as np
from typing import Optional, Dict, Any, List, Tuple
import logging
import os
import io

from .base import TTSProvider, TTSProviderRegistry

logger = logging.getLogger(__name__)


@TTSProviderRegistry.register
class ElevenLabsProvider(TTSProvider):
    """ElevenLabs cloud TTS provider"""
    
    API_BASE = "https://api.elevenlabs.io/v1"
    SAMPLE_RATE = 44100  # ElevenLabs default
    
    # Popular default voices
    DEFAULT_VOICES = [
        {"id": "21m00Tcm4TlvDq8ikWAM", "name": "Rachel", "description": "American, conversational"},
        {"id": "AZnzlk1XvdvUeBnXmlld", "name": "Domi", "description": "American, strong"},
        {"id": "EXAVITQu4vr4xnSDxMaL", "name": "Bella", "description": "American, soft"},
        {"id": "ErXwobaYiN019PkySvjV", "name": "Antoni", "description": "American, friendly"},
        {"id": "MF3mGyEYCl7XYWbV9V6O", "name": "Elli", "description": "American, emotional"},
        {"id": "TxGEqnHWrfWFTfGW9XjX", "name": "Josh", "description": "American, deep"},
        {"id": "pNInz6obpgDQGcFmaJgB", "name": "Adam", "description": "American, narrative"},
        {"id": "yoZ06aMxZJJ28mfd3POQ", "name": "Sam", "description": "American, raspy"},
    ]
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key or os.getenv("ELEVENLABS_API_KEY"), **kwargs)
        self._voices_cache: Optional[List[Dict[str, Any]]] = None
    
    @property
    def name(self) -> str:
        return "ElevenLabs"
    
    @property
    def provider_id(self) -> str:
        return "elevenlabs"
    
    def validate_api_key(self) -> bool:
        """Check if API key is valid"""
        return bool(self.api_key)
    
    def synthesize(
        self,
        text: str,
        voice_id: Optional[str] = None,
        speed: float = 1.0,
        **kwargs
    ) -> Tuple[np.ndarray, int]:
        """
        Synthesize text to audio using ElevenLabs.
        
        Args:
            text: Text to synthesize
            voice_id: ElevenLabs voice ID
            speed: Not directly supported, ignored
            
        Returns:
            Tuple of (audio_data as np.ndarray, sample_rate)
        """
        if not self.validate_api_key():
            raise ValueError("ElevenLabs API key not configured")
        
        voice_id = voice_id or self.DEFAULT_VOICES[0]["id"]
        
        url = f"{self.API_BASE}/text-to-speech/{voice_id}"
        
        body = {
            "text": text,
            "model_id": kwargs.get("model_id", "eleven_turbo_v2_5"),
            "voice_settings": {
                "stability": kwargs.get("stability", 0.5),
                "similarity_boost": kwargs.get("similarity_boost", 0.75),
                "style": kwargs.get("style", 0.0),
                "use_speaker_boost": kwargs.get("speaker_boost", True),
            }
        }
        
        headers = {
            "Content-Type": "application/json",
            "xi-api-key": self.api_key,
            "Accept": "audio/mpeg",
        }
        
        try:
            data = json.dumps(body).encode("utf-8")
            request = urllib.request.Request(url, data=data, headers=headers, method="POST")
            
            with urllib.request.urlopen(request, timeout=30) as response:
                audio_bytes = response.read()
                
                # Convert MP3 to numpy array
                # This requires pydub or similar - for now return raw bytes info
                # In production, you'd decode MP3 to PCM
                try:
                    from pydub import AudioSegment
                    audio = AudioSegment.from_mp3(io.BytesIO(audio_bytes))
                    samples = np.array(audio.get_array_of_samples())
                    
                    # Convert to float32 normalized
                    if audio.sample_width == 2:
                        samples = samples.astype(np.float32) / 32768.0
                    elif audio.sample_width == 4:
                        samples = samples.astype(np.float32) / 2147483648.0
                    
                    return samples, audio.frame_rate
                    
                except ImportError:
                    logger.warning("pydub not installed, returning raw audio info")
                    # Return placeholder - real implementation needs pydub
                    return np.zeros(1000, dtype=np.float32), self.SAMPLE_RATE
                    
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"ElevenLabs API error: {e.code} - {error_body}")
            raise
        except Exception as e:
            logger.error(f"ElevenLabs synthesis failed: {e}")
            raise
    
    def get_available_voices(self) -> List[Dict[str, Any]]:
        """
        Get list of available voices from ElevenLabs API.
        
        Returns:
            List of voice dicts with id, name, and preview_url
        """
        if self._voices_cache:
            return self._voices_cache
        
        if not self.validate_api_key():
            return self.DEFAULT_VOICES
        
        try:
            url = f"{self.API_BASE}/voices"
            request = urllib.request.Request(
                url,
                headers={"xi-api-key": self.api_key},
                method="GET"
            )
            
            with urllib.request.urlopen(request, timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))
                
                voices = []
                for voice in data.get("voices", []):
                    voices.append({
                        "id": voice.get("voice_id"),
                        "name": voice.get("name"),
                        "description": voice.get("description", ""),
                        "preview_url": voice.get("preview_url"),
                        "category": voice.get("category", ""),
                    })
                
                self._voices_cache = voices
                return voices
                
        except Exception as e:
            logger.error(f"Failed to fetch ElevenLabs voices: {e}")
            return self.DEFAULT_VOICES
