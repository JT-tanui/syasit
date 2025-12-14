"""
Anthropic Provider - Direct Claude API integration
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
class AnthropicProvider(LLMProvider):
    """Direct Anthropic Claude API provider"""
    
    API_URL = "https://api.anthropic.com/v1/messages"
    API_VERSION = "2023-06-01"
    
    DEFAULT_MODELS = [
        {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4"},
        {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet"},
        {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku"},
        {"id": "claude-3-opus-20240229", "name": "Claude 3 Opus"},
    ]
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key or os.getenv("ANTHROPIC_API_KEY"), **kwargs)
    
    @property
    def name(self) -> str:
        return "Anthropic"
    
    @property
    def provider_id(self) -> str:
        return "anthropic"
    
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
        
        model = model or "claude-sonnet-4-20250514"
        
        body = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "stream": stream,
        }
        
        if system:
            body["system"] = system
        
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": self.API_VERSION,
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
        """Generate a complete response from Claude"""
        
        if not self.validate_api_key():
            raise ValueError("Anthropic API key not configured")
        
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
                
                # Extract text from content blocks
                content = data.get("content", [])
                text_parts = [block["text"] for block in content if block.get("type") == "text"]
                return "".join(text_parts)
                
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"Anthropic API error: {e.code} - {error_body}")
            raise
        except Exception as e:
            logger.error(f"Anthropic request failed: {e}")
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
        """Stream response chunks from Claude"""
        
        if not self.validate_api_key():
            raise ValueError("Anthropic API key not configured")
        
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
                buffer = ""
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
                            event_type = data.get("type", "")
                            
                            if event_type == "content_block_delta":
                                delta = data.get("delta", {})
                                if delta.get("type") == "text_delta":
                                    text = delta.get("text", "")
                                    if text:
                                        yield text
                                        
                        except json.JSONDecodeError:
                            continue
                            
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"Anthropic streaming error: {e.code} - {error_body}")
            raise
        except Exception as e:
            logger.error(f"Anthropic streaming failed: {e}")
            raise
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """Return available Claude models"""
        return self.DEFAULT_MODELS
