"""
Ollama Provider - Local LLM via Ollama API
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
class OllamaProvider(LLMProvider):
    """Local Ollama LLM provider"""
    
    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key=None, **kwargs)  # Ollama doesn't need API key
        self.host = kwargs.get('host') or os.getenv("OLLAMA_HOST", "http://localhost:11434")
    
    @property
    def name(self) -> str:
        return "Ollama (Local)"
    
    @property
    def provider_id(self) -> str:
        return "ollama"
    
    def validate_api_key(self) -> bool:
        """No API key needed for Ollama"""
        return True
    
    def _get_url(self, endpoint: str) -> str:
        """Build Ollama API URL"""
        return f"{self.host}/api/{endpoint}"
    
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a complete response from Ollama"""
        
        model = model or "llama3.2"
        
        body = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
            }
        }
        
        if system:
            body["system"] = system
        
        if max_tokens:
            body["options"]["num_predict"] = max_tokens
        
        try:
            url = self._get_url("generate")
            data = json.dumps(body).encode("utf-8")
            request = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.loads(response.read().decode("utf-8"))
                return result.get("response", "")
                
        except urllib.error.URLError as e:
            logger.error(f"Ollama connection error: {e}")
            raise ConnectionError(f"Cannot connect to Ollama at {self.host}. Is Ollama running?")
        except Exception as e:
            logger.error(f"Ollama request failed: {e}")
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
        """Stream response chunks from Ollama"""
        
        model = model or "llama3.2"
        
        body = {
            "model": model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": temperature,
            }
        }
        
        if system:
            body["system"] = system
        
        if max_tokens:
            body["options"]["num_predict"] = max_tokens
        
        try:
            url = self._get_url("generate")
            data = json.dumps(body).encode("utf-8")
            request = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=300) as response:
                for line in response:
                    if not line:
                        continue
                    
                    try:
                        chunk = json.loads(line.decode("utf-8"))
                        text = chunk.get("response", "")
                        if text:
                            yield text
                        
                        # Check if done
                        if chunk.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue
                        
        except urllib.error.URLError as e:
            logger.error(f"Ollama streaming error: {e}")
            raise ConnectionError(f"Cannot connect to Ollama at {self.host}")
        except Exception as e:
            logger.error(f"Ollama streaming failed: {e}")
            raise
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """Fetch available models from Ollama"""
        try:
            url = self._get_url("tags")
            request = urllib.request.Request(url, method="GET")
            
            with urllib.request.urlopen(request, timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))
                
                models = []
                for model in data.get("models", []):
                    name = model.get("name", "")
                    models.append({
                        "id": name,
                        "name": name.replace(":latest", ""),
                        "size": model.get("size", 0),
                    })
                
                return models if models else [{"id": "llama3.2", "name": "Llama 3.2"}]
                
        except Exception as e:
            logger.warning(f"Failed to fetch Ollama models: {e}")
            # Return common defaults
            return [
                {"id": "llama3.2", "name": "Llama 3.2"},
                {"id": "llama3.1", "name": "Llama 3.1"},
                {"id": "mistral", "name": "Mistral"},
                {"id": "codellama", "name": "Code Llama"},
                {"id": "phi3", "name": "Phi 3"},
            ]
    
    def is_available(self) -> bool:
        """Check if Ollama is running and accessible"""
        try:
            url = self._get_url("tags")
            request = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status == 200
        except:
            return False
