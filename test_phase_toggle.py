#!/usr/bin/env python3
"""
Test script to verify phase toggle functionality
"""

import requests
import json

WAF_URL = "http://localhost:8000"

def test_phase_toggle():
    print("=" * 60)
    print("Testing Phase Toggle Functionality")
    print("=" * 60)
    
    # Step 1: Check current phase states
    print("\n1. Checking current phase toggle states...")
    try:
        res = requests.get(f"{WAF_URL}/api/toggle-phase")
        phases = res.json()
        print(f"   Current phases: {json.dumps(phases, indent=2)}")
    except Exception as e:
        print(f"   Error: {e}")
        return
    
    # Step 2: Turn OFF SQL Injection phase
    print("\n2. Turning OFF SQL Injection phase...")
    try:
        res = requests.post(
            f"{WAF_URL}/api/toggle-phase",
            json={"phase": "phase_sqli", "enabled": False}
        )
        result = res.json()
        print(f"   Response: {json.dumps(result, indent=2)}")
        print(f"   phase_sqli should now be: False")
    except Exception as e:
        print(f"   Error: {e}")
        return
    
    # Step 3: Verify the toggle is OFF
    print("\n3. Verifying toggle state...")
    try:
        res = requests.get(f"{WAF_URL}/api/toggle-phase")
        phases = res.json()
        sqli_enabled = phases.get("phase_sqli", True)
        print(f"   phase_sqli enabled: {sqli_enabled}")
        if sqli_enabled is False:
            print("   ✓ Toggle is OFF correctly")
        else:
            print("   ✗ Toggle is still ON - this is the problem!")
    except Exception as e:
        print(f"   Error: {e}")
        return
    
    # Step 4: Send SQL injection attack
    print("\n4. Sending SQL injection attack...")
    try:
        res = requests.get(f"{WAF_URL}/search?q=' OR 1=1--", timeout=5)
        print(f"   Status Code: {res.status_code}")
        print(f"   Response: {res.text[:100]}")
        if res.status_code == 200:
            print("   ✓ Attack succeeded (phase bypass working)")
        elif res.status_code == 403:
            print("   ✗ Attack blocked (phase bypass NOT working)")
        else:
            print(f"   ? Unexpected status: {res.status_code}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Step 5: Turn ON SQL Injection phase
    print("\n5. Turning ON SQL Injection phase...")
    try:
        res = requests.post(
            f"{WAF_URL}/api/toggle-phase",
            json={"phase": "phase_sqli", "enabled": True}
        )
        print(f"   phase_sqli should now be: True")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Step 6: Send SQL injection attack again
    print("\n6. Sending SQL injection attack again (should be blocked)...")
    try:
        res = requests.get(f"{WAF_URL}/search?q=' OR 1=1--", timeout=5)
        print(f"   Status Code: {res.status_code}")
        if res.status_code == 403:
            print("   ✓ Attack blocked (phase protection working)")
        elif res.status_code == 200:
            print("   ✗ Attack succeeded (should be blocked)")
        else:
            print(f"   ? Unexpected status: {res.status_code}")
    except Exception as e:
        print(f"   Error: {e}")
    
    print("\n" + "=" * 60)
    print("Test Complete")
    print("=" * 60)

if __name__ == "__main__":
    test_phase_toggle()
