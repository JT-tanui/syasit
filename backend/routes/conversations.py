"""
Conversations Routes Blueprint - Extracted from main app.py
Handles conversation CRUD and related operations
"""
from flask import Blueprint, request, jsonify
import logging
from typing import Optional

logger = logging.getLogger(__name__)

conversations_bp = Blueprint('conversations', __name__, url_prefix='/api')

# These will be set during blueprint registration
_db = None


def init_conversations_routes(db):
    """Initialize conversation routes with database dependency"""
    global _db
    _db = db


def get_profile_id() -> str:
    """Get profile ID from request headers"""
    return request.headers.get('X-Profile-ID', 'default')


@conversations_bp.route('/conversations', methods=['GET'])
def get_conversations():
    """Get all conversations for a profile"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    try:
        conversations = _db.get_conversations(profile_id=profile_id)
        return jsonify({"conversations": conversations})
    except Exception as e:
        logger.error(f"Error getting conversations: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations', methods=['POST'])
def create_conversation():
    """Create a new conversation"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    title = data.get("title", "New Conversation")
    folder_id = data.get("folder_id")
    
    # Generate conversation ID
    import uuid
    conversation_id = str(uuid.uuid4())
    
    try:
        conversation = _db.create_conversation(
            conversation_id=conversation_id,
            title=title,
            profile_id=profile_id,
            folder_id=folder_id
        )
        return jsonify(conversation), 201
    except Exception as e:
        logger.error(f"Error creating conversation: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>', methods=['GET'])
def get_conversation(conversation_id: str):
    """Get a single conversation with messages"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    try:
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404
        return jsonify(conversation)
    except Exception as e:
        logger.error(f"Error getting conversation: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>', methods=['PATCH'])
def update_conversation(conversation_id: str):
    """Update conversation (title, etc.)"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    
    try:
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404

        title = data.get("title")
        if title is not None:
            _db.update_conversation(conversation_id, title=title)

        if "summary" in data:
            _db.update_summary(conversation_id, data.get("summary"))

        if "use_as_context" in data:
            _db.toggle_context_usage(conversation_id, bool(data.get("use_as_context")))

        if "folder_id" in data:
            _db.set_conversation_folder(conversation_id, data.get("folder_id"))

        if "pinned" in data:
            _db.pin_conversation(conversation_id, pinned=bool(data.get("pinned")))

        if "archived" in data:
            _db.archive_conversation(conversation_id, archived=bool(data.get("archived")))

        updated_conversation = _db.get_conversation(conversation_id)
        return jsonify(updated_conversation)
    except Exception as e:
        logger.error(f"Error updating conversation: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>', methods=['DELETE'])
def delete_conversation(conversation_id: str):
    """Delete a conversation"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    try:
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404

        success = _db.delete_conversation(conversation_id)
        if not success:
            return jsonify({"error": "Conversation not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>/messages', methods=['POST'])
def add_message(conversation_id: str):
    """Add a message to a conversation"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    
    role = data.get("role", "user")
    content = data.get("content")
    
    if not content:
        return jsonify({"error": "Content required"}), 400
    
    try:
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404

        import uuid
        message = _db.add_message(
            message_id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            role=role,
            content=content
        )
        return jsonify(message), 201
    except Exception as e:
        logger.error(f"Error adding message: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>/pin', methods=['POST', 'PATCH'])
def pin_conversation(conversation_id: str):
    """Pin or unpin a conversation"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    pinned = data.get("pinned", True)
    
    try:
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404

        success = _db.pin_conversation(conversation_id, pinned=bool(pinned))
        return jsonify({"success": success, "pinned": pinned})
    except Exception as e:
        logger.error(f"Error pinning conversation: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>/archive', methods=['POST', 'PATCH'])
def archive_conversation(conversation_id: str):
    """Archive or unarchive a conversation"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    archived = data.get("archived", True)
    
    try:
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404

        success = _db.archive_conversation(conversation_id, archived=bool(archived))
        return jsonify({"success": success, "archived": archived})
    except Exception as e:
        logger.error(f"Error archiving conversation: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>/toggle-context', methods=['PATCH'])
def toggle_context(conversation_id: str):
    """Enable/disable a conversation for cross-context memory"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500

    profile_id = get_profile_id()
    data = request.json or {}
    enabled = bool(data.get("enabled", True))

    try:
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404

        _db.toggle_context_usage(conversation_id, enabled)
        return jsonify({"success": True, "use_as_context": enabled})
    except Exception as e:
        logger.error(f"Error toggling context: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>/folder', methods=['PATCH'])
def set_conversation_folder(conversation_id: str):
    """Assign a conversation to a folder"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500

    profile_id = get_profile_id()
    data = request.json or {}
    folder_id: Optional[str] = data.get("folder_id")

    try:
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404

        _db.set_conversation_folder(conversation_id, folder_id)
        updated = _db.get_conversation(conversation_id)
        return jsonify(updated)
    except Exception as e:
        logger.error(f"Error setting folder: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/messages/search', methods=['GET'])
def search_messages():
    """Full-text search across all messages"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    query = request.args.get("q", "")
    
    if not query:
        return jsonify({"results": []})
    
    try:
        results = _db.search_messages(query, profile_id=profile_id)
        return jsonify({"results": results})
    except Exception as e:
        logger.error(f"Error searching messages: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>/tags', methods=['POST'])
def add_conversation_tag(conversation_id: str):
    """Add a tag to a conversation"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    # Accept both camelCase and snake_case keys from clients
    tag_id = data.get('tagId') or data.get('tag_id')
    
    if not tag_id:
        return jsonify({"error": "Tag ID is required"}), 400
    
    try:
        # Verify conversation belongs to profile
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404
        
        # Add tag
        success = _db.add_conversation_tag(conversation_id, tag_id)
        return jsonify({"success": success}), 200
    except Exception as e:
        logger.error(f"Error adding tag to conversation: {e}")
        return jsonify({"error": str(e)}), 500


@conversations_bp.route('/conversations/<conversation_id>/tags/<tag_id>', methods=['DELETE'])
def remove_conversation_tag(conversation_id: str, tag_id: str):
    """Remove a tag from a conversation"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    
    try:
        # Verify conversation belongs to profile
        conversation = _db.get_conversation(conversation_id)
        if not conversation or conversation.get('profile_id') != profile_id:
            return jsonify({"error": "Conversation not found"}), 404
        
        # Remove tag
        success = _db.remove_conversation_tag(conversation_id, tag_id)
        return jsonify({"success": success}), 200
    except Exception as e:
        logger.error(f"Error removing tag from conversation: {e}")
        return jsonify({"error": str(e)}), 500
