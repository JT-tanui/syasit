"""
LiveKit Token Generation - For real-time video/voice conferencing
"""
import os
import time
import json
import base64
import hmac
import hashlib
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class LiveKitToken:
    """
    Generate LiveKit access tokens for room connections.
    https://docs.livekit.io/realtime/concepts/authentication/
    """
    
    def __init__(
        self,
        api_key: str = None,
        api_secret: str = None
    ):
        self.api_key = api_key or os.getenv("LIVEKIT_API_KEY", "")
        self.api_secret = api_secret or os.getenv("LIVEKIT_API_SECRET", "")
    
    def _base64url_encode(self, data: bytes) -> str:
        """Base64 URL-safe encoding without padding"""
        return base64.urlsafe_b64encode(data).rstrip(b'=').decode('utf-8')
    
    def _create_jwt(self, payload: dict) -> str:
        """Create a JWT token"""
        header = {"alg": "HS256", "typ": "JWT"}
        
        # Encode header and payload
        header_b64 = self._base64url_encode(json.dumps(header).encode())
        payload_b64 = self._base64url_encode(json.dumps(payload).encode())
        
        # Create signature
        message = f"{header_b64}.{payload_b64}"
        signature = hmac.new(
            self.api_secret.encode(),
            message.encode(),
            hashlib.sha256
        ).digest()
        signature_b64 = self._base64url_encode(signature)
        
        return f"{message}.{signature_b64}"
    
    def create_token(
        self,
        identity: str,
        room: str,
        name: Optional[str] = None,
        ttl_seconds: int = 3600,
        can_publish: bool = True,
        can_subscribe: bool = True,
        can_publish_data: bool = True,
        metadata: Optional[str] = None
    ) -> str:
        """
        Create an access token for LiveKit.
        
        Args:
            identity: Unique identifier for the participant
            room: Room name to join
            name: Display name (defaults to identity)
            ttl_seconds: Token validity in seconds
            can_publish: Allow publishing audio/video
            can_subscribe: Allow subscribing to others
            can_publish_data: Allow data channel publishing
            metadata: Custom metadata JSON string
            
        Returns:
            JWT access token string
        """
        if not self.api_key or not self.api_secret:
            raise ValueError("LiveKit API key and secret required")
        
        now = int(time.time())
        
        # Build video grant
        video_grant = {
            "room": room,
            "roomJoin": True,
            "canPublish": can_publish,
            "canSubscribe": can_subscribe,
            "canPublishData": can_publish_data,
        }
        
        # Build payload
        payload = {
            "iss": self.api_key,      # Issuer: API key
            "sub": identity,           # Subject: participant identity
            "nbf": now,               # Not before
            "exp": now + ttl_seconds, # Expiration
            "jti": f"{identity}-{now}", # JWT ID
            "video": video_grant,
        }
        
        if name:
            payload["name"] = name
        if metadata:
            payload["metadata"] = metadata
        
        return self._create_jwt(payload)
    
    def create_room_token(
        self,
        identity: str,
        room: str,
        is_admin: bool = False
    ) -> str:
        """
        Create a token with room-specific permissions.
        
        Args:
            identity: User identity
            room: Room name
            is_admin: Whether user has admin permissions
        """
        return self.create_token(
            identity=identity,
            room=room,
            can_publish=True,
            can_subscribe=True,
            can_publish_data=True,
            ttl_seconds=7200 if is_admin else 3600,
            metadata=json.dumps({"admin": is_admin}) if is_admin else None
        )


# Flask route for token generation
def create_livekit_routes(app):
    """Add LiveKit routes to Flask app"""
    from flask import request, jsonify
    
    token_generator = LiveKitToken()
    
    @app.route('/api/livekit/token', methods=['POST'])
    def get_livekit_token():
        """Generate a LiveKit access token"""
        data = request.json or {}
        room = data.get('room', 'default-room')
        identity = data.get('identity')
        
        if not identity:
            # Use profile ID or generate one
            identity = request.headers.get('X-Profile-ID', f'user-{int(time.time())}')
        
        try:
            token = token_generator.create_room_token(
                identity=identity,
                room=room
            )
            return jsonify({
                'token': token,
                'room': room,
                'identity': identity
            })
        except ValueError as e:
            return jsonify({
                'error': str(e),
                'message': 'LiveKit not configured'
            }), 503
        except Exception as e:
            logger.error(f"LiveKit token error: {e}")
            return jsonify({'error': 'Token generation failed'}), 500
    
    @app.route('/api/livekit/rooms', methods=['GET'])
    def list_rooms():
        """List active rooms (requires LiveKit server API)"""
        # This would require the LiveKit server SDK
        return jsonify({'rooms': [], 'message': 'Server SDK required'})
    
    return app
