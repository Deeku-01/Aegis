# Fixes Applied for Request Blocking Issue

## 🔍 **Problem Identified**

All requests from different IPs were being blocked due to:

1. **Anomaly Detector Too Aggressive**
   - Baseline training data was too narrow (exact values: [1, 0.1, 100, 10, 0.0])
   - Running on first request from new IPs (no pattern established)
   - Threshold too low (0.65)

2. **Header Count Differences**
   - X-Forwarded-For header increases header count
   - Different header counts trigger anomaly detection

3. **No Minimum Request Threshold**
   - Anomaly detection ran immediately on first request
   - No chance for IPs to establish normal patterns

## ✅ **Fixes Applied**

### 1. **Updated Anomaly Detector Baseline** (`app/middleware/anomaly.py`)
   - Changed from narrow baseline to realistic varied patterns
   - Now includes varied normal traffic:
     - rpm: 1-4 requests per minute
     - uri_entropy: 0.1-0.5 (varied)
     - payload_size: 0-200 bytes (GET/POST)
     - header_count: 8-15 headers
     - error_ratio: 0-20%
   - Increased contamination from 0.05 to 0.1 (less sensitive)

### 2. **Added Minimum Request Threshold** (`app/proxy.py`)
   - Anomaly detection now requires **at least 5 requests** before checking
   - Prevents false positives on first requests from new IPs
   - Allows legitimate users to establish normal patterns

### 3. **Increased Anomaly Threshold** (`config.yaml`)
   - Changed from 0.65 to 0.75
   - Reduces false positives
   - Only blocks truly anomalous behavior

## 🧪 **Testing**

Run the test script to verify fixes:

```powershell
python test_ip_extraction.py
```

This will:
- Test requests with and without X-Forwarded-For header
- Check if normal requests are allowed
- Show current metrics and logs
- Help identify any remaining issues

## 🎯 **Expected Behavior Now**

### **Normal Requests:**
- ✅ First request from new IP: **ALLOWED** (anomaly check skipped)
- ✅ Multiple requests from same IP: **ALLOWED** (if under rate limit)
- ✅ Requests with X-Forwarded-For header: **ALLOWED** (IP extracted correctly)

### **Attack Requests:**
- 🔴 SQL Injection: **BLOCKED** (rule engine)
- 🔴 XSS: **BLOCKED** (rule engine)
- 🟡 Rate Limit Flood: **BLOCKED** (rate limiter after 10 requests)
- 🔴 Bot Traffic: **BLOCKED** (anomaly detection after 5+ requests if truly anomalous)

## 🔧 **If Still Having Issues**

### **Option 1: Disable Anomaly Detection Temporarily**
Edit `config.yaml`:
```yaml
anomaly:
  enabled: false  # Disable to test other features
  threshold: 0.75
```

Or use dashboard toggle to disable "Bot Detection" and "Behavioral Analysis"

### **Option 2: Clear All Bans**
```python
# Run in Python console
import sqlite3
conn = sqlite3.connect('data/waf.db')
conn.execute('DELETE FROM bans')
conn.commit()
conn.close()
```

### **Option 3: Increase Minimum Request Threshold**
Edit `app/proxy.py` line 78:
```python
if features["rpm"] >= 10:  # Increase from 5 to 10
```

### **Option 4: Further Increase Anomaly Threshold**
Edit `config.yaml`:
```yaml
anomaly:
  threshold: 0.85  # Even more conservative
```

## 📊 **Verification Steps**

1. **Check if requests are being allowed:**
   ```bash
   curl -H "X-Forwarded-For: 192.168.1.10" "http://localhost:8000/search?q=test"
   ```
   Should return 200 OK

2. **Check dashboard metrics:**
   ```bash
   curl http://localhost:8000/api/metrics
   ```
   Should show allowed requests increasing

3. **Check logs:**
   ```bash
   curl http://localhost:8000/api/logs?limit=10
   ```
   Should show mix of "allowed" and "blocked" decisions

4. **Run simulation:**
   ```powershell
   python simulate_attacks.py
   ```
   Normal requests should be allowed, attacks should be blocked

## 🎯 **Key Changes Summary**

| Component | Before | After |
|-----------|--------|-------|
| Anomaly Baseline | Narrow [1, 0.1, 100, 10, 0.0] | Varied realistic patterns |
| Min Requests | 0 (checks immediately) | 5 (allows pattern establishment) |
| Threshold | 0.65 | 0.75 |
| Contamination | 0.05 | 0.1 |

---

**The fixes ensure that:**
- ✅ Normal requests are allowed
- ✅ New IPs can make requests without immediate blocking
- ✅ Only truly anomalous behavior is blocked
- ✅ Attack detection still works correctly
