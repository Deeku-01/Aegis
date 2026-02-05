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
    phase_toggles = getattr(request.app.state, "phase_toggles", {})
    
    banned = await ban_manager.is_banned(ip)
    if banned:
        await log_event(settings.logging.db_path, ip, request.url.path, "blocked", "banned", 403)
        return Response(status_code=403, content="banned")
    
    # Read and store body for rule engine inspection
    body = await request.body()
    request.state.body = body
    
    # Detect which phase this request belongs to
    try:
        body_text = body.decode("utf-8", errors="ignore")
    except:
        body_text = body.decode("latin-1", errors="ignore")
    
    detected_phase = PhaseDetector.detect_phase(request, body_text)
    
    # Check if this phase is enabled (if disabled, bypass all security checks for this phase)
    phase_enabled = phase_toggles.get(detected_phase, True)
    
    if not phase_enabled:
        # Phase is disabled - allow request through without security checks
        # But still log it for monitoring
        fire_and_forget(
            log_event(
                settings.logging.db_path,
                ip,
                request.url.path,
                "allowed",
                f"phase_bypass_{detected_phase}",
                200,
            )
        )
        # Forward request without security checks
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
        return Response(
            content=proxied.content,
            status_code=proxied.status_code,
            headers=dict(proxied.headers),
        )
    
    # Phase is enabled - proceed with normal security checks
    
    # Rule Engine Check (if enabled)
    if toggles.get("rule_engine", True):
        verdict = await rule_engine.inspect(request)
        if verdict and verdict.get("action") == "block":
            ban = await ban_manager.ban_ip(ip, verdict.get("message", "blocked"))
            await log_event(settings.logging.db_path, ip, request.url.path, "blocked", verdict.get("message", "rule"), 403)
            return Response(status_code=403, content=f"blocked: {ban['reason']}")
    
    # Rate Limiting Check (if enabled)
    # Only check rate limiting if phase_rate_limit is enabled OR if it's a rate limit attack
    if toggles.get("rate_limiting", True):
        # Check rate limit for rate_limit phase attacks
        if detected_phase == "phase_rate_limit" or phase_toggles.get("phase_rate_limit", True):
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
    # Only check anomaly for bot phase attacks
    if detected_phase == "phase_bot" and phase_toggles.get("phase_bot", True) and toggles.get("behavioral_analysis", True) and toggles.get("bot_detection", True) and settings.anomaly.enabled:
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

