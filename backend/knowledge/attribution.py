"""
Source Attribution Module - Track and display which sources informed AI responses

Provides utilities for extracting citations, formatting source references,
and injecting attribution into responses.
"""
from typing import List, Dict, Any, Tuple, Optional
import re
import logging

logger = logging.getLogger(__name__)


class SourceAttribution:
    """
    Tracks sources used in a response and formats citations.
    """
    
    def __init__(self):
        self.sources: List[Dict[str, Any]] = []
        self.citations: List[Tuple[str, str]] = []  # (text, source_id)
    
    def add_source(self, source: Dict[str, Any]):
        """Add a source that was used"""
        if source not in self.sources:
            self.sources.append(source)
    
    def format_context_with_markers(
        self,
        chunks: List[Dict[str, Any]],
        max_chunks: int = 5
    ) -> str:
        """
        Format chunks as context with source markers for injection into prompt.
        
        Args:
            chunks: List of chunk dicts with 'content' and 'source_name'
            max_chunks: Maximum chunks to include
            
        Returns:
            Formatted context string with source markers
        """
        if not chunks:
            return ""
        
        parts = []
        for i, chunk in enumerate(chunks[:max_chunks]):
            source_name = chunk.get('source_name', f'Source {i+1}')
            source_id = chunk.get('source_id', str(i+1))
            content = chunk.get('content', '')
            
            # Add source to tracking
            self.add_source({
                'id': source_id,
                'name': source_name,
                'index': i + 1,
            })
            
            # Format with marker
            parts.append(f"[Source {i+1}: {source_name}]\n{content}")
        
        return "\n\n---\n\n".join(parts)
    
    def inject_attribution_instruction(self, system_prompt: str) -> str:
        """
        Add attribution instruction to system prompt.
        
        Args:
            system_prompt: Original system prompt
            
        Returns:
            Modified prompt with attribution instruction
        """
        if not self.sources:
            return system_prompt
        
        attribution_instruction = """
When using information from the provided sources, cite them using [Source N] notation.
At the end of your response, if you used any sources, add a "Sources:" section listing which sources you referenced.
"""
        return f"{system_prompt}\n\n{attribution_instruction}"
    
    def extract_citations_from_response(self, response: str) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Extract source citations from AI response.
        
        Args:
            response: AI response text
            
        Returns:
            Tuple of (clean response, list of citations used)
        """
        # Find all [Source N] patterns
        pattern = r'\[Source\s*(\d+)\]'
        matches = re.findall(pattern, response)
        
        used_sources = []
        for match in set(matches):
            idx = int(match) - 1
            if 0 <= idx < len(self.sources):
                used_sources.append(self.sources[idx])
        
        return response, used_sources
    
    def format_sources_footer(self, used_sources: List[Dict[str, Any]] = None) -> str:
        """
        Format a footer showing sources used.
        
        Args:
            used_sources: List of sources to include (uses all if None)
            
        Returns:
            Formatted sources footer
        """
        sources = used_sources if used_sources is not None else self.sources
        
        if not sources:
            return ""
        
        lines = ["---", "**Sources:**"]
        for source in sources:
            idx = source.get('index', 0)
            name = source.get('name', 'Unknown')
            lines.append(f"[{idx}] {name}")
        
        return "\n".join(lines)


def create_attributed_context(
    query: str,
    chunks: List[Dict[str, Any]],
    system_prompt: Optional[str] = None
) -> Tuple[str, str, SourceAttribution]:
    """
    Create context and modified system prompt with attribution support.
    
    Args:
        query: User query
        chunks: Retrieved chunks
        system_prompt: Original system prompt
        
    Returns:
        Tuple of (context, modified_system_prompt, attribution_tracker)
    """
    attribution = SourceAttribution()
    
    # Format context with markers
    context = attribution.format_context_with_markers(chunks)
    
    # Modify system prompt to request citations
    base_prompt = system_prompt or "You are a helpful assistant."
    modified_prompt = attribution.inject_attribution_instruction(base_prompt)
    
    return context, modified_prompt, attribution


def format_response_with_sources(
    response: str,
    attribution: SourceAttribution,
    include_footer: bool = True
) -> Dict[str, Any]:
    """
    Process AI response to extract and format source attribution.
    
    Args:
        response: Raw AI response
        attribution: SourceAttribution tracker
        include_footer: Whether to append sources footer
        
    Returns:
        Dict with 'text', 'sources_used', and optionally formatted text
    """
    clean_response, used_sources = attribution.extract_citations_from_response(response)
    
    result = {
        'text': clean_response,
        'sources_used': used_sources,
        'all_sources': attribution.sources,
    }
    
    if include_footer and used_sources:
        footer = attribution.format_sources_footer(used_sources)
        result['text_with_sources'] = f"{clean_response}\n\n{footer}"
    else:
        result['text_with_sources'] = clean_response
    
    return result
