# 🎯 WAF Attack Simulation Guide

Complete guide for simulating live attacks and demonstrating the WAF dashboard.

---

## 📁 **Files Created**

1. **`simulate_attacks.py`** - Comprehensive Python script with 8 attack phases
2. **`attack_commands.sh`** - Bash script with curl commands
3. **`attack_commands.ps1`** - PowerShell script for Windows
4. **`DEMO_NARRATION.md`** - 2-minute demo script with explanations
5. **`QUICK_ATTACK_COMMANDS.md`** - Quick reference for all commands

---

## 🚀 **Quick Start (3 Steps)**

### Step 1: Start the Servers

**Terminal 1 - Backend:**
```powershell
cd "d:\Cyber\New folder\Aegis"
.\venv\Scripts\Activate.ps1
cd backend
uvicorn app:app --host 0.0.0.0 --port 9000
```

**Terminal 2 - WAF:**
```powershell
cd "d:\Cyber\New folder\Aegis"
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 2: Open Dashboard

Open browser: `http://localhost:8000/dashboard`

### Step 3: Run Attack Simulation

**Option A - Python Script (Recommended):**
```powershell
python simulate_attacks.py
```

**Option B - PowerShell Script:**
```powershell
.\attack_commands.ps1
```

**Option C - Individual Commands:**
See `QUICK_ATTACK_COMMANDS.md`

---

## 🎬 **Demo Flow (2 Minutes)**

### Phase 1: Normal Traffic (15s)
- **What:** Send 10 legitimate requests
- **Dashboard Shows:** Green rows, "Allowed" counter increases
- **Internal:** Requests pass all checks, forwarded to backend

### Phase 2: SQL Injection (20s)
- **What:** Launch 8 SQL injection attacks
- **Dashboard Shows:** Red rows, "Blocked" counter jumps, SQL Injection in pie chart
- **Internal:** Rule engine detects patterns, IPs auto-banned

### Phase 3: XSS Attacks (15s)
- **What:** Launch 8 XSS attempts
- **Dashboard Shows:** More red rows, XSS appears in attack types
- **Internal:** Rule engine matches XSS patterns, blocks immediately

### Phase 4: Rate Limit Flood (20s)
- **What:** Send 15 rapid requests
- **Dashboard Shows:** Yellow rows (429), Rate-Limited counter increases
- **Internal:** Rate limiter triggers after 10 requests, IP banned

### Phase 5: Bot Behavior (15s)
- **What:** Simulate bot traffic (20 rapid requests)
- **Dashboard Shows:** Bot Traffic in attack types, anomaly detection triggers
- **Internal:** Behavioral analysis detects unusual patterns, IsolationForest scores high

### Phase 6: Live Controls (20s)
- **What:** Toggle security features on/off
- **Dashboard Shows:** Toggle switches update, attack behavior changes
- **Internal:** Feature toggles stored in app.state, checked before each security layer

### Phase 7: Analytics Review (15s)
- **What:** Review dashboard metrics and logs
- **Dashboard Shows:** Complete attack timeline, IP reputation, attack distribution
- **Internal:** SQLite queries aggregate data, Chart.js visualizes results

---

## 📊 **What Examiner Sees vs Internal Process**

| **Visual Element** | **What Examiner Sees** | **What's Happening Internally** |
|-------------------|------------------------|--------------------------------|
| **Counter Increments** | Number increases | SQLite INSERT executed, dashboard polls API |
| **Red Row Appears** | Blocked request in table | Request logged with `decision='blocked'` |
| **Chart Updates** | Graph redraws | Chart.js receives new data from `/api/traffic-timeseries` |
| **IP in Top Offenders** | IP with violation count | SQL `GROUP BY ip` query aggregates blocked requests |
| **Attack Type in Pie Chart** | Slice appears/grows | Attack reason categorized from log `reason` field |
| **Toggle Switch** | Feature enabled/disabled | `app.state.feature_toggles` dict updated |
| **Ban Button** | IP status changes | `BanManager.unban_ip()` updates SQLite `bans` table |
| **Real-time Updates** | Dashboard refreshes | JavaScript `setInterval()` polls APIs every 2 seconds |

---

## 🔍 **Attack Types & Detection**

### SQL Injection
- **Patterns Detected:** `' OR 1=1`, `union select`, `sleep()`, `benchmark()`
- **Detection Module:** Rule Engine
- **Action:** Immediate block + IP ban
- **Dashboard Shows:** "SQL Injection" in attack types

### XSS (Cross-Site Scripting)
- **Patterns Detected:** `<script>`, `onerror=`, `javascript:`, `document.cookie`
- **Detection Module:** Rule Engine
- **Action:** Immediate block + IP ban
- **Dashboard Shows:** "XSS" in attack types

### Rate Limit Abuse
- **Pattern Detected:** >10 requests in 10 seconds
- **Detection Module:** Rate Limiter
- **Action:** 429 response + IP ban
- **Dashboard Shows:** Yellow rows, "Rate Limit Abuse" in attack types

### Bot Traffic
- **Pattern Detected:** Unusual behavior (high request rate, low entropy)
- **Detection Module:** Behavioral Analysis + Anomaly Detector
- **Action:** Block if anomaly score > 0.65
- **Dashboard Shows:** "Bot Traffic" in attack types

---

## 🎛️ **Feature Toggles**

The dashboard allows real-time control of security features:

1. **Rule Engine** - Pattern-based attack detection
2. **Rate Limiting** - Request rate enforcement
3. **Bot Detection** - Anomaly-based bot identification
4. **Behavioral Analysis** - ML-based behavior scoring

**Toggle via Dashboard:** Click switches in "Security Controls" panel

**Toggle via API:**
```bash
curl -X POST http://localhost:8000/api/toggle-feature \
  -H "Content-Type: application/json" \
  -d '{"feature": "rule_engine", "enabled": false}'
```

---

## 📈 **Dashboard Metrics Explained**

### Key Metrics Cards
- **Total Requests:** All requests (allowed + blocked)
- **Allowed Requests:** Requests that passed all security checks
- **Blocked Attacks:** Requests blocked by any security layer
- **Rate-Limited Requests:** Requests blocked by rate limiter (429)
- **Active Banned IPs:** IPs currently banned (not expired)

### Charts
- **Requests Per Second:** Line graph showing traffic over time
- **Blocked vs Allowed:** Bar chart comparing allowed vs blocked
- **Attack Types Distribution:** Pie chart showing attack type breakdown

### Live Attack Feed
- **Color Coding:**
  - 🟢 Green = Allowed
  - 🔴 Red = Blocked
  - 🟡 Yellow = Rate Limited
- **Columns:** Timestamp, IP, Path, Module, Action, Reason

### Top Offenders
- Shows IPs with most violations
- Status badges: Active / Banned
- Manual ban/unban buttons

---

## 🛠️ **Troubleshooting**

### Issue: Localhost is Banned
**Solution:** Use dashboard "Unban" button or:
```bash
curl -X POST http://localhost:8000/api/unban-ip \
  -H "Content-Type: application/json" \
  -d '{"ip": "127.0.0.1"}'
```

### Issue: Dashboard Not Updating
**Check:**
1. WAF server is running on port 8000
2. Browser console for JavaScript errors
3. Network tab for API responses
4. Auto-refresh is set to 2 seconds (check code)

### Issue: Attacks Not Being Blocked
**Check:**
1. Feature toggles are enabled in dashboard
2. Rule patterns match in `rules/owasp_rules.yaml`
3. Rate limit threshold in `config.yaml` (default: 10/10s)
4. Anomaly detection enabled and threshold set (default: 0.65)

### Issue: No Data in Dashboard
**Check:**
1. Database exists at `data/waf.db`
2. Requests are being logged (check terminal output)
3. API endpoints return data: `curl http://localhost:8000/api/metrics`

---

## 📝 **Customization**

### Adjust Rate Limits
Edit `config.yaml`:
```yaml
rate_limit:
  requests: 10      # Max requests
  per_seconds: 10    # Time window
```

### Adjust Anomaly Threshold
Edit `config.yaml`:
```yaml
anomaly:
  enabled: true
  threshold: 0.65    # Lower = more sensitive
```

### Add Custom Attack Rules
Edit `rules/owasp_rules.yaml`:
```yaml
rules:
  - id: custom_rule
    type: contains
    patterns:
      - "custom_pattern"
    action: block
    message: Custom attack detected
```

### Change Ban Duration
Edit `config.yaml`:
```yaml
ban:
  duration_seconds: 300  # 5 minutes default
```

---

## 🎯 **Demo Best Practices**

1. **Start Fresh:** Clear database or restart servers for clean demo
2. **Explain Each Phase:** Narrate what's happening as attacks run
3. **Show Dashboard:** Keep dashboard visible during attacks
4. **Demonstrate Controls:** Show feature toggles working
5. **Highlight Analytics:** Point out attack type distribution
6. **Show Real-time:** Emphasize 2-second auto-refresh
7. **Manual Actions:** Demonstrate ban/unban functionality

---

## 📚 **Additional Resources**

- **Dashboard API Docs:** See `app/dashboard/routes.py` for all endpoints
- **Attack Patterns:** See `rules/owasp_rules.yaml` for detection rules
- **Configuration:** See `config.yaml` for all settings
- **Main README:** See `README.md` for architecture details

---

## ✅ **Checklist Before Demo**

- [ ] Backend server running on port 9000
- [ ] WAF server running on port 8000
- [ ] Dashboard accessible at `http://localhost:8000/dashboard`
- [ ] Virtual environment activated
- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] Database initialized (auto-created on first request)
- [ ] Attack scripts ready (`simulate_attacks.py`)
- [ ] Browser dashboard open and visible
- [ ] Feature toggles all enabled (default state)

---

**Ready to Demo! 🚀**

Run `python simulate_attacks.py` and watch the magic happen!
