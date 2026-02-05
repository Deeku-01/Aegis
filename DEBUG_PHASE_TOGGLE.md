# Debugging Phase Toggle Issue

## Current Code Flow

When toggle is OFF (False):
1. Rule engine detects attack ✅
2. Maps to phase (e.g., `phase_sqli`) ✅
3. Gets toggle: `phase_toggles.get("phase_sqli")` → should return `False` ✅
4. Checks: `if phase_enabled == False or phase_enabled is False:` ✅
5. Logs as allowed ✅
6. **Continues to forwarding section** ✅
7. Should return 200 OK ✅

## Debugging Steps

### 1. Check Toggle State via API
```bash
curl http://localhost:8000/api/toggle-phase
```
Look for: `"phase_sqli": false` (should be lowercase `false`, not string `"false"`)

### 2. Turn OFF Toggle via API
```bash
curl -X POST http://localhost:8000/api/toggle-phase \
  -H "Content-Type: application/json" \
  -d '{"phase": "phase_sqli", "enabled": false}'
```

### 3. Verify Toggle is OFF
```bash
curl http://localhost:8000/api/toggle-phase | grep phase_sqli
```
Should show: `"phase_sqli": false`

### 4. Check WAF Server Console
When you send an attack, look for:
```
[WAF DEBUG] ========================================
[WAF DEBUG] Attack detected: 'sql injection pattern detected'
[WAF DEBUG] Mapped to phase: phase_sqli
[WAF DEBUG] Phase toggle raw value: False
[WAF DEBUG] Phase enabled (boolean): False
[WAF DEBUG] All phase toggles: {'phase_sqli': False, ...}
[WAF DEBUG] ========================================
[WAF DEBUG] ✓✓✓ Phase phase_sqli is DISABLED (False) - ALLOWING attack through ✓✓✓
```

### 5. Check Browser Console
When you toggle in dashboard, look for:
```
[DASHBOARD] Toggling phase phase_sqli to false
[DASHBOARD] Toggle response: {success: true, phase: "phase_sqli", enabled: false, ...}
[DASHBOARD] Verified phase states: {phase_sqli: false, ...}
```

## Common Issues

### Issue 1: Toggle Not Being Set
**Symptom**: API shows toggle is still `true` after turning OFF
**Fix**: Check dashboard JavaScript console for errors

### Issue 2: Wrong Phase Mapping
**Symptom**: Attack detected but mapped to wrong phase
**Fix**: Check `[WAF DEBUG] Mapped to phase:` in console

### Issue 3: IP is Banned
**Symptom**: All requests blocked with "banned"
**Fix**: Unban IP via dashboard or clear bans table

### Issue 4: Rate Limiting Kicking In
**Symptom**: Requests blocked with 429
**Fix**: Wait for rate limit window to expire, or disable rate limiting

## Test Script

Run: `python test_toggle_simple.py`

This will:
- Check toggle state
- Turn OFF phase
- Verify it's OFF
- Test attack
- Show detailed debug info

## Expected Behavior

| Toggle State | Attack Type | Expected Result |
|--------------|-------------|-----------------|
| OFF (false)  | SQL Injection | ✅ 200 OK |
| ON (true)    | SQL Injection | 🔴 403 Blocked |
| OFF (false)  | XSS          | ✅ 200 OK |
| ON (true)    | XSS          | 🔴 403 Blocked |

---

**If toggle is OFF but attacks are still blocked, check the WAF server console for [WAF DEBUG] messages to see what's happening!**
