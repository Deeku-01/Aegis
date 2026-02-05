# Quick Attack Commands Reference

## 🚀 **Quick Start**

### Option 1: Run Python Simulation Script (Recommended)
```powershell
python simulate_attacks.py
```
This runs all attack phases automatically with narration.

### Option 2: Run PowerShell Script
```powershell
.\attack_commands.ps1
```

### Option 3: Run Individual Commands (see below)

---

## 📊 **NORMAL TRAFFIC**

```bash
# Normal search queries
curl http://localhost:8000/search?q=hello
curl http://localhost:8000/search?q=world
curl http://localhost:8000/search?q=test
curl http://localhost:8000/search?q=products
curl http://localhost:8000/search?q=about
```

**Expected:** ✅ Allowed (200 OK)

---

## 💉 **SQL INJECTION ATTACKS**

```bash
# Classic OR 1=1
curl "http://localhost:8000/search?q=' OR 1=1--"

# OR condition bypass
curl "http://localhost:8000/search?q=' OR '1'='1"

# UNION SELECT attack
curl "http://localhost:8000/search?q=union select"

# Comment-based bypass
curl "http://localhost:8000/search?q=admin'--"

# Time-based blind SQLi
curl "http://localhost:8000/search?q=sleep(5)"

# CPU-intensive SQLi
curl "http://localhost:8000/search?q=benchmark(1000000,md5('test'))"

# Destructive SQLi
curl "http://localhost:8000/search?q='; DROP TABLE users--"
```

**Expected:** 🔴 Blocked (403 Forbidden)

---

## 🎯 **XSS ATTACKS**

```bash
# Basic script tag
curl "http://localhost:8000/search?q=<script>alert('xss')</script>"

# Image onerror handler
curl "http://localhost:8000/search?q=<img src=x onerror=alert('xss')>"

# JavaScript protocol
curl "http://localhost:8000/search?q=javascript:alert('xss')"

# Cookie theft attempt
curl "http://localhost:8000/search?q=document.cookie"

# Body onload handler
curl "http://localhost:8000/search?q=<body onload=alert('xss')>"

# SVG onload handler
curl "http://localhost:8000/search?q=<svg onload=alert('xss')>"
```

**Expected:** 🔴 Blocked (403 Forbidden)

---

## ⚡ **RATE LIMIT FLOOD**

```bash
# Send 15 rapid requests (triggers rate limit after 10)
for i in {1..15}; do curl "http://localhost:8000/search?q=flood$i" & sleep 0.1; done
```

**PowerShell version:**
```powershell
for ($i=1; $i -le 15; $i++) {
    Invoke-WebRequest -Uri "http://localhost:8000/search?q=flood$i" -UseBasicParsing
    Start-Sleep -Milliseconds 100
}
```

**Expected:** 
- First 10: ✅ Allowed (200 OK)
- After 10: 🟡 Rate Limited (429 Too Many Requests)

---

## 🤖 **BOT BEHAVIOR SIMULATION**

```bash
# Rapid, repetitive requests (simulates bot)
for i in {1..20}; do curl "http://localhost:8000/search?q=test" & sleep 0.05; done
```

**PowerShell version:**
```powershell
for ($i=1; $i -le 20; $i++) {
    Invoke-WebRequest -Uri "http://localhost:8000/search?q=test" -UseBasicParsing
    Start-Sleep -Milliseconds 50
}
```

**Expected:** 🔴 Blocked by anomaly detection (403 Forbidden)

---

## 📮 **POST REQUEST ATTACKS**

```bash
# Normal POST login
curl -X POST http://localhost:8000/login -d "username=admin&password=password"

# SQL injection in POST data
curl -X POST http://localhost:8000/login -d "username=' OR 1=1--&password=anything"

# XSS in POST data
curl -X POST http://localhost:8000/login -d "username=<script>alert('xss')</script>&password=test"

# SQL injection in password field
curl -X POST http://localhost:8000/login -d "username=admin&password=' OR '1'='1"
```

**Expected:**
- Normal: ✅ Allowed (200 OK)
- Attacks: 🔴 Blocked (403 Forbidden)

---

## 🔀 **MIXED ATTACK VECTORS**

```bash
# SQLi + XSS combo
curl "http://localhost:8000/search?q=' OR 1=1--<script>alert('xss')</script>"

# Command injection + XSS
curl "http://localhost:8000/search?q=test; rm -rf<script>alert('xss')</script>"

# SQLi bypass + XSS
curl "http://localhost:8000/search?q=admin'--<img src=x onerror=alert(1)>"
```

**Expected:** 🔴 Blocked (403 Forbidden) - Multiple attack patterns detected

---

## 🎛️ **TESTING FEATURE TOGGLES**

```bash
# Disable rule engine
curl -X POST http://localhost:8000/api/toggle-feature \
  -H "Content-Type: application/json" \
  -d '{"feature": "rule_engine", "enabled": false}'

# Now SQL injection should pass through (if backend allows)
curl "http://localhost:8000/search?q=' OR 1=1--"

# Re-enable rule engine
curl -X POST http://localhost:8000/api/toggle-feature \
  -H "Content-Type: application/json" \
  -d '{"feature": "rule_engine", "enabled": true}'

# Now SQL injection should be blocked again
curl "http://localhost:8000/search?q=' OR 1=1--"
```

---

## 🚫 **MANUAL IP BANNING**

```bash
# Ban an IP manually
curl -X POST http://localhost:8000/api/ban-ip \
  -H "Content-Type: application/json" \
  -d '{"ip": "192.168.1.100", "reason": "manual_ban", "duration_seconds": 3600}'

# Unban an IP
curl -X POST http://localhost:8000/api/unban-ip \
  -H "Content-Type: application/json" \
  -d '{"ip": "192.168.1.100"}'
```

---

## 📊 **CHECK DASHBOARD METRICS**

```bash
# Get comprehensive metrics
curl http://localhost:8000/api/metrics

# Get recent logs
curl http://localhost:8000/api/logs?limit=20

# Get attack statistics
curl http://localhost:8000/api/attack-stats

# Get top offenders
curl http://localhost:8000/api/top-offenders

# Get traffic timeseries
curl http://localhost:8000/api/traffic-timeseries?minutes=5

# Get feature toggle states
curl http://localhost:8000/api/toggle-feature
```

---

## 🎬 **COMPLETE DEMO SEQUENCE**

Run these commands in sequence for a complete demo:

```bash
# 1. Normal traffic (5 requests)
curl http://localhost:8000/search?q=hello && sleep 0.3
curl http://localhost:8000/search?q=world && sleep 0.3
curl http://localhost:8000/search?q=test && sleep 0.3
curl http://localhost:8000/search?q=products && sleep 0.3
curl http://localhost:8000/search?q=about && sleep 2

# 2. SQL injection attacks (3 requests)
curl "http://localhost:8000/search?q=' OR 1=1--" && sleep 0.5
curl "http://localhost:8000/search?q=union select" && sleep 0.5
curl "http://localhost:8000/search?q=sleep(5)" && sleep 2

# 3. XSS attacks (3 requests)
curl "http://localhost:8000/search?q=<script>alert('xss')</script>" && sleep 0.5
curl "http://localhost:8000/search?q=javascript:alert('xss')" && sleep 0.5
curl "http://localhost:8000/search?q=document.cookie" && sleep 2

# 4. Rate limit flood (15 rapid requests)
for i in {1..15}; do curl "http://localhost:8000/search?q=flood$i" & sleep 0.1; done
sleep 3

# 5. Bot behavior (20 rapid requests)
for i in {1..20}; do curl "http://localhost:8000/search?q=bot$i" & sleep 0.05; done
sleep 2

echo "Demo complete! Check dashboard at http://localhost:8000/dashboard"
```

---

## 💡 **TIPS**

1. **Watch Dashboard Live:** Keep `http://localhost:8000/dashboard` open in browser
2. **Timing:** Add small delays (`sleep 0.3`) between requests to see updates clearly
3. **Rate Limits:** Default is 10 requests per 10 seconds - adjust in `config.yaml`
4. **Unban Localhost:** If you get banned, use the dashboard "Unban" button or API
5. **Multiple Terminals:** Run attacks from different terminals to see multiple IPs

---

## 🔍 **VERIFYING RESULTS**

After running attacks, verify:

```bash
# Check total blocked requests
curl http://localhost:8000/api/metrics | grep blocked

# Check attack types
curl http://localhost:8000/api/attack-stats

# Check banned IPs
curl http://localhost:8000/dashboard/bans

# View recent logs
curl http://localhost:8000/api/logs?limit=10
```

---

**Happy Testing! 🚀**
