"""
Task Router - Intelligent query classification and routing (DeepSeek-style)
Routes queries to appropriate models/tools based on complexity heuristics.
"""
import re
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class TaskComplexity(Enum):
    TRIVIAL = "trivial"      # Hi, Hello, simple greetings
    SIMPLE = "simple"        # Short factual questions
    MODERATE = "moderate"    # Needs some context
    COMPLEX = "complex"      # Multi-step reasoning
    RESEARCH = "research"    # Needs web search
    RAG = "rag"              # Needs knowledge base


@dataclass
class TaskRoute:
    """Routing decision for a task"""
    complexity: TaskComplexity
    model_tier: str  # "fast", "default", "powerful"
    tools: List[str]  # ["web", "rag", "council"]
    temperature: float
    reasoning: str


class TaskRouter:
    """
    Routes queries based on complexity WITHOUT extra API calls.
    Uses heuristics and patterns to classify requests.
    """
    
    # Patterns for classification
    GREETING_PATTERNS = [
        r'^(hi|hello|hey|howdy|greetings|yo|sup)[\s!.,?]*$',
        r'^good\s+(morning|afternoon|evening|night)[\s!.,?]*$',
        r'^what\'?s?\s+up[\s!.,?]*$',
    ]
    
    RESEARCH_PATTERNS = [
        r'\b(search|find|look\s+up|google|browse|research)\b',
        r'\b(latest|recent|current|today|news)\b',
        r'\b(what\s+is\s+happening|what\'?s\s+new)\b',
    ]
    
    RAG_PATTERNS = [
        r'\b(in\s+my\s+(docs?|files?|documents?|notes?))\b',
        r'\b(from\s+my\s+(knowledge|sources?|data))\b',
        r'\b(according\s+to\s+my)\b',
        r'\b(based\s+on\s+my\s+(files?|docs?))\b',
    ]
    
    COMPLEX_PATTERNS = [
        r'\b(compare|contrast|analyze|evaluate|assess)\b',
        r'\b(pros?\s+and\s+cons?|advantages?\s+and\s+disadvantages?)\b',
        r'\b(step\s+by\s+step|detailed|comprehensive|thorough)\b',
        r'\b(explain\s+in\s+detail|break\s+down)\b',
    ]
    
    CODE_PATTERNS = [
        r'\b(code|program|script|function|class|implement)\b',
        r'\b(debug|fix|error|bug|issue)\b',
        r'```',  # Code blocks
    ]
    
    # Route configurations
    ROUTES = {
        TaskComplexity.TRIVIAL: TaskRoute(
            complexity=TaskComplexity.TRIVIAL,
            model_tier="fast",
            tools=[],
            temperature=0.7,
            reasoning="Simple greeting or trivial query"
        ),
        TaskComplexity.SIMPLE: TaskRoute(
            complexity=TaskComplexity.SIMPLE,
            model_tier="default",
            tools=[],
            temperature=0.7,
            reasoning="Simple question, no tools needed"
        ),
        TaskComplexity.MODERATE: TaskRoute(
            complexity=TaskComplexity.MODERATE,
            model_tier="default",
            tools=["context"],
            temperature=0.7,
            reasoning="Needs conversation context"
        ),
        TaskComplexity.COMPLEX: TaskRoute(
            complexity=TaskComplexity.COMPLEX,
            model_tier="powerful",
            tools=["context", "rag"],
            temperature=0.5,
            reasoning="Complex reasoning required"
        ),
        TaskComplexity.RESEARCH: TaskRoute(
            complexity=TaskComplexity.RESEARCH,
            model_tier="powerful",
            tools=["web", "context"],
            temperature=0.5,
            reasoning="Web search needed"
        ),
        TaskComplexity.RAG: TaskRoute(
            complexity=TaskComplexity.RAG,
            model_tier="default",
            tools=["rag"],
            temperature=0.7,
            reasoning="Knowledge base query"
        ),
    }
    
    def __init__(self, user_overrides: Optional[Dict[str, Any]] = None):
        """
        Args:
            user_overrides: User feature settings that override routing
        """
        self.overrides = user_overrides or {}
    
    def classify(self, query: str) -> TaskRoute:
        """
        Classify query and return routing decision.
        
        Args:
            query: User input text
            
        Returns:
            TaskRoute with model/tool recommendations
        """
        query_lower = query.lower().strip()
        word_count = len(query.split())
        
        # Check for forced modes from user settings
        if self.overrides.get("force_quick_reply"):
            return self.ROUTES[TaskComplexity.TRIVIAL]
        if self.overrides.get("force_deep_think"):
            return self.ROUTES[TaskComplexity.COMPLEX]
        
        # Trivial: Greetings and very short queries
        for pattern in self.GREETING_PATTERNS:
            if re.match(pattern, query_lower, re.IGNORECASE):
                logger.info(f"Classified as TRIVIAL: greeting pattern")
                return self.ROUTES[TaskComplexity.TRIVIAL]
        
        # Very short = trivial
        if word_count <= 3:
            logger.info(f"Classified as TRIVIAL: short query ({word_count} words)")
            return self.ROUTES[TaskComplexity.TRIVIAL]
        
        # RAG: References to user's documents
        for pattern in self.RAG_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                logger.info(f"Classified as RAG: document reference")
                return self.ROUTES[TaskComplexity.RAG]
        
        # Research: Needs web search
        for pattern in self.RESEARCH_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                logger.info(f"Classified as RESEARCH: search pattern")
                return self.ROUTES[TaskComplexity.RESEARCH]
        
        # Complex: Analysis, comparison, detailed explanation
        for pattern in self.COMPLEX_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                logger.info(f"Classified as COMPLEX: analysis pattern")
                return self.ROUTES[TaskComplexity.COMPLEX]
        
        # Code: Programming related
        for pattern in self.CODE_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                logger.info(f"Classified as COMPLEX: code pattern")
                return self.ROUTES[TaskComplexity.COMPLEX]
        
        # Long queries tend to be more complex
        if word_count > 50:
            logger.info(f"Classified as MODERATE: long query ({word_count} words)")
            return self.ROUTES[TaskComplexity.MODERATE]
        
        # Default: Simple
        logger.info(f"Classified as SIMPLE: default")
        return self.ROUTES[TaskComplexity.SIMPLE]
    
    def get_model_for_tier(self, tier: str, available_models: Dict[str, str]) -> str:
        """
        Get actual model ID for a tier.
        
        Args:
            tier: "fast", "default", or "powerful"
            available_models: Dict mapping tiers to model IDs
            
        Returns:
            Model ID to use
        """
        return available_models.get(tier, available_models.get("default", ""))
    
    def should_use_tool(self, tool: str, route: TaskRoute, feature_settings: Dict[str, bool]) -> bool:
        """
        Check if a tool should be used based on route and user settings.
        
        Args:
            tool: Tool name ("web", "rag", "council", etc.)
            route: Current task route
            feature_settings: User's feature toggle settings
            
        Returns:
            True if tool should be used
        """
        # Tool must be in route
        if tool not in route.tools:
            return False
        
        # Check user's feature settings
        tool_settings_map = {
            "web": "webSearch",
            "rag": "ragEnabled",
            "council": "llmCouncil",
            "context": "crossContext",
        }
        
        setting_key = tool_settings_map.get(tool)
        if setting_key and not feature_settings.get(setting_key, True):
            return False
        
        return True
