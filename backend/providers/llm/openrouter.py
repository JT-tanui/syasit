"""
OpenRouter Provider - Multi-model gateway API
"""
import json
import urllib.request
import urllib.error
from typing import Iterator, Optional, Dict, Any, List
import logging
import os

from .base import LLMProvider, LLMProviderRegistry

logger = logging.getLogger(__name__)


@LLMProviderRegistry.register
class OpenRouterProvider(LLMProvider):
    """OpenRouter gateway for 100+ models"""
    
    API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MODELS_URL = "https://openrouter.ai/api/v1/models"
    
    # Popular model mappings (friendly name -> OpenRouter ID)
    MODEL_MAPPINGS = {
        "claude-sonnet": "anthropic/claude-3.5-sonnet",
        "claude-opus": "anthropic/claude-3-opus",
        "gpt-4": "openai/gpt-4-turbo",
        "gpt-4o": "openai/gpt-4o",
        "gemini-pro": "google/gemini-pro-1.5",
        "llama-3.3-70b": "meta-llama/llama-3.3-70b-instruct",
        "llama-3.1-405b": "meta-llama/llama-3.1-405b-instruct",
        "mistral-large": "mistralai/mistral-large",
        "deepseek-v3": "deepseek/deepseek-chat",
        "qwen-72b": "qwen/qwen-2.5-72b-instruct",
    }
    
    DEFAULT_MODELS = [
        {"id": "anthropic/claude-3.5-sonnet", "name": "Claude 3.5 Sonnet"},
        {"id": "openai/gpt-4o", "name": "GPT-4o"},
        {"id": "google/gemini-pro-1.5", "name": "Gemini Pro 1.5"},
        {"id": "meta-llama/llama-3.3-70b-instruct", "name": "Llama 3.3 70B"},
        {"id": "deepseek/deepseek-chat", "name": "DeepSeek V3"},
        {"id": "qwen/qwen-2.5-72b-instruct", "name": "Qwen 2.5 72B"},
        {"id": "mistralai/mistral-large", "name": "Mistral Large"},
    ]
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key or os.getenv("OPENROUTER_API_KEY"), **kwargs)
        self.site_url = kwargs.get('site_url', os.getenv("SITE_URL", "http://localhost:3000"))
        self.app_name = kwargs.get('app_name', "Syvellas Assistant")
    
    @property
    def name(self) -> str:
        return "OpenRouter"
    
    @property
    def provider_id(self) -> str:
        return "openrouter"
    
    def _resolve_model(self, model: str) -> str:
        """Resolve friendly model name to OpenRouter ID"""
        return self.MODEL_MAPPINGS.get(model, model)
    
    def _build_messages(self, prompt: str, system: Optional[str] = None) -> List[Dict[str, str]]:
        """Build messages array for chat completion"""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return messages
    
    def _make_request(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        stream: bool = False
    ) -> urllib.request.Request:
        """Build the API request"""
        
        model = self._resolve_model(model or "anthropic/claude-3.5-sonnet")
        
        body = {
            "model": model,
            "messages": self._build_messages(prompt, system),
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": self.site_url,
            "X-Title": self.app_name,
        }
        
        data = json.dumps(body).encode("utf-8")
        return urllib.request.Request(self.API_URL, data=data, headers=headers, method="POST")
    
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a complete response via OpenRouter"""
        
        if not self.validate_api_key():
            raise ValueError("OpenRouter API key not configured")
        
        try:
            request = self._make_request(
                prompt=prompt,
                system=system,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
                stream=False
            )
            
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.loads(response.read().decode("utf-8"))
                
                choices = data.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "")
                return ""
                
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"OpenRouter API error: {e.code} - {error_body}")
            # Surface API error details to callers
            raise ValueError(error_body or f"HTTP {e.code}") from e
        except Exception as e:
            logger.error(f"OpenRouter request failed: {e}")
            raise
    
    def stream_generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Iterator[str]:
        """Stream response chunks via OpenRouter"""
        
        if not self.validate_api_key():
            raise ValueError("OpenRouter API key not configured")
        
        try:
            request = self._make_request(
                prompt=prompt,
                system=system,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
                stream=True
            )
            
            with urllib.request.urlopen(request, timeout=300) as response:
                for line in response:
                    line = line.decode("utf-8").strip()
                    
                    if not line or line.startswith(":"):
                        continue
                    
                    if line.startswith("data: "):
                        data_str = line[6:]
                        
                        if data_str == "[DONE]":
                            break
                        
                        try:
                            data = json.loads(data_str)
                            choices = data.get("choices", [])
                            if choices:
                                delta = choices[0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                        except json.JSONDecodeError:
                            continue
                            
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"OpenRouter streaming error: {e.code} - {error_body}")
            # Raise a descriptive error so the caller can send it over SSE
            raise ValueError(error_body or f"HTTP {e.code}") from e
        except Exception as e:
            logger.error(f"OpenRouter streaming failed: {e}")
            raise
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """Fetch available models from OpenRouter"""
        if not self.validate_api_key():
            return self.DEFAULT_MODELS
        
        try:
            request = urllib.request.Request(
                self.MODELS_URL,
                headers={"Authorization": f"Bearer {self.api_key}"},
                method="GET"
            )
            
            with urllib.request.urlopen(request, timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))
                
                models = []
                for model in data.get("data", [])[:50]:  # Limit to 50
                    models.append({
                        "id": model.get("id"),
                        "name": model.get("name", model.get("id")),
                        "context_length": model.get("context_length"),
                        "pricing": model.get("pricing"),
                    })
                
                return models if models else self.DEFAULT_MODELS
                
        except Exception as e:
            logger.warning(f"Failed to fetch OpenRouter models: {e}")
            return self.DEFAULT_MODELS
