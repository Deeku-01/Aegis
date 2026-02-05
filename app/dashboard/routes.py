from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import aiosqlite
from pathlib import Path
from datetime import datetime, timedelta
from app.config import get_settings
from app.middleware.ban_manager import BanManager


templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))


router = APIRouter()


class ToggleFeatureRequest(BaseModel):
    feature: str
    enabled: bool


class TogglePhaseRequest(BaseModel):
    phase: str
    enabled: bool


class BanIPRequest(BaseModel):
    ip: str
    reason: str = "manual_ban"
    duration_seconds: int = 3600


async def fetch_rows(db_path: str, query: str, limit: int = 100):
    try:
        async with aiosqlite.connect(db_path) as db:
            cursor = await db.execute(query + " LIMIT ?", (limit,))
            rows = await cursor.fetchall()
        return rows
    except Exception:
        return []


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request, settings=Depends(get_settings)):
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/dashboard/logs")
async def dashboard_logs(settings=Depends(get_settings)):
    rows = await fetch_rows(settings.logging.db_path, "SELECT timestamp, ip, path, decision, reason, status FROM requests ORDER BY id DESC", 200)
    return JSONResponse([{"timestamp": r[0], "ip": r[1], "path": r[2], "decision": r[3], "reason": r[4], "status": r[5]} for r in rows])


@router.get("/dashboard/metrics")
async def dashboard_metrics(settings=Depends(get_settings)):
    try:
        async with aiosqlite.connect(settings.logging.db_path) as db:
            cursor = await db.execute("SELECT decision, count(*) FROM requests GROUP BY decision")
            rows = await cursor.fetchall()
        return JSONResponse({"counts": {r[0]: r[1] for r in rows}})
    except Exception:
        return JSONResponse({"counts": {}})


@router.get("/dashboard/traffic")
async def dashboard_traffic(settings=Depends(get_settings)):
    try:
        async with aiosqlite.connect(settings.logging.db_path) as db:
            cursor = await db.execute(
                "SELECT timestamp, count(*) FROM requests GROUP BY substr(timestamp, 1, 16) ORDER BY timestamp DESC LIMIT 50"
            )
            rows = await cursor.fetchall()
        return JSONResponse({"data": [{"time": r[0], "count": r[1]} for r in reversed(rows)]})
    except Exception:
        return JSONResponse({"data": []})


@router.get("/dashboard/attacks")
async def dashboard_attacks(settings=Depends(get_settings)):
    try:
        async with aiosqlite.connect(settings.logging.db_path) as db:
            cursor = await db.execute(
                "SELECT reason, count(*) FROM requests WHERE decision='blocked' GROUP BY reason ORDER BY count(*) DESC"
            )
            rows = await cursor.fetchall()
        return JSONResponse({"data": {r[0]: r[1] for r in rows}})
    except Exception:
        return JSONResponse({"data": {}})


@router.get("/dashboard/top_ips")
async def dashboard_top_ips(settings=Depends(get_settings)):
    try:
        async with aiosqlite.connect(settings.logging.db_path) as db:
            cursor = await db.execute(
                "SELECT ip, count(*) FROM requests WHERE decision='blocked' GROUP BY ip ORDER BY count(*) DESC LIMIT 10"
            )
            rows = await cursor.fetchall()
        return JSONResponse({"data": {r[0]: r[1] for r in rows}})
    except Exception:
        return JSONResponse({"data": {}})


@router.get("/dashboard/bans")
async def dashboard_bans(settings=Depends(get_settings)):
    rows = await fetch_rows(settings.logging.db_path, "SELECT ip, reason, expires_at FROM bans ORDER BY id DESC", 100)
    return JSONResponse([{"ip": r[0], "reason": r[1], "expires_at": r[2]} for r in rows])


# New comprehensive API endpoints
@router.get("/api/metrics")
async def api_metrics(request: Request, settings=Depends(get_settings)):
    """Comprehensive metrics endpoint for dashboard"""
    try:
        async with aiosqlite.connect(settings.logging.db_path) as db:
            # Total requests
            cursor = await db.execute("SELECT COUNT(*) FROM requests")
            total_requests = (await cursor.fetchone())[0]
            
            # Allowed requests
            cursor = await db.execute("SELECT COUNT(*) FROM requests WHERE decision='allowed'")
            allowed_requests = (await cursor.fetchone())[0]
            
            # Blocked requests
            cursor = await db.execute("SELECT COUNT(*) FROM requests WHERE decision='blocked'")
            blocked_requests = (await cursor.fetchone())[0]
            
            # Rate-limited requests
            cursor = await db.execute("SELECT COUNT(*) FROM requests WHERE reason='rate_limit'")
            rate_limited = (await cursor.fetchone())[0]
            
            # Active banned IPs
            import time
            now_ts = int(time.time())
            cursor = await db.execute("SELECT COUNT(DISTINCT ip) FROM bans WHERE expires_at > ?", (now_ts,))
            active_banned_ips = (await cursor.fetchone())[0]
            
            # Requests per second (last minute)
            from datetime import datetime, timedelta
            cutoff_60s = (datetime.utcnow() - timedelta(seconds=60)).isoformat()
            cutoff_30s = (datetime.utcnow() - timedelta(seconds=30)).isoformat()
            
            cursor = await db.execute(
                "SELECT COUNT(*) FROM requests WHERE timestamp > ?",
                (cutoff_60s,)
            )
            requests_per_minute = (await cursor.fetchone())[0]
            
            # Recent requests per second (last 30 seconds)
            cursor = await db.execute(
                "SELECT COUNT(*) FROM requests WHERE timestamp > ?",
                (cutoff_30s,)
            )
            requests_per_30s = (await cursor.fetchone())[0]
            
            return JSONResponse({
                "total_requests": total_requests,
                "allowed_requests": allowed_requests,
                "blocked_requests": blocked_requests,
                "rate_limited_requests": rate_limited,
                "active_banned_ips": active_banned_ips,
                "requests_per_minute": requests_per_minute,
                "requests_per_30s": requests_per_30s,
            })
    except Exception as e:
        return JSONResponse({
            "total_requests": 0,
            "allowed_requests": 0,
            "blocked_requests": 0,
            "rate_limited_requests": 0,
            "active_banned_ips": 0,
            "requests_per_minute": 0,
            "requests_per_30s": 0,
        })


@router.get("/api/attack-stats")
async def api_attack_stats(settings=Depends(get_settings)):
    """Attack statistics by type"""
    try:
        async with aiosqlite.connect(settings.logging.db_path) as db:
            # Group by reason for blocked requests
            cursor = await db.execute(
                "SELECT reason, COUNT(*) FROM requests WHERE decision='blocked' GROUP BY reason ORDER BY COUNT(*) DESC"
            )
            rows = await cursor.fetchall()
            
            attack_stats = {}
            for reason, count in rows:
                # Categorize attack types
                reason_lower = reason.lower()
                if "sql" in reason_lower or "sqli" in reason_lower:
                    attack_type = "SQL Injection"
                elif "xss" in reason_lower or "script" in reason_lower:
                    attack_type = "XSS"
                elif "path" in reason_lower or "traversal" in reason_lower or "../" in reason:
                    attack_type = "Path Traversal"
                elif "rate_limit" in reason_lower:
                    attack_type = "Rate Limit Abuse"
                elif "anomaly" in reason_lower or "bot" in reason_lower:
                    attack_type = "Bot Traffic"
                elif "rule" in reason_lower:
                    attack_type = "Rule Violation"
                else:
                    attack_type = reason.capitalize()
                
                if attack_type not in attack_stats:
                    attack_stats[attack_type] = 0
                attack_stats[attack_type] += count
            
            return JSONResponse({"attack_types": attack_stats})
    except Exception:
        return JSONResponse({"attack_types": {}})


@router.post("/api/toggle-feature")
async def api_toggle_feature(request: Request, toggle_req: ToggleFeatureRequest):
    """Toggle WAF features on/off"""
    valid_features = ["rule_engine", "rate_limiting", "bot_detection", "behavioral_analysis"]
    
    if toggle_req.feature not in valid_features:
        raise HTTPException(status_code=400, detail=f"Invalid feature. Must be one of: {valid_features}")
    
    if not hasattr(request.app.state, "feature_toggles"):
        request.app.state.feature_toggles = {
            "rule_engine": True,
            "rate_limiting": True,
            "bot_detection": True,
            "behavioral_analysis": True,
        }
    
    request.app.state.feature_toggles[toggle_req.feature] = toggle_req.enabled
    
    return JSONResponse({
        "success": True,
        "feature": toggle_req.feature,
        "enabled": toggle_req.enabled,
        "all_toggles": request.app.state.feature_toggles
    })


@router.get("/api/toggle-feature")
async def api_get_features(request: Request):
    """Get current feature toggle states"""
    toggles = getattr(request.app.state, "feature_toggles", {
        "rule_engine": True,
        "rate_limiting": True,
        "bot_detection": True,
        "behavioral_analysis": True,
    })
    return JSONResponse(toggles)


@router.post("/api/toggle-phase")
async def api_toggle_phase(request: Request, toggle_req: TogglePhaseRequest):
    """Toggle attack phase protection on/off"""
    valid_phases = [
        "phase_normal", "phase_sqli", "phase_xss", 
        "phase_rate_limit", "phase_bot", "phase_mixed", "phase_post"
    ]
    
    if toggle_req.phase not in valid_phases:
        raise HTTPException(status_code=400, detail=f"Invalid phase. Must be one of: {valid_phases}")
    
    # Ensure phase_toggles exists
    if not hasattr(request.app.state, "phase_toggles"):
        request.app.state.phase_toggles = {
            "phase_normal": True,
            "phase_sqli": True,
            "phase_xss": True,
            "phase_rate_limit": True,
            "phase_bot": True,
            "phase_mixed": True,
            "phase_post": True,
        }
    
    # Set the toggle value - use the exact boolean value from the request
    # When toggle is OFF, enabled will be False
    # When toggle is ON, enabled will be True
    enabled_value = toggle_req.enabled  # Keep as-is, don't convert with bool()
    request.app.state.phase_toggles[toggle_req.phase] = enabled_value
    
    # Debug logging
    print(f"[TOGGLE DEBUG] ========================================")
    print(f"[TOGGLE DEBUG] Setting phase {toggle_req.phase}")
    print(f"[TOGGLE DEBUG] Request enabled value: {toggle_req.enabled} (type: {type(toggle_req.enabled)})")
    print(f"[TOGGLE DEBUG] Setting to: {enabled_value} (type: {type(enabled_value)})")
    print(f"[TOGGLE DEBUG] All phases after update: {request.app.state.phase_toggles}")
    print(f"[TOGGLE DEBUG] ========================================")
    
    return JSONResponse({
        "success": True,
        "phase": toggle_req.phase,
        "enabled": enabled_value,
        "all_phases": request.app.state.phase_toggles
    })


@router.get("/api/toggle-phase")
async def api_get_phases(request: Request):
    """Get current phase toggle states"""
    phases = getattr(request.app.state, "phase_toggles", {
        "phase_normal": True,
        "phase_sqli": True,
        "phase_xss": True,
        "phase_rate_limit": True,
        "phase_bot": True,
        "phase_mixed": True,
        "phase_post": True,
    })
    return JSONResponse(phases)


@router.get("/api/debug-phase")
async def api_debug_phase(request: Request, test_url: str = ""):
    """Debug endpoint to test phase detection"""
    from app.middleware.phase_detector import PhaseDetector
    from fastapi import Request as FastAPIRequest
    from starlette.requests import Request as StarletteRequest
    
    if not test_url:
        return JSONResponse({"error": "Provide test_url parameter"})
    
    # Parse the test URL
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(test_url)
    query_params = parse_qs(parsed.query)
    
    # Create a mock request
    class MockRequest:
        def __init__(self):
            self.url = type('obj', (object,), {'path': parsed.path})()
            self.query_params = type('obj', (object,), {'items': lambda: query_params.items()})()
            self.method = "GET"
    
    mock_req = MockRequest()
    detected = PhaseDetector.detect_phase(mock_req, "")
    phase_enabled = getattr(request.app.state, "phase_toggles", {}).get(detected, True)
    
    return JSONResponse({
        "test_url": test_url,
        "detected_phase": detected,
        "phase_enabled": phase_enabled,
        "all_phases": getattr(request.app.state, "phase_toggles", {})
    })


@router.post("/api/ban-ip")
async def api_ban_ip(request: Request, ban_req: BanIPRequest, settings=Depends(get_settings)):
    """Manually ban an IP address"""
    ban_manager: BanManager = request.app.state.ban_manager
    
    import time
    expires_at = int(time.time()) + ban_req.duration_seconds
    
    ban = await ban_manager.ban_ip(ban_req.ip, ban_req.reason)
    
    return JSONResponse({
        "success": True,
        "ip": ban_req.ip,
        "reason": ban_req.reason,
        "expires_at": expires_at,
        "message": f"IP {ban_req.ip} banned successfully"
    })


@router.post("/api/unban-ip")
async def api_unban_ip(request: Request, ip_data: dict):
    """Unban an IP address"""
    ban_manager: BanManager = request.app.state.ban_manager
    
    ip = ip_data.get("ip")
    if not ip:
        raise HTTPException(status_code=400, detail="IP address required")
    
    print(f"[UNBAN DEBUG] Attempting to unban IP: {ip}")
    success = await ban_manager.unban_ip(ip)
    print(f"[UNBAN DEBUG] Unban result: {success}")
    
    return JSONResponse({
        "success": success,
        "ip": ip,
        "message": f"IP {ip} {'unbanned successfully' if success else 'not found or already unbanned'}"
    })


@router.get("/api/logs")
async def api_logs(settings=Depends(get_settings), limit: int = 50):
    """Get recent request logs"""
    rows = await fetch_rows(
        settings.logging.db_path,
        "SELECT timestamp, ip, path, decision, reason, status FROM requests ORDER BY id DESC",
        limit
    )
    return JSONResponse([
        {
            "timestamp": r[0],
            "ip": r[1],
            "path": r[2],
            "decision": r[3],
            "reason": r[4],
            "status": r[5]
        }
        for r in rows
    ])


@router.get("/api/top-offenders")
async def api_top_offenders(settings=Depends(get_settings), limit: int = 10):
    """Get top attacking IPs"""
    try:
        async with aiosqlite.connect(settings.logging.db_path) as db:
            # Get IPs with blocked requests
            cursor = await db.execute(
                "SELECT ip, COUNT(*) as violations FROM requests WHERE decision='blocked' GROUP BY ip ORDER BY violations DESC LIMIT ?",
                (limit,)
            )
            rows = await cursor.fetchall()
            
            # Check which IPs are currently banned
            import time
            now_ts = int(time.time())
            cursor = await db.execute(
                "SELECT DISTINCT ip FROM bans WHERE expires_at > ?",
                (now_ts,)
            )
            banned_ips = {row[0] for row in await cursor.fetchall()}
            
            offenders = []
            for ip, violations in rows:
                offenders.append({
                    "ip": ip,
                    "violations": violations,
                    "status": "Banned" if ip in banned_ips else "Active"
                })
            
            return JSONResponse({"offenders": offenders})
    except Exception:
        return JSONResponse({"offenders": []})


@router.get("/api/traffic-timeseries")
async def api_traffic_timeseries(settings=Depends(get_settings), minutes: int = 5):
    """Get requests per second over time"""
    try:
        async with aiosqlite.connect(settings.logging.db_path) as db:
            # Calculate cutoff time (ISO format)
            from datetime import datetime, timedelta
            cutoff = (datetime.utcnow() - timedelta(minutes=minutes)).isoformat()
            
            # Group by second for the last N minutes (ISO format: YYYY-MM-DDTHH:MM:SS)
            cursor = await db.execute(
                """
                SELECT 
                    substr(timestamp, 1, 19) as time_sec,
                    COUNT(*) as count,
                    SUM(CASE WHEN decision='blocked' THEN 1 ELSE 0 END) as blocked,
                    SUM(CASE WHEN decision='allowed' THEN 1 ELSE 0 END) as allowed
                FROM requests 
                WHERE timestamp > ?
                GROUP BY time_sec
                ORDER BY time_sec DESC
                LIMIT 300
                """,
                (cutoff,)
            )
            rows = await cursor.fetchall()
            
            # Reverse to show chronological order
            data = [
                {
                    "time": row[0],
                    "total": row[1],
                    "blocked": row[2],
                    "allowed": row[3]
                }
                for row in reversed(rows)
            ]
            
            return JSONResponse({"data": data})
    except Exception as e:
        import traceback
        print(f"Error in traffic-timeseries: {e}")
        print(traceback.format_exc())
        return JSONResponse({"data": []})

