from pathlib import Path
import yaml
import urllib.parse
import re
from fastapi import Request


class RuleEngine:
    def __init__(self, rules_path: Path) -> None:
        self.rules_path = rules_path
        self.rules = self._load_rules()

    def _load_rules(self) -> list[dict]:
        with self.rules_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return data.get("rules", [])

    def _decode_url_encoded(self, text: str) -> str:
        """Decode URL-encoded strings multiple times to handle double encoding"""
        decoded = text
        for _ in range(3):  # Handle double/triple encoding
            try:
                decoded = urllib.parse.unquote(decoded)
            except:
                break
        return decoded

    def _extract_payloads(self, request: Request, body_text: str) -> str:
        """Extract and decode all possible payload locations"""
        payloads = []
        
        # URL path
        payloads.append(request.url.path)
        
        # Query parameters - decode each value
        for key, value in request.query_params.items():
            payloads.append(f"{key}={value}")
            # Decode URL-encoded values
            decoded_key = self._decode_url_encoded(key)
            decoded_value = self._decode_url_encoded(value)
            payloads.append(f"{decoded_key}={decoded_value}")
        
        # Full query string
        query_string = str(request.query_params)
        payloads.append(query_string)
        payloads.append(self._decode_url_encoded(query_string))
        
        # Request body
        payloads.append(body_text)
        payloads.append(self._decode_url_encoded(body_text))
        
        # For form-encoded POST data, also parse key-value pairs
        if request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
            try:
                parsed = urllib.parse.parse_qs(body_text)
                for key, values in parsed.items():
                    for value in values:
                        payloads.append(f"{key}={value}")
                        payloads.append(f"{self._decode_url_encoded(key)}={self._decode_url_encoded(value)}")
            except:
                pass
        
        # Combine all payloads
        combined = "\n".join(payloads).lower()
        return combined

    async def inspect(self, request: Request) -> dict | None:
        # Get request body
        if hasattr(request.state, "body"):
            body_bytes = request.state.body
        else:
            body_bytes = await request.body()
            request.state.body = body_bytes
        
        try:
            body_text = body_bytes.decode("utf-8", errors="ignore")
        except:
            body_text = body_bytes.decode("latin-1", errors="ignore")
        
        # Extract and decode all payloads
        payload = self._extract_payloads(request, body_text)
        
        # Check each rule
        for rule in self.rules:
            if rule.get("type") == "contains":
                for pattern in rule.get("patterns", []):
                    pattern_lower = pattern.lower()
                    # Direct pattern match
                    if pattern_lower in payload:
                        return {
                            "id": rule.get("id"),
                            "message": rule.get("message"),
                            "action": rule.get("action", "block"),
                        }
                    # Also check URL-encoded version of pattern
                    encoded_pattern = urllib.parse.quote(pattern_lower)
                    # Check both encoded pattern and decoded payload
                    decoded_payload = self._decode_url_encoded(payload)
                    if encoded_pattern.lower() in payload or pattern_lower in decoded_payload:
                        return {
                            "id": rule.get("id"),
                            "message": rule.get("message"),
                            "action": rule.get("action", "block"),
                        }
                    # Also check if pattern appears in any part of the decoded payload (handles spaces, etc.)
                    if pattern_lower.replace(" ", "") in decoded_payload.replace(" ", ""):
                        return {
                            "id": rule.get("id"),
                            "message": rule.get("message"),
                            "action": rule.get("action", "block"),
                        }
            
            elif rule.get("type") == "regex":
                # Support regex patterns for more flexible matching
                for pattern in rule.get("patterns", []):
                    try:
                        if re.search(pattern, payload, re.IGNORECASE):
                            return {
                                "id": rule.get("id"),
                                "message": rule.get("message"),
                                "action": rule.get("action", "block"),
                            }
                    except re.error:
                        # Invalid regex, skip
                        continue
        
        return None

