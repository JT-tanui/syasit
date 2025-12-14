"""
Knowledge/RAG Routes Blueprint - Extracted from main app.py
Handles document sources, embeddings, and retrieval
"""
from flask import Blueprint, request, jsonify
import os
import logging
import hashlib
import uuid
from typing import Optional, List, Dict, Any
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)

knowledge_bp = Blueprint('knowledge', __name__, url_prefix='/api/rag')

# These will be set during blueprint registration
_db = None
_upload_folder = None
_allowed_extensions = {'txt', 'md', 'pdf', 'docx', 'markdown'}


def init_knowledge_routes(db, upload_folder: str):
    """Initialize knowledge routes with dependencies"""
    global _db, _upload_folder
    _db = db
    _upload_folder = upload_folder


def get_profile_id() -> str:
    """Get profile ID from request headers"""
    return request.headers.get('X-Profile-ID', 'default')


def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in _allowed_extensions


@knowledge_bp.route('/sources', methods=['GET'])
def get_sources():
    """Get all knowledge sources for a profile"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    try:
        sources = _db.list_rag_sources(profile_id=profile_id)
        return jsonify({"sources": sources})
    except Exception as e:
        logger.error(f"Error getting sources: {e}")
        return jsonify({"error": str(e)}), 500


@knowledge_bp.route('/sources', methods=['POST'])
def create_source():
    """Upload a new knowledge source"""
    if not _db or not _upload_folder:
        return jsonify({"error": "Service not initialized"}), 500
    
    profile_id = get_profile_id()
    
    # Handle file upload
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if not allowed_file(file.filename):
        return jsonify({"error": f"File type not allowed. Supported: {', '.join(_allowed_extensions)}"}), 400
    
    try:
        # Save file
        filename = secure_filename(file.filename)
        source_id = str(uuid.uuid4())
        file_path = os.path.join(_upload_folder, f"{source_id}_{filename}")
        file.save(file_path)
        
        # Get custom name from form data
        name = request.form.get('name', filename)
        
        # Create source record
        source = _db.create_rag_source(
            profile_id=profile_id,
            source_id=source_id,
            name=name,
            file_path=file_path,
            file_type=filename.rsplit('.', 1)[1].lower()
        )
        
        # TODO: Process document and create embeddings asynchronously
        
        return jsonify(source), 201
        
    except Exception as e:
        logger.error(f"Error creating source: {e}")
        return jsonify({"error": str(e)}), 500


@knowledge_bp.route('/sources/<source_id>', methods=['GET'])
def get_source(source_id: str):
    """Get a single source with metadata"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    try:
        source = _db.get_rag_source(source_id, profile_id=profile_id)
        if not source:
            return jsonify({"error": "Source not found"}), 404
        return jsonify(source)
    except Exception as e:
        logger.error(f"Error getting source: {e}")
        return jsonify({"error": str(e)}), 500


@knowledge_bp.route('/sources/<source_id>', methods=['DELETE'])
def delete_source(source_id: str):
    """Delete a knowledge source"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    try:
        # Get source to verify ownership and find file path
        source = _db.get_rag_source(source_id, profile_id=profile_id)
        if not source:
            return jsonify({"error": "Source not found"}), 404
        
        # Delete file if it exists
        if source.get('file_path') and os.path.exists(source['file_path']):
            os.remove(source['file_path'])
        
        success = _db.delete_rag_source(source_id, profile_id=profile_id)
        if not success:
            return jsonify({"error": "Source not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        logger.error(f"Error deleting source: {e}")
        return jsonify({"error": str(e)}), 500


@knowledge_bp.route('/search', methods=['POST'])
def search_knowledge():
    """Search across knowledge sources"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    query = data.get("query", "")
    source_id = data.get("source_id")
    limit = data.get("limit", 5)
    
    if not query:
        return jsonify({"results": []})
    
    try:
        results = _db.search_rag_chunks(
            query=query,
            profile_id=profile_id,
            source_id=source_id,
            limit=limit
        )
        return jsonify({"results": results})
    except Exception as e:
        logger.error(f"Error searching knowledge: {e}")
        return jsonify({"error": str(e)}), 500


@knowledge_bp.route('/context', methods=['POST'])
def get_context():
    """Get contextual chunks for a query (used by chat)"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    query = data.get("query", "")
    source_id = data.get("source_id")
    limit = data.get("limit", 5)
    
    if not query:
        return jsonify({"context": ""})
    
    try:
        results = _db.search_rag_chunks(
            query=query,
            profile_id=profile_id,
            source_id=source_id,
            limit=limit
        )
        
        # Format as context string
        context_parts = []
        for r in results:
            context_parts.append(f"[{r.get('source_name', 'Unknown')}]\n{r.get('content', '')}")
        
        context = "\n\n---\n\n".join(context_parts)
        return jsonify({"context": context, "sources": results})
    except Exception as e:
        logger.error(f"Error getting context: {e}")
        return jsonify({"error": str(e)}), 500
