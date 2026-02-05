# WAF Dashboard Demo Narration Script
## 2-Minute Live Attack Demonstration

---

## 🎯 **PRE-DEMO SETUP** (30 seconds)

**Narrator:** *"Before we begin, let me set the stage. I have a Web Application Firewall running that protects a backend server. The dashboard you see here monitors all traffic in real-time, showing attacks as they happen."*

**What to show:**
- Open dashboard at `http://localhost:8000/dashboard`
- Point out the empty metrics (all zeros)
- Show the empty logs table
- Explain the 5 key metric cards at the top

**What's happening internally:**
- WAF is running and waiting for requests
- SQLite database is initialized but empty
- All security modules are active and ready

---

## 📊 **PHASE 1: Normal Traffic** (15 seconds)

**Narrator:** *"Let's start with normal user traffic. Watch the dashboard as legitimate requests come through."*

**Commands to run:**
```bash
# Send 5-10 normal requests
curl http://localhost:8000/search?q=hello
curl http://localhost:8000/search?q=world
curl http://localhost:8000/search?q=test
```

**What the examiner sees:**
- ✅ **Total Requests** counter increments
- ✅ **Allowed Requests** counter increases
- ✅ Green rows appear in the Live Attack Feed
- ✅ Requests/sec chart shows activity
- ✅ Blocked vs Allowed bar chart shows green bar growing

**What's happening internally:**
1. Request arrives at WAF (port 8000)
2. Ban check: IP not banned → proceed
3. Rule engine: No attack patterns found → pass
4. Rate limiter: Under threshold → pass
5. Behavioral analysis: Normal patterns → pass
6. Request forwarded to backend (port 9000)
7. Response logged as "allowed" in SQLite
8. Dashboard polls database every 2 seconds → updates

---

## 💉 **PHASE 2: SQL Injection Attacks** (20 seconds)

**Narrator:** *"Now watch what happens when we launch SQL injection attacks. The WAF detects these immediately."*

**Commands to run:**
```bash
curl "http://localhost:8000/search?q=' OR 1=1--"
curl "http://localhost:8000/search?q=union select"
curl "http://localhost:8000/search?q=sleep(5)"
```

**What the examiner sees:**
- 🔴 **Blocked Attacks** counter jumps up
- 🔴 Red rows appear in Live Attack Feed
- 🔴 Attack Types pie chart shows "SQL Injection" slice
- 🔴 IP appears in Top Offenders panel
- 🔴 Blocked vs Allowed chart shows red bar growing
- 🔴 Status shows "BLOCK" in red

**What's happening internally:**
1. Request arrives with SQL injection payload
2. Ban check: IP not banned → proceed
3. **Rule Engine**: Pattern match! Detects `' OR 1=1--` → **BLOCK**
4. IP is automatically banned (5-minute ban)
5. Ban record written to SQLite `bans` table
6. Request logged as "blocked" with reason "SQL injection pattern detected"
7. Response: 403 Forbidden sent to attacker
8. Dashboard updates show blocked count incrementing

---

## 🎯 **PHASE 3: XSS Attacks** (15 seconds)

**Narrator:** *"Cross-site scripting attacks are also caught instantly. Notice how the attack type distribution updates."*

**Commands to run:**
```bash
curl "http://localhost:8000/search?q=<script>alert('xss')</script>"
curl "http://localhost:8000/search?q=javascript:alert('xss')"
```

**What the examiner sees:**
- 🔴 More red rows in Live Attack Feed
- 🔴 "XSS" appears in Attack Types pie chart
- 🔴 Blocked counter continues climbing
- 🔴 Multiple attack types now visible

**What's happening internally:**
1. XSS payload detected by rule engine
2. Pattern match: `<script>` tag found → **BLOCK**
3. IP banned automatically
4. Logged with reason "XSS pattern detected"
5. Dashboard categorizes attack type from reason field

---

## ⚡ **PHASE 4: Rate Limit Flood** (20 seconds)

**Narrator:** *"Now watch what happens when we flood the server with rapid requests. The rate limiter kicks in."*

**Commands to run:**
```bash
# Send 15 rapid requests
for i in {1..15}; do curl "http://localhost:8000/search?q=flood$i" & done
```

**What the examiner sees:**
- 🟡 **Rate-Limited Requests** counter increases
- 🟡 Yellow rows appear (rate-limited requests)
- 🟡 Status codes show "429" (Too Many Requests)
- 🟡 IP moves to Top Offenders with "Banned" status
- 🟡 Requests/sec chart spikes then drops

**What's happening internally:**
1. First 10 requests: Allowed (under rate limit threshold)
2. Request #11: Rate limiter detects >10 requests in 10 seconds → **BLOCK**
3. Raises `RateLimitExceeded` exception
4. IP automatically banned
5. Response: 429 Too Many Requests
6. Logged with reason "rate_limit"
7. Dashboard shows rate-limited count separately

---

## 🤖 **PHASE 5: Bot Behavior** (15 seconds)

**Narrator:** *"The behavioral analysis module detects unusual patterns. Watch how it identifies bot-like traffic."*

**Commands to run:**
```bash
# Rapid, repetitive requests (bot-like)
for i in {1..20}; do curl "http://localhost:8000/search?q=test" & sleep 0.05; done
```

**What the examiner sees:**
- 🔴 Anomaly detection triggers
- 🔴 "Bot Traffic" appears in Attack Types
- 🔴 Behavioral analysis flags unusual patterns
- 🔴 More IPs appear in Top Offenders

**What's happening internally:**
1. Behavior tracker captures features:
   - Requests per minute (high)
   - URI entropy (low - repetitive)
   - Payload size (normal)
   - Header count (normal)
2. IsolationForest anomaly detector scores behavior
3. Score exceeds threshold (0.65) → **ANOMALY DETECTED**
4. Request blocked, IP banned
5. Logged with reason "anomaly"

---

## 🎛️ **PHASE 6: Live Controls Demo** (20 seconds)

**Narrator:** *"Here's the powerful part - I can toggle security features in real-time. Watch what happens when I disable the rule engine."*

**What to do:**
1. Click toggle to disable "Rule Engine"
2. Send SQL injection attack
3. Show it now passes through (if backend allows)
4. Re-enable rule engine
5. Show it blocks again

**What the examiner sees:**
- ✅ Toggle switches update instantly
- ✅ Attack behavior changes based on toggle state
- ✅ Dashboard reflects current protection level

**What's happening internally:**
1. Toggle state stored in `app.state.feature_toggles`
2. Proxy checks toggle before each security check
3. If disabled, that check is skipped
4. Dashboard polls toggle state every 2 seconds

---

## 📈 **PHASE 7: Dashboard Analytics** (15 seconds)

**Narrator:** *"Let's examine what we've captured. The dashboard provides comprehensive analytics."*

**What to show:**
- Point to Attack Types pie chart showing distribution
- Show Top Offenders panel with violation counts
- Scroll through Live Attack Feed showing all attack types
- Highlight color coding (red=blocked, green=allowed, yellow=rate-limited)
- Show manual ban button functionality

**What the examiner sees:**
- Complete attack timeline
- Attack type breakdown
- IP reputation scores
- Real-time log streaming

**What's happening internally:**
- All data stored in SQLite database
- Dashboard queries run every 2 seconds:
  - `SELECT COUNT(*) FROM requests WHERE decision='blocked'`
  - `SELECT reason, COUNT(*) FROM requests GROUP BY reason`
  - `SELECT ip, COUNT(*) FROM requests WHERE decision='blocked' GROUP BY ip`
- Charts update using Chart.js with new data

---

## 🎬 **CLOSING** (10 seconds)

**Narrator:** *"In just 2 minutes, we've demonstrated: real-time attack detection, automatic IP banning, rate limiting, behavioral analysis, and live monitoring. The dashboard provides complete visibility into your security posture."*

**Key Takeaways:**
- ✅ All attacks detected and blocked in real-time
- ✅ Dashboard updates automatically every 2 seconds
- ✅ Multiple security layers working together
- ✅ Complete audit trail in logs
- ✅ Manual controls for fine-tuning

---

## 📋 **QUICK REFERENCE: What vs Why**

| **What Examiner Sees** | **What's Happening Internally** |
|------------------------|----------------------------------|
| Counter increments | SQLite INSERT query executed |
| Red row appears | Request logged with `decision='blocked'` |
| IP moves to Top Offenders | SQL GROUP BY query aggregates violations |
| Chart updates | Chart.js receives new data from API |
| Toggle changes | `app.state.feature_toggles` dict updated |
| Ban button works | `BanManager.unban_ip()` updates SQLite |
| Real-time updates | JavaScript `setInterval()` polls APIs every 2s |

---

## 🚀 **RUNNING THE DEMO**

1. **Start Backend:**
   ```powershell
   cd backend
   uvicorn app:app --host 0.0.0.0 --port 9000
   ```

2. **Start WAF:**
   ```powershell
   cd ..
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

3. **Open Dashboard:**
   - Navigate to `http://localhost:8000/dashboard`

4. **Run Attack Simulation:**
   ```powershell
   python simulate_attacks.py
   ```
   OR use individual curl commands from `attack_commands.ps1`

5. **Watch Dashboard Update Live!**

---

**Total Demo Time: ~2 minutes**
**Traffic Generated: ~50-100 requests**
**Attacks Demonstrated: SQLi, XSS, Rate Limiting, Bot Detection**
