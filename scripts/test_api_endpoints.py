#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test the backend API endpoints"""

import sys
import os
import requests
import json
from pathlib import Path

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

sys.path.insert(0, str(Path(__file__).parent.parent))

BASE_URL = "http://localhost:5000"

def test_endpoint(method, path, data=None, expected_status=None):
    """Test an API endpoint"""
    url = f"{BASE_URL}{path}"
    print(f"\n{'='*60}")
    print(f"{method} {path}")
    print(f"{'='*60}")
    
    try:
        if method == "GET":
            response = requests.get(url)
        elif method == "POST":
            response = requests.post(url, json=data)
        elif method == "PUT":
            response = requests.put(url, json=data)
        elif method == "DELETE":
            response = requests.delete(url)
        else:
            print(f"Unknown method: {method}")
            return False
        
        print(f"Status: {response.status_code}")
        
        try:
            print(f"Response: {json.dumps(response.json(), indent=2)}")
        except:
            print(f"Response (text): {response.text[:200]}")
        
        if expected_status and response.status_code != expected_status:
            print(f"❌ Expected {expected_status}, got {response.status_code}")
            return False
        
        print("✅ Success")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Connection refused - is the server running?")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Run all endpoint tests"""
    print("Testing Assistant Backend API")
    print("="*60)
    
    tests = [
        # Health and info
        ("GET", "/health", None, 200),
        ("GET", "/", None, 200),
        
        # Settings
        ("GET", "/api/settings/features", None, 200),
        ("GET", "/api/settings/llm-provider", None, 200),
        ("GET", "/api/settings/tts-provider", None, 200),
        
        # Conversations (no trailing slash!)
        ("GET", "/api/conversations", None, 200),
        ("POST", "/api/conversations", {"title": "Test Conversation", "model": "gpt-4"}, 201),
        
        # Chat
        ("GET", "/api/voice/voices", None, 200),
        
        # Knowledge
        ("GET", "/api/rag/sources", None, 200),
        
        # Integrations
        ("GET", "/api/integrations/", None, 200),
    ]
    
    passed = 0
    failed = 0
    
    for method, path, data, expected in tests:
        if test_endpoint(method, path, data, expected):
            passed += 1
        else:
            failed += 1
    
    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
