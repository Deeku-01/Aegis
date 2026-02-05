"""
Clear all WAF data - logs, bans, and reset database
"""
import asyncio
import aiosqlite
from pathlib import Path
from app.config import get_settings

async def clear_all_data():
    """Clear all data from the WAF database"""
    settings = get_settings()
    db_path = settings.logging.db_path
    
    print(f"Clearing all data from: {db_path}")
    
    # Check if database exists
    db_file = Path(db_path)
    if not db_file.exists():
        print("Database file does not exist. Nothing to clear.")
        return
    
    try:
        async with aiosqlite.connect(db_path) as db:
            # Clear all tables
            await db.execute("DELETE FROM requests")
            await db.execute("DELETE FROM bans")
            await db.commit()
            
            # Get counts to verify
            cursor = await db.execute("SELECT COUNT(*) FROM requests")
            request_count = (await cursor.fetchone())[0]
            
            cursor = await db.execute("SELECT COUNT(*) FROM bans")
            ban_count = (await cursor.fetchone())[0]
            
            print(f"✓ Cleared all data:")
            print(f"  - Requests: {request_count} remaining")
            print(f"  - Bans: {ban_count} remaining")
            print(f"\nDatabase is now empty and ready for fresh start!")
            
    except Exception as e:
        print(f"Error clearing data: {e}")

if __name__ == "__main__":
    asyncio.run(clear_all_data())
