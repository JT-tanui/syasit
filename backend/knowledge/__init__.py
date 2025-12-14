"""
Knowledge module - RAG, embeddings, and source attribution
"""
from .embeddings import (
    EmbeddingProvider,
    HashEmbedding,
    OllamaEmbedding,
    cosine_similarity,
    semantic_rank,
    create_embedding_provider,
)
from .attribution import (
    SourceAttribution,
    create_attributed_context,
    format_response_with_sources,
)

__all__ = [
    'EmbeddingProvider', 'HashEmbedding', 'OllamaEmbedding',
    'cosine_similarity', 'semantic_rank', 'create_embedding_provider',
    'SourceAttribution', 'create_attributed_context', 'format_response_with_sources',
]
