# Phase Toggle Fix - Attacks Should Pass When Toggle is OFF

## Issue
When phase toggles are turned OFF, attacks are still being blocked instead of allowed through.

## Root Cause
The logic was checking phase toggles correctly, but there may be an issue with:
1. Boolean value comparison
2. Phase toggle state not being properly set
3. Default values causing issues

## Fix Applied

### 1. **Improved Boolean Check** (`app/proxy.py`)
Changed from:
```python
if phase_enabled is False or phase_enabled == False:
```

To:
```python
is_phase_disabled = not bool(phase_enabled)
if is_phase_disabled:
```

This ensures proper boolean comparison regardless of value type.

### 2. **Added Debug Logging**
Added comprehensive debug output to track:
- Attack detection
- Phase mapping
- Toggle state
- Decision made

### 3. **Ensured Proper Toggle Setting** (`app/dashboard/routes.py`)
Added explicit boolean conversion:
```python
enabled_value = bool(toggle_req.enabled)
request.app.state.phase_toggles[toggle_req.phase] = enabled_value
```

## How It Works Now

### When Phase Toggle is OFF (False):
1. Request arrives with attack pattern
2. Rule engine detects attack → returns verdict
3. Maps attack to phase (e.g., SQL injection → `phase_sqli`)
4. Checks toggle: `phase_toggles.get("phase_sqli")` → returns `False`
5. `is_phase_disabled = not bool(False)` → `True`
6. **Action**: Log as allowed, continue processing (don't block)
7. **Result**: Request forwarded to backend ✅

### When Phase Toggle is ON (True):
1. Request arrives with attack pattern
2. Rule engine detects attack → returns verdict
3. Maps attack to phase
4. Checks toggle: `phase_toggles.get("phase_sqli")` → returns `True`
5. `is_phase_disabled = not bool(True)` → `False`
6. **Action**: Block request, ban IP
7. **Result**: 403 Forbidden ✅

## Testing

### Test Script
Run: `python test_phase_toggle.py`

This will:
1. Check current phase states
2. Turn OFF SQL injection phase
3. Verify toggle is OFF
4. Send SQL injection attack (should succeed)
5. Turn ON SQL injection phase
6. Send SQL injection attack again (should be blocked)

### Manual Testing

1. **Check toggle state:**
   ```bash
   curl http://localhost:8000/api/toggle-phase
   ```

2. **Turn OFF SQL injection phase:**
   ```bash
   curl -X POST http://localhost:8000/api/toggle-phase \
     -H "Content-Type: application/json" \
     -d '{"phase": "phase_sqli", "enabled": false}'
   ```

3. **Verify it's OFF:**
   ```bash
   curl http://localhost:8000/api/toggle-phase
   ```
   Should show: `"phase_sqli": false`

4. **Send SQL injection attack:**
   ```bash
   curl "http://localhost:8000/search?q=' OR 1=1--"
   ```
   **Expected**: 200 OK (attack succeeds)

5. **Turn ON SQL injection phase:**
   ```bash
   curl -X POST http://localhost:8000/api/toggle-phase \
     -H "Content-Type: application/json" \
     -d '{"phase": "phase_sqli", "enabled": true}'
   ```

6. **Send SQL injection attack again:**
   ```bash
   curl "http://localhost:8000/search?q=' OR 1=1--"
   ```
   **Expected**: 403 Forbidden (attack blocked)

## Debug Output

When you send an attack, check the WAF server console for debug output:
```
[WAF DEBUG] Attack detected: 'sql injection pattern detected'
[WAF DEBUG] Mapped to phase: phase_sqli
[WAF DEBUG] Phase enabled (should block): False
[WAF DEBUG] All phase toggles: {'phase_sqli': False, ...}
[WAF DEBUG] Phase check: phase_sqli = False (type: <class 'bool'>), disabled=True
[WAF DEBUG] ✓ Phase phase_sqli is DISABLED - ALLOWING attack through
```

## Troubleshooting

If attacks are still being blocked when toggle is OFF:

1. **Check toggle state:**
   - Open dashboard
   - Verify toggle is actually OFF (not just visually)
   - Check browser console for API errors

2. **Check server logs:**
   - Look for `[WAF DEBUG]` messages
   - Verify `phase_enabled` value
   - Check if `is_phase_disabled` is `True`

3. **Verify API call:**
   ```bash
   curl http://localhost:8000/api/toggle-phase
   ```
   Should show the phase as `false`

4. **Check for IP bans:**
   - If your IP is banned, attacks will be blocked regardless of phase toggle
   - Unban your IP via dashboard or API

5. **Restart WAF server:**
   - Sometimes state doesn't persist
   - Restart to ensure fresh state

## Expected Behavior Summary

| Phase Toggle | Attack Type | Expected Result |
|--------------|-------------|-----------------|
| OFF (False)  | SQL Injection | ✅ 200 OK (allowed) |
| ON (True)    | SQL Injection | 🔴 403 Blocked |
| OFF (False)  | XSS          | ✅ 200 OK (allowed) |
| ON (True)    | XSS          | 🔴 403 Blocked |

---

**The fix ensures that when a phase toggle is OFF, attacks from that phase will pass through successfully!**
