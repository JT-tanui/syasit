"""
Backend Flask Application
Main entry point for the Assistant API backend
"""

import os
import sys
import logging
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Flask & Extensions
from flask import Flask, request, jsonify
from flask_cors import CORS

# Import backend components
from backend.database import ConversationDB

# Import routes
from backend.routes import (
    settings_bp,
    chat_bp, init_chat_routes,
    conversations_bp, init_conversations_routes,
    knowledge_bp, init_knowledge_routes,
    integrations_bp, init_integrations_routes,
    voice_bp, init_voice_routes
)
from backend.routes.tags import tags_bp

# Import services
from backend.services import LLMCouncil, TaskRouter, DocumentProcessor
from backend.integrations.manager import IntegrationManager
from backend.external_services import ExternalServicesManager

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# =====================================================================
# APPLICATION FACTORY
# =====================================================================

def create_app(config=None):
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Load environment
    from dotenv import load_dotenv
    load_dotenv()
    
    # Configure app
    app.config.update({
        'SECRET_KEY': os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production'),
        'MAX_CONTENT_LENGTH': 50 * 1024 * 1024,  # 50MB max upload
        'UPLOAD_FOLDER': os.path.join(os.path.dirname(__file__), 'uploads'),
        'JSON_SORT_KEYS': False,
    })
    
    # Apply custom config if provided
    if config:
        app.config.update(config)
    
    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Enable CORS
    allowed_origins = os.getenv(
        'CORS_ALLOWED_ORIGINS',
        'http://localhost:3000,http://127.0.0.1:3000,http://localhost:3002'
    ).split(',')
    CORS(app, resources={r"/api/*": {"origins": allowed_origins}}, supports_credentials=True)
    
    # =====================================================================
    # DATABASE INITIALIZATION
    # =====================================================================
    
    db_path = os.getenv('DATABASE_PATH', 'conversations.db')
    db = ConversationDB(db_path)
    logger.info(f"Database initialized at {db_path}")
    
    # Store db in app context
    app.db = db
    
    # =====================================================================
    # SERVICES INITIALIZATION
    # =====================================================================
    
    try:
        # Initialize LLM Council
        llm_council = LLMCouncil()
        app.llm_council = llm_council
        logger.info("LLM Council initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize LLM Council: {e}")
        app.llm_council = None
    
    try:
        # Initialize Task Router
        task_router = TaskRouter()
        app.task_router = task_router
        logger.info("Task Router initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize Task Router: {e}")
        app.task_router = None
    
    try:
        # Initialize Document Processor
        doc_processor = DocumentProcessor(db)
        app.doc_processor = doc_processor
        logger.info("Document Processor initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize Document Processor: {e}")
        app.doc_processor = None
    
    try:
        # Initialize Integration Manager
        integration_manager = IntegrationManager(db)
        # Register available integrations
        from backend.integrations.asana import AsanaIntegration
        from backend.integrations.trello import TrelloIntegration
        from backend.integrations.notion import NotionIntegration
        from backend.integrations.microsoft_graph import MicrosoftGraphIntegration
        from backend.integrations.google_drive import GoogleDriveIntegration
        from backend.integrations.google_keep import GoogleKeepIntegration
        
        integration_manager.register(AsanaIntegration)
        integration_manager.register(TrelloIntegration)
        integration_manager.register(NotionIntegration)
        integration_manager.register(MicrosoftGraphIntegration)
        integration_manager.register(GoogleDriveIntegration)
        integration_manager.register(GoogleKeepIntegration)
        
        app.integration_manager = integration_manager
        logger.info("Integration Manager initialized with 6 integrations")
    except Exception as e:
        logger.warning(f"Failed to initialize Integration Manager: {e}")
        app.integration_manager = None
    
    # =====================================================================
    # EXTERNAL SERVICES INITIALIZATION
    # =====================================================================
    
    logger.info("Initializing External Services Manager...")
    try:
        external_services = ExternalServicesManager()
        app.external_services = external_services
        
        # Log status of external services
        statuses = external_services.get_all_statuses()
        for name, status in statuses.items():
            if status['available']:
                logger.info(f"✓ {name} is available at {status['url']}")
            else:
                logger.info(f"✗ {name} is not available (enabled: {status['enabled']})")
        
        logger.info(f"External Services Manager initialized with {len(external_services.get_available_services())} available services")
    except Exception as e:
        logger.warning(f"Failed to initialize External Services Manager: {e}")
        app.external_services = None
    
    # =====================================================================
    # BLUEPRINT REGISTRATION
    # =====================================================================
    
    logger.info("Registering API blueprints...")
    
    # Register blueprints
    app.register_blueprint(settings_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(conversations_bp)
    app.register_blueprint(knowledge_bp)
    app.register_blueprint(integrations_bp)
    app.register_blueprint(voice_bp)
    app.register_blueprint(tags_bp, url_prefix='/api')
    
    # Initialize routes with dependencies
    try:
        init_conversations_routes(db=db)
        init_knowledge_routes(db=db, upload_folder=app.config['UPLOAD_FOLDER'])
        init_integrations_routes(db=db, integration_manager=app.integration_manager)
        # Chat routes - Initialize with basic functions, can be enhanced later
        init_chat_routes(pipeline=app, db=db, get_rag_context_func=None, get_web_search_func=None)
        init_voice_routes(tts_engine=app)
        logger.info("All route dependencies initialized")
    except Exception as e:
        logger.warning(f"Error initializing route dependencies: {e}")
    
    logger.info("All blueprint routes registered successfully")
    
    # =====================================================================
    # ERROR HANDLERS
    # =====================================================================
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found"}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({"error": "Internal server error"}), 500
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({"error": "Forbidden"}), 403
    
    # =====================================================================
    # HEALTH CHECK
    # =====================================================================
    
    @app.route('/health', methods=['GET'])
    def health():
        """Health check endpoint"""
        external_services_status = {}
        if app.external_services:
            external_services_status = app.external_services.get_all_statuses()
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'database': 'connected' if db else 'unavailable',
            'services': {
                'llm_council': 'running' if app.llm_council else 'unavailable',
                'task_router': 'running' if app.task_router else 'unavailable',
                'doc_processor': 'running' if app.doc_processor else 'unavailable',
                'integration_manager': 'running' if app.integration_manager else 'unavailable'
            },
            'external_services': external_services_status
        })
    
    # =====================================================================
    # FRONTEND COMPATIBILITY ROUTES
    # =====================================================================
    
    @app.route('/api/auth/me', methods=['GET'])
    def auth_me():
        """Get current user info - returns a default user for now"""
        return jsonify({
            'user': {
                'id': 'default-user',
                'email': 'user@example.com'
            }
        })
    
    @app.route('/api/auth/request-code', methods=['POST'])
    def auth_request_code():
        """Request auth code - returns a dev code"""
        data = request.json or {}
        email = data.get('email', 'user@example.com')
        return jsonify({
            'code': '123456',  # Dev code
            'email': email
        })
    
@app.route('/api/auth/verify-code', methods=['POST'])
@app.route('/api/auth/verify', methods=['POST'])  # Alias for existing frontend call
def auth_verify_code():
    """Verify auth code"""
    data = request.json or {}
    return jsonify({
        'authenticated': True,
            'user': {
                'id': 'default-user',
                'email': data.get('email', 'user@example.com')
            }
        })
    
    @app.route('/api/voices', methods=['GET'])
    def get_voices():
        """Get available voices for TTS providers"""
        from backend.providers.tts import TTSProviderRegistry
        
        provider_id = request.args.get('provider', 'supertonic')
        try:
            # Get provider from registry
            provider = TTSProviderRegistry.get(provider_id)
            if provider:
                # Use provider's actual voices
                voices = provider.get_available_voices()
                return jsonify({
                    'voices': voices,
                    'provider': provider_id
                })
            else:
                # Fallback to defaults
                return jsonify({
                    'voices': [
                        {'id': 'default', 'name': 'Default'},
                        {'id': 'male', 'name': 'Male'},
                        {'id': 'female', 'name': 'Female'},
                    ],
                    'provider': 'browser'
                })
        except Exception as e:
            logger.error(f"Failed to list voices: {e}")
            return jsonify({
                'error': str(e),
                'voices': []
            }), 500
    
    @app.route('/api/tts/providers', methods=['GET'])
    def get_tts_providers():
        """Get available TTS providers"""
        from backend.providers.tts import TTSProviderRegistry
        
        try:
            providers = []
            for provider_id in TTSProviderRegistry.list_providers():
                provider = TTSProviderRegistry.get(provider_id)
                if provider:
                    providers.append({
                        'id': provider.provider_id,
                        'name': provider.name,
                    })
            
            return jsonify({'providers': providers})
        except Exception as e:
            logger.error(f"Failed to list TTS providers: {e}")
            return jsonify({'error': str(e), 'providers': []}), 500
    
    @app.route('/api/tts', methods=['POST'])
    def text_to_speech():
        """Text-to-speech endpoint"""
        from backend.providers.tts import TTSProviderRegistry
        import base64
        import numpy as np
        import io
        import wave
        
        data = request.json or {}
        text = data.get('text', '')
        voice_id = data.get('voice', 'default')
        speed = float(data.get('speed', 1.0))
        provider_id = data.get('provider', 'supertonic')
        profile_id = request.headers.get('X-Profile-ID', 'default')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400
        
        try:
            # Get API key from database if needed
            api_key = None
            if db and provider_id != 'supertonic':
                api_key = db.get_api_key(profile_id, provider_id)
            
            # Get TTS provider
            provider = TTSProviderRegistry.get(provider_id, api_key=api_key)
            if not provider:
                return jsonify({'error': f'TTS provider {provider_id} not available'}), 400
            
            # Synthesize speech
            audio_data, sample_rate = provider.synthesize(
                text=text,
                voice_id=voice_id,
                speed=speed
            )
            
            # Convert numpy array to WAV bytes
            buffer = io.BytesIO()
            with wave.open(buffer, 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                # Convert float to int16
                audio_int16 = (audio_data * 32767).astype(np.int16)
                wav_file.writeframes(audio_int16.tobytes())
            
            buffer.seek(0)
            audio_base64 = base64.b64encode(buffer.read()).decode('utf-8')
            
            return jsonify({
                'audio': audio_base64,
                'format': 'audio/wav',
                'sample_rate': sample_rate
            })
            
        except Exception as e:
            logger.error(f"TTS error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/voice-profiles', methods=['GET', 'POST'])
    def voice_profiles():
        """Frontend compatibility endpoint for voice profiles"""
        if request.method == 'POST':
            # Create new voice profile
            data = request.json or {}
            return jsonify({
                'id': 'profile-' + str(datetime.utcnow().timestamp()),
                'name': data.get('name', 'New Profile'),
                'voice_id': data.get('voice_id', 'default'),
                'provider': data.get('provider', 'supertonic')
            }), 201
        else:
            # List voice profiles
            return jsonify({
                'profiles': [
                    {'id': 'default', 'name': 'Default', 'voice_id': 'default', 'provider': 'supertonic'}
                ]
            })
    
    @app.route('/', methods=['GET'])
    def index():
        """API root endpoint"""
        return jsonify({
            'name': 'Assistant API',
            'version': '1.0.0',
            'status': 'running',
            'endpoints': {
                'health': '/health',
                'settings': '/api/settings/*',
                'chat': '/api/chat/*',
                'conversations': '/api/conversations/*',
                'knowledge': '/api/knowledge/*',
                'integrations': '/api/integrations/*',
                'voice': '/api/voice/*',
                'external_services': '/api/external-services/*'
            }
        })
    
    @app.route('/api/external-services', methods=['GET'])
    def get_external_services():
        """Get status of all external services"""
        if not app.external_services:
            return jsonify({
                'error': 'External services manager not initialized'
            }), 503
        
        return jsonify({
            'services': app.external_services.get_all_statuses(),
            'available': app.external_services.get_available_services()
        })
    
    @app.route('/api/external-services/<service_name>/status', methods=['GET'])
    def get_service_status(service_name):
        """Get status of a specific external service"""
        if not app.external_services:
            return jsonify({
                'error': 'External services manager not initialized'
            }), 503
        
        service = app.external_services.get_service(service_name)
        if not service:
            return jsonify({
                'error': f'Service {service_name} not found'
            }), 404
        
        return jsonify(service.get_status())
    
    # =====================================================================
    # MODELS & CONFIGURATION ENDPOINTS
    # =====================================================================
    
    @app.route('/api/models', methods=['GET'])
    def get_models():
        """Get available models for a provider"""
        from backend.config import LLMConfig
        
        provider = request.args.get('provider', 'ollama').lower()
        
        if provider == 'ollama':
            try:
                import requests
                response = requests.get(f"{LLMConfig.OLLAMA_HOST}/api/tags", timeout=5)
                if response.ok:
                    data = response.json()
                    models = [
                        {
                            'id': model['name'],
                            'name': model['name'],
                            'context': model.get('details', {}).get('parameter_size', 'Unknown')
                        }
                        for model in data.get('models', [])
                    ]
                    return jsonify({'models': models, 'provider': 'ollama'})
            except Exception as e:
                logger.error(f"Failed to fetch Ollama models: {e}")
                # Return default Ollama models
                return jsonify({
                    'models': [
                        {'id': 'llama3.2', 'name': 'Llama 3.2', 'context': '8192'},
                        {'id': 'tinyllama', 'name': 'TinyLlama', 'context': '2048'},
                        {'id': 'mistral', 'name': 'Mistral', 'context': '32768'},
                        {'id': 'neural-chat', 'name': 'Neural Chat', 'context': '4096'},
                    ],
                    'provider': 'ollama'
                })
        
        elif provider == 'openrouter':
            # OpenRouter models
            return jsonify({
                'models': [
                    {'id': 'openai/gpt-4o', 'name': 'GPT-4 Omni'},
                    {'id': 'google/gemini-2.0-flash', 'name': 'Gemini 2.0 Flash'},
                    {'id': 'anthropic/claude-3.5-sonnet', 'name': 'Claude 3.5 Sonnet'},
                    {'id': 'meta-llama/llama-3.3-70b-instruct', 'name': 'Llama 3.3 70B'},
                    {'id': 'qwen/qwen-2.5-72b-instruct', 'name': 'Qwen 2.5 72B'},
                ],
                'provider': 'openrouter'
            })
        
        else:
            # Default response
            return jsonify({
                'models': [],
                'provider': provider,
                'error': f'Unknown provider: {provider}'
            }), 400
    
    @app.route('/api/conversation-styles', methods=['GET'])
    def get_conversation_styles():
        """Get available conversation styles"""
        return jsonify({
            'styles': {
                'default': {
                    'name': 'Default',
                    'description': 'Standard conversational style',
                    'tone': 'friendly',
                    'systemPrompt': 'You are a helpful assistant.'
                },
                'professional': {
                    'name': 'Professional',
                    'description': 'Formal and business-oriented',
                    'tone': 'formal',
                    'systemPrompt': 'You are a professional assistant providing expert guidance.'
                },
                'creative': {
                    'name': 'Creative',
                    'description': 'Imaginative and exploratory',
                    'tone': 'creative',
                    'systemPrompt': 'You are a creative assistant that explores ideas imaginatively.'
                },
                'technical': {
                    'name': 'Technical',
                    'description': 'Detailed and technical',
                    'tone': 'technical',
                    'systemPrompt': 'You are a technical expert providing detailed explanations.'
                },
                'casual': {
                    'name': 'Casual',
                    'description': 'Relaxed and informal',
                    'tone': 'casual',
                    'systemPrompt': 'You are a friendly assistant with a casual tone.'
                }
            }
        })

    # =====================================================================
    # PROFILES ENDPOINTS
    # =====================================================================
    
    @app.route('/api/profiles', methods=['GET'])
    def list_profiles():
        """List all profiles for current user"""
        try:
            profiles = db.get_profiles() if db else []
            return jsonify({'profiles': profiles})
        except Exception as e:
            logger.error(f"Error listing profiles: {e}")
            return jsonify({'profiles': []}), 200
    
    @app.route('/api/profiles', methods=['POST'])
    def create_profile():
        """Create a new profile"""
        try:
            data = request.json or {}
            name = data.get('name', 'New Profile')
            avatar = data.get('avatar', '')
            
            if db:
                profile_id = db.create_profile(name=name, avatar_path=avatar)
                return jsonify({
                    'id': profile_id,
                    'name': name,
                    'avatar': avatar
                }), 201
            else:
                return jsonify({'error': 'Database not initialized'}), 500
        except Exception as e:
            logger.error(f"Error creating profile: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/profiles/<profile_id>', methods=['GET'])
    def get_profile(profile_id):
        """Get a specific profile"""
        try:
            if db:
                profile = db.get_profile(profile_id)
                if profile:
                    return jsonify(profile)
            return jsonify({'error': 'Profile not found'}), 404
        except Exception as e:
            logger.error(f"Error getting profile: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/profiles/<profile_id>', methods=['DELETE'])
    def delete_profile(profile_id):
        """Delete a profile"""
        try:
            if db and db.delete_profile(profile_id):
                return jsonify({'success': True})
            return jsonify({'error': 'Profile not found'}), 404
        except Exception as e:
            logger.error(f"Error deleting profile: {e}")
            return jsonify({'error': str(e)}), 500
    
    # =====================================================================
    # FOLDERS ENDPOINTS
    # =====================================================================
    
    @app.route('/api/folders', methods=['GET'])
    def list_folders():
        """List all folders for current profile"""
        try:
            profile_id = request.headers.get('X-Profile-ID', 'default')
            folders = db.get_folders(profile_id) if db else []
            return jsonify({'folders': folders})
        except Exception as e:
            logger.error(f"Error listing folders: {e}")
            return jsonify({'folders': []}), 200
    
    @app.route('/api/folders', methods=['POST'])
    def create_folder():
        """Create a new folder"""
        try:
            profile_id = request.headers.get('X-Profile-ID', 'default')
            data = request.json or {}
            name = data.get('name', 'New Folder')
            color = data.get('color', '#64748b')
            icon = data.get('icon', '📁')
            
            if db:
                folder = db.create_folder(profile_id=profile_id, name=name, color=color, icon=icon)
                return jsonify(folder), 201
            else:
                return jsonify({'error': 'Database not initialized'}), 500
        except Exception as e:
            logger.error(f"Error creating folder: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/folders/<folder_id>', methods=['DELETE'])
    def delete_folder(folder_id):
        """Delete a folder"""
        try:
            profile_id = request.headers.get('X-Profile-ID', 'default')
            if db and db.delete_folder(folder_id, profile_id):
                return jsonify({'success': True})
            return jsonify({'error': 'Folder not found'}), 404
        except Exception as e:
            logger.error(f"Error deleting folder: {e}")
            return jsonify({'error': str(e)}), 500
    
    # =====================================================================
    # INTEGRATION ENDPOINTS
    # =====================================================================
    
    @app.route('/api/integrations/google_drive/folders', methods=['GET'])
    def list_google_drive_folders():
        """List Google Drive folders (requires OAuth)"""
        try:
            profile_id = request.headers.get('X-Profile-ID', 'default')
            # Placeholder - returns empty list
            # In production, would use Google Drive API
            return jsonify({'folders': []})
        except Exception as e:
            logger.error(f"Error listing Google Drive folders: {e}")
            return jsonify({'folders': []}), 200

    @app.route('/debug/routes', methods=['GET'])
    def debug_routes():
        """Debug endpoint to list all registered routes"""
        routes = []
        for rule in app.url_map.iter_rules():
            routes.append({
                'endpoint': rule.endpoint,
                'methods': sorted(rule.methods - {'HEAD', 'OPTIONS'}),
                'path': rule.rule
            })
        return jsonify(sorted(routes, key=lambda x: x['path']))
    
    return app

# =====================================================================
# APPLICATION STARTUP
# =====================================================================

if __name__ == '__main__':
    app = create_app()
    
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', '0') == '1'
    
    logger.info(f"Starting Flask backend on port {port} (debug={debug})")
    app.run(host='0.0.0.0', port=port, debug=debug, use_reloader=debug)
