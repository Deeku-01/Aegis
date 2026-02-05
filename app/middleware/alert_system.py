"""
Alert System
Manages real-time security alerts and notifications
"""

import time
import json
import aiosqlite
from typing import Dict, List, Optional
from datetime import datetime
from collections import defaultdict
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import httpx


class AlertSystem:
    """Manages security alerts and notifications"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.alert_rules = []
        self.alert_history = []
        self.aggregated_alerts = defaultdict(list)  # Group alerts by type/IP
        
        # Default alert rules
        self._init_default_rules()
    
    def _init_default_rules(self):
        """Initialize default alert rules"""
        self.alert_rules = [
            {
                "id": "critical_attack",
                "name": "Critical Attack Detected",
                "condition": lambda data: data.get("attack_score", 0) >= 90,
                "severity": "critical",
                "channels": ["database"]
            },
            {
                "id": "campaign_detected",
                "name": "Attack Campaign Detected",
                "condition": lambda data: data.get("campaign_detected", False),
                "severity": "high",
                "channels": ["database"]
            },
            {
                "id": "high_rate_attacks",
                "name": "High Rate of Attacks",
                "condition": lambda data: data.get("attack_count_1min", 0) >= 10,
                "severity": "high",
                "channels": ["database"]
            },
            {
                "id": "account_takeover",
                "name": "Potential Account Takeover",
                "condition": lambda data: data.get("account_takeover", False),
                "severity": "critical",
                "channels": ["database"]
            }
        ]
    
    async def create_alert(self, alert_type: str, severity: str, message: str, ip: str = None, metadata: Dict = None):
        """Create a new alert"""
        alert = {
            "timestamp": datetime.utcnow().isoformat(),
            "alert_type": alert_type,
            "severity": severity,
            "message": message,
            "ip": ip,
            "metadata": metadata or {},
            "resolved": False
        }
        
        # Store in database
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    """
                    INSERT INTO alerts (timestamp, alert_type, severity, message, ip, resolved, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        alert["timestamp"],
                        alert["alert_type"],
                        alert["severity"],
                        alert["message"],
                        alert["ip"],
                        0,
                        json.dumps(alert["metadata"])
                    )
                )
                await db.commit()
        except Exception:
            pass
        
        # Check alert rules
        await self._evaluate_rules(alert)
        
        # Aggregate alerts
        self._aggregate_alert(alert)
        
        return alert
    
    def _aggregate_alert(self, alert: Dict):
        """Aggregate similar alerts"""
        key = f"{alert['alert_type']}_{alert.get('ip', 'unknown')}"
        self.aggregated_alerts[key].append(alert)
        
        # Keep only last 100 alerts per key
        if len(self.aggregated_alerts[key]) > 100:
            self.aggregated_alerts[key] = self.aggregated_alerts[key][-100:]
    
    async def _evaluate_rules(self, alert: Dict):
        """Evaluate alert against rules"""
        for rule in self.alert_rules:
            try:
                if rule["condition"](alert.get("metadata", {})):
                    # Trigger notification channels
                    for channel in rule.get("channels", []):
                        if channel == "email":
                            await self._send_email(alert, rule)
                        elif channel == "webhook":
                            await self._send_webhook(alert, rule)
            except Exception:
                pass  # Skip failed rule evaluations
    
    async def _send_email(self, alert: Dict, rule: Dict):
        """Send email alert (requires SMTP configuration)"""
        # This is a placeholder - would need SMTP config
        # For demo purposes, we'll just log it
        pass
    
    async def _send_webhook(self, alert: Dict, rule: Dict):
        """Send webhook notification"""
        webhook_url = rule.get("webhook_url")
        if not webhook_url:
            return
        
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    webhook_url,
                    json={
                        "alert": alert,
                        "rule": rule["name"],
                        "severity": alert["severity"]
                    },
                    timeout=5.0
                )
        except Exception:
            pass  # Fail silently
    
    async def get_recent_alerts(self, limit: int = 50, severity: Optional[str] = None) -> List[Dict]:
        """Get recent alerts"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                query = "SELECT timestamp, alert_type, severity, message, ip, resolved, metadata FROM alerts"
                params = []
                
                if severity:
                    query += " WHERE severity = ?"
                    params.append(severity)
                
                query += " ORDER BY id DESC LIMIT ?"
                params.append(limit)
                
                cursor = await db.execute(query, params)
                rows = await cursor.fetchall()
                
                alerts = []
                for row in rows:
                    alerts.append({
                        "timestamp": row[0],
                        "alert_type": row[1],
                        "severity": row[2],
                        "message": row[3],
                        "ip": row[4],
                        "resolved": bool(row[5]),
                        "metadata": json.loads(row[6]) if row[6] else {}
                    })
                
                return alerts
        except Exception:
            return []
    
    async def resolve_alert(self, alert_id: int):
        """Mark alert as resolved"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE alerts SET resolved = 1 WHERE id = ?",
                    (alert_id,)
                )
                await db.commit()
        except Exception:
            pass
    
    def add_alert_rule(self, rule: Dict):
        """Add custom alert rule"""
        self.alert_rules.append(rule)
    
    async def get_alert_stats(self) -> Dict:
        """Get alert statistics"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Total alerts
                cursor = await db.execute("SELECT COUNT(*) FROM alerts")
                total = (await cursor.fetchone())[0] or 0
                
                # By severity
                cursor = await db.execute(
                    "SELECT severity, COUNT(*) FROM alerts GROUP BY severity"
                )
                by_severity = {row[0]: row[1] for row in await cursor.fetchall()}
                
                # Unresolved
                cursor = await db.execute("SELECT COUNT(*) FROM alerts WHERE resolved = 0")
                unresolved = (await cursor.fetchone())[0] or 0
                
                return {
                    "total": total,
                    "by_severity": by_severity,
                    "unresolved": unresolved
                }
        except Exception:
            return {
                "total": 0,
                "by_severity": {},
                "unresolved": 0
            }
