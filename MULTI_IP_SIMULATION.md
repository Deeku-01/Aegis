# Multi-IP Attack Simulation Guide

## 🔧 **Problem Solved**

Previously, all requests came from `127.0.0.1` (localhost), causing:
- All requests to be tracked under one IP
- Rate limiting to affect all traffic
- Difficulty distinguishing between different attackers
- IP bans affecting all test traffic

## ✅ **Solution Implemented**

### 1. **IP Extraction from Headers**
Created `app/utils/ip_extractor.py` that:
- Checks `X-Forwarded-For` header first (standard proxy header)
- Falls back to `X-Real-IP` header (nginx-style)
- Finally uses direct connection IP (`request.client.host`)
- Allows simulation of different source IPs via headers

### 2. **Updated All IP Extraction Points**
Modified these files to use the new IP extractor:
- `app/proxy.py` - Main request handler
- `app/middleware/rate_limiter.py` - Rate limiting
- `app/middleware/behaviour.py` - Behavioral tracking
- `app/main.py` - Exception handler

### 3. **Enhanced Simulation Script**
Updated `simulate_attacks.py` to:
- Send requests with `X-Forwarded-For` header
- Use different IP addresses for different attack types
- Distinguish between legitimate users and attackers

## 📋 **IP Address Assignments**

### **Attacker IPs** (for attack simulation)
```python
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
```

### **Normal User IPs** (for legitimate traffic)
```python
NORMAL_USER_IPS = [
    "192.168.1.10",
    "192.168.1.11",
    "192.168.1.12",
    "10.0.0.100",
    "10.0.0.101",
]
```

## 🎯 **How It Works**

### **Request Flow:**
1. Simulation script sends request with `X-Forwarded-For: 192.168.1.100`
2. WAF extracts IP using `get_client_ip(request)`
3. IP is used for:
   - Ban checking
   - Rate limiting (per IP)
   - Behavioral tracking (per IP)
   - Logging

### **Example:**
```python
# SQL injection from attacker IP
result = send_request(
    f"{WAF_URL}/search?q=' OR 1=1--",
    ip_address="192.168.1.100"  # Sets X-Forwarded-For header
)
```

## 📊 **Dashboard Benefits**

Now the dashboard will show:
- **Multiple IPs** in Top Offenders panel
- **Different violation counts** per IP
- **IP-specific bans** (one IP banned doesn't affect others)
- **Per-IP rate limiting** (each attacker tracked separately)
- **Better analytics** showing attack distribution by IP

## 🚀 **Usage**

### **Run Simulation:**
```powershell
python simulate_attacks.py
```

### **What You'll See:**
- Normal traffic from multiple user IPs (192.168.1.10-12, etc.)
- SQL injection attacks from 192.168.1.100
- XSS attacks from 192.168.1.101
- Rate limit floods from 192.168.1.102
- Bot traffic from 192.168.1.103
- Mixed attacks from 192.168.1.104
- Each IP tracked separately in dashboard

### **Manual Testing:**
```bash
# Test with specific IP
curl -H "X-Forwarded-For: 192.168.1.100" \
     "http://localhost:8000/search?q=' OR 1=1--"

# Normal request from different IP
curl -H "X-Forwarded-For: 192.168.1.10" \
     "http://localhost:8000/search?q=hello"
```

## 🔍 **Verification**

After running simulation, check dashboard:
1. **Top Offenders Panel** - Should show multiple IPs
2. **Live Attack Feed** - IPs should vary
3. **Metrics** - Multiple banned IPs
4. **Rate Limiting** - Each IP tracked separately

## 🛠️ **Technical Details**

### **IP Extraction Priority:**
1. `X-Forwarded-For` header (first IP if multiple)
2. `X-Real-IP` header
3. `request.client.host` (direct connection)
4. `"unknown"` (fallback)

### **Code Changes:**
- **New file:** `app/utils/ip_extractor.py`
- **Modified:** 5 files to use new IP extractor
- **Enhanced:** `simulate_attacks.py` with IP simulation

## ✅ **Benefits**

1. ✅ **No more localhost ban issues** - Each test uses different IP
2. ✅ **Realistic simulation** - Multiple attackers, multiple users
3. ✅ **Better testing** - Rate limits work per IP
4. ✅ **Dashboard clarity** - See which IPs are attacking
5. ✅ **Production-ready** - Works with real proxy headers

---

**Now you can simulate realistic multi-attacker scenarios!** 🎯
