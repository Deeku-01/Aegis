"""
IP Address Extraction Utility
Extracts client IP from request headers (X-Forwarded-For, X-Real-IP) or falls back to direct connection IP
"""

from fastapi import Request


def get_client_ip(request: Request) -> str:
    """
    Extract client IP address from request.
    
    Priority:
    1. X-Forwarded-For header (first IP in chain)
    2. X-Real-IP header
    3. Direct connection IP (request.client.host)
    4. Fallback to "unknown"
    
    Args:
        request: FastAPI Request object
        
    Returns:
        str: Client IP address
    """
    # Check X-Forwarded-For header (common in proxy/load balancer setups)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For can contain multiple IPs: "client, proxy1, proxy2"
        # Take the first one (original client)
        ip = forwarded_for.split(",")[0].strip()
        if ip:
            return ip
    
    # Check X-Real-IP header (nginx and other proxies)
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        ip = real_ip.strip()
        if ip:
            return ip
    
    # Fallback to direct connection IP
    if request.client:
        return request.client.host
    
    return "unknown"
