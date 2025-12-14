"""
OpenAI Provider - Direct OpenAI API integration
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
class OpenAIProvider(LLMProvider):
    """Direct OpenAI API provider"""
    
    API_URL = "https://api.openai.com/v1/chat/completions"
    
    DEFAULT_MODELS = [
        {"id": "gpt-4o", "name": "GPT-4o"},
        {"id": "gpt-4o-mini", "name": "GPT-4o Mini"},
        {"id": "gpt-4-turbo", "name": "GPT-4 Turbo"},
        {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo"},
        {"id": "o1-preview", "name": "o1 Preview"},
        {"id": "o1-mini", "name": "o1 Mini"},
    ]
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key or os.getenv("OPENAI_API_KEY"), **kwargs)
    
    @property
    def name(self) -> str:
        return "OpenAI"
    
    @property
    def provider_id(self) -> str:
        return "openai"
    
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
        
        model = model or "gpt-4o"
        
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
        """Generate a complete response from OpenAI"""
        
        if not self.validate_api_key():
            raise ValueError("OpenAI API key not configured")
        
        try:
            request = self._make_request(
                prompt=prompt,
                system=system,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
                stream=False
            )
            
            with urllib.request.urlopen(request, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))
                
                choices = data.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "")
                return ""
                
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"OpenAI API error: {e.code} - {error_body}")
            raise
        except Exception as e:
            logger.error(f"OpenAI request failed: {e}")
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
        """Stream response chunks from OpenAI"""
        
        if not self.validate_api_key():
            raise ValueError("OpenAI API key not configured")
        
        try:
            request = self._make_request(
                prompt=prompt,
                system=system,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
                stream=True
            )
            
            with urllib.request.urlopen(request, timeout=120) as response:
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
            logger.error(f"OpenAI streaming error: {e.code} - {error_body}")
            raise
        except Exception as e:
            logger.error(f"OpenAI streaming failed: {e}")
            raise
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """Return available OpenAI models"""
        return self.DEFAULT_MODELS
