import time
from app.logging import models


class BanManager:
    def __init__(self, db_path: str, duration: int) -> None:
        self.db_path = db_path
        self.duration = duration

    async def is_banned(self, ip: str) -> dict | None:
        now_ts = int(time.time())
        return await models.active_ban(self.db_path, ip, now_ts)

    async def ban_ip(self, ip: str, reason: str) -> dict:
        expires_at = int(time.time()) + self.duration
        await models.record_ban(self.db_path, ip, reason, expires_at)
        return {"ip": ip, "reason": reason, "expires_at": expires_at}

    async def unban_ip(self, ip: str) -> bool:
        """Unban an IP by setting all its active bans to expired"""
        import aiosqlite
        now_ts = int(time.time())
        async with aiosqlite.connect(self.db_path) as db:
            # Set expires_at to past time to effectively unban (only for active bans)
            cursor = await db.execute(
                "UPDATE bans SET expires_at = ? WHERE ip = ? AND expires_at > ?",
                (now_ts - 1, ip, now_ts)
            )
            await db.commit()
            return cursor.rowcount > 0

