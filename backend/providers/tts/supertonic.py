"""
Supertonic TTS Provider - Local ONNX-based TTS (existing implementation wrapper)
"""
import os
import numpy as np
from typing import Optional, Dict, Any, List, Tuple
import logging

from .base import TTSProvider, TTSProviderRegistry

logger = logging.getLogger(__name__)


@TTSProviderRegistry.register
class SupertonicProvider(TTSProvider):
    """Local Supertonic TTS using ONNX models"""
    
    @staticmethod
    def _get_assets_dir():
        """Get the correct path to supertonic assets directory"""
        # Start from the backend directory
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        assistant_dir = os.path.dirname(backend_dir)
        assets_dir = os.path.join(assistant_dir, "supertonic", "assets")
        return assets_dir
    
    # Path to assets directory
    ASSETS_DIR = _get_assets_dir()
    
    # Default voice styles
    DEFAULT_VOICES = [
        {"id": "default", "name": "Default", "description": "Standard voice"},
        {"id": "calm", "name": "Calm", "description": "Relaxed, soothing tone"},
        {"id": "energetic", "name": "Energetic", "description": "Upbeat, lively tone"},
    ]
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key=api_key, **kwargs)
        self._tts_engine = None
        self._loaded = False
    
    @property
    def name(self) -> str:
        return "Supertonic (Local)"
    
    @property
    def provider_id(self) -> str:
        return "supertonic"
    
    def _load_engine(self):
        """Lazy load the TTS engine"""
        if self._loaded:
            return
        
        try:
            # Import the existing supertonic implementation
            from backend.core.tts_supertonic import SupertonicTTS
            self._tts_engine = SupertonicTTS(assets_dir=self.ASSETS_DIR)
            self._loaded = True
            logger.info("Supertonic TTS engine loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Supertonic TTS: {e}")
            raise
    
    def validate_api_key(self) -> bool:
        """No API key needed for local TTS"""
        return True
    
    def synthesize(
        self,
        text: str,
        voice_id: Optional[str] = None,
        speed: float = 1.0,
        **kwargs
    ) -> Tuple[np.ndarray, int]:
        """
        Synthesize text to audio using Supertonic.
        
        Args:
            text: Text to synthesize
            voice_id: Voice style ID (maps to style file)
            speed: Speech speed multiplier
            
        Returns:
            Tuple of (audio_data as np.ndarray, sample_rate)
        """
        self._load_engine()
        
        # Map voice_id to style path if provided
        style_path = None
        if voice_id and voice_id != "default":
            style_file = f"{voice_id}.npz"
            potential_path = os.path.join(self.ASSETS_DIR, "styles", style_file)
            if os.path.exists(potential_path):
                style_path = potential_path
        
        try:
            # Use the existing synthesize method
            audio_data, sample_rate = self._tts_engine.synthesize(
                text=text,
                style_path=style_path,
                speed=speed,
                steps=kwargs.get("steps", 5)
            )
            return audio_data, sample_rate
            
        except Exception as e:
            logger.error(f"Supertonic synthesis failed: {e}")
            raise
    
    def get_available_voices(self) -> List[Dict[str, Any]]:
        """
        Get list of available voice styles.
        
        Returns:
            List of voice dicts with id, name, and description
        """
        voices = list(self.DEFAULT_VOICES)
        
        # Check for additional style files
        styles_dir = os.path.join(self.ASSETS_DIR, "styles")
        if os.path.exists(styles_dir):
            for filename in os.listdir(styles_dir):
                if filename.endswith(".npz"):
                    voice_id = filename[:-4]
                    if not any(v["id"] == voice_id for v in voices):
                        voices.append({
                            "id": voice_id,
                            "name": voice_id.replace("_", " ").title(),
                            "description": "Custom voice style"
                        })
        
        return voices
