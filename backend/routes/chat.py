"""
Chat Routes Blueprint - Extracted from main app.py
Handles /api/chat and /api/chat/stream endpoints
"""
from flask import Blueprint, request, jsonify, Response
import logging
import json

logger = logging.getLogger(__name__)

chat_bp = Blueprint('chat', __name__, url_prefix='/api')

# These will be set during blueprint registration
_pipeline = None
_db = None
_get_rag_context = None
_get_web_search_context = None


def init_chat_routes(pipeline, db, get_rag_context_func, get_web_search_func):
    """Initialize chat routes with required dependencies"""
    global _pipeline, _db, _get_rag_context, _get_web_search_context
    _pipeline = pipeline
    _db = db
    _get_rag_context = get_rag_context_func
    _get_web_search_context = get_web_search_func


def get_profile_id():
    """Get profile ID from request headers"""
    return request.headers.get('X-Profile-ID', 'default')


@chat_bp.route('/chat', methods=['POST'])
def chat():
    """Non-streaming chat endpoint"""
    if not _pipeline:
        return jsonify({"error": "Chat pipeline not initialized"}), 500
    
    data = request.json or {}
    user_input = data.get("text")
    model_preference = data.get("model", "chat")
    voice_style = data.get("voice")
    voice_speed = data.get("speed", 1.0)
    enable_tts = data.get("tts", True)
    provider = data.get("provider", "ollama")
    api_key = data.get("api_key")
    system_prompt = data.get("system_prompt")
    conversation_history = data.get("conversation_history", [])
    temperature = float(data.get("temperature", 0.7))
    use_web_search = data.get("use_web_search", False)
    use_rag = data.get("use_rag", False)
    rag_source_id = data.get("rag_source_id")
    profile_id = get_profile_id()
    
    if not user_input:
        return jsonify({"error": "No input provided"}), 400
    
    # Build context
    context_parts = []
    rag_sources = []
    
    if use_rag and _get_rag_context:
        rag_data = _get_rag_context(user_input, profile_id, limit=5, source_id=rag_source_id)
        if rag_data.get('context'):
            context_parts.append(f"Relevant knowledge:\n{rag_data['context']}")
            rag_sources = rag_data.get('sources', [])
    
    if use_web_search and _get_web_search_context:
        web_context = _get_web_search_context(user_input, limit=3)
        if web_context:
            context_parts.append(f"Web search results:\n{web_context}")
    
    # Inject context into system prompt
    if context_parts:
        context_block = "\n\n".join(context_parts)
        if system_prompt:
            system_prompt = f"{system_prompt}\n\n{context_block}"
        else:
            system_prompt = f"Use this context to answer:\n\n{context_block}"
    
    try:
        response = _pipeline.process(
            text_input=user_input,
            model_preference=model_preference,
            voice_style=voice_style,
            voice_speed=voice_speed,
            enable_tts=enable_tts,
            provider=provider,
            api_key=api_key,
            system_prompt=system_prompt,
            conversation_history=conversation_history,
            temperature=temperature
        )
        return jsonify(response)
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({"error": str(e)}), 500


@chat_bp.route('/chat/stream', methods=['POST'])
def chat_stream():
    """Streaming chat endpoint with cross-context support"""
    from backend.providers.llm import LLMProviderRegistry
    from flask import current_app
    
    data = request.json or {}
    user_input = data.get("text")
    # Accept both camelCase and snake_case from various clients
    conversation_id = data.get("conversationId") or data.get("conversation_id")
    provider_id = data.get("provider", "ollama")
    model = data.get("model")
    system_prompt = data.get("system_prompt", "")
    temperature = float(data.get("temperature", 0.7))
    conversation_history = data.get("conversation_history", [])
    use_cross_context = data.get("use_cross_context", True)
    cross_context_limit = int(data.get("cross_context_limit", 10))  # NEW: Configurable limit
    use_rag = data.get("use_rag", False)
    rag_source_id = data.get("rag_source_id")
    profile_id = get_profile_id()
    
    if not user_input:
        return jsonify({"error": "No input provided"}), 400
    
    # Get API key and database BEFORE generator
    db = current_app.db if hasattr(current_app, 'db') else _db
    api_key = data.get("api_key")
    if not api_key and db:
        api_key = db.get_api_key(profile_id, provider_id)
    
    def generate():
        try:
            full_text = ""
            rag_sources = []
            
            # Build context with conversation history and cross-context
            context_parts = []
            
            # Add RAG context if enabled
            if use_rag and _get_rag_context:
                rag_data = _get_rag_context(user_input, profile_id, limit=5, source_id=rag_source_id)
                if rag_data.get('context'):
                    context_parts.append("# Relevant knowledge from documents:")
                    context_parts.append(rag_data['context'])
                    rag_sources = rag_data.get('sources', [])
            
            # Add current conversation history
            if conversation_history:
                context_parts.append("# Current conversation:")
                for msg in conversation_history[-10:]:  # Last 10 messages
                    role = "User" if msg.get('role') == 'user' else "Assistant"
                    context_parts.append(f"{role}: {msg.get('content', '')}")
            
            # Add cross-conversation context if enabled
            if use_cross_context and conversation_id and db:
                try:
                    cross_messages = db.get_all_context_messages(
                        exclude_id=conversation_id,
                        limit=cross_context_limit,  # Use configurable limit
                        profile_id=profile_id
                    )
                    if cross_messages:
                        context_parts.insert(0, "# Long-term personality & context from previous conversations:")
                        for msg in cross_messages[:cross_context_limit]:  # Use configured limit
                            role = "User" if msg.get('role') == 'user' else "Assistant"
                            context_parts.insert(1, f"{role}: {msg.get('content', '')[:200]}...")  # Truncate long messages
                except Exception as e:
                    logger.error(f"Error loading cross-context: {e}")
            
            # Add current user input
            context_parts.append(f"\nUser: {user_input}")
            
            # Build final prompt
            if context_parts:
                full_prompt = "\n".join(context_parts)
            else:
                full_prompt = user_input
            
            # Log context info
            logger.info(f"[STREAM] Context length: {len(full_prompt)} chars, cross-context: {use_cross_context}, limit: {cross_context_limit}")
            
            # Get LLM provider
            provider = LLMProviderRegistry.get(provider_id, api_key=api_key)
            if not provider:
                yield f"data: {json.dumps({'type': 'error', 'error': f'Provider {provider_id} not available'})}\n\n"
                return

            # Fallback model for providers that require one
            if not model:
                if provider_id == "openrouter":
                    model = "openai/gpt-4o"
                elif provider_id == "ollama":
                    model = "llama3.2"

            # Stream response from LLM
            for chunk in provider.stream_generate(
                prompt=full_prompt,
                system=system_prompt,
                model=model,
                temperature=temperature
            ):
                full_text += chunk
                logger.info(f"[STREAM] Chunk received: '{chunk[:50]}...', full_text now: {len(full_text)} chars")
                yield f"data: {json.dumps({'type': 'content', 'content': chunk})}\n\n"
            
            logger.info(f"[STREAM] Stream complete, sending done with full_text: {len(full_text)} chars, sources: {len(rag_sources)}")
            logger.info(f"[STREAM] full_text preview: {full_text[:200]}...")
            
            # Include RAG sources in done event for citation display
            done_payload = {
                'type': 'done',
                'full_text': full_text,
                'sources': rag_sources
            }
            yield f"data: {json.dumps(done_payload)}\n\n"
            
        except ConnectionError as e:
            logger.error(f"LLM connection error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
    
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
        }
    )
