#!/usr/bin/env python3
"""List all API routes in the Flask app"""
from backend.app import create_app

app = create_app()
routes = sorted([r.rule for r in app.url_map.iter_rules() if 'settings' in r.rule])
print("\nAvailable settings routes:")
for route in routes:
    print(f"  {route}")
