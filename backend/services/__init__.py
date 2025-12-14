"""
Backend Services Package

This package contains service modules for:
- llm_council: Multi-model consensus system (based on karpathy/llm-council)
- midscene: Visual AI automation (based on web-infra-dev/midscene)
- document_processor: Multimodal document processing for RAG
- livekit: Real-time video/voice token generation
- task_router: Smart routing for query complexity
"""

from .llm_council import LLMCouncil, create_council_routes
from .midscene import MidsceneService, create_midscene_routes
from .document_processor import DocumentProcessor, ProcessedDocument, create_document_processor_routes
from .livekit import LiveKitToken, create_livekit_routes
from .task_router import TaskRouter

__all__ = [
    # LLM Council
    "LLMCouncil",
    "create_council_routes",
    
    # Midscene
    "MidsceneService", 
    "create_midscene_routes",
    
    # Document Processor
    "DocumentProcessor",
    "ProcessedDocument",
    "create_document_processor_routes",
    
    # LiveKit
    "LiveKitToken",
    "create_livekit_routes",
    
    # Task Router
    "TaskRouter",
]
