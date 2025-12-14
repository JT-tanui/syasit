"""
Integrations Routes Blueprint - Extracted from main app.py
Handles third-party service connections (OAuth, API)
"""
from flask import Blueprint, request, jsonify, redirect
import logging
from typing import Optional

logger = logging.getLogger(__name__)

integrations_bp = Blueprint('integrations', __name__, url_prefix='/api/integrations')

# These will be set during blueprint registration
_db = None
_integration_manager = None


def init_integrations_routes(db, integration_manager):
    """Initialize integrations routes with dependencies"""
    global _db, _integration_manager
    _db = db
    _integration_manager = integration_manager


def get_profile_id() -> str:
    """Get profile ID from request headers"""
    return request.headers.get('X-Profile-ID', 'default')


@integrations_bp.route('/', methods=['GET'])
def list_integrations():
    """List available integrations and their connection status"""
    if not _integration_manager:
        return jsonify({"error": "Integration manager not initialized"}), 500
    
    profile_id = get_profile_id()
    
    try:
        # Use IntegrationManager's get_integration_statuses method
        integrations = _integration_manager.get_integration_statuses(profile_id)
        
        # Add OAuth URLs where applicable
        for integration in integrations:
            service_id = integration.get('id')
            if service_id:
                instance = _integration_manager.get_integration_instance(service_id, profile_id)
                if instance and hasattr(instance, 'get_auth_url'):
                    integration['oauthUrl'] = instance.get_auth_url(profile_id)
                else:
                    integration['oauthUrl'] = None
        
        return jsonify({"integrations": integrations})
    except Exception as e:
        logger.error(f"Error listing integrations: {e}")
        return jsonify({"error": str(e)}), 500


@integrations_bp.route('/connect', methods=['POST'])
def connect_integration():
    """Create or update an integration connection"""
    if not _integration_manager:
        return jsonify({"error": "Integration manager not initialized"}), 500
    
    profile_id = get_profile_id()
    data = request.json or {}
    service_id = data.get("service_id")
    credentials = data.get("credentials", {})
    
    if not service_id:
        return jsonify({"error": "service_id required"}), 400
    
    try:
        integration_class = _integration_manager.get_by_id(service_id)
        if not integration_class:
            return jsonify({"error": f"Unknown integration: {service_id}"}), 404
        
        integration = integration_class(_db)
        
        # Store credentials
        success = _db.save_integration_credentials(
            profile_id=profile_id,
            service_id=service_id,
            credentials=credentials
        )
        
        if success:
            return jsonify({"success": True, "message": f"Connected to {integration.service_name}"})
        else:
            return jsonify({"error": "Failed to save credentials"}), 500
            
    except Exception as e:
        logger.error(f"Error connecting integration: {e}")
        return jsonify({"error": str(e)}), 500


@integrations_bp.route('/<service_id>', methods=['DELETE'])
def disconnect_integration(service_id: str):
    """Disconnect an integration"""
    if not _db:
        return jsonify({"error": "Database not initialized"}), 500
    
    profile_id = get_profile_id()
    
    try:
        success = _db.delete_integration(profile_id, service_id)
        if success:
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Integration not found"}), 404
    except Exception as e:
        logger.error(f"Error disconnecting integration: {e}")
        return jsonify({"error": str(e)}), 500


@integrations_bp.route('/callback/<service>', methods=['GET', 'POST'])
def integration_callback(service: str):
    """OAuth callback for integrations"""
    if not _integration_manager or not _db:
        return jsonify({"error": "Service not initialized"}), 500
    
    try:
        integration_class = _integration_manager.get_by_id(service)
        if not integration_class:
            return jsonify({"error": f"Unknown service: {service}"}), 404
        
        integration = integration_class(_db)
        
        # Get OAuth code and state
        code = request.args.get("code")
        state = request.args.get("state")  # Usually contains profile_id
        error = request.args.get("error")
        
        if error:
            logger.error(f"OAuth error for {service}: {error}")
            return redirect(f"/?error={error}")
        
        if not code:
            return jsonify({"error": "No authorization code received"}), 400
        
        # Exchange code for tokens
        profile_id = state or get_profile_id()
        result = integration.handle_callback(code, profile_id)
        
        if result.get("success"):
            return redirect("/?integration_success=true")
        else:
            return redirect(f"/?integration_error={result.get('error', 'Unknown error')}")
            
    except Exception as e:
        logger.error(f"OAuth callback error: {e}")
        return redirect(f"/?integration_error={str(e)}")


@integrations_bp.route('/<service_id>/test', methods=['POST'])
def test_integration(service_id: str):
    """Test an integration connection"""
    if not _integration_manager:
        return jsonify({"error": "Integration manager not initialized"}), 500
    
    profile_id = get_profile_id()
    
    try:
        integration_class = _integration_manager.get_by_id(service_id)
        if not integration_class:
            return jsonify({"error": f"Unknown integration: {service_id}"}), 404
        
        integration = integration_class(_db)
        result = integration.test_connection(profile_id)
        
        return jsonify(result)
    except Exception as e:
        logger.error(f"Integration test error: {e}")
        return jsonify({"success": False, "error": str(e)})
