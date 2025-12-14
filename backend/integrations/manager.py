from typing import Dict, List, Optional, Type
from .base import Integration


class IntegrationManager:
    """Manages available and active integrations"""
    
    def __init__(self, db):
        self.db = db
        self._registry: Dict[str, Type[Integration]] = {}
        self._instances: Dict[str, Integration] = {}
        
    def register(self, integration_cls: Type[Integration]):
        """Register a new integration class"""
        # Create a dummy instance to get ID (no db needed for this)
        instance = integration_cls("dummy")
        self._registry[instance.get_id()] = integration_cls
    
    def get_registered(self) -> List[Type[Integration]]:
        """Get list of registered integration classes"""
        return list(self._registry.values())
    
    def get_by_id(self, service_id: str) -> Optional[Type[Integration]]:
        """Get integration class by ID"""
        return self._registry.get(service_id)
        
    def get_available_integrations(self) -> List[Dict]:
        """Get list of supported integrations"""
        available = []
        for integration_cls in self._registry.values():
            instance = integration_cls("dummy")
            available.append({
                "id": instance.get_id(),
                "name": instance.get_name(),
                "description": (instance.__doc__ or "").strip()
            })
        return available
        
    def get_integration_instance(self, service_id: str, profile_id: str) -> Optional[Integration]:
        """Get or create an instance of an integration for a profile"""
        key = f"{service_id}:{profile_id}"
        
        if key in self._instances:
            return self._instances[key]
            
        if service_id not in self._registry:
            return None
        
        # Create instance with db for credential storage
        cls = self._registry[service_id]
        instance = cls(profile_id, db=self.db)
        self._instances[key] = instance
        return instance
    
    def get_connected_integrations(self, profile_id: str) -> List[Integration]:
        """Get all connected integrations for a profile"""
        connected = []
        for service_id in self._registry:
            instance = self.get_integration_instance(service_id, profile_id)
            if instance and instance.is_connected:
                connected.append(instance)
        return connected
    
    def get_integration_statuses(self, profile_id: str) -> List[Dict]:
        """Get status of all integrations for a profile"""
        statuses = []
        for service_id, cls in self._registry.items():
            instance = self.get_integration_instance(service_id, profile_id)
            status = instance.get_status() if instance else {"connected": False}
            status["id"] = service_id
            status["name"] = cls("dummy").get_name()
            status["description"] = (cls.__doc__ or "").strip()
            statuses.append(status)
        return statuses
