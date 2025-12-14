"""
LLM Council - Multi-Model Consensus System
Based on: https://github.com/karpathy/llm-council

A 3-stage process that uses multiple LLMs to generate, evaluate, 
and synthesize responses for higher quality outputs.

Stage 1: Collect individual responses from council models
Stage 2: Each model ranks anonymized responses
Stage 3: Chairman synthesizes final answer from all inputs
"""
import os
import re
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional, Tuple
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


# Configuration
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Default council models
DEFAULT_COUNCIL_MODELS = [
    "openai/gpt-4o",
    "google/gemini-2.0-flash",
    "anthropic/claude-3.5-sonnet",
    "meta-llama/llama-3.3-70b-instruct",
]

# Default chairman
DEFAULT_CHAIRMAN_MODEL = "google/gemini-2.0-flash"


class LLMCouncil:
    """
    Multi-model consensus system that improves answer quality through
    collective intelligence of multiple LLMs.
    """
    
    def __init__(
        self,
        api_key: str = None,
        council_models: List[str] = None,
        chairman_model: str = None,
        timeout: float = 120.0
    ):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.council_models = council_models or DEFAULT_COUNCIL_MODELS
        self.chairman_model = chairman_model or DEFAULT_CHAIRMAN_MODEL
        self.timeout = timeout
    
    async def query_model(
        self,
        model: str,
        messages: List[Dict[str, str]],
        timeout: float = None
    ) -> Optional[Dict[str, Any]]:
        """Query a single model via OpenRouter API."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": model,
            "messages": messages,
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    OPENROUTER_API_URL,
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=timeout or self.timeout)
                ) as response:
                    if response.status != 200:
                        error = await response.text()
                        logger.error(f"Model {model} error: {error}")
                        return None
                    
                    data = await response.json()
                    message = data['choices'][0]['message']
                    
                    return {
                        'content': message.get('content'),
                        'reasoning_details': message.get('reasoning_details')
                    }
                    
        except Exception as e:
            logger.error(f"Error querying model {model}: {e}")
            return None
    
    async def query_models_parallel(
        self,
        models: List[str],
        messages: List[Dict[str, str]]
    ) -> Dict[str, Optional[Dict[str, Any]]]:
        """Query multiple models in parallel."""
        tasks = [self.query_model(model, messages) for model in models]
        responses = await asyncio.gather(*tasks)
        return {model: response for model, response in zip(models, responses)}
    
    async def stage1_collect_responses(
        self,
        user_query: str
    ) -> List[Dict[str, Any]]:
        """
        Stage 1: Collect individual responses from all council models.
        """
        messages = [{"role": "user", "content": user_query}]
        responses = await self.query_models_parallel(self.council_models, messages)
        
        stage1_results = []
        for model, response in responses.items():
            if response is not None:
                stage1_results.append({
                    "model": model,
                    "response": response.get('content', '')
                })
        
        return stage1_results
    
    async def stage2_collect_rankings(
        self,
        user_query: str,
        stage1_results: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
        """
        Stage 2: Each model ranks the anonymized responses.
        """
        # Create anonymized labels (A, B, C, ...)
        labels = [chr(65 + i) for i in range(len(stage1_results))]
        
        label_to_model = {
            f"Response {label}": result['model']
            for label, result in zip(labels, stage1_results)
        }
        
        # Build ranking prompt
        responses_text = "\n\n".join([
            f"Response {label}:\n{result['response']}"
            for label, result in zip(labels, stage1_results)
        ])
        
        ranking_prompt = f"""You are evaluating different responses to the following question:

Question: {user_query}

Here are the responses from different models (anonymized):

{responses_text}

Your task:
1. First, evaluate each response individually. For each response, explain what it does well and what it does poorly.
2. Then, at the very end of your response, provide a final ranking.

IMPORTANT: Your final ranking MUST be formatted EXACTLY as follows:
- Start with the line "FINAL RANKING:" (all caps, with colon)
- Then list the responses from best to worst as a numbered list
- Each line should be: number, period, space, then ONLY the response label (e.g., "1. Response A")
- Do not add any other text or explanations in the ranking section

Example format:
FINAL RANKING:
1. Response C
2. Response A
3. Response B

Now provide your evaluation and ranking:"""

        messages = [{"role": "user", "content": ranking_prompt}]
        responses = await self.query_models_parallel(self.council_models, messages)
        
        stage2_results = []
        for model, response in responses.items():
            if response is not None:
                full_text = response.get('content', '')
                parsed = self._parse_ranking(full_text)
                stage2_results.append({
                    "model": model,
                    "ranking": full_text,
                    "parsed_ranking": parsed
                })
        
        return stage2_results, label_to_model
    
    async def stage3_synthesize_final(
        self,
        user_query: str,
        stage1_results: List[Dict[str, Any]],
        stage2_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Stage 3: Chairman synthesizes final response.
        """
        stage1_text = "\n\n".join([
            f"Model: {result['model']}\nResponse: {result['response']}"
            for result in stage1_results
        ])
        
        stage2_text = "\n\n".join([
            f"Model: {result['model']}\nRanking: {result['ranking']}"
            for result in stage2_results
        ])
        
        chairman_prompt = f"""You are the Chairman of an LLM Council. Multiple AI models have provided responses to a user's question, and then ranked each other's responses.

Original Question: {user_query}

STAGE 1 - Individual Responses:
{stage1_text}

STAGE 2 - Peer Rankings:
{stage2_text}

Your task as Chairman is to synthesize all of this information into a single, comprehensive, accurate answer to the user's original question. Consider:
- The individual responses and their insights
- The peer rankings and what they reveal about response quality
- Any patterns of agreement or disagreement

Provide a clear, well-reasoned final answer that represents the council's collective wisdom:"""

        messages = [{"role": "user", "content": chairman_prompt}]
        response = await self.query_model(self.chairman_model, messages)
        
        if response is None:
            return {
                "model": self.chairman_model,
                "response": "Error: Unable to generate final synthesis."
            }
        
        return {
            "model": self.chairman_model,
            "response": response.get('content', '')
        }
    
    def _parse_ranking(self, ranking_text: str) -> List[str]:
        """Parse the FINAL RANKING section from the model's response."""
        if "FINAL RANKING:" in ranking_text:
            parts = ranking_text.split("FINAL RANKING:")
            if len(parts) >= 2:
                ranking_section = parts[1]
                numbered_matches = re.findall(r'\d+\.\s*Response [A-Z]', ranking_section)
                if numbered_matches:
                    return [re.search(r'Response [A-Z]', m).group() for m in numbered_matches]
                
                matches = re.findall(r'Response [A-Z]', ranking_section)
                return matches
        
        matches = re.findall(r'Response [A-Z]', ranking_text)
        return matches
    
    def _calculate_aggregate_rankings(
        self,
        stage2_results: List[Dict[str, Any]],
        label_to_model: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Calculate aggregate rankings across all models."""
        model_positions = defaultdict(list)
        
        for ranking in stage2_results:
            parsed_ranking = ranking.get('parsed_ranking', [])
            for position, label in enumerate(parsed_ranking, start=1):
                if label in label_to_model:
                    model_name = label_to_model[label]
                    model_positions[model_name].append(position)
        
        aggregate = []
        for model, positions in model_positions.items():
            if positions:
                avg_rank = sum(positions) / len(positions)
                aggregate.append({
                    "model": model,
                    "average_rank": round(avg_rank, 2),
                    "rankings_count": len(positions)
                })
        
        aggregate.sort(key=lambda x: x['average_rank'])
        return aggregate
    
    async def run_council(
        self,
        user_query: str,
        include_details: bool = True
    ) -> Dict[str, Any]:
        """
        Run the complete 3-stage council process.
        
        Args:
            user_query: The user's question
            include_details: Include stage details in response
            
        Returns:
            Dict with final response and optional stage details
        """
        # Stage 1
        stage1_results = await self.stage1_collect_responses(user_query)
        
        if not stage1_results:
            return {
                "success": False,
                "error": "All models failed to respond",
                "response": ""
            }
        
        # Stage 2
        stage2_results, label_to_model = await self.stage2_collect_rankings(
            user_query, stage1_results
        )
        
        aggregate_rankings = self._calculate_aggregate_rankings(
            stage2_results, label_to_model
        )
        
        # Stage 3
        stage3_result = await self.stage3_synthesize_final(
            user_query, stage1_results, stage2_results
        )
        
        result = {
            "success": True,
            "response": stage3_result.get("response", ""),
            "chairman_model": self.chairman_model,
        }
        
        if include_details:
            result.update({
                "stage1": stage1_results,
                "stage2": stage2_results,
                "aggregate_rankings": aggregate_rankings,
                "models_used": self.council_models,
            })
        
        return result
    
    def run_council_sync(self, user_query: str, include_details: bool = True) -> Dict[str, Any]:
        """Synchronous wrapper for run_council."""
        return asyncio.run(self.run_council(user_query, include_details))


# Flask routes for LLM Council
def create_council_routes(app):
    """Add LLM Council routes to Flask app."""
    from flask import request, jsonify
    import asyncio
    
    def run_async(coro):
        """Run async function from sync context."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()
    
    @app.route('/api/council/query', methods=['POST'])
    def council_query():
        """Run a query through the LLM Council."""
        data = request.json or {}
        query = data.get("query", "")
        
        if not query:
            return jsonify({"error": "Query required"}), 400
        
        api_key = data.get("api_key") or request.headers.get("X-OpenRouter-Key")
        models = data.get("models")
        chairman = data.get("chairman")
        include_details = data.get("include_details", False)
        
        council = LLMCouncil(
            api_key=api_key,
            council_models=models,
            chairman_model=chairman
        )
        
        try:
            result = run_async(council.run_council(query, include_details))
            return jsonify(result)
        except Exception as e:
            logger.error(f"Council error: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/council/models', methods=['GET'])
    def council_models():
        """Get default council models."""
        return jsonify({
            "council_models": DEFAULT_COUNCIL_MODELS,
            "chairman_model": DEFAULT_CHAIRMAN_MODEL
        })
    
    @app.route('/api/council/quick', methods=['POST'])
    def council_quick():
        """Quick council query - returns only final response."""
        data = request.json or {}
        query = data.get("query", "")
        
        if not query:
            return jsonify({"error": "Query required"}), 400
        
        council = LLMCouncil()
        
        try:
            result = run_async(council.run_council(query, include_details=False))
            return jsonify({
                "response": result.get("response", ""),
                "success": result.get("success", False)
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    return app
