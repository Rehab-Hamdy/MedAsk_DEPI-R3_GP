# tests/test_db_connection.py
import sys
from pathlib import Path
from sqlalchemy import text

# Add parent directory to path so we can import app module
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import engine

def test_database_connection():
    try:
        print("Attempting to connect to database...")
        with engine.connect() as conn:
            print("Connection established!")
            # Use text() to properly format the SQL query
            result = conn.execute(text("SELECT 1"))
            value = result.scalar()
            assert value == 1
            print("[SUCCESS] Database connection successful!")
            return True
    except Exception as e:
        print(f"[ERROR] Database connection failed: {e}")
        return False

if __name__ == "__main__":
    test_database_connection()
