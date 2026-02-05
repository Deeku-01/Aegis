# Attack Phase Controls

## 🎯 **Overview**

The dashboard now includes phase-specific controls that allow you to toggle attack protection for each phase independently. When a phase is **OFF**, attacks from that phase will bypass the WAF and succeed. When **ON**, attacks are blocked as normal.

## 📋 **Available Phases**

1. **📊 Phase 1: Normal Traffic**
   - Controls: Normal user requests
   - When OFF: All normal traffic bypasses WAF

2. **💉 Phase 2: SQL Injection**
   - Controls: SQL injection attacks
   - When OFF: SQL injection attacks succeed
   - Patterns: `' OR 1=1`, `union select`, `sleep()`, etc.

3. **🎯 Phase 3: XSS Attacks**
   - Controls: Cross-site scripting attacks
   - When OFF: XSS attacks succeed
   - Patterns: `<script>`, `onerror=`, `javascript:`, etc.

4. **⚡ Phase 4: Rate Limit Flood**
   - Controls: Rate limit attacks
   - When OFF: Rate limit attacks succeed
   - Behavior: Rapid requests bypass rate limiting

5. **🤖 Phase 5: Bot Behavior**
   - Controls: Bot-like traffic
   - When OFF: Bot behavior bypasses anomaly detection
   - Behavior: Rapid, repetitive requests

6. **🔀 Phase 6: Mixed Attacks**
   - Controls: Combined attack vectors
   - When OFF: Mixed attacks succeed
   - Patterns: SQLi + XSS, Command injection + XSS

7. **📮 Phase 7: POST Attacks**
   - Controls: POST-based attacks
   - When OFF: POST attacks succeed
   - Patterns: SQLi/XSS in form data

## 🔧 **How It Works**

### **Phase Detection**

The `PhaseDetector` analyzes each request to determine which phase it belongs to:

```python
detected_phase = PhaseDetector.detect_phase(request, body_text)
```

### **Bypass Logic**

When a phase toggle is **OFF**:

```python
if not phase_enabled:
    # Bypass all security checks
    # Forward request directly to backend
    # Log as "phase_bypass_{phase_name}"
```

When a phase toggle is **ON**:

```python
# Normal security checks apply:
# - Rule engine checks
# - Rate limiting (for rate_limit phase)
# - Anomaly detection (for bot phase)
```

## 🎮 **Usage**

### **Dashboard Controls**

1. Open dashboard: `http://localhost:8000/dashboard`
2. Find "Attack Phase Controls" section
3. Toggle phases ON/OFF as needed
4. Run simulation: `python simulate_attacks.py`

### **Example Scenarios**

#### **Scenario 1: Test SQL Injection Bypass**
1. Toggle "Phase 2: SQL Injection" **OFF**
2. Run simulation
3. SQL injection attacks will succeed (200 OK)
4. Other attacks still blocked

#### **Scenario 2: Test XSS Bypass**
1. Toggle "Phase 3: XSS Attacks" **OFF**
2. Run simulation
3. XSS attacks will succeed
4. SQL injection still blocked

#### **Scenario 3: Test Rate Limit Bypass**
1. Toggle "Phase 4: Rate Limit Flood" **OFF**
2. Send 15 rapid requests
3. All requests succeed (no 429 errors)
4. Other protections still active

## 📊 **API Endpoints**

### **Toggle Phase**
```bash
POST /api/toggle-phase
Content-Type: application/json

{
  "phase": "phase_sqli",
  "enabled": false
}
```

### **Get Phase States**
```bash
GET /api/toggle-phase

Response:
{
  "phase_normal": true,
  "phase_sqli": true,
  "phase_xss": true,
  "phase_rate_limit": true,
  "phase_bot": true,
  "phase_mixed": true,
  "phase_post": true
}
```

## 🔍 **Detection Logic**

### **SQL Injection Detection**
- Checks for: `' OR 1=1`, `union select`, `sleep()`, etc.
- Returns: `phase_sqli`

### **XSS Detection**
- Checks for: `<script>`, `onerror=`, `javascript:`, etc.
- Returns: `phase_xss`

### **Mixed Attack Detection**
- Checks for: SQLi + XSS, or Command injection + XSS
- Returns: `phase_mixed`

### **POST Attack Detection**
- Checks: POST method + attack patterns
- Returns: `phase_post`

### **Rate Limit Detection**
- Detected by: Behavior (rapid requests)
- Returns: `phase_rate_limit`

### **Bot Detection**
- Detected by: Anomaly detection (behavioral analysis)
- Returns: `phase_bot`

## ⚠️ **Important Notes**

1. **Phase Detection is Pattern-Based**
   - SQL injection and XSS are detected by patterns
   - Rate limit and bot are detected by behavior
   - Mixed attacks require multiple patterns

2. **Bypass Logging**
   - Bypassed requests are logged with reason: `phase_bypass_{phase_name}`
   - Status code: 200 (successful)
   - Useful for monitoring what was bypassed

3. **Security Implications**
   - Turning phases OFF allows attacks through
   - Use only for testing/demonstration
   - Keep all phases ON in production

4. **Rate Limiting**
   - Rate limiting applies to all requests
   - Phase toggle only affects rate_limit phase detection
   - Normal rate limiting still works

5. **Anomaly Detection**
   - Bot detection requires 5+ requests
   - Phase toggle affects bot phase specifically
   - Other anomaly detection still works

## 🧪 **Testing**

Run the simulation script and toggle phases:

```powershell
# Start WAF
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Open dashboard and toggle phases
# Then run simulation
python simulate_attacks.py
```

**Expected Behavior:**
- Phase ON: Attacks blocked (403)
- Phase OFF: Attacks succeed (200)

---

**Phase controls allow you to demonstrate WAF effectiveness by showing attacks succeed when protection is disabled!** 🎯
