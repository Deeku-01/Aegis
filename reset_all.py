"""
Complete reset - Delete database file and let it recreate fresh
"""
import asyncio
from pathlib import Path
from app.config import get_settings

def reset_all():
    """Delete database file completely for fresh start"""
    settings = get_settings()
    db_path = settings.logging.db_path
    
    db_file = Path(db_path)
    
    if db_file.exists():
        db_file.unlink()
        print(f"✓ Deleted database file: {db_path}")
        print(f"  Database will be recreated automatically on next server start")
    else:
        print(f"Database file does not exist: {db_path}")
        print(f"  Nothing to delete - database will be created on first request")
    
    print(f"\n✓ Reset complete!")
    print(f"  - All logs cleared")
    print(f"  - All bans cleared")
    print(f"  - Phase toggles will reset to defaults on server restart")
    print(f"\nRestart your WAF server to start fresh.")

if __name__ == "__main__":
    reset_all()
