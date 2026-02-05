#!/usr/bin/env python3
"""
Test script to verify IP extraction and request handling
"""

import requests
import json

WAF_URL = "http://localhost:8000"

def test_ip_extraction():
    """Test if IP extraction is working correctly"""
    print("Testing IP Extraction and Request Handling\n")
    print("=" * 60)
    
    # Test 1: Normal request without header (should use localhost)
    print("\n1. Testing request WITHOUT X-Forwarded-For header:")
    try:
        response = requests.get(f"{WAF_URL}/search?q=test1", timeout=5)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}")
        if response.status_code == 403:
            print("   ⚠️  BLOCKED - This might be expected if localhost is banned")
        else:
            print("   ✓ ALLOWED")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Test 2: Normal request with different IP header
    print("\n2. Testing request WITH X-Forwarded-For header (normal IP):")
    try:
        headers = {"X-Forwarded-For": "192.168.1.10"}
        response = requests.get(f"{WAF_URL}/search?q=test2", headers=headers, timeout=5)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}")
        if response.status_code == 403:
            print("   ✗ BLOCKED - This should be ALLOWED for normal requests!")
        else:
            print("   ✓ ALLOWED")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Test 3: Multiple requests from same IP (should work)
    print("\n3. Testing multiple requests from same IP (should be allowed):")
    try:
        headers = {"X-Forwarded-For": "192.168.1.20"}
        for i in range(3):
            response = requests.get(f"{WAF_URL}/search?q=normal{i}", headers=headers, timeout=5)
            print(f"   Request {i+1}: Status {response.status_code} - {'BLOCKED' if response.status_code == 403 else 'ALLOWED'}")
            if response.status_code == 403:
                print(f"      Response: {response.text[:100]}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Test 4: Check dashboard metrics
    print("\n4. Checking dashboard metrics:")
    try:
        response = requests.get(f"{WAF_URL}/api/metrics", timeout=5)
        if response.status_code == 200:
            metrics = response.json()
            print(f"   Total Requests: {metrics.get('total_requests', 0)}")
            print(f"   Allowed: {metrics.get('allowed_requests', 0)}")
            print(f"   Blocked: {metrics.get('blocked_requests', 0)}")
            print(f"   Active Banned IPs: {metrics.get('active_banned_ips', 0)}")
        else:
            print(f"   ✗ Could not fetch metrics: {response.status_code}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Test 5: Check recent logs
    print("\n5. Checking recent logs:")
    try:
        response = requests.get(f"{WAF_URL}/api/logs?limit=5", timeout=5)
        if response.status_code == 200:
            logs = response.json()
            print(f"   Found {len(logs)} recent log entries:")
            for log in logs[:3]:
                print(f"   - IP: {log.get('ip')}, Decision: {log.get('decision')}, Reason: {log.get('reason')}")
        else:
            print(f"   ✗ Could not fetch logs: {response.status_code}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    print("\n" + "=" * 60)
    print("\nIf all requests are being blocked:")
    print("1. Check if anomaly detection threshold is too low")
    print("2. Check if behavioral analysis is too aggressive")
    print("3. Check database for active bans")
    print("4. Try disabling features via dashboard toggles")

if __name__ == "__main__":
    test_ip_extraction()
