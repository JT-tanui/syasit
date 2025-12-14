"""
Flask Application Factory - Main entry point for the modular backend

This creates a Flask app with all blueprints registered. Can be used
alongside the existing app.py during migration.
"""
import os
import sys
import logging
from flask import Flask
from flask_cors import CORS

# Ensure project root is on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.config import LLMConfig, TTSConfig

logger = logging.getLogger(__name__)


def create_app(config_override: dict = None) -> Flask:
    """
    Application factory for Flask.
    
    Args:
        config_override: Optional dict to override config values
        
    Returns:
        Configured Flask application
    """
    app = Flask(__name__, 
                static_folder="../web/static",
                template_folder="../web")
    
    # Configure app
    app.config.update({
        'SECRET_KEY': os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production'),
        'MAX_CONTENT_LENGTH': 50 * 1024 * 1024,  # 50MB max upload
        'UPLOAD_FOLDER': os.path.join(os.path.dirname(__file__), '..', 'web', 'static', 'uploads'),
    })
    
    if config_override:
        app.config.update(config_override)
    
    # Enable CORS (Strict Mode)
    allowed_origins = os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:3000,http://127.0.0.1:3000').split(',')
    CORS(app, resources={r"/api/*": {"origins": allowed_origins}}, supports_credentials=True)

    # Security Headers
    @app.after_request
    def add_security_headers(response):
        # Content Security Policy (Adjust 'self' and others as needed for external resources like fonts/images)
        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "  # Next.js often needs unsafe-eval in dev
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob: https:; "
            "font-src 'self' data:; "
            "connect-src 'self' ws: wss: http: https:;"
        )
        response.headers['Content-Security-Policy'] = csp
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        return response
    
    # Ensure upload folders exist
    upload_folders = [
        app.config['UPLOAD_FOLDER'],
        os.path.join(app.config['UPLOAD_FOLDER'], 'memos'),
        os.path.join(app.config['UPLOAD_FOLDER'], 'voices'),
        os.path.join(app.config['UPLOAD_FOLDER'], 'rag'),
    ]
    for folder in upload_folders:
        os.makedirs(folder, exist_ok=True)
    
    # Initialize database
    from backend.database import ConversationDB
    db = ConversationDB()
    app.db = db
    
    # Initialize pipeline
    from backend.core.pipeline import AssistantPipeline
    pipeline = AssistantPipeline()
    app.pipeline = pipeline
    
    # Initialize integrations
    from backend.integrations.manager import IntegrationManager
    from backend.integrations.dummy import DummyIntegration
    from backend.integrations.notion import NotionIntegration
    from backend.integrations.google_drive import GoogleDriveIntegration
    from backend.integrations.google_keep import GoogleKeepIntegration
    from backend.integrations.microsoft_graph import MicrosoftGraphIntegration
    from backend.integrations.trello import TrelloIntegration
    from backend.integrations.asana import AsanaIntegration
    
    integration_manager = IntegrationManager(db)
    integration_manager.register(DummyIntegration)
    integration_manager.register(NotionIntegration)
    integration_manager.register(GoogleDriveIntegration)
    integration_manager.register(GoogleKeepIntegration)
    integration_manager.register(MicrosoftGraphIntegration)
    integration_manager.register(TrelloIntegration)
    integration_manager.register(AsanaIntegration)
    app.integration_manager = integration_manager
    
    # Register blueprints
    _register_blueprints(app, db, pipeline, integration_manager)
    
    # Health check route
    @app.route('/health')
    def health():
        return {'status': 'healthy', 'version': '2.0.0'}
    
    logger.info("Flask app created with all blueprints registered")
    return app


def _register_blueprints(app: Flask, db, pipeline, integration_manager):
    """Register all route blueprints"""
    from backend.routes import (
        settings_bp,
        chat_bp, init_chat_routes,
        conversations_bp, init_conversations_routes,
        knowledge_bp, init_knowledge_routes,
        integrations_bp, init_integrations_routes,
    )
    
    # Helper functions for RAG context
    def get_rag_context(query, profile_id, limit=5, source_id=None):
        """Retrieve RAG context for a query with source citations"""
        try:
            results = db.search_rag_chunks(query, profile_id, source_id, limit)
            if not results:
                return {"context": "", "sources": []}
            
            # Format context with citations
            context_parts = []
            sources = []
            
            for i, r in enumerate(results, 1):
                content = r.get('content', '')
                source_name = r.get('source_name', 'Unknown')
                source_id = r.get('source_id', '')
                
                # Add numbered citation
                context_parts.append(f"[{i}] {content}")
                
                # Track unique sources
                if source_id and not any(s['id'] == source_id for s in sources):
                    sources.append({
                        'id': source_id,
                        'name': source_name,
                        'citation': i
                    })
            
            context = "\n\n".join(context_parts)
            return {"context": context, "sources": sources}
        except Exception as e:
            logger.error(f"RAG context error: {e}")
            return {"context": "", "sources": []}
    
    def get_web_search_context(query, limit=3):
        """Perform web search using DuckDuckGo"""
        try:
            from duckduckgo_search import DDGS
            
            logger.info(f"Performing web search for: {query}")
            results = DDGS().text(query, max_results=limit)
            
            if not results:
                logger.warning("No web search results found")
                return ""
            
            # Format results with title, URL, and snippet
            formatted_results = []
            for i, r in enumerate(results, 1):
                title = r.get('title', 'No title')
                body = r.get('body', r.get('description', 'No description'))
                url = r.get('href', r.get('link', ''))
                
                formatted_results.append(
                    f"[{i}] {title}\n{body}\nSource: {url}\n"
                )
            
            context = "\n".join(formatted_results)
            logger.info(f"Web search returned {len(results)} results")
            return context
            
        except ImportError:
            logger.error("duckduckgo-search not installed. Install with: pip install duckduckgo-search")
            return ""
        except Exception as e:
            logger.error(f"Web search error: {e}")
            return ""
    
    # Initialize routes with dependencies
    init_chat_routes(pipeline, db, get_rag_context, get_web_search_context)
    init_conversations_routes(db)
    init_knowledge_routes(db, os.path.join(app.config['UPLOAD_FOLDER'], 'rag'))
    init_integrations_routes(db, integration_manager)
    
    # Register blueprints
    app.register_blueprint(settings_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(conversations_bp)
    app.register_blueprint(knowledge_bp)
    app.register_blueprint(integrations_bp)
    
    # Register additional service routes
    _register_service_routes(app)
    
    logger.info("All blueprints and service routes registered successfully")


def _register_service_routes(app: Flask):
    """Register routes for additional services (LLM Council, Midscene, etc.)"""
    from backend.services import (
        create_council_routes,
        create_midscene_routes,
        create_document_processor_routes,
        create_livekit_routes,
    )
    
    # LLM Council - Multi-model consensus (karpathy/llm-council)
    create_council_routes(app)
    
    # Midscene - Visual AI automation (web-infra-dev/midscene)
    create_midscene_routes(app)
    
    # Document Processor - Multimodal RAG
    upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
    create_document_processor_routes(app, upload_folder)
    
    # LiveKit - Real-time video/voice
    create_livekit_routes(app)
    
    logger.info("Service routes registered: council, midscene, documents, livekit")


# Run standalone
if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    app = create_app()
    print("Starting Modular Backend on http://localhost:5001")
    app.run(debug=True, host='0.0.0.0', port=5001)
