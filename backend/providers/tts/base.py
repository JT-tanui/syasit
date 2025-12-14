"""
Base TTS Provider - Abstract interface for all voice providers
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, Tuple
import numpy as np
import logging

logger = logging.getLogger(__name__)


class TTSProvider(ABC):
    """Abstract base class for TTS providers"""
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        self.api_key = api_key
        self.config = kwargs
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for display"""
        pass
    
    @property
    @abstractmethod
    def provider_id(self) -> str:
        """Unique provider identifier"""
        pass
    
    @abstractmethod
    def synthesize(
        self,
        text: str,
        voice_id: Optional[str] = None,
        speed: float = 1.0,
        **kwargs
    ) -> Tuple[np.ndarray, int]:
        """
        Synthesize text to audio.
        
        Args:
            text: Text to synthesize
            voice_id: Voice identifier
            speed: Speech speed multiplier
            
        Returns:
            Tuple of (audio_data, sample_rate)
        """
        pass
    
    @abstractmethod
    def get_available_voices(self) -> list[Dict[str, Any]]:
        """
        Get list of available voices.
        
        Returns:
            List of dicts with 'id', 'name', and optional 'preview_url'
        """
        pass
    
    def validate_api_key(self) -> bool:
        """Check if API key is valid (if required)"""
        return True  # Override in providers that need API keys


class TTSProviderRegistry:
    """Registry for TTS providers"""
    
    _providers: Dict[str, type[TTSProvider]] = {}
    _instances: Dict[str, TTSProvider] = {}
    
    @classmethod
    def register(cls, provider_class: type[TTSProvider]):
        """Register a provider class"""
        instance = provider_class()
        cls._providers[instance.provider_id] = provider_class
        return provider_class
    
    @classmethod
    def get(cls, provider_id: str, api_key: Optional[str] = None, **kwargs) -> Optional[TTSProvider]:
        """Get or create a provider instance"""
        cache_key = f"{provider_id}:{api_key or 'default'}"
        
        if cache_key not in cls._instances:
            if provider_id not in cls._providers:
                logger.error(f"Unknown TTS provider: {provider_id}")
                return None
            cls._instances[cache_key] = cls._providers[provider_id](api_key=api_key, **kwargs)
        
        return cls._instances[cache_key]
    
    @classmethod
    def list_providers(cls) -> list[str]:
        """List registered provider IDs"""
        return list(cls._providers.keys())
