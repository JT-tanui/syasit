"""
TTS Providers module
"""
from .base import TTSProvider, TTSProviderRegistry
from .supertonic import SupertonicProvider
from .elevenlabs import ElevenLabsProvider
from .kokoro import KokoroProvider

__all__ = [
    'TTSProvider',
    'TTSProviderRegistry',
    'SupertonicProvider',
    'ElevenLabsProvider',
    'KokoroProvider',
]
