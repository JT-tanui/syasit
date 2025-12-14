"""
Routes module - All Flask blueprints for the modular backend
"""
from .settings import settings_bp
from .chat import chat_bp, init_chat_routes
from .conversations import conversations_bp, init_conversations_routes
from .knowledge import knowledge_bp, init_knowledge_routes
from .integrations import integrations_bp, init_integrations_routes
from .voice import voice_bp, init_voice_routes

__all__ = [
    'settings_bp',
    'chat_bp', 'init_chat_routes',
    'conversations_bp', 'init_conversations_routes',
    'knowledge_bp', 'init_knowledge_routes',
    'integrations_bp', 'init_integrations_routes',
    'voice_bp', 'init_voice_routes',
]
