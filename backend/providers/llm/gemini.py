"""
Gemini Provider - Direct Google Gemini API integration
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
class GeminiProvider(LLMProvider):
    """Direct Google Gemini API provider"""
    
    API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
    
    DEFAULT_MODELS = [
        {"id": "gemini-2.0-flash-exp", "name": "Gemini 2.0 Flash"},
        {"id": "gemini-1.5-pro", "name": "Gemini 1.5 Pro"},
        {"id": "gemini-1.5-flash", "name": "Gemini 1.5 Flash"},
    ]
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key or os.getenv("GOOGLE_AI_API_KEY"), **kwargs)
    
    @property
    def name(self) -> str:
        return "Google Gemini"
    
    @property
    def provider_id(self) -> str:
        return "gemini"
    
    def _get_url(self, model: str, stream: bool = False) -> str:
        """Build API URL"""
        action = "streamGenerateContent" if stream else "generateContent"
        return f"{self.API_BASE}/{model}:{action}?key={self.api_key}"
    
    def _build_request_body(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> Dict[str, Any]:
        """Build request body"""
        
        contents = []
        
        # System instruction (Gemini uses systemInstruction field)
        if system:
            contents.append({
                "role": "user",
                "parts": [{"text": f"[System]: {system}"}]
            })
            contents.append({
                "role": "model", 
                "parts": [{"text": "Understood. I will follow these instructions."}]
            })
        
        # User prompt
        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })
        
        return {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            }
        }
    
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a complete response from Gemini"""
        
        if not self.validate_api_key():
            raise ValueError("Google AI API key not configured")
        
        model = model or "gemini-2.0-flash-exp"
        
        try:
            url = self._get_url(model, stream=False)
            body = self._build_request_body(
                prompt=prompt,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
            )
            
            data = json.dumps(body).encode("utf-8")
            request = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))
                
                # Extract text from candidates
                candidates = data.get("candidates", [])
                if candidates:
                    content = candidates[0].get("content", {})
                    parts = content.get("parts", [])
                    if parts:
                        return parts[0].get("text", "")
                
                return ""
                
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"Gemini API error: {e.code} - {error_body}")
            raise
        except Exception as e:
            logger.error(f"Gemini request failed: {e}")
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
        """Stream response chunks from Gemini"""
        
        if not self.validate_api_key():
            raise ValueError("Google AI API key not configured")
        
        model = model or "gemini-2.0-flash-exp"
        
        try:
            url = self._get_url(model, stream=True) + "&alt=sse"
            body = self._build_request_body(
                prompt=prompt,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
            )
            
            data = json.dumps(body).encode("utf-8")
            request = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=120) as response:
                for line in response:
                    line = line.decode("utf-8").strip()
                    
                    if not line or line.startswith(":"):
                        continue
                    
                    if line.startswith("data: "):
                        data_str = line[6:]
                        
                        try:
                            chunk = json.loads(data_str)
                            candidates = chunk.get("candidates", [])
                            if candidates:
                                content = candidates[0].get("content", {})
                                parts = content.get("parts", [])
                                if parts:
                                    text = parts[0].get("text", "")
                                    if text:
                                        yield text
                        except json.JSONDecodeError:
                            continue
                            
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"Gemini streaming error: {e.code} - {error_body}")
            raise
        except Exception as e:
            logger.error(f"Gemini streaming failed: {e}")
            raise
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """Return available Gemini models"""
        return self.DEFAULT_MODELS
