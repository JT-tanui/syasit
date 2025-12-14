"""
Microsoft Graph Integration - OAuth 2.0 implementation
Access Microsoft 365 services: Todo, OneDrive, Outlook, Calendar
https://docs.microsoft.com/en-us/graph/auth-v2-user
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


class MicrosoftGraphIntegration(Integration):
    """Microsoft 365 integration via Graph API"""
    
    AUTH_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    TOKEN_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
    API_URL = "https://graph.microsoft.com/v1.0"
    
    # Scopes for different services
    DEFAULT_SCOPES = [
        "offline_access",
        "User.Read",
        "Tasks.ReadWrite",
        "Files.ReadWrite",
        "Mail.Send",
        "Calendars.ReadWrite",
    ]
    
    def __init__(self, profile_id: str, config: Dict[str, Any] = None, db=None):
        super().__init__(profile_id, config)
        self.db = db
        self.client_id = os.getenv("MS_CLIENT_ID", "")
        self.client_secret = os.getenv("MS_CLIENT_SECRET", "")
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
            logger.error(f"Failed to load Microsoft tokens: {e}")
    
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
                logger.error(f"Failed to save Microsoft tokens: {e}")
    
    def get_id(self) -> str:
        return "microsoft_graph"
    
    def get_name(self) -> str:
        return "Microsoft 365"
    
    def get_auth_url(self, redirect_uri: str, scopes: List[str] = None) -> str:
        """Generate OAuth authorization URL"""
        scope_str = " ".join(scopes or self.DEFAULT_SCOPES)
        
        params = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scope_str,
            "response_mode": "query",
            "state": self.profile_id,
        }
        return f"{self.AUTH_URL}?{urllib.parse.urlencode(params)}"
    
    def handle_callback(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange authorization code for access tokens"""
        if not self.client_id or not self.client_secret:
            return {"success": False, "error": "Microsoft credentials not configured"}
        
        try:
            data = urllib.parse.urlencode({
                "grant_type": "authorization_code",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uri": redirect_uri,
                "code": code,
                "scope": " ".join(self.DEFAULT_SCOPES),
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
            logger.error(f"Microsoft token exchange failed: {e.code} - {error_body}")
            return {"success": False, "error": f"Token exchange failed: {e.code}"}
        except Exception as e:
            logger.error(f"Microsoft auth error: {e}")
            return {"success": False, "error": str(e)}
    
    def refresh_token(self) -> bool:
        """Refresh the access token"""
        if not self._tokens or not self._tokens.get("refresh_token"):
            return False
        
        try:
            data = urllib.parse.urlencode({
                "grant_type": "refresh_token",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "refresh_token": self._tokens["refresh_token"],
                "scope": " ".join(self.DEFAULT_SCOPES),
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
                
                self._save_tokens(tokens)
                return True
                
        except Exception as e:
            logger.error(f"Microsoft token refresh failed: {e}")
            return False
    
    def _ensure_valid_token(self) -> bool:
        """Ensure we have a valid access token"""
        if not self._tokens:
            return False
        
        # Check if token is expired (with 5 min buffer)
        expires_at = self._tokens.get("expires_at", 0)
        if expires_at and time.time() > (expires_at - 300):
            return self.refresh_token()
        
        return bool(self._tokens.get("access_token"))
    
    def _api_request(
        self,
        endpoint: str,
        method: str = "GET",
        data: dict = None,
        params: dict = None
    ) -> Dict[str, Any]:
        """Make authenticated API request"""
        if not self._ensure_valid_token():
            raise Exception("Not authenticated with Microsoft")
        
        url = f"{self.API_URL}/{endpoint}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        
        headers = {
            "Authorization": f"Bearer {self._tokens['access_token']}",
            "Content-Type": "application/json",
        }
        
        body = json.dumps(data).encode("utf-8") if data else None
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        
        with urllib.request.urlopen(request, timeout=30) as response:
            content = response.read().decode("utf-8")
            return json.loads(content) if content else {}
    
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
                user = self._api_request("me")
                status["user"] = {
                    "name": user.get("displayName"),
                    "email": user.get("mail") or user.get("userPrincipalName"),
                }
            except:
                pass
        
        return status
    
    # === Microsoft To Do (Tasks) ===
    
    def get_task_lists(self) -> List[Dict[str, Any]]:
        """Get user's task lists"""
        result = self._api_request("me/todo/lists")
        return result.get("value", [])
    
    def get_tasks(self, list_id: str) -> List[Dict[str, Any]]:
        """Get tasks in a list"""
        result = self._api_request(f"me/todo/lists/{list_id}/tasks")
        return result.get("value", [])
    
    def create_task(
        self,
        list_id: str,
        title: str,
        body: str = "",
        due_date: str = None
    ) -> Dict[str, Any]:
        """Create a new task"""
        data = {"title": title}
        
        if body:
            data["body"] = {"content": body, "contentType": "text"}
        if due_date:
            data["dueDateTime"] = {"dateTime": due_date, "timeZone": "UTC"}
        
        return self._api_request(f"me/todo/lists/{list_id}/tasks", method="POST", data=data)
    
    def complete_task(self, list_id: str, task_id: str) -> Dict[str, Any]:
        """Mark a task as complete"""
        return self._api_request(
            f"me/todo/lists/{list_id}/tasks/{task_id}",
            method="PATCH",
            data={"status": "completed"}
        )
    
    # === OneDrive ===
    
    def get_drive_files(self, folder_path: str = "root") -> List[Dict[str, Any]]:
        """Get files in a folder"""
        if folder_path == "root":
            result = self._api_request("me/drive/root/children")
        else:
            result = self._api_request(f"me/drive/root:/{folder_path}:/children")
        return result.get("value", [])
    
    def search_files(self, query: str) -> List[Dict[str, Any]]:
        """Search for files"""
        result = self._api_request("me/drive/root/search", params={"q": query})
        return result.get("value", [])
    
    # === Calendar ===
    
    def get_events(self, start: str = None, end: str = None) -> List[Dict[str, Any]]:
        """Get calendar events"""
        params = {}
        if start:
            params["startDateTime"] = start
        if end:
            params["endDateTime"] = end
        
        result = self._api_request("me/calendarView", params=params) if params else self._api_request("me/events")
        return result.get("value", [])
    
    def create_event(
        self,
        subject: str,
        start: str,
        end: str,
        body: str = "",
        attendees: List[str] = None
    ) -> Dict[str, Any]:
        """Create a calendar event"""
        data = {
            "subject": subject,
            "start": {"dateTime": start, "timeZone": "UTC"},
            "end": {"dateTime": end, "timeZone": "UTC"},
        }
        
        if body:
            data["body"] = {"content": body, "contentType": "text"}
        if attendees:
            data["attendees"] = [
                {"emailAddress": {"address": email}, "type": "required"}
                for email in attendees
            ]
        
        return self._api_request("me/events", method="POST", data=data)
    
    # === Mail ===
    
    def send_email(
        self,
        to: List[str],
        subject: str,
        body: str,
        html: bool = False
    ) -> bool:
        """Send an email"""
        data = {
            "message": {
                "subject": subject,
                "body": {
                    "contentType": "HTML" if html else "Text",
                    "content": body,
                },
                "toRecipients": [
                    {"emailAddress": {"address": email}}
                    for email in to
                ],
            },
            "saveToSentItems": True,
        }
        
        self._api_request("me/sendMail", method="POST", data=data)
        return True
