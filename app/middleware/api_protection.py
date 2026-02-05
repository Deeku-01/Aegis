"""
API Protection System
Detects and protects API endpoints with specialized rules
"""

import re
import json
import time
from typing import Dict, Optional, List
from collections import defaultdict
import aiosqlite
from datetime import datetime, timedelta


class APIProtection:
    """Protects API endpoints with specialized security rules"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.api_endpoints = set()  # Track discovered API endpoints
        self.api_keys = {}  # Track API key usage: {key: {ip, usage_count, last_seen}}
        self.rate_limits = defaultdict(lambda: {"count": 0, "reset_time": time.time() + 60})  # Per-endpoint rate limits
        
        # Common API path patterns
        self.api_patterns = [
            r"/api/.*",
            r"/v\d+/.*",
            r"/graphql",
            r"/rest/.*",
            r"/.*\.json$",
            r"/.*\.xml$",
        ]
    
    def is_api_endpoint(self, path: str) -> bool:
        """Check if path is an API endpoint"""
        for pattern in self.api_patterns:
            if re.match(pattern, path, re.IGNORECASE):
                return True
        
        # Check if path is in known API endpoints
        if path in self.api_endpoints:
            return True
        
        # Check for common API indicators
        if any(indicator in path.lower() for indicator in ["/api/", "/v1/", "/v2/", "/graphql", "/rest/"]):
            self.api_endpoints.add(path)
            return True
        
        return False
    
    def extract_api_key(self, request) -> Optional[str]:
        """Extract API key from request"""
        # Check Authorization header
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header.split(" ", 1)[1]
        if auth_header.startswith("ApiKey "):
            return auth_header.split(" ", 1)[1]
        
        # Check X-API-Key header
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return api_key
        
        # Check query parameter
        if "api_key" in request.query_params:
            return request.query_params["api_key"]
        
        return None
    
    async def validate_json(self, body: bytes) -> Dict:
        """Validate JSON structure"""
        try:
            data = json.loads(body.decode("utf-8"))
            return {"valid": True, "data": data, "error": None}
        except json.JSONDecodeError as e:
            return {"valid": False, "data": None, "error": str(e)}
        except UnicodeDecodeError:
            return {"valid": False, "data": None, "error": "Invalid encoding"}
    
    async def validate_graphql(self, body: bytes) -> Dict:
        """Basic GraphQL validation"""
        try:
            data = json.loads(body.decode("utf-8"))
            
            # Check for GraphQL structure
            if not isinstance(data, dict):
                return {"valid": False, "error": "Invalid GraphQL structure"}
            
            # Check for query/mutation
            if "query" not in data and "mutation" not in data:
                return {"valid": False, "error": "Missing query or mutation"}
            
            # Check query depth (basic protection)
            query = data.get("query", "")
            depth = query.count("{") - query.count("}")
            if depth > 10:  # Prevent deep queries
                return {"valid": False, "error": "Query depth too high"}
            
            return {"valid": True, "data": data, "error": None}
        except Exception as e:
            return {"valid": False, "data": None, "error": str(e)}
    
    async def check_rate_limit(self, endpoint: str, limit: int = 100, window: int = 60) -> Dict:
        """Check per-endpoint rate limit"""
        now = time.time()
        key = f"api_{endpoint}"
        
        if key not in self.rate_limits or now > self.rate_limits[key]["reset_time"]:
            self.rate_limits[key] = {
                "count": 0,
                "reset_time": now + window
            }
        
        self.rate_limits[key]["count"] += 1
        
        if self.rate_limits[key]["count"] > limit:
            return {
                "allowed": False,
                "limit": limit,
                "current": self.rate_limits[key]["count"],
                "reset_in": int(self.rate_limits[key]["reset_time"] - now)
            }
        
        return {
            "allowed": True,
            "limit": limit,
            "current": self.rate_limits[key]["count"],
            "reset_in": int(self.rate_limits[key]["reset_time"] - now)
        }
    
    async def track_api_key(self, api_key: str, ip: str):
        """Track API key usage"""
        if api_key not in self.api_keys:
            self.api_keys[api_key] = {
                "ip": ip,
                "usage_count": 0,
                "first_seen": time.time(),
                "last_seen": time.time()
            }
        
        self.api_keys[api_key]["usage_count"] += 1
        self.api_keys[api_key]["last_seen"] = time.time()
    
    async def detect_api_abuse(self, request, path: str) -> Dict:
        """Detect API abuse patterns"""
        issues = []
        
        # Check for unusual endpoints
        if path not in self.api_endpoints:
            # New endpoint discovery
            if len(self.api_endpoints) > 0:
                # Check if similar to known endpoints
                known_prefixes = {ep.split("/")[1] for ep in self.api_endpoints if "/" in ep}
                current_prefix = path.split("/")[1] if "/" in path else ""
                
                if current_prefix not in known_prefixes:
                    issues.append(f"Unknown API endpoint: {path}")
        
        # Check for malformed requests
        if request.method in ["POST", "PUT", "PATCH"]:
            body = await request.body()
            if body:
                # Try to parse as JSON
                json_result = await self.validate_json(body)
                if not json_result["valid"]:
                    issues.append(f"Invalid JSON: {json_result.get('error', 'Unknown error')}")
        
        # Check for suspicious headers
        suspicious_headers = ["X-Forwarded-Host", "X-Original-URL", "X-Rewrite-URL"]
        for header in suspicious_headers:
            if header in request.headers:
                issues.append(f"Suspicious header: {header}")
        
        return {
            "is_abuse": len(issues) > 0,
            "issues": issues,
            "severity": "high" if len(issues) >= 2 else "medium" if len(issues) == 1 else "low"
        }
    
    async def inspect(self, request, path: str) -> Dict:
        """
        Inspect API request for security issues
        
        Returns:
            dict with security assessment
        """
        if not self.is_api_endpoint(path):
            return {"is_api": False}
        
        result = {
            "is_api": True,
            "endpoint": path,
            "method": request.method,
            "issues": [],
            "action": "allow"
        }
        
        # Extract API key
        api_key = self.extract_api_key(request)
        if api_key:
            await self.track_api_key(api_key, request.client.host if request.client else "unknown")
            result["has_api_key"] = True
        else:
            result["has_api_key"] = False
        
        # Check rate limit
        rate_limit_result = await self.check_rate_limit(path)
        if not rate_limit_result["allowed"]:
            result["issues"].append(f"Rate limit exceeded: {rate_limit_result['current']}/{rate_limit_result['limit']}")
            result["action"] = "block"
        
        # Validate request body
        if request.method in ["POST", "PUT", "PATCH"]:
            body = await request.body()
            if body:
                # Check if GraphQL
                if "/graphql" in path.lower():
                    graphql_result = await self.validate_graphql(body)
                    if not graphql_result["valid"]:
                        result["issues"].append(f"Invalid GraphQL: {graphql_result.get('error', 'Unknown error')}")
                        result["action"] = "block"
                else:
                    # Validate as JSON
                    json_result = await self.validate_json(body)
                    if not json_result["valid"]:
                        result["issues"].append(f"Invalid JSON: {json_result.get('error', 'Unknown error')}")
                        result["action"] = "challenge"  # Challenge instead of block for malformed JSON
        
        # Detect abuse
        abuse_result = await self.detect_api_abuse(request, path)
        if abuse_result["is_abuse"]:
            result["issues"].extend(abuse_result["issues"])
            if abuse_result["severity"] == "high":
                result["action"] = "block"
            elif abuse_result["severity"] == "medium" and result["action"] == "allow":
                result["action"] = "challenge"
        
        return result
