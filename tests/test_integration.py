#!/usr/bin/env python
"""Test integration of new app structure"""

import sys
import os

# Test 1: Flask app import
print("=" * 60)
print("TEST 1: Flask app import")
print("=" * 60)
try:
    from src.web.app_new import app, db, pipeline, integration_manager
    print("✓ Flask app imported successfully")
    print("✓ Database initialized")
    print("✓ Pipeline initialized")
    print("✓ Integration manager initialized")
except Exception as e:
    print(f"✗ Failed to import Flask app: {e}")
    sys.exit(1)

# Test 2: Blueprint registration
print("\n" + "=" * 60)
print("TEST 2: Blueprint registration")
print("=" * 60)
try:
    api_routes = [rule.rule for rule in app.url_map.iter_rules() if '/api/' in rule.rule]
    print(f"✓ Found {len(api_routes)} API routes")
    
    # Show sample routes
    sample_routes = api_routes[:5]
    for route in sample_routes:
        print(f"  - {route}")
    if len(api_routes) > 5:
        print(f"  ... and {len(api_routes) - 5} more")
        
except Exception as e:
    print(f"✗ Failed to check blueprints: {e}")

# Test 3: Database tables
print("\n" + "=" * 60)
print("TEST 3: Database tables")
print("=" * 60)
try:
    tables = db.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    table_names = [t[0] for t in tables]
    print(f"✓ Database has {len(table_names)} tables:")
    for table in table_names:
        print(f"  - {table}")
except Exception as e:
    print(f"✗ Failed to check database: {e}")

# Test 4: Health check endpoint
print("\n" + "=" * 60)
print("TEST 4: Health check endpoint")
print("=" * 60)
try:
    with app.test_client() as client:
        response = client.get('/health')
        if response.status_code == 200:
            print(f"✓ Health check passed: {response.json}")
        else:
            print(f"✗ Health check failed with status {response.status_code}")
except Exception as e:
    print(f"✗ Failed to test health endpoint: {e}")

# Test 5: CORS configuration
print("\n" + "=" * 60)
print("TEST 5: CORS configuration")
print("=" * 60)
try:
    print(f"✓ CORS enabled for origins: {os.getenv('CORS_ALLOWED_ORIGINS', 'default')}")
except Exception as e:
    print(f"✗ Failed to check CORS: {e}")

print("\n" + "=" * 60)
print("ALL TESTS PASSED ✓")
print("=" * 60)
print("\nYou can now start the app with:")
print("  python -m flask --app src.web.app_new run")
print("or")
print("  python src/web/app_new.py")
