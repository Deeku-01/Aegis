from fastapi import APIRouter, Request, Depends, Response
import httpx
from slowapi.errors import RateLimitExceeded
from app.config import get_settings
from app.middleware.ban_manager import BanManager
from app.middleware.rule_engine import RuleEngine
from app.middleware.behaviour import BehaviourTracker
from app.middleware.anomaly import AnomalyDetector
from app.middleware.phase_detector import PhaseDetector
from app.logging.logger import log_event, fire_and_forget
from app.utils.ip_extractor import get_client_ip


router = APIRouter()


def get_ban_manager(request: Request) -> BanManager:
    return request.app.state.ban_manager


def get_rule_engine(request: Request) -> RuleEngine:
    return request.app.state.rule_engine


def get_behaviour(request: Request) -> BehaviourTracker:
    return request.app.state.behaviour


def get_anomaly(request: Request) -> AnomalyDetector:
    return request.app.state.anomaly


def get_rate_limiter(request: Request):
    return request.app.state.rate_limiter


@router.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
async def forward(
    path: str,
    request: Request,
    settings=Depends(get_settings),
    ban_manager: BanManager = Depends(get_ban_manager),
    rule_engine: RuleEngine = Depends(get_rule_engine),
    behaviour: BehaviourTracker = Depends(get_behaviour),
    anomaly: AnomalyDetector = Depends(get_anomaly),
):
    ip = get_client_ip(request)
    toggles = getattr(request.app.state, "feature_toggles", {})
    
    # Get phase toggles - ensure it exists and is initialized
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
    phase_toggles = request.app.state.phase_toggles
    
    # Read body early to detect phase before ban check
    body = await request.body()
    request.state.body = body
    
    # Detect which phase this request belongs to (needed for ban check bypass)
    try:
        body_text = body.decode("utf-8", errors="ignore")
    except:
        body_text = body.decode("latin-1", errors="ignore")
    
    detected_phase = PhaseDetector.detect_phase(request, body_text)
    
    # Debug: Print detected phase
    print(f"[PROXY DEBUG] Detected phase: {detected_phase} for path: {request.url.path}")
    
    # Check ban - but skip if this attack phase is disabled
    # This allows attacks to pass when phase toggle is OFF, even if IP was previously banned
    # For normal traffic, always check ban
    if detected_phase == "phase_normal":
        banned = await ban_manager.is_banned(ip)
        if banned:
            print(f"[PROXY DEBUG] IP {ip} is banned, blocking request")
            await log_event(settings.logging.db_path, ip, request.url.path, "blocked", "banned", 403)
            return Response(status_code=403, content="banned")
    else:
        # For attack phases, only check ban if phase is enabled
        phase_enabled_for_ban = phase_toggles.get(detected_phase, True)
        print(f"[PROXY DEBUG] Phase {detected_phase} enabled for ban check: {phase_enabled_for_ban}")
        
        if phase_enabled_for_ban:  # Only check ban if phase is enabled
            banned = await ban_manager.is_banned(ip)
            if banned:
                print(f"[PROXY DEBUG] IP {ip} is banned, blocking request")
                await log_event(settings.logging.db_path, ip, request.url.path, "blocked", "banned", 403)
                return Response(status_code=403, content="banned")
        else:
            print(f"[PROXY DEBUG] Phase {detected_phase} is DISABLED - skipping ban check for IP {ip}")
    
    # Rule Engine Check (if enabled)
    # Always run rule engine to detect attacks, then check phase toggle to decide if we block
    if toggles.get("rule_engine", True):
        verdict = await rule_engine.inspect(request)
        if verdict and verdict.get("action") == "block":
            # Determine which phase this attack belongs to based on the attack message
            attack_message = verdict.get("message", "").lower()
            phase_to_check = None
            
            # Map attack types to phases based on attack message
            attack_message_lower = attack_message.lower()
            phase_to_check = None
            
            if "sql injection" in attack_message_lower:
                phase_to_check = "phase_sqli"
            elif "xss" in attack_message_lower or "cross-site" in attack_message_lower:
                phase_to_check = "phase_xss"
            elif "command injection" in attack_message_lower:
                phase_to_check = "phase_mixed"
            elif "path traversal" in attack_message_lower:
                phase_to_check = "phase_mixed"
            elif "ldap injection" in attack_message_lower:
                phase_to_check = "phase_mixed"
            elif "xxe" in attack_message_lower or "xml" in attack_message_lower:
                phase_to_check = "phase_mixed"
            elif "nosql injection" in attack_message_lower:
                phase_to_check = "phase_mixed"
            elif "template injection" in attack_message_lower or "ssti" in attack_message_lower:
                phase_to_check = "phase_mixed"
            else:
                # Use detected phase as fallback
                phase_to_check = detected_phase
            
            # Check if this attack phase is disabled
            # Get the phase toggle state directly from the dictionary
            # Default to True (blocking) if key doesn't exist
            phase_enabled = phase_toggles.get(phase_to_check, True)
            
            # Debug logging
            print(f"[WAF DEBUG] ========================================")
            print(f"[WAF DEBUG] Attack detected: '{attack_message[:50]}'")
            print(f"[WAF DEBUG] Mapped to phase: {phase_to_check}")
            print(f"[WAF DEBUG] Phase toggle value: {phase_enabled} (type: {type(phase_enabled)})")
            print(f"[WAF DEBUG] phase_enabled == False: {phase_enabled == False}")
            print(f"[WAF DEBUG] phase_enabled is False: {phase_enabled is False}")
            print(f"[WAF DEBUG] not phase_enabled: {not phase_enabled}")
            print(f"[WAF DEBUG] All phase toggles: {phase_toggles}")
            print(f"[WAF DEBUG] ========================================")
            
            # If phase is disabled (False), allow attack through
            # If phase is enabled (True), block the attack
            # Check: if phase_enabled is False (toggle is OFF), allow through
            if phase_enabled is False:
                # Phase toggle is OFF - allow this attack through (bypass blocking)
                print(f"[WAF DEBUG] ✓✓✓ Phase {phase_to_check} is DISABLED (False) - ALLOWING attack through ✓✓✓")
                fire_and_forget(
                    log_event(
                        settings.logging.db_path,
                        ip,
                        request.url.path,
                        "allowed",
                        f"phase_bypass_{phase_to_check}",
                        200,
                    )
                )
                # Continue processing - request will be forwarded to backend
                # Don't return here, let it proceed to the forwarding section below
            else:
                # Phase toggle is ON (True) or not set (defaults to True) - block the attack
                print(f"[WAF DEBUG] ✗✗✗ Phase {phase_to_check} is ENABLED ({phase_enabled}) - BLOCKING attack ✗✗✗")
                # Only ban IP if phase is enabled - don't ban when phase is disabled
                ban = await ban_manager.ban_ip(ip, verdict.get("message", "blocked"))
                await log_event(settings.logging.db_path, ip, request.url.path, "blocked", verdict.get("message", "rule"), 403)
                return Response(status_code=403, content=f"blocked: {ban['reason']}")
    
    # Rate Limiting Check (if enabled)
    # Always check rate limiting unless it's a rate_limit phase attack and that phase is disabled
    if toggles.get("rate_limiting", True):
        # Skip rate limit check only if this is a rate_limit attack AND that phase is disabled
        skip_rate_limit = (detected_phase == "phase_rate_limit" and not phase_toggles.get("phase_rate_limit", True))
        
        if not skip_rate_limit:
            limiter = get_rate_limiter(request)
            try:
                await limiter.check(request)
            except RateLimitExceeded:
                await behaviour.capture(request, status=429)
                ban = await ban_manager.ban_ip(ip, "rate_limit")
                await log_event(settings.logging.db_path, ip, request.url.path, "blocked", "rate_limit", 429)
                return Response(status_code=429, content=f"rate limited: {ban['reason']}")
    
    # Behavioral Analysis & Anomaly Detection (if enabled)
    features = await behaviour.capture(request)
    # Skip anomaly check only if this is a bot phase attack AND that phase is disabled
    skip_anomaly = (detected_phase == "phase_bot" and not phase_toggles.get("phase_bot", True))
    
    if not skip_anomaly and toggles.get("behavioral_analysis", True) and toggles.get("bot_detection", True) and settings.anomaly.enabled:
        # Require at least 5 requests before anomaly detection kicks in
        if features["rpm"] >= 5:
            score = anomaly.score(features)
            if score > settings.anomaly.threshold:
                ban = await ban_manager.ban_ip(ip, "anomaly")
                await log_event(settings.logging.db_path, ip, request.url.path, "blocked", "anomaly", 403)
                return Response(status_code=403, content=f"blocked: {ban['reason']}")
    headers = dict(request.headers)
    url = f"{settings.backend_url.rstrip('/')}/{path}"
    async with httpx.AsyncClient(follow_redirects=True) as client:
        proxied = await client.request(
            request.method,
            url,
            headers=headers,
            content=body if body else None,
            params=dict(request.query_params),
        )
    fire_and_forget(
        log_event(
            settings.logging.db_path,
            ip,
            request.url.path,
            "allowed",
            "ok",
            proxied.status_code,
        )
    )
    return Response(
        content=proxied.content,
        status_code=proxied.status_code,
        headers=dict(proxied.headers),
    )

