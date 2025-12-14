"""
Asana Integration - Complete OAuth 2.0 implementation
https://developers.asana.com/docs/oauth
"""
import os
import json
import time
import urllib.request
import urllib.error
import urllib.parse
from typing import Dict, Any, Optional, List
import logging

from .base import Integration

logger = logging.getLogger(__name__)


class AsanaIntegration(Integration):
    """Asana project management integration"""
    
    AUTH_URL = "https://app.asana.com/-/oauth_authorize"
    TOKEN_URL = "https://app.asana.com/-/oauth_token"
    API_URL = "https://app.asana.com/api/1.0"
    
    SCOPES = "default"
    
    def __init__(self, profile_id: str, config: Dict[str, Any] = None, db=None):
        super().__init__(profile_id, config)
        self.db = db
        self.client_id = os.getenv("ASANA_CLIENT_ID", "")
        self.client_secret = os.getenv("ASANA_CLIENT_SECRET", "")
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
                    self.is_connected = bool(creds.get("access_token"))
        except Exception as e:
            logger.error(f"Failed to load Asana tokens: {e}")
    
    def _save_tokens(self, tokens: Dict[str, Any]):
        """Save tokens to database"""
        self._tokens = tokens
        self.is_connected = bool(tokens.get("access_token"))
        
        if self.db:
            try:
                self.db.save_integration_credentials(
                    profile_id=self.profile_id,
                    service_id=self.get_id(),
                    credentials=tokens
                )
            except Exception as e:
                logger.error(f"Failed to save Asana tokens: {e}")
    
    def get_id(self) -> str:
        return "asana"
    
    def get_name(self) -> str:
        return "Asana"
    
    def get_auth_url(self, redirect_uri: str) -> str:
        """Generate OAuth authorization URL"""
        params = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": self.SCOPES,
            "state": self.profile_id,  # Pass profile_id for callback
        }
        return f"{self.AUTH_URL}?{urllib.parse.urlencode(params)}"
    
    def handle_callback(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange authorization code for access tokens"""
        if not self.client_id or not self.client_secret:
            return {"success": False, "error": "Asana credentials not configured"}
        
        try:
            data = urllib.parse.urlencode({
                "grant_type": "authorization_code",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uri": redirect_uri,
                "code": code,
            }).encode("utf-8")
            
            request = urllib.request.Request(
                self.TOKEN_URL,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=30) as response:
                tokens = json.loads(response.read().decode("utf-8"))
                
                # Add expiry timestamp
                if "expires_in" in tokens:
                    tokens["expires_at"] = int(time.time()) + tokens["expires_in"]
                
                self._save_tokens(tokens)
                
                return {
                    "success": True,
                    "access_token": tokens.get("access_token"),
                    "refresh_token": tokens.get("refresh_token"),
                    "expires_at": tokens.get("expires_at"),
                }
                
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            logger.error(f"Asana token exchange failed: {e.code} - {error_body}")
            return {"success": False, "error": f"Token exchange failed: {e.code}"}
        except Exception as e:
            logger.error(f"Asana auth error: {e}")
            return {"success": False, "error": str(e)}
    
    def refresh_token(self) -> bool:
        """Refresh the access token using refresh token"""
        if not self._tokens or not self._tokens.get("refresh_token"):
            return False
        
        try:
            data = urllib.parse.urlencode({
                "grant_type": "refresh_token",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "refresh_token": self._tokens["refresh_token"],
            }).encode("utf-8")
            
            request = urllib.request.Request(
                self.TOKEN_URL,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST"
            )
            
            with urllib.request.urlopen(request, timeout=30) as response:
                tokens = json.loads(response.read().decode("utf-8"))
                
                if "expires_in" in tokens:
                    tokens["expires_at"] = int(time.time()) + tokens["expires_in"]
                
                # Keep old refresh token if new one not provided
                if not tokens.get("refresh_token"):
                    tokens["refresh_token"] = self._tokens.get("refresh_token")
                
                self._save_tokens(tokens)
                return True
                
        except Exception as e:
            logger.error(f"Asana token refresh failed: {e}")
            return False
    
    def _ensure_valid_token(self) -> bool:
        """Ensure we have a valid access token, refreshing if needed"""
        if not self._tokens:
            return False
        
        # Check if token is expired (with 5 min buffer)
        expires_at = self._tokens.get("expires_at", 0)
        if expires_at and time.time() > (expires_at - 300):
            return self.refresh_token()
        
        return bool(self._tokens.get("access_token"))
    
    def _api_request(self, endpoint: str, method: str = "GET", data: dict = None) -> Dict[str, Any]:
        """Make authenticated API request"""
        if not self._ensure_valid_token():
            raise Exception("Not authenticated with Asana")
        
        url = f"{self.API_URL}/{endpoint}"
        headers = {
            "Authorization": f"Bearer {self._tokens['access_token']}",
            "Content-Type": "application/json",
        }
        
        body = json.dumps({"data": data}).encode("utf-8") if data else None
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        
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
        """Get connection status and user info"""
        status = {
            "connected": self.is_connected,
            "id": self.get_id(),
            "name": self.get_name(),
        }
        
        if self.is_connected and self._tokens:
            try:
                user = self._api_request("users/me")
                status["user"] = {
                    "name": user.get("data", {}).get("name"),
                    "email": user.get("data", {}).get("email"),
                }
            except:
                pass
        
        return status
    
    # === Asana-specific API methods ===
    
    def get_workspaces(self) -> List[Dict[str, Any]]:
        """Get user's workspaces"""
        result = self._api_request("workspaces")
        return result.get("data", [])
    
    def get_projects(self, workspace_gid: str = None) -> List[Dict[str, Any]]:
        """Get projects, optionally filtered by workspace"""
        endpoint = "projects"
        if workspace_gid:
            endpoint = f"workspaces/{workspace_gid}/projects"
        result = self._api_request(endpoint)
        return result.get("data", [])
    
    def get_tasks(self, project_gid: str) -> List[Dict[str, Any]]:
        """Get tasks in a project"""
        result = self._api_request(f"projects/{project_gid}/tasks")
        return result.get("data", [])
    
    def create_task(self, project_gid: str, name: str, notes: str = "") -> Dict[str, Any]:
        """Create a new task"""
        result = self._api_request("tasks", method="POST", data={
            "projects": [project_gid],
            "name": name,
            "notes": notes,
        })
        return result.get("data", {})
    
    def complete_task(self, task_gid: str) -> Dict[str, Any]:
        """Mark a task as complete"""
        result = self._api_request(f"tasks/{task_gid}", method="PUT", data={
            "completed": True
        })
        return result.get("data", {})
