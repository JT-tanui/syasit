"""
Settings Routes - API endpoints for feature toggles and provider settings
"""
from flask import Blueprint, request, jsonify, current_app
import logging
import sqlite3

logger = logging.getLogger(__name__)

settings_bp = Blueprint('settings', __name__, url_prefix='/api/settings')


# In-memory storage for now (should be moved to database)
_feature_settings = {}
_provider_settings = {}


def get_profile_id():
    """Get profile ID from request headers"""
    return request.headers.get('X-Profile-ID', 'default')


def get_db():
    """Get database instance from current app"""
    return current_app.db if hasattr(current_app, 'db') else None


@settings_bp.route('/features', methods=['GET'])
def get_features():
    """Get feature toggle settings"""
    profile_id = get_profile_id()
    settings = _feature_settings.get(profile_id, {
        'llmCouncil': False,
        'crossContext': True,
        'webSearch': False,
        'ragEnabled': False,
        'ttsEnabled': True,
        'voiceInput': True,
        'forceQuickReply': False,
        'forceDeepThink': False,
        'integrations': {},
    })
    return jsonify(settings)


@settings_bp.route('/features', methods=['PATCH'])
def update_features():
    """Update feature toggle settings"""
    profile_id = get_profile_id()
    data = request.get_json() or {}
    
    current = _feature_settings.get(profile_id, {})
    current.update(data)
    _feature_settings[profile_id] = current
    
    logger.info(f"Updated feature settings for {profile_id}: {current}")
    return jsonify(current)


@settings_bp.route('/llm-provider', methods=['GET'])
def get_llm_provider():
    """Get LLM provider settings"""
    profile_id = get_profile_id()
    settings = _provider_settings.get(f"{profile_id}:llm", {
        'provider': 'ollama',
        'model': '',
    })
    return jsonify(settings)


@settings_bp.route('/llm-provider', methods=['PATCH'])
def update_llm_provider():
    """Update LLM provider settings"""
    profile_id = get_profile_id()
    data = request.get_json() or {}
    
    _provider_settings[f"{profile_id}:llm"] = data
    logger.info(f"Updated LLM provider for {profile_id}: {data}")
    return jsonify(data)


@settings_bp.route('/tts-provider', methods=['GET'])
def get_tts_provider():
    """Get TTS provider settings"""
    profile_id = get_profile_id()
    settings = _provider_settings.get(f"{profile_id}:tts", {
        'provider': 'supertonic',
        'voice': '',
    })
    return jsonify(settings)


@settings_bp.route('/tts-provider', methods=['PATCH'])
def update_tts_provider():
    """Update TTS provider settings"""
    profile_id = get_profile_id()
    data = request.get_json() or {}
    
    _provider_settings[f"{profile_id}:tts"] = data
    logger.info(f"Updated TTS provider for {profile_id}: {data}")
    return jsonify(data)


@settings_bp.route('/models', methods=['GET'])
def get_models():
    """Get available models for a provider"""
    provider = request.args.get('provider', 'ollama').lower()
    
    if provider == 'openrouter':
        return get_openrouter_models()
    elif provider == 'openai':
        return get_openai_models()
    elif provider == 'anthropic':
        return get_anthropic_models()
    elif provider == 'gemini':
        return get_gemini_models()
    elif provider == 'ollama':
        return get_ollama_models()
    else:
        return jsonify({'models': [], 'message': f'Provider {provider} not supported'}), 400


@settings_bp.route('/models/ollama', methods=['GET'])
def get_ollama_models():
    """Fetch available models from local Ollama instance"""
    import requests
    import os
    
    ollama_url = request.headers.get('X-Ollama-URL') or os.getenv('OLLAMA_URL', 'http://localhost:11434')
    
    try:
        response = requests.get(
            f'{ollama_url}/api/tags',
            timeout=5
        )
        
        if response.status_code != 200:
            return jsonify({'models': [], 'error': f'Ollama not responding: {response.status_code}'}), 400
        
        data = response.json()
        models = data.get('models', [])
        
        formatted = [{
            'id': m['name'],
            'name': m['name'],
            'size': m.get('size'),
            'modified_at': m.get('modified_at')
        } for m in models]
        
        return jsonify({'models': formatted})
    except Exception as e:
        logger.warning(f"Failed to fetch Ollama models: {e}")
        return jsonify({'models': [], 'error': 'Ollama not available'}), 400


@settings_bp.route('/models/anthropic', methods=['GET'])
def get_anthropic_models():
    """Fetch available models from Anthropic API"""
    import requests
    import os
    
    api_key = request.headers.get('X-API-Key') or os.getenv('ANTHROPIC_API_KEY')
    
    db = get_db()
    if not api_key and db:
        profile_id = get_profile_id()
        api_key = db.get_api_key(profile_id, 'anthropic')
    
    if not api_key:
        return jsonify({'models': [], 'error': 'Anthropic API key not configured'}), 400
    
    try:
        response = requests.get(
            'https://api.anthropic.com/v1/models',
            headers={'x-api-key': api_key},
            timeout=15
        )
        
        if response.status_code != 200:
            return jsonify({'models': [], 'error': f'Anthropic API error: {response.status_code}'}), response.status_code
        
        data = response.json()
        models = data.get('data', [])
        
        formatted = [{
            'id': m['id'],
            'name': m['id'],
            'created_at': m.get('created_at'),
            'input_tokens': m.get('input_tokens'),
            'output_tokens': m.get('output_tokens')
        } for m in models]
        
        return jsonify({'models': formatted})
    except Exception as e:
        logger.error(f"Failed to fetch Anthropic models: {e}")
        return jsonify({'models': [], 'error': str(e)}), 500


@settings_bp.route('/models/gemini', methods=['GET'])
def get_gemini_models():
    """Fetch available models from Google Gemini API"""
    import requests
    import os
    
    api_key = request.headers.get('X-API-Key') or os.getenv('GOOGLE_API_KEY')
    
    db = get_db()
    if not api_key and db:
        profile_id = get_profile_id()
        api_key = db.get_api_key(profile_id, 'gemini')
    
    if not api_key:
        return jsonify({'models': [], 'error': 'Google API key not configured'}), 400
    
    try:
        response = requests.get(
            f'https://generativelanguage.googleapis.com/v1beta/models?key={api_key}',
            timeout=15
        )
        
        if response.status_code != 200:
            return jsonify({'models': [], 'error': f'Google API error: {response.status_code}'}), response.status_code
        
        data = response.json()
        models = data.get('models', [])
        
        # Filter to only generative models that support generateContent
        chat_models = [m for m in models if 'generateContent' in m.get('supportedGenerationMethods', [])]
        
        formatted = [{
            'id': m['name'].replace('models/', ''),
            'name': m.get('displayName', m['name']),
            'description': m.get('description', ''),
            'version': m.get('version', ''),
        } for m in chat_models]
        
        return jsonify({'models': formatted})
    except Exception as e:
        logger.error(f"Failed to fetch Gemini models: {e}")
        return jsonify({'models': [], 'error': str(e)}), 500


@settings_bp.route('/models/openrouter', methods=['GET'])
def get_openrouter_models():
    """Fetch available models from OpenRouter API"""
    import requests
    import os
    
    # Try to get API key from request or environment
    api_key = request.headers.get('X-API-Key') or os.getenv('OPENROUTER_API_KEY')
    
    # Also check database for saved key
    db = get_db()
    if not api_key and db:
        profile_id = get_profile_id()
        api_key = db.get_api_key(profile_id, 'openrouter')
    
    if not api_key:
        return jsonify({'error': 'OpenRouter API key not configured'}), 400
    
    try:
        response = requests.get(
            'https://openrouter.ai/api/v1/models',
            headers={
                'Authorization': f'Bearer {api_key}',
                'HTTP-Referer': 'http://localhost:3000',
                'X-Title': 'Tanui AI Assistant'
            },
            timeout=15
        )
        
        if response.status_code != 200:
            return jsonify({'error': f'OpenRouter API error: {response.status_code}'}), response.status_code
        
        data = response.json()
        models = data.get('data', [])
        
        # Format models for frontend
        formatted = [{
            'id': m['id'],
            'name': m.get('name', m['id']),
            'description': m.get('description', ''),
            'context_length': m.get('context_length', 4096),
            'pricing': m.get('pricing', {})
        } for m in models]
        
        return jsonify({'models': formatted})
    except Exception as e:
        logger.error(f"Failed to fetch OpenRouter models: {e}")
        return jsonify({'error': str(e)}), 500


@settings_bp.route('/models/openai', methods=['GET'])
def get_openai_models():
    """Fetch available models from OpenAI API"""
    import requests
    import os
    
    api_key = request.headers.get('X-API-Key') or os.getenv('OPENAI_API_KEY')
    
    db = get_db()
    if not api_key and db:
        profile_id = get_profile_id()
        api_key = db.get_api_key(profile_id, 'openai')
    
    if not api_key:
        return jsonify({'error': 'OpenAI API key not configured'}), 400
    
    try:
        response = requests.get(
            'https://api.openai.com/v1/models',
            headers={'Authorization': f'Bearer {api_key}'},
            timeout=15
        )
        
        if response.status_code != 200:
            return jsonify({'error': f'OpenAI API error: {response.status_code}'}), response.status_code
        
        data = response.json()
        models = data.get('data', [])
        
        # Filter to only chat models
        chat_models = [m for m in models if 'gpt' in m['id'].lower() or 'o1' in m['id'].lower()]
        
        formatted = [{
            'id': m['id'],
            'name': m['id'],
            'created': m.get('created'),
            'owned_by': m.get('owned_by')
        } for m in chat_models]
        
        return jsonify({'models': formatted})
    except Exception as e:
        logger.error(f"Failed to fetch OpenAI models: {e}")
        return jsonify({'error': str(e)}), 500


@settings_bp.route('/api-key/<provider_id>/status', methods=['GET'])
def get_api_key_status(provider_id: str):
    """Check if an API key is set for a provider"""
    profile_id = get_profile_id()
    db = get_db()
    if db:
        has_key = db.has_api_key(profile_id, provider_id)
    else:
        has_key = False
    return jsonify({'hasKey': has_key})


@settings_bp.route('/api-key/<provider_id>', methods=['POST'])
def set_api_key(provider_id: str):
    """Set an API key for a provider"""
    profile_id = get_profile_id()
    data = request.get_json() or {}
    api_key = data.get('apiKey', '')
    
    if not api_key:
        return jsonify({'error': 'No API key provided'}), 400
    
    db = get_db()
    if db:
        success = db.save_api_key(profile_id, provider_id, api_key)
        if success:
            logger.info(f"Saved API key for {provider_id} (profile: {profile_id})")
            return jsonify({'success': True})
        else:
            return jsonify({'error': 'Failed to save API key'}), 500
    else:
        return jsonify({'error': 'Database not available'}), 500


@settings_bp.route('/api-key/<provider_id>', methods=['DELETE'])
def delete_api_key(provider_id: str):
    """Delete an API key for a provider"""
    profile_id = get_profile_id()
    
    db = get_db()
    if db:
        success = db.delete_api_key(profile_id, provider_id)
        if success:
            logger.info(f"Deleted API key for {provider_id} (profile: {profile_id})")
        return jsonify({'success': success})
    else:
        return jsonify({'error': 'Database not available'}), 500


@settings_bp.route('/services', methods=['GET'])
def get_services_status():
    """Get availability status of all integrated services"""
    from backend.config import get_service_status, CouncilConfig, MidsceneConfig, LiveKitConfig
    
    status = get_service_status()
    
    # Add additional details
    return jsonify({
        'services': status,
        'details': {
            'council': {
                'available': status['council'],
                'models': CouncilConfig.COUNCIL_MODELS if status['council'] else [],
                'chairman': CouncilConfig.CHAIRMAN_MODEL if status['council'] else None,
            },
            'midscene': {
                'available': status['midscene'],
                'model': MidsceneConfig.MODEL_NAME,
                'headless': MidsceneConfig.HEADLESS,
            },
            'livekit': {
                'available': status['livekit'],
                'url': LiveKitConfig.URL if status['livekit'] else None,
            },
        }
    })


# Service config storage (UI overrides for env vars)
_service_config = {}


@settings_bp.route('/service-config', methods=['GET'])
def get_service_config():
    """Get saved service configuration (UI overrides)"""
    profile_id = get_profile_id()
    config = _service_config.get(profile_id, {})
    return jsonify({'config': config})


@settings_bp.route('/service-config', methods=['POST'])
def save_service_config():
    """Save service configuration from UI. These override .env values."""
    import os
    profile_id = get_profile_id()
    data = request.get_json() or {}
    config = data.get('config', {})
    
    # Store in memory
    _service_config[profile_id] = config
    
    # Apply to environment (runtime override)
    for key, value in config.items():
        if value:  # Only set non-empty values
            os.environ[key] = str(value)
            logger.info(f"Applied config override: {key}")
    
    logger.info(f"Saved service config for {profile_id}: {list(config.keys())}")
    return jsonify({'success': True, 'applied': list(config.keys())})


@settings_bp.route('/service-config/apply', methods=['POST'])
def apply_service_config():
    """Apply saved config to current runtime"""
    import os
    profile_id = get_profile_id()
    config = _service_config.get(profile_id, {})
    
    applied = []
    for key, value in config.items():
        if value:
            os.environ[key] = str(value)
            applied.append(key)
    
    return jsonify({'success': True, 'applied': applied})


@settings_bp.route('/context/stats', methods=['GET'])
def get_context_stats():
    """Get context memory statistics"""
    profile_id = get_profile_id()
    db = get_db()
    
    if not db:
        return jsonify({'error': 'Database not available'}), 500
    
    try:
        # Count conversations with use_as_context=1
        conn = db._connect()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) as conversation_count,
                   COUNT(DISTINCT m.id) as message_count
            FROM conversations c
            LEFT JOIN messages m ON c.id = m.conversation_id
            WHERE c.use_as_context = 1 AND c.profile_id = ?
        """, (profile_id,))
        
        result = cursor.fetchone()
        conn.close()
        return jsonify({
            'conversation_count': result['conversation_count'],
            'message_count': result['message_count']
        })
    except Exception as e:
        logger.error(f"Error getting context stats: {e}")
        return jsonify({'error': str(e)}), 500


@settings_bp.route('/context/reset', methods=['POST'])
def reset_context_memory():
    """Reset personality learning by setting use_as_context=0 on all conversations"""
    profile_id = get_profile_id()
    db = get_db()
    
    if not db:
        return jsonify({'error': 'Database not available'}), 500
    
    try:
        conn = db._connect()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE conversations
            SET use_as_context = 0
            WHERE profile_id = ?
        """, (profile_id,))
        conn.commit()
        conn.close()
        
        db.conn.commit()
        affected = cursor.rowcount
        
        logger.info(f"Reset context memory for {profile_id}: {affected} conversations")
        return jsonify({
            'success': True,
            'reset_count': affected,
            'message': f'Reset {affected} conversations from context memory'
        })
    except Exception as e:
        logger.error(f"Error resetting context: {e}")
        return jsonify({'error': str(e)}), 500
