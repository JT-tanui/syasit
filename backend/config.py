"""
Backend Configuration - Centralized settings for all providers and features
"""
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, field


# Base Paths
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SUPERTONIC_ROOT = PROJECT_ROOT / "supertonic"
ASSETS_DIR = SUPERTONIC_ROOT / "assets"


@dataclass
class FeatureSettings:
    """User-controllable feature toggles"""
    # AI Features
    llm_council: bool = False           # Multi-LLM consensus
    cross_context: bool = True          # Use other conversations as context
    
    # Search & Retrieval
    web_search: bool = False            # Web search capability
    rag_enabled: bool = False           # Knowledge base retrieval
    
    # Voice Features
    tts_enabled: bool = True            # Text-to-speech output
    voice_input: bool = True            # Speech recognition input
    
    # Task Routing
    force_quick_reply: bool = False     # Always use fast model
    force_deep_think: bool = False      # Always use powerful model
    
    # Integrations
    integrations: Dict[str, bool] = field(default_factory=lambda: {
        "asana": False,
        "trello": False,
        "notion": False,
        "google_drive": False,
        "google_keep": False,
        "microsoft_graph": False,
    })
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "llmCouncil": self.llm_council,
            "crossContext": self.cross_context,
            "webSearch": self.web_search,
            "ragEnabled": self.rag_enabled,
            "ttsEnabled": self.tts_enabled,
            "voiceInput": self.voice_input,
            "forceQuickReply": self.force_quick_reply,
            "forceDeepThink": self.force_deep_think,
            "integrations": self.integrations,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeatureSettings":
        return cls(
            llm_council=data.get("llmCouncil", False),
            cross_context=data.get("crossContext", True),
            web_search=data.get("webSearch", False),
            rag_enabled=data.get("ragEnabled", False),
            tts_enabled=data.get("ttsEnabled", True),
            voice_input=data.get("voiceInput", True),
            force_quick_reply=data.get("forceQuickReply", False),
            force_deep_think=data.get("forceDeepThink", False),
            integrations=data.get("integrations", {}),
        )


# LLM Configuration
class LLMConfig:
    """LLM provider configuration"""
    
    # Model tiers for TaskRouter
    MODEL_TIERS = {
        "fast": os.getenv("LLM_FAST_MODEL", "tinyllama"),
        "default": os.getenv("LLM_DEFAULT_MODEL", "llama3.2"),
        "powerful": os.getenv("LLM_POWERFUL_MODEL", "claude-sonnet-4-20250514"),
    }
    
    # Provider settings
    OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    GOOGLE_AI_API_KEY = os.getenv("GOOGLE_AI_API_KEY")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    
    # Default provider
    DEFAULT_PROVIDER = os.getenv("DEFAULT_LLM_PROVIDER", "ollama")


# TTS Configuration
class TTSConfig:
    """TTS provider configuration"""
    
    ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
    PLAYHT_API_KEY = os.getenv("PLAYHT_API_KEY")
    PLAYHT_USER_ID = os.getenv("PLAYHT_USER_ID")
    
    # Default provider (supertonic is local/free)
    DEFAULT_PROVIDER = os.getenv("DEFAULT_TTS_PROVIDER", "supertonic")
    
    # Supertonic paths
    SUPERTONIC_ASSETS = ASSETS_DIR
    SAMPLE_RATE = 24000


# LLM Council Configuration (from karpathy/llm-council)
class CouncilConfig:
    """Multi-model consensus configuration"""
    
    # OpenRouter API (required for council mode)
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    # Council models - can be overridden via env
    COUNCIL_MODELS = [
        m.strip() for m in 
        os.getenv("COUNCIL_MODELS", "openai/gpt-4o,google/gemini-2.0-flash,anthropic/claude-3.5-sonnet,meta-llama/llama-3.3-70b-instruct").split(",")
    ]
    
    # Chairman model - synthesizes final response
    CHAIRMAN_MODEL = os.getenv("COUNCIL_CHAIRMAN", "google/gemini-2.0-flash")
    
    # Timeout for council queries
    TIMEOUT = int(os.getenv("COUNCIL_TIMEOUT", "120"))
    
    @classmethod
    def get_models(cls, override: list = None) -> list:
        """Get council models with optional override"""
        return override if override else cls.COUNCIL_MODELS
    
    @classmethod
    def is_available(cls) -> bool:
        """Check if council is properly configured"""
        return bool(cls.OPENROUTER_API_KEY)


# Midscene Configuration (from web-infra-dev/midscene)
class MidsceneConfig:
    """Visual AI automation configuration"""
    
    # Working directory for midscene scripts
    WORKING_DIR = os.getenv("MIDSCENE_WORKING_DIR", str(PROJECT_ROOT / "midscene_workspace"))
    
    # Vision model for understanding UI
    MODEL_NAME = os.getenv("MIDSCENE_MODEL", "gemini-2.5-pro")
    
    # Node.js path (required)
    NODE_PATH = os.getenv("NODE_PATH", "node")
    
    # Whether headless browser
    HEADLESS = os.getenv("MIDSCENE_HEADLESS", "false").lower() == "true"
    
    # Script timeout
    TIMEOUT = int(os.getenv("MIDSCENE_TIMEOUT", "120"))
    
    @classmethod
    def is_available(cls) -> bool:
        """Check if Midscene deps are installed"""
        import shutil
        return shutil.which(cls.NODE_PATH) is not None


# CloudMeet Configuration (from dennisklappe/CloudMeet)
class CloudMeetConfig:
    """Video conferencing configuration"""
    
    # Cloudflare Workers
    CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "")
    CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "")
    
    # Database
    DATABASE_URL = os.getenv("CLOUDMEET_DATABASE_URL", "")
    
    # WebRTC
    TURN_SERVER = os.getenv("TURN_SERVER", "")
    TURN_USERNAME = os.getenv("TURN_USERNAME", "")
    TURN_CREDENTIAL = os.getenv("TURN_CREDENTIAL", "")
    
    @classmethod
    def is_available(cls) -> bool:
        return bool(cls.CLOUDFLARE_ACCOUNT_ID and cls.CLOUDFLARE_API_TOKEN)


# Norish Configuration (from norish-recipes/norish)
class NorishConfig:
    """Recipe processing configuration"""
    
    # OpenAI for recipe parsing
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    
    # yt-dlp for video recipes
    YTDLP_PATH = os.getenv("YTDLP_PATH", "yt-dlp")
    
    # FFmpeg for video processing
    FFMPEG_PATH = os.getenv("FFMPEG_PATH", "ffmpeg")
    
    @classmethod
    def is_available(cls) -> bool:
        import shutil
        return bool(cls.OPENAI_API_KEY) and shutil.which(cls.YTDLP_PATH) is not None


# LiveKit Configuration
class LiveKitConfig:
    """Real-time video/voice configuration"""
    
    URL = os.getenv("LIVEKIT_URL", "")
    API_KEY = os.getenv("LIVEKIT_API_KEY", "")
    API_SECRET = os.getenv("LIVEKIT_API_SECRET", "")
    
    @classmethod
    def is_available(cls) -> bool:
        return bool(cls.URL and cls.API_KEY and cls.API_SECRET)


# Document Processor Configuration
class DocumentProcessorConfig:
    """Multimodal document processing configuration"""
    
    # Chunk sizes
    CHUNK_SIZE = int(os.getenv("DOC_CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP = int(os.getenv("DOC_CHUNK_OVERLAP", "200"))
    
    # Vision model for image captioning
    VISION_MODEL = os.getenv("DOC_VISION_MODEL", "llava")
    
    # Ollama host
    OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")


# System Prompts
SYSTEM_PROMPTS = {
    "assistant": """You are Tanui, a helpful AI assistant. Be concise, accurate, and friendly.
When you don't know something, admit it. Provide actionable information when possible.""",
    
    "recipes": """You are a culinary expert helping with the Norish recipe platform.
Help users find recipes, suggest ingredient substitutions, and provide cooking tips.
Be specific about measurements and cooking times.""",
    
    "council": """You are facilitating a multi-LLM council discussion.
Synthesize different perspectives and highlight areas of agreement and disagreement.
Provide a balanced final recommendation.""",
    
    "automation": """You are helping automate tasks via the Midscene testing framework.
Guide users through writing automation scripts using natural language.
Be precise about selectors and actions.""",
    
    "quick": """You are in quick reply mode. Give the shortest possible accurate answer.
Skip pleasantries and explanations unless explicitly asked.""",
    
    "video": """You are helping with video conferencing via CloudMeet.
Help users set up meetings, troubleshoot audio/video issues, and manage participants.""",
}


def get_system_prompt(mode: str = "assistant", custom: Optional[str] = None) -> str:
    """Get system prompt for a mode, with optional custom override"""
    if custom:
        return custom
    return SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["assistant"])


def get_service_status() -> Dict[str, bool]:
    """Get availability status of all integrated services"""
    return {
        "council": CouncilConfig.is_available(),
        "midscene": MidsceneConfig.is_available(),
        "cloudmeet": CloudMeetConfig.is_available(),
        "norish": NorishConfig.is_available(),
        "livekit": LiveKitConfig.is_available(),
    }
