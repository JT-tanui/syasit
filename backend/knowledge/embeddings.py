"""
Vector Embeddings Module - For semantic search in RAG

Uses sentence embeddings for semantic similarity matching.
Falls back to hash-based embeddings if no embedding model available.
"""
import numpy as np
from typing import List, Optional, Tuple
import logging
import hashlib
import os

logger = logging.getLogger(__name__)


class EmbeddingProvider:
    """Abstract embedding provider interface"""
    
    def embed(self, text: str) -> np.ndarray:
        """Generate embedding for text"""
        raise NotImplementedError
    
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for multiple texts"""
        return np.array([self.embed(t) for t in texts])
    
    @property
    def dimension(self) -> int:
        """Embedding dimension"""
        raise NotImplementedError


class SentenceTransformerEmbedding(EmbeddingProvider):
    """
    High-quality embeddings using sentence-transformers.
    Uses all-MiniLM-L6-v2 (384 dim) for fast, efficient embeddings.
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize sentence-transformers model.
        
        Args:
            model_name: HuggingFace model name (default: all-MiniLM-L6-v2)
                       Other options: all-mpnet-base-v2 (768 dim, higher quality)
        """
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
            self._dim = self.model.get_sentence_embedding_dimension()
            logger.info(f"Initialized SentenceTransformer: {model_name} (dim={self._dim})")
        except Exception as e:
            logger.error(f"Failed to load SentenceTransformer: {e}")
            raise
    
    @property
    def dimension(self) -> int:
        return self._dim
    
    def embed(self, text: str) -> np.ndarray:
        """Generate high-quality embedding"""
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            # Fallback to zero vector
            return np.zeros(self._dim)
    
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for multiple texts (optimized batch processing)"""
        try:
            embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
            return embeddings
        except Exception as e:
            logger.error(f"Batch embedding failed: {e}")
            return np.array([self.embed(t) for t in texts])


class HashEmbedding(EmbeddingProvider):
    """
    Fallback hash-based embeddings.
    Creates deterministic embeddings using word hashes.
    Not as good as neural embeddings but works offline.
    """
    
    def __init__(self, dim: int = 256):
        self._dim = dim
    
    @property
    def dimension(self) -> int:
        return self._dim
    
    def embed(self, text: str) -> np.ndarray:
        """Generate hash-based embedding"""
        words = text.lower().split()
        vec = np.zeros(self._dim)
        
        for word in words:
            h = hashlib.md5(word.encode()).hexdigest()
            # Use hash to seed indices and values
            for i in range(0, min(len(h), 8), 2):
                idx = int(h[i:i+2], 16) % self._dim
                val = (int(h[i+2:i+4] if i+4 <= len(h) else "ff", 16) - 128) / 128.0
                vec[idx] += val
        
        # Normalize
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        
        return vec


class OllamaEmbedding(EmbeddingProvider):
    """
    Ollama-based embeddings using local models.
    Uses mxbai-embed-large or nomic-embed-text.
    """
    
    def __init__(self, model: str = "mxbai-embed-large", host: str = None):
        self.model = model
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self._dim = 1024  # Default for mxbai-embed-large
    
    @property
    def dimension(self) -> int:
        return self._dim
    
    def embed(self, text: str) -> np.ndarray:
        """Generate embedding via Ollama"""
        import json
        import urllib.request
        
        try:
            url = f"{self.host}/api/embeddings"
            body = {"model": self.model, "prompt": text}
            
            data = json.dumps(body).encode("utf-8")
            request = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
                embedding = result.get("embedding", [])
                self._dim = len(embedding)
                return np.array(embedding)
                
        except Exception as e:
            logger.warning(f"Ollama embedding failed: {e}, using hash fallback")
            return HashEmbedding(self._dim).embed(text)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Calculate cosine similarity between two vectors"""
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    
    if norm_a == 0 or norm_b == 0:
        return 0.0
    
    return dot / (norm_a * norm_b)


def semantic_rank(
    query: str,
    chunks: List[dict],
    embedding_provider: EmbeddingProvider = None,
    top_k: int = 5
) -> List[Tuple[dict, float]]:
    """
    Rank chunks by semantic similarity to query.
    
    Args:
        query: Search query
        chunks: List of chunk dicts with 'content' key
        embedding_provider: Embedding provider to use
        top_k: Number of top results to return
        
    Returns:
        List of (chunk, similarity_score) tuples
    """
    if not chunks:
        return []
    
    provider = embedding_provider or HashEmbedding()
    
    # Embed query
    query_embedding = provider.embed(query)
    
    # Score each chunk
    scored = []
    for chunk in chunks:
        content = chunk.get('content', '')
        if not content:
            continue
        
        # Check for cached embedding or compute new one
        if 'embedding' in chunk:
            chunk_embedding = np.array(chunk['embedding'])
        else:
            chunk_embedding = provider.embed(content)
        
        score = cosine_similarity(query_embedding, chunk_embedding)
        scored.append((chunk, score))
    
    # Sort by score descending
    scored.sort(key=lambda x: x[1], reverse=True)
    
    return scored[:top_k]


def create_embedding_provider(use_ollama: bool = True) -> EmbeddingProvider:
    """
    Create appropriate embedding provider with smart fallback chain:
    1. SentenceTransformers (best quality, works offline)
    2. Ollama (good quality, requires running service)
    3. Hash-based (fastest, lowest quality)
    
    Args:
        use_ollama: Try Ollama if SentenceTransformers fails
        
    Returns:
        EmbeddingProvider instance
    """
    # Try SentenceTransformers first (best option)
    try:
        provider = SentenceTransformerEmbedding()
        # Test with a simple query
        test = provider.embed("test")
        if len(test) > 0:
            logger.info(f"✓ Using SentenceTransformers embeddings (dim={provider.dimension})")
            return provider
    except Exception as e:
        logger.warning(f"SentenceTransformers unavailable: {e}")
    
    # Try Ollama as second option
    if use_ollama:
        try:
            provider = OllamaEmbedding()
            test = provider.embed("test")
            if len(test) > 0:
                logger.info(f"✓ Using Ollama embeddings (dim={provider.dimension})")
                return provider
        except Exception as e:
            logger.warning(f"Ollama embeddings unavailable: {e}")
    
    # Fallback to hash-based
    logger.warning("⚠ Using hash-based embeddings (lower quality)")
    return HashEmbedding()
