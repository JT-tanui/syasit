"""
Kokoro TTS Provider - High-quality local TTS using ONNX
"""
import numpy as np
from typing import Optional, Tuple, List, Dict
import logging
import io
import wave

from .base import TTSProvider, TTSProviderRegistry

logger = logging.getLogger(__name__)


@TTSProviderRegistry.register
class KokoroProvider(TTSProvider):
    """Kokoro TTS - High-quality local text-to-speech"""
    
    # Available voices
    VOICES = [
        {"id": "af", "name": "American Female", "description": "Natural American female voice"},
        {"id": "af_bella", "name": "Bella (American Female)", "description": "Warm, expressive American female"},
        {"id": "af_sarah", "name": "Sarah (American Female)", "description": "Professional American female"},
        {"id": "am_adam", "name": "Adam (American Male)", "description": "Clear American male voice"},
        {"id": "am_michael", "name": "Michael (American Male)", "description": "Deep American male voice"},
        {"id": "bf_emma", "name": "Emma (British Female)", "description": "British female accent"},
        {"id": "bm_george", "name": "George (British Male)", "description": "British male accent"},
    ]
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key=api_key, **kwargs)
        self._kokoro = None
        self._loaded = False
    
    @property
    def name(self) -> str:
        return "Kokoro (Local)"
    
    @property
    def provider_id(self) -> str:
        return "kokoro"
    
    def _load_engine(self):
        """Lazy load the Kokoro engine"""
        if self._loaded:
            return
        
        try:
            from kokoro_onnx import Kokoro
            
            # Initialize Kokoro with default voice
            self._kokoro = Kokoro("af", lang="en-us")
            self._loaded = True
            logger.info("Kokoro TTS engine loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Kokoro TTS: {e}")
            raise
    
    def validate_api_key(self) -> bool:
        """No API key needed for local TTS"""
        return True
    
    def get_available_voices(self) -> List[Dict[str, str]]:
        """Get available Kokoro voices"""
        return self.VOICES
    
    def synthesize(
        self,
        text: str,
        voice_id: Optional[str] = None,
        speed: float = 1.0,
        **kwargs
    ) -> Tuple[np.ndarray, int]:
        """
        Synthesize text to audio using Kokoro.
        
        Args:
            text: Text to synthesize
            voice_id: Voice ID (e.g., "af", "af_bella", "am_adam")
            speed: Speech speed multiplier (0.5-2.0)
            
        Returns:
            Tuple of (audio_data as np.ndarray, sample_rate)
        """
        self._load_engine()
        
        # Default voice
        voice = voice_id or "af"
        
        # Reload kokoro if voice changed
        if self._kokoro.lang_code != voice:
            try:
                from kokoro_onnx import Kokoro
                self._kokoro = Kokoro(voice, lang="en-us")
                logger.info(f"Switched to Kokoro voice: {voice}")
            except Exception as e:
                logger.warning(f"Failed to switch voice to {voice}, using default: {e}")
        
        try:
            # Generate audio
            # Kokoro returns a list of numpy arrays (one per sentence)
            audio_chunks = self._kokoro.create(text, speed=speed)
            
            # Concatenate all chunks
            if isinstance(audio_chunks, list):
                audio_data = np.concatenate(audio_chunks)
            else:
                audio_data = audio_chunks
            
            # Sample rate is 24000 Hz for Kokoro
            sample_rate = 24000
            
            logger.info(f"Generated {len(audio_data)} samples at {sample_rate}Hz with voice '{voice}' and speed {speed}")
            
            return audio_data, sample_rate
            
        except Exception as e:
            logger.error(f"Kokoro synthesis failed: {e}")
            raise
    
    def synthesize_to_file(
        self,
        text: str,
        output_path: str,
        voice_id: Optional[str] = None,
        speed: float = 1.0,
        **kwargs
    ) -> bool:
        """
        Synthesize text to audio file.
        
        Args:
            text: Text to synthesize
            output_path: Path to save audio file
            voice_id: Voice ID
            speed: Speech speed multiplier
            
        Returns:
            True if successful
        """
        try:
            audio_data, sample_rate = self.synthesize(text, voice_id, speed, **kwargs)
            
            # Convert to 16-bit PCM
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            # Write to WAV file
            with wave.open(output_path, 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_int16.tobytes())
            
            logger.info(f"Audio saved to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save audio to file: {e}")
            return False
