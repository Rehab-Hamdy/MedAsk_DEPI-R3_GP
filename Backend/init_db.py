"""
Database initialization script for MedAsk.
Run this script once to create the database tables.
"""
from database import init_db, engine
from models import Base

if __name__ == "__main__":
    print("Initializing MedAsk database...")
    print("Creating tables...")
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Enable pgvector extension
    from sqlalchemy import text
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        print("✓ pgvector extension enabled")
    
    print("✓ Database initialized successfully!")
    print("\nYou can now start the FastAPI server with: uvicorn main:app --reload")

