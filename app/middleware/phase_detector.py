"""
Phase Detector - Identifies which attack phase a request belongs to
"""

from fastapi import Request
import urllib.parse


class PhaseDetector:
    """Detects which attack phase a request belongs to based on patterns"""
    
    # SQL Injection patterns (Phase 2)
    SQLI_PATTERNS = [
        "' or 1=1", "' or '1'='1", "union select", "sleep(", "benchmark(",
        "admin'--", "'; drop", "'; delete", "extractvalue(", "updatexml(",
        "or 1=1", "or '1'='1", "1' or", "1=1", "union", "select * from",
        "drop table", "delete from", "insert into", "update set"
    ]
    
    # XSS patterns (Phase 3)
    XSS_PATTERNS = [
        "<script", "onerror=", "onload=", "javascript:", "document.cookie",
        "<img", "<svg", "<iframe", "<body", "eval(", "alert("
    ]
    
    # Command injection patterns (part of mixed attacks)
    CMD_PATTERNS = [
        "; rm -rf", "| cat", "|| ls", "`whoami`", "$(whoami)"
    ]
    
    @staticmethod
    def _decode_payload(text: str) -> str:
        """Decode URL-encoded strings"""
        decoded = text
        for _ in range(3):
            try:
                decoded = urllib.parse.unquote(decoded)
            except:
                break
        return decoded.lower()
    
    @staticmethod
    def detect_phase(request: Request, body_text: str = "") -> str:
        """
        Detect which attack phase a request belongs to
        
        Returns:
            - "phase_normal": Normal traffic
            - "phase_sqli": SQL injection attack
            - "phase_xss": XSS attack
            - "phase_rate_limit": Rate limit attack (detected by behavior, not pattern)
            - "phase_bot": Bot behavior (detected by behavior, not pattern)
            - "phase_mixed": Mixed attack (SQLi + XSS or CMD + XSS)
            - "phase_post": POST-based attack
        """
        # Combine all payload sources
        payloads = []
        
        # URL path
        payloads.append(request.url.path)
        
        # Query parameters
        for key, value in request.query_params.items():
            payloads.append(f"{key}={value}")
            payloads.append(f"{PhaseDetector._decode_payload(key)}={PhaseDetector._decode_payload(value)}")
        
        # Request body
        if body_text:
            payloads.append(body_text)
            payloads.append(PhaseDetector._decode_payload(body_text))
        
        # Combine and lowercase
        combined = "\n".join(payloads).lower()
        
        # Check for SQL injection - check both raw and decoded patterns
        # Also check for common SQL keywords that indicate injection attempts
        has_sqli = (
            any(pattern.lower() in combined for pattern in PhaseDetector.SQLI_PATTERNS) or
            any(keyword in combined for keyword in ["union select", "or 1=1", "or '1'='1", "admin'--", "'; drop", "sleep(", "benchmark("])
        )
        
        # Check for XSS
        has_xss = any(pattern.lower() in combined for pattern in PhaseDetector.XSS_PATTERNS)
        
        # Check for command injection
        has_cmd = any(pattern.lower() in combined for pattern in PhaseDetector.CMD_PATTERNS)
        
        # Check if POST request
        is_post = request.method == "POST"
        
        # Determine phase
        if has_sqli and has_xss:
            return "phase_mixed"
        elif has_cmd and has_xss:
            return "phase_mixed"
        elif has_sqli:
            return "phase_sqli"
        elif has_xss:
            return "phase_xss"
        elif is_post and (has_sqli or has_xss):
            return "phase_post"
        else:
            return "phase_normal"
