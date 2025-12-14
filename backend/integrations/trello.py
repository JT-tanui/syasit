"""
Trello Integration - OAuth 1.0a implementation (REST API)
https://developer.atlassian.com/cloud/trello/guides/rest-api/authorization/
"""
import os
import json
import time
import urllib.request
import urllib.error
import urllib.parse
from typing import Dict, Any, Optional, List
import logging
import hashlib
import hmac
import base64

from .base import Integration

logger = logging.getLogger(__name__)


class TrelloIntegration(Integration):
    """Trello board and card management integration"""
    
    # Trello uses OAuth 1.0a style auth with API key + token
    AUTH_URL = "https://trello.com/1/authorize"
    API_URL = "https://api.trello.com/1"
    
    def __init__(self, profile_id: str, config: Dict[str, Any] = None, db=None):
        super().__init__(profile_id, config)
        self.db = db
        self.api_key = os.getenv("TRELLO_API_KEY", "")
        self.api_secret = os.getenv("TRELLO_API_SECRET", "")
        self._tokens = None
        
        # Load tokens if available
        if db and profile_id:
            self._load_tokens()
    
    def _load_tokens(self):
        """Load tokens from database"""
        try:
            if self.db:
                creds = self.db.get_integration_credentials(self.profile_id, self.get_id())
                if creds:
                    self._tokens = creds
                    self.is_connected = bool(creds.get("token"))
        except Exception as e:
            logger.error(f"Failed to load Trello tokens: {e}")
    
    def _save_tokens(self, tokens: Dict[str, Any]):
        """Save tokens to database"""
        self._tokens = tokens
        self.is_connected = bool(tokens.get("token"))
        
        if self.db:
            try:
                self.db.save_integration_credentials(
                    profile_id=self.profile_id,
                    service_id=self.get_id(),
                    credentials=tokens
                )
            except Exception as e:
                logger.error(f"Failed to save Trello tokens: {e}")
    
    def get_id(self) -> str:
        return "trello"
    
    def get_name(self) -> str:
        return "Trello"
    
    def get_auth_url(self, redirect_uri: str) -> str:
        """Generate Trello authorization URL"""
        # Trello uses a simpler approach - user authorizes and gets a token
        params = {
            "key": self.api_key,
            "name": "Syvellas Assistant",
            "scope": "read,write",
            "expiration": "never",
            "response_type": "token",
            "return_url": redirect_uri,
            "callback_method": "fragment",  # Token returned in URL fragment
        }
        return f"{self.AUTH_URL}?{urllib.parse.urlencode(params)}"
    
    def handle_callback(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """
        Handle callback with token from Trello.
        Note: Trello returns the token directly in the URL fragment,
        so `code` here is actually the token.
        """
        if not code:
            return {"success": False, "error": "No token received"}
        
        try:
            # Verify the token works by making a test request
            tokens = {"token": code}
            self._tokens = tokens
            
            # Test the token
            me = self._api_request("members/me")
            if me.get("id"):
                tokens["user_id"] = me.get("id")
                tokens["username"] = me.get("username")
                tokens["full_name"] = me.get("fullName")
                
                self._save_tokens(tokens)
                
                return {
                    "success": True,
                    "token": code,
                    "user": me.get("fullName"),
                }
            else:
                return {"success": False, "error": "Token validation failed"}
                
        except Exception as e:
            logger.error(f"Trello auth error: {e}")
            return {"success": False, "error": str(e)}
    
    def _api_request(
        self,
        endpoint: str,
        method: str = "GET",
        data: dict = None
    ) -> Dict[str, Any]:
        """Make authenticated API request"""
        if not self._tokens or not self._tokens.get("token"):
            raise Exception("Not authenticated with Trello")
        
        # Build URL with auth params
        url = f"{self.API_URL}/{endpoint}"
        params = {
            "key": self.api_key,
            "token": self._tokens["token"],
        }
        
        if method == "GET" and data:
            params.update(data)
            data = None
        
        url_with_params = f"{url}?{urllib.parse.urlencode(params)}"
        
        headers = {"Content-Type": "application/json"}
        body = json.dumps(data).encode("utf-8") if data else None
        
        request = urllib.request.Request(
            url_with_params,
            data=body,
            headers=headers,
            method=method
        )
        
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    
    def disconnect(self) -> bool:
        """Disconnect and clear credentials"""
        self._tokens = None
        self.is_connected = False
        
        if self.db:
            try:
                self.db.delete_integration_credentials(self.profile_id, self.get_id())
            except:
                pass
        
        return True
    
    def get_status(self) -> Dict[str, Any]:
        """Get connection status"""
        status = {
            "connected": self.is_connected,
            "id": self.get_id(),
            "name": self.get_name(),
        }
        
        if self.is_connected and self._tokens:
            status["user"] = {
                "name": self._tokens.get("full_name"),
                "username": self._tokens.get("username"),
            }
        
        return status
    
    # === Trello-specific API methods ===
    
    def get_boards(self) -> List[Dict[str, Any]]:
        """Get user's boards"""
        return self._api_request("members/me/boards", data={
            "fields": "name,desc,url,closed"
        })
    
    def get_lists(self, board_id: str) -> List[Dict[str, Any]]:
        """Get lists in a board"""
        return self._api_request(f"boards/{board_id}/lists")
    
    def get_cards(self, list_id: str) -> List[Dict[str, Any]]:
        """Get cards in a list"""
        return self._api_request(f"lists/{list_id}/cards")
    
    def create_card(
        self,
        list_id: str,
        name: str,
        desc: str = "",
        due: str = None
    ) -> Dict[str, Any]:
        """Create a new card"""
        data = {
            "idList": list_id,
            "name": name,
            "desc": desc,
        }
        if due:
            data["due"] = due
        
        return self._api_request("cards", method="POST", data=data)
    
    def move_card(self, card_id: str, list_id: str) -> Dict[str, Any]:
        """Move a card to another list"""
        return self._api_request(f"cards/{card_id}", method="PUT", data={
            "idList": list_id
        })
    
    def add_comment(self, card_id: str, text: str) -> Dict[str, Any]:
        """Add a comment to a card"""
        return self._api_request(f"cards/{card_id}/actions/comments", method="POST", data={
            "text": text
        })
    
    def search(self, query: str, board_id: str = None) -> Dict[str, Any]:
        """Search cards and boards"""
        data = {"query": query}
        if board_id:
            data["idBoards"] = board_id
        return self._api_request("search", data=data)
