"""
External Services Bridge
Connects to external services like CloudMeet, LLM-Council, Midscene, Norish
"""
import os
import logging
from typing import Dict, Any, Optional, List
import requests

logger = logging.getLogger(__name__)


class ExternalServiceBridge:
    """Base class for external service bridges"""
    
    def __init__(self, service_name: str, base_url: str = None):
        self.service_name = service_name
        self.base_url = base_url or os.getenv(f"{service_name.upper()}_URL")
        self.enabled = os.getenv(f"ENABLE_{service_name.upper()}", "false").lower() == "true"
    
    def is_available(self) -> bool:
        """Check if service is available"""
        if not self.enabled or not self.base_url:
            return False
        
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        return {
            "name": self.service_name,
            "enabled": self.enabled,
            "url": self.base_url,
            "available": self.is_available()
        }


class CloudMeetBridge(ExternalServiceBridge):
    """
    Bridge to CloudMeet - Meeting scheduler
    Integrates with Google Calendar and Outlook Calendar
    """
    
    def __init__(self):
        super().__init__("cloudmeet", os.getenv("CLOUDMEET_URL", "http://localhost:8787"))
    
    def schedule_meeting(
        self,
        title: str,
        duration_minutes: int,
        attendees: List[str],
        description: str = ""
    ) -> Optional[Dict[str, Any]]:
        """Schedule a meeting via CloudMeet"""
        if not self.is_available():
            logger.warning("CloudMeet is not available")
            return None
        
        try:
            response = requests.post(
                f"{self.base_url}/api/schedule",
                json={
                    "title": title,
                    "duration": duration_minutes,
                    "attendees": attendees,
                    "description": description
                },
                timeout=10
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"CloudMeet error: {e}")
            return None
    
    def get_availability(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user availability from CloudMeet"""
        if not self.is_available():
            return None
        
        try:
            response = requests.get(
                f"{self.base_url}/api/availability/{user_id}",
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"CloudMeet error: {e}")
            return None


class LLMCouncilBridge(ExternalServiceBridge):
    """
    Bridge to LLM-Council - Multi-model consensus system
    Uses multiple LLMs to get better responses through voting
    """
    
    def __init__(self):
        super().__init__("llm-council", os.getenv("LLM_COUNCIL_URL", "http://localhost:8000"))
    
    def query_council(
        self,
        prompt: str,
        council_models: Optional[List[str]] = None,
        chairman_model: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Query the LLM council for a response
        Returns the chairman's final answer plus individual model responses
        """
        if not self.is_available():
            logger.warning("LLM-Council is not available, using built-in LLMCouncil")
            return None
        
        try:
            payload = {"prompt": prompt}
            if council_models:
                payload["council_models"] = council_models
            if chairman_model:
                payload["chairman_model"] = chairman_model
            
            response = requests.post(
                f"{self.base_url}/api/query",
                json=payload,
                timeout=120
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"LLM-Council error: {e}")
            return None


class MidsceneBridge(ExternalServiceBridge):
    """
    Bridge to Midscene.js - Visual-driven AI operator
    Automates web, Android, iOS interactions using AI
    """
    
    def __init__(self):
        super().__init__("midscene", os.getenv("MIDSCENE_URL", "http://localhost:3000"))
    
    def automate_task(
        self,
        instruction: str,
        platform: str = "web",
        target_url: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Automate a task using Midscene
        platform: 'web', 'android', 'ios'
        """
        if not self.is_available():
            logger.warning("Midscene is not available")
            return None
        
        try:
            payload = {
                "instruction": instruction,
                "platform": platform
            }
            if target_url:
                payload["url"] = target_url
            
            response = requests.post(
                f"{self.base_url}/api/automate",
                json=payload,
                timeout=60
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Midscene error: {e}")
            return None
    
    def capture_screenshot(self, platform: str = "web") -> Optional[bytes]:
        """Capture screenshot from Midscene"""
        if not self.is_available():
            return None
        
        try:
            response = requests.get(
                f"{self.base_url}/api/screenshot",
                params={"platform": platform},
                timeout=10
            )
            if response.status_code == 200:
                return response.content
            return None
        except Exception as e:
            logger.error(f"Midscene error: {e}")
            return None


class NorishBridge(ExternalServiceBridge):
    """
    Bridge to Norish - Next.js application
    (Appears to be a web app framework/starter)
    """
    
    def __init__(self):
        super().__init__("norish", os.getenv("NORISH_URL", "http://localhost:3001"))
    
    def get_app_info(self) -> Optional[Dict[str, Any]]:
        """Get Norish app information"""
        if not self.is_available():
            return None
        
        try:
            response = requests.get(f"{self.base_url}/api/info", timeout=5)
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Norish error: {e}")
            return None


class ExternalServicesManager:
    """Manages all external service bridges"""
    
    def __init__(self):
        self.cloudmeet = CloudMeetBridge()
        self.llm_council = LLMCouncilBridge()
        self.midscene = MidsceneBridge()
        self.norish = NorishBridge()
        
        self.services = {
            "cloudmeet": self.cloudmeet,
            "llm-council": self.llm_council,
            "midscene": self.midscene,
            "norish": self.norish
        }
    
    def get_all_statuses(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all external services"""
        return {
            name: service.get_status()
            for name, service in self.services.items()
        }
    
    def get_available_services(self) -> List[str]:
        """Get list of available services"""
        return [
            name for name, service in self.services.items()
            if service.is_available()
        ]
    
    def get_service(self, name: str) -> Optional[ExternalServiceBridge]:
        """Get a specific service bridge"""
        return self.services.get(name)
