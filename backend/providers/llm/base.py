"""
Base LLM Provider - Abstract interface for all AI providers
"""
from abc import ABC, abstractmethod
from typing import Iterator, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers"""
    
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
    def generate(
        self, 
        prompt: str, 
        system: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """
        Generate a complete response.
        
        Args:
            prompt: User message/prompt
            system: System prompt
            model: Model identifier
            temperature: Sampling temperature
            max_tokens: Maximum response tokens
            
        Returns:
            Complete response text
        """
        pass
    
    @abstractmethod
    def stream_generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Iterator[str]:
        """
        Stream response chunks.
        
        Args:
            prompt: User message/prompt
            system: System prompt
            model: Model identifier
            temperature: Sampling temperature
            max_tokens: Maximum response tokens
            
        Yields:
            Response text chunks
        """
        pass
    
    @abstractmethod
    def get_available_models(self) -> list[Dict[str, Any]]:
        """
        Get list of available models.
        
        Returns:
            List of dicts with 'id' and 'name' keys
        """
        pass
    
    def validate_api_key(self) -> bool:
        """Check if API key is valid"""
        return bool(self.api_key)


class LLMProviderRegistry:
    """Registry for LLM providers"""
    
    _providers: Dict[str, type[LLMProvider]] = {}
    _instances: Dict[str, LLMProvider] = {}
    
    @classmethod
    def register(cls, provider_class: type[LLMProvider]):
        """Register a provider class"""
        instance = provider_class()
        cls._providers[instance.provider_id] = provider_class
        return provider_class
    
    @classmethod
    def get(cls, provider_id: str, api_key: Optional[str] = None, **kwargs) -> Optional[LLMProvider]:
        """Get or create a provider instance"""
        cache_key = f"{provider_id}:{api_key or 'default'}"
        
        if cache_key not in cls._instances:
            if provider_id not in cls._providers:
                logger.error(f"Unknown provider: {provider_id}")
                return None
            cls._instances[cache_key] = cls._providers[provider_id](api_key=api_key, **kwargs)
        
        return cls._instances[cache_key]
    
    @classmethod
    def list_providers(cls) -> list[str]:
        """List registered provider IDs"""
        return list(cls._providers.keys())
