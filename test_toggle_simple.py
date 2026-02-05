#!/usr/bin/env python3
"""
Simple test to verify phase toggle works
"""

import requests
import json

WAF_URL = "http://localhost:8000"

print("=" * 70)
print("PHASE TOGGLE TEST - Simple Verification")
print("=" * 70)

# Step 1: Check initial state
print("\n1. Checking initial phase states...")
res = requests.get(f"{WAF_URL}/api/toggle-phase")
phases = res.json()
print(f"   phase_sqli: {phases.get('phase_sqli')} (type: {type(phases.get('phase_sqli'))})")

# Step 2: Turn OFF SQL injection phase
print("\n2. Turning OFF SQL Injection phase...")
res = requests.post(
    f"{WAF_URL}/api/toggle-phase",
    json={"phase": "phase_sqli", "enabled": False}
)
result = res.json()
print(f"   Response: {json.dumps(result, indent=2)}")

# Step 3: Verify it's OFF
print("\n3. Verifying toggle is OFF...")
res = requests.get(f"{WAF_URL}/api/toggle-phase")
phases = res.json()
sqli_value = phases.get("phase_sqli")
print(f"   phase_sqli value: {sqli_value}")
print(f"   Type: {type(sqli_value)}")
print(f"   Is False?: {sqli_value is False}")
print(f"   == False?: {sqli_value == False}")
print(f"   bool(): {bool(sqli_value)}")
print(f"   not bool(): {not bool(sqli_value)}")

if sqli_value is False:
    print("   ✓ Toggle is OFF (False)")
else:
    print(f"   ✗ Toggle is NOT False! Value: {sqli_value}, Type: {type(sqli_value)}")
    print("   This is the problem!")

# Step 4: Test SQL injection attack
print("\n4. Testing SQL injection attack (should succeed if toggle is OFF)...")
try:
    res = requests.get(f"{WAF_URL}/search?q=' OR 1=1--", timeout=5)
    print(f"   Status Code: {res.status_code}")
    print(f"   Response (first 100 chars): {res.text[:100]}")
    
    if res.status_code == 200:
        print("   ✓ Attack SUCCEEDED (toggle is working correctly)")
    elif res.status_code == 403:
        print("   ✗ Attack BLOCKED (toggle is NOT working - should be allowed)")
        print("   Check WAF server console for [WAF DEBUG] messages")
    else:
        print(f"   ? Unexpected status: {res.status_code}")
except Exception as e:
    print(f"   Error: {e}")

print("\n" + "=" * 70)
print("Check WAF server console for [WAF DEBUG] messages to see what's happening")
print("=" * 70)
