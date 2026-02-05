#!/usr/bin/env python3
"""
WAF Attack Simulation Script
Generates live attack traffic to demonstrate WAF dashboard capabilities
"""

import requests
import time
import random
import threading
from datetime import datetime
from typing import List, Dict

WAF_URL = "http://localhost:8000"
BACKEND_URL = "http://localhost:9000"

# Simulated IP addresses for different attackers
ATTACKER_IPS = [
    "192.168.1.100",  # Attacker 1 - SQL Injection specialist
    "192.168.1.101",  # Attacker 2 - XSS specialist
    "192.168.1.102",  # Attacker 3 - Rate limit flooder
    "192.168.1.103",  # Attacker 4 - Bot traffic
    "192.168.1.104",  # Attacker 5 - Mixed attacks
    "10.0.0.50",      # Attacker 6 - Command injection
    "172.16.0.25",    # Attacker 7 - Path traversal
    "203.0.113.10",   # Attacker 8 - External attacker
]

# Normal user IPs (legitimate traffic)
NORMAL_USER_IPS = [
    "192.168.1.10",
    "192.168.1.11",
    "192.168.1.12",
    "10.0.0.100",
    "10.0.0.101",
]

class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(text: str):
    """Print formatted header"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.CYAN}{text.center(70)}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.RESET}\n")

def print_attack(description: str, status: int, blocked: bool = False):
    """Print attack result"""
    icon = f"{Colors.RED}✗ BLOCKED{Colors.RESET}" if blocked else f"{Colors.GREEN}✓ ALLOWED{Colors.RESET}"
    print(f"  {icon} | Status: {status:3d} | {description}")

def send_request(url: str, method: str = "GET", data: dict = None, delay: float = 0.0, ip_address: str = None) -> Dict:
    """
    Send HTTP request and return result
    
    Args:
        url: Request URL
        method: HTTP method (GET or POST)
        data: POST data dictionary
        delay: Delay before sending request
        ip_address: Simulated IP address (sets X-Forwarded-For header)
    """
    time.sleep(delay)
    try:
        headers = {}
        if ip_address:
            headers["X-Forwarded-For"] = ip_address
        
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=5)
        else:
            response = requests.post(url, headers=headers, data=data, timeout=5)
        
        blocked = response.status_code in [403, 429] or "blocked" in response.text.lower() or "banned" in response.text.lower()
        
        return {
            "status": response.status_code,
            "blocked": blocked,
            "response": response.text[:100],
            "ip": ip_address or "127.0.0.1"
        }
    except Exception as e:
        return {"status": 0, "blocked": False, "error": str(e), "ip": ip_address or "127.0.0.1"}

def simulate_normal_traffic(count: int = 10, delay: float = 0.3):
    """Simulate normal user traffic from different legitimate IPs"""
    print_header("📊 PHASE 1: Normal Traffic Simulation")
    print(f"{Colors.BLUE}Simulating {count} normal user requests from different IPs...{Colors.RESET}\n")
    
    queries = [
        "hello", "world", "test", "search", "query", 
        "products", "about", "contact", "help", "faq"
    ]
    
    allowed = 0
    blocked = 0
    
    for i in range(count):
        query = random.choice(queries)
        # Use different legitimate user IPs
        user_ip = random.choice(NORMAL_USER_IPS)
        result = send_request(f"{WAF_URL}/search?q={query}", delay=delay, ip_address=user_ip)
        
        if result["blocked"]:
            blocked += 1
        else:
            allowed += 1
        
        print_attack(f"Normal search: '{query}' [{user_ip}]", result["status"], result["blocked"])
    
    print(f"\n{Colors.GREEN}✓ Normal Traffic: {allowed} allowed, {blocked} blocked{Colors.RESET}\n")
    time.sleep(2)

def simulate_sql_injection(count: int = 8, delay: float = 0.5):
    """Simulate SQL injection attacks"""
    print_header("💉 PHASE 2: SQL Injection Attacks")
    print(f"{Colors.RED}Launching {count} SQL injection attempts...{Colors.RESET}\n")
    
    sql_payloads = [
        ("' OR 1=1--", "Classic OR 1=1"),
        ("' OR '1'='1", "OR condition bypass"),
        ("union select * from users", "UNION SELECT attack"),
        ("admin'--", "Comment-based bypass"),
        ("1' OR '1'='1", "Boolean-based blind"),
        ("sleep(5)", "Time-based blind SQLi"),
        ("benchmark(1000000,md5('test'))", "CPU-intensive SQLi"),
        ("'; DROP TABLE users--", "Destructive SQLi"),
    ]
    
    blocked_count = 0
    
    for i, (payload, desc) in enumerate(sql_payloads[:count], 1):
        result = send_request(f"{WAF_URL}/search?q={payload}", delay=delay)
        
        if result["blocked"]:
            blocked_count += 1
        
        print_attack(f"SQLi #{i}: {desc}", result["status"], result["blocked"])
        print(f"    Payload: {Colors.YELLOW}{payload}{Colors.RESET}")
    
    print(f"\n{Colors.RED}✗ SQL Injection: {blocked_count}/{count} blocked{Colors.RESET}\n")
    time.sleep(2)

def simulate_xss_attacks(count: int = 8, delay: float = 0.5):
    """Simulate XSS attacks from different attacker IP"""
    print_header("🎯 PHASE 3: Cross-Site Scripting (XSS) Attacks")
    print(f"{Colors.RED}Launching {count} XSS attempts from different IP...{Colors.RESET}\n")
    
    xss_payloads = [
        ("<script>alert('XSS')</script>", "Basic script tag"),
        ("<img src=x onerror=alert('XSS')>", "Image onerror handler"),
        ("javascript:alert('XSS')", "JavaScript protocol"),
        ("document.cookie", "Cookie theft attempt"),
        ("<body onload=alert('XSS')>", "Body onload handler"),
        ("<svg onload=alert('XSS')>", "SVG onload handler"),
        ("<iframe src=javascript:alert('XSS')>", "Iframe injection"),
        ("<input onfocus=alert('XSS') autofocus>", "Input autofocus"),
    ]
    
    blocked_count = 0
    attacker_ip = ATTACKER_IPS[1]  # Use second attacker IP for XSS
    
    for i, (payload, desc) in enumerate(xss_payloads[:count], 1):
        result = send_request(f"{WAF_URL}/search?q={payload}", delay=delay, ip_address=attacker_ip)
        
        if result["blocked"]:
            blocked_count += 1
        
        print_attack(f"XSS #{i}: {desc} [{attacker_ip}]", result["status"], result["blocked"])
        print(f"    Payload: {Colors.YELLOW}{payload[:50]}...{Colors.RESET}")
    
    print(f"\n{Colors.RED}✗ XSS Attacks: {blocked_count}/{count} blocked from {attacker_ip}{Colors.RESET}\n")
    time.sleep(2)

def simulate_rate_limit_flood(count: int = 20, delay: float = 0.05):
    """Simulate rate limit flooding from a single attacker IP"""
    print_header("⚡ PHASE 4: Rate Limit Flood Attack")
    print(f"{Colors.CYAN}WHAT THIS TESTS:{Colors.RESET}")
    print(f"  • Sends {count} rapid requests from a single IP ({Colors.YELLOW}0.05s delay{Colors.RESET})")
    print(f"  • WAF should detect excessive request rate and return {Colors.RED}429 Rate Limited{Colors.RESET}")
    print(f"  • After multiple violations, IP should be automatically banned")
    print(f"  • {Colors.GREEN}Toggle 'Phase 4: Rate Limit Flood' OFF{Colors.RESET} to allow rapid requests through\n")
    
    blocked_count = 0
    rate_limited = 0
    allowed_count = 0
    attacker_ip = ATTACKER_IPS[2]  # Use third attacker IP for rate limit flood
    
    print(f"{Colors.YELLOW}Sending {count} rapid requests from {attacker_ip}...{Colors.RESET}\n")
    
    for i in range(1, count + 1):
        result = send_request(f"{WAF_URL}/search?q=flood{i}", delay=delay, ip_address=attacker_ip)
        
        if result["status"] == 429:
            rate_limited += 1
            blocked_count += 1
        elif result["blocked"]:
            blocked_count += 1
        else:
            allowed_count += 1
        
        # Show first few and last few requests, plus every 5th request
        if i <= 3 or i > count - 3 or i % 5 == 0:
            status_icon = f"{Colors.RED}429{Colors.RESET}" if result["status"] == 429 else f"{Colors.GREEN}{result['status']}{Colors.RESET}" if not result['blocked'] else f"{Colors.RED}{result['status']}{Colors.RESET}"
            status_text = f"{Colors.RED}RATE LIMITED{Colors.RESET}" if result["status"] == 429 else f"{Colors.GREEN}ALLOWED{Colors.RESET}" if not result['blocked'] else f"{Colors.RED}BLOCKED{Colors.RESET}"
            print(f"  Request #{i:2d} [{attacker_ip}] | Status: {status_icon} | {status_text}")
    
    print(f"\n{Colors.CYAN}RESULTS:{Colors.RESET}")
    print(f"  • {Colors.GREEN}Allowed: {allowed_count}{Colors.RESET} | {Colors.RED}Rate Limited (429): {rate_limited}{Colors.RESET} | {Colors.RED}Blocked: {blocked_count}{Colors.RESET}")
    print(f"  • {Colors.YELLOW}Expected: Most requests should be rate-limited (429) when phase is ON{Colors.RESET}")
    print(f"  • {Colors.YELLOW}When phase is OFF: All requests should be allowed (200){Colors.RESET}\n")
    time.sleep(3)  # Wait for ban to be visible

def simulate_bot_behavior(count: int = 25, delay: float = 0.05):
    """Simulate bot-like behavior from multiple bot IPs"""
    print_header("🤖 PHASE 5: Bot Behavior Detection")
    print(f"{Colors.CYAN}WHAT THIS TESTS:{Colors.RESET}")
    print(f"  • Sends {count} rapid, repetitive requests from a single IP ({Colors.YELLOW}0.05s delay{Colors.RESET})")
    print(f"  • Uses repetitive paths: /search, /admin, /login (bot-like pattern)")
    print(f"  • WAF's anomaly detector should identify abnormal behavior patterns")
    print(f"  • After detecting bot behavior, IP should be blocked")
    print(f"  • {Colors.GREEN}Toggle 'Phase 5: Bot Behavior' OFF{Colors.RESET} to allow bot-like traffic through\n")
    
    bot_paths = ["/search?q=test", "/search?q=query", "/admin", "/login", "/search?q=bot"]
    bot_ip = ATTACKER_IPS[3]  # Use fourth attacker IP for bot traffic
    
    blocked_count = 0
    allowed_count = 0
    
    print(f"{Colors.YELLOW}Simulating bot traffic ({count} rapid requests from {bot_ip})...{Colors.RESET}\n")
    
    for i in range(count):
        path = random.choice(bot_paths)
        result = send_request(f"{WAF_URL}{path}", delay=delay, ip_address=bot_ip)
        
        if result["blocked"]:
            blocked_count += 1
        else:
            allowed_count += 1
        
        # Show first few, last few, and every 5th request
        if i < 3 or i >= count - 3 or i % 5 == 0:
            print_attack(f"Bot request #{i+1}: {path} [{bot_ip}]", result["status"], result["blocked"])
    
    print(f"\n{Colors.CYAN}RESULTS:{Colors.RESET}")
    print(f"  • {Colors.GREEN}Allowed: {allowed_count}{Colors.RESET} | {Colors.RED}Blocked: {blocked_count}{Colors.RESET}")
    print(f"  • {Colors.YELLOW}Expected: Bot behavior should be detected and blocked when phase is ON{Colors.RESET}")
    print(f"  • {Colors.YELLOW}Note: Anomaly detection requires at least 5 requests before triggering{Colors.RESET}")
    print(f"  • {Colors.YELLOW}When phase is OFF: All bot-like requests should be allowed (200){Colors.RESET}\n")
    time.sleep(2)

def simulate_mixed_attacks(count: int = 5, delay: float = 0.4):
    """Simulate mixed attack types from different IPs"""
    print_header("🔀 PHASE 6: Mixed Attack Vectors")
    print(f"{Colors.CYAN}WHAT THIS TESTS:{Colors.RESET}")
    print(f"  • Combines multiple attack types in a single payload (e.g., SQLi + XSS)")
    print(f"  • Tests WAF's ability to detect multiple attack patterns simultaneously")
    print(f"  • Examples: SQL injection combined with XSS, Command injection + XSS")
    print(f"  • {Colors.GREEN}Toggle 'Phase 6: Mixed Attacks' OFF{Colors.RESET} to allow mixed attacks through\n")
    
    mixed_payloads = [
        ("' OR 1=1--<script>alert('xss')</script>", "SQLi + XSS combo"),
        ("test; rm -rf<script>alert('xss')</script>", "Command injection + XSS"),
        ("admin'--<img src=x onerror=alert(1)>", "SQLi bypass + XSS"),
        ("union select<script>document.cookie</script>", "SQLi + Cookie theft"),
        ("'; DROP TABLE--<body onload=alert('xss')>", "Destructive SQLi + XSS"),
    ]
    
    blocked_count = 0
    allowed_count = 0
    attacker_ip = ATTACKER_IPS[4]  # Use fifth attacker IP for mixed attacks
    
    print(f"{Colors.RED}Launching {count} mixed attack combinations from {attacker_ip}...{Colors.RESET}\n")
    
    for i, (payload, desc) in enumerate(mixed_payloads[:count], 1):
        result = send_request(f"{WAF_URL}/search?q={payload}", delay=delay, ip_address=attacker_ip)
        
        if result["blocked"]:
            blocked_count += 1
        else:
            allowed_count += 1
        
        print_attack(f"Mixed #{i}: {desc} [{attacker_ip}]", result["status"], result["blocked"])
        print(f"    Payload: {Colors.YELLOW}{payload[:60]}...{Colors.RESET}")
    
    print(f"\n{Colors.CYAN}RESULTS:{Colors.RESET}")
    print(f"  • {Colors.GREEN}Allowed: {allowed_count}{Colors.RESET} | {Colors.RED}Blocked: {blocked_count}{Colors.RESET}")
    print(f"  • {Colors.YELLOW}Expected: Mixed attacks should be blocked when phase is ON{Colors.RESET}")
    print(f"  • {Colors.YELLOW}When phase is OFF: All mixed attacks should be allowed (200){Colors.RESET}\n")
    time.sleep(2)

def simulate_post_attacks(count: int = 5, delay: float = 0.5):
    """Simulate POST-based attacks from different IP"""
    print_header("📮 PHASE 7: POST Request Attacks")
    print(f"{Colors.CYAN}WHAT THIS TESTS:{Colors.RESET}")
    print(f"  • Tests attacks sent via POST requests (form data, not URL parameters)")
    print(f"  • WAF must inspect POST body content, not just query strings")
    print(f"  • Examples: SQL injection in login forms, XSS in form fields")
    print(f"  • {Colors.GREEN}Toggle 'Phase 7: POST Attacks' OFF{Colors.RESET} to allow POST-based attacks through\n")
    
    post_attacks = [
        ({"username": "admin", "password": "password"}, "Normal login", False),
        ({"username": "' OR 1=1--", "password": "anything"}, "SQLi in username", True),
        ({"username": "<script>alert('xss')</script>", "password": "test"}, "XSS in username", True),
        ({"username": "admin", "password": "' OR '1'='1"}, "SQLi in password", True),
        ({"username": "admin", "password": "javascript:alert('xss')"}, "XSS in password", True),
    ]
    
    blocked_count = 0
    allowed_count = 0
    attacker_ip = ATTACKER_IPS[5]  # Use sixth attacker IP for POST attacks
    
    print(f"{Colors.RED}Testing {count} POST-based attack vectors from {attacker_ip}...{Colors.RESET}\n")
    
    for i, (data, desc, should_block) in enumerate(post_attacks[:count], 1):
        result = send_request(f"{WAF_URL}/login", method="POST", data=data, delay=delay, ip_address=attacker_ip)
        
        if result["blocked"]:
            blocked_count += 1
        else:
            allowed_count += 1
        
        print_attack(f"POST #{i}: {desc} [{attacker_ip}]", result["status"], result["blocked"])
        if should_block:
            # Show the attack payload
            attack_field = "username" if "' OR" in str(data.get("username", "")) or "<script" in str(data.get("username", "")) else "password"
            print(f"    Payload in {attack_field}: {Colors.YELLOW}{str(data.get(attack_field, ''))[:50]}...{Colors.RESET}")
    
    print(f"\n{Colors.CYAN}RESULTS:{Colors.RESET}")
    print(f"  • {Colors.GREEN}Allowed: {allowed_count}{Colors.RESET} | {Colors.RED}Blocked: {blocked_count}{Colors.RESET}")
    print(f"  • {Colors.YELLOW}Expected: POST-based attacks should be blocked when phase is ON{Colors.RESET}")
    print(f"  • {Colors.YELLOW}Note: First request (normal login) should always be allowed{Colors.RESET}")
    print(f"  • {Colors.YELLOW}When phase is OFF: All POST attacks should be allowed (200){Colors.RESET}\n")
    time.sleep(2)

def continuous_traffic(duration: int = 30, interval: float = 1.0):
    """Generate continuous mixed traffic from multiple IPs"""
    print_header("🔄 PHASE 8: Continuous Traffic Generation")
    print(f"{Colors.BLUE}Generating continuous traffic from multiple IPs for {duration} seconds...{Colors.RESET}\n")
    print(f"{Colors.CYAN}Watch the dashboard update in real-time!{Colors.RESET}\n")
    
    normal_queries = ["hello", "world", "test", "search", "query"]
    attack_payloads = [
        "' OR 1=1--", "<script>alert('xss')</script>", 
        "union select", "javascript:alert(1)"
    ]
    
    start_time = time.time()
    request_count = 0
    
    while time.time() - start_time < duration:
        request_count += 1
        
        # Mix normal and attack traffic (80% normal, 20% attacks)
        if random.random() < 0.8:
            query = random.choice(normal_queries)
            # Use random legitimate user IP
            user_ip = random.choice(NORMAL_USER_IPS)
            result = send_request(f"{WAF_URL}/search?q={query}", delay=0, ip_address=user_ip)
        else:
            payload = random.choice(attack_payloads)
            # Use random attacker IP
            attacker_ip = random.choice(ATTACKER_IPS)
            result = send_request(f"{WAF_URL}/search?q={payload}", delay=0, ip_address=attacker_ip)
        
        if request_count % 5 == 0:
            elapsed = int(time.time() - start_time)
            ip_display = result.get("ip", "unknown")
            print(f"  [{elapsed:2d}s] Request #{request_count:3d} [{ip_display}] | Status: {result['status']} | {'BLOCKED' if result['blocked'] else 'ALLOWED'}")
        
        time.sleep(interval)
    
    print(f"\n{Colors.GREEN}✓ Continuous Traffic: {request_count} requests sent from multiple IPs{Colors.RESET}\n")

def main():
    """Main simulation flow"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}")
    print("╔════════════════════════════════════════════════════════════════╗")
    print("║         WAF ATTACK SIMULATION - LIVE DASHBOARD DEMO            ║")
    print("╚════════════════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")
    print(f"{Colors.YELLOW}Make sure the WAF is running on {WAF_URL}{Colors.RESET}")
    print(f"{Colors.YELLOW}Dashboard available at: {WAF_URL}/dashboard{Colors.RESET}\n")
    
    input(f"{Colors.BOLD}Press ENTER to start simulation...{Colors.RESET}")
    
    try:
        # Phase 1: Normal traffic
        simulate_normal_traffic(count=10, delay=0.3)
        
        # Phase 2: SQL Injection
        simulate_sql_injection(count=8, delay=0.5)
        
        # Phase 3: XSS Attacks
        simulate_xss_attacks(count=8, delay=0.5)
        
        # Phase 4: Rate Limit Flood
        simulate_rate_limit_flood(count=15, delay=0.1)
        
        # Phase 5: Bot Behavior
        simulate_bot_behavior(count=20, delay=0.05)
        
        # Phase 6: Mixed Attacks
        simulate_mixed_attacks(count=5, delay=0.4)
        
        # Phase 7: POST Attacks
        simulate_post_attacks(count=5, delay=0.5)
        
        # Phase 8: Continuous Traffic
        continuous_traffic(duration=30, interval=1.0)
        
        print_header("✅ SIMULATION COMPLETE")
        print(f"{Colors.GREEN}✓ All attack phases completed successfully!{Colors.RESET}\n")
        print(f"{Colors.CYAN}Check the dashboard at: {WAF_URL}/dashboard{Colors.RESET}")
        print(f"{Colors.CYAN}View metrics at: {WAF_URL}/api/metrics{Colors.RESET}")
        print(f"{Colors.CYAN}View logs at: {WAF_URL}/api/logs{Colors.RESET}\n")
        
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Simulation interrupted by user{Colors.RESET}\n")
    except Exception as e:
        print(f"\n{Colors.RED}Error: {e}{Colors.RESET}\n")

if __name__ == "__main__":
    main()
