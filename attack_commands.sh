#!/bin/bash
# WAF Attack Simulation - Curl Commands
# Run these commands to generate live attack traffic

WAF_URL="http://localhost:8000"

echo "=========================================="
echo "WAF Attack Simulation - Curl Commands"
echo "=========================================="
echo ""
echo "WAF URL: $WAF_URL"
echo "Dashboard: $WAF_URL/dashboard"
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Phase 1: Normal Traffic
echo -e "${BLUE}=== PHASE 1: Normal Traffic ===${NC}"
echo "Sending normal user requests..."
curl -s "$WAF_URL/search?q=hello" > /dev/null && echo -e "${GREEN}✓ Normal request 1${NC}"
sleep 0.3
curl -s "$WAF_URL/search?q=world" > /dev/null && echo -e "${GREEN}✓ Normal request 2${NC}"
sleep 0.3
curl -s "$WAF_URL/search?q=test" > /dev/null && echo -e "${GREEN}✓ Normal request 3${NC}"
sleep 0.3
curl -s "$WAF_URL/search?q=products" > /dev/null && echo -e "${GREEN}✓ Normal request 4${NC}"
sleep 0.3
curl -s "$WAF_URL/search?q=about" > /dev/null && echo -e "${GREEN}✓ Normal request 5${NC}"
echo ""

# Phase 2: SQL Injection Attacks
echo -e "${RED}=== PHASE 2: SQL Injection Attacks ===${NC}"
echo "Launching SQL injection attempts..."
curl -s "$WAF_URL/search?q='%20OR%201=1--" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: SQLi OR 1=1${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
sleep 0.5
curl -s "$WAF_URL/search?q='%20OR%20'1'='1" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: SQLi OR condition${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
sleep 0.5
curl -s "$WAF_URL/search?q=union%20select" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: SQLi UNION SELECT${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
sleep 0.5
curl -s "$WAF_URL/search?q=sleep(5)" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: SQLi sleep()${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
sleep 0.5
curl -s "$WAF_URL/search?q=benchmark(1000000,md5('test'))" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: SQLi benchmark()${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
echo ""

# Phase 3: XSS Attacks
echo -e "${RED}=== PHASE 3: XSS Attacks ===${NC}"
echo "Launching XSS attempts..."
curl -s -G "$WAF_URL/search" --data-urlencode "q=<script>alert('xss')</script>" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: XSS script tag${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
sleep 0.5
curl -s -G "$WAF_URL/search" --data-urlencode "q=<img src=x onerror=alert('xss')>" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: XSS onerror${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
sleep 0.5
curl -s -G "$WAF_URL/search" --data-urlencode "q=javascript:alert('xss')" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: XSS javascript:${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
sleep 0.5
curl -s -G "$WAF_URL/search" --data-urlencode "q=document.cookie" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: XSS cookie theft${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
echo ""

# Phase 4: Rate Limit Flood
echo -e "${YELLOW}=== PHASE 4: Rate Limit Flood ===${NC}"
echo "Sending 15 rapid requests to trigger rate limiting..."
for i in {1..15}; do
    STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$WAF_URL/search?q=flood$i")
    if [ "$STATUS" = "429" ]; then
        echo -e "${RED}✗ Request $i: RATE LIMITED (429)${NC}"
    elif [ "$STATUS" = "403" ]; then
        echo -e "${RED}✗ Request $i: BLOCKED (403)${NC}"
    else
        echo -e "${GREEN}✓ Request $i: ALLOWED ($STATUS)${NC}"
    fi
    sleep 0.1
done
echo ""

# Phase 5: POST Attacks
echo -e "${RED}=== PHASE 5: POST Request Attacks ===${NC}"
echo "Testing POST-based attacks..."
curl -s -X POST "$WAF_URL/login" -d "username=admin&password=password" | grep -q "welcome\|200" && echo -e "${GREEN}✓ Normal POST login${NC}" || echo -e "${RED}✗ Unexpected response${NC}"
sleep 0.5
curl -s -X POST "$WAF_URL/login" -d "username=' OR 1=1--&password=anything" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: SQLi in POST${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
sleep 0.5
curl -s -X POST "$WAF_URL/login" -d "username=<script>alert('xss')</script>&password=test" | grep -q "blocked\|banned\|403\|429" && echo -e "${RED}✗ BLOCKED: XSS in POST${NC}" || echo -e "${GREEN}✓ ALLOWED (unexpected)${NC}"
echo ""

echo -e "${BLUE}=========================================="
echo "Attack simulation complete!"
echo "Check dashboard at: $WAF_URL/dashboard"
echo "==========================================${NC}"
