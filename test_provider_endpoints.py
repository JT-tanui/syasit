#!/usr/bin/env python3
"""
Test script to verify provider model endpoints work correctly
"""
import requests
import json
import sys

BASE_URL = "http://localhost:5001"
PROFILE_ID = "default"

def test_endpoint(method, endpoint, data=None, headers=None):
    """Helper to test an endpoint"""
    if headers is None:
        headers = {}
    
    headers['X-Profile-ID'] = PROFILE_ID
    
    url = f"{BASE_URL}{endpoint}"
    print(f"\n{'='*60}")
    print(f"Testing: {method} {endpoint}")
    print(f"{'='*60}")
    
    try:
        if method == 'GET':
            resp = requests.get(url, headers=headers, timeout=10)
        elif method == 'POST':
            resp = requests.post(url, json=data, headers=headers, timeout=10)
        elif method == 'PATCH':
            resp = requests.patch(url, json=data, headers=headers, timeout=10)
        else:
            print(f"Unknown method: {method}")
            return False
        
        print(f"Status: {resp.status_code}")
        try:
            body = resp.json()
            print(f"Response: {json.dumps(body, indent=2)}")
        except:
            print(f"Response: {resp.text}")
        
        return resp.status_code in [200, 201, 204]
    except Exception as e:
        print(f"Error: {e}")
        return False


def main():
    print("Testing Provider Selector API Endpoints")
    print("="*60)
    
    # Test 1: Get LLM provider settings
    print("\n1. Testing GET /api/settings/llm-provider")
    test_endpoint('GET', '/api/settings/llm-provider')
    
    # Test 2: Update LLM provider
    print("\n2. Testing PATCH /api/settings/llm-provider")
    test_endpoint('PATCH', '/api/settings/llm-provider', {
        'provider': 'ollama',
        'model': ''
    })
    
    # Test 3: Get TTS provider settings
    print("\n3. Testing GET /api/settings/tts-provider")
    test_endpoint('GET', '/api/settings/tts-provider')
    
    # Test 4: Update TTS provider
    print("\n4. Testing PATCH /api/settings/tts-provider")
    test_endpoint('PATCH', '/api/settings/tts-provider', {
        'provider': 'supertonic',
        'model': ''
    })
    
    # Test 5: Get models for ollama
    print("\n5. Testing GET /api/settings/models?provider=ollama")
    test_endpoint('GET', '/api/settings/models?provider=ollama')
    
    # Test 6: Check API key status for openai
    print("\n6. Testing GET /api/settings/api-key/openai/status")
    test_endpoint('GET', '/api/settings/api-key/openai/status')
    
    # Test 7: Check API key status for anthropic
    print("\n7. Testing GET /api/settings/api-key/anthropic/status")
    test_endpoint('GET', '/api/settings/api-key/anthropic/status')
    
    print("\n" + "="*60)
    print("Testing complete!")


if __name__ == '__main__':
    main()
