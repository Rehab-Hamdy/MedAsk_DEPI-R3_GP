from sqlalchemy import inspect, text
from app.database import engine

def check_tables_exist():
    inspector = inspect(engine)
    required_tables = {
        'rag.documents',
        'rag.docs',
        'rag.docs_chunks',
        'rag.document_chunks',
        'rag.docchunks',
        'medical.hospitals',
        'medical.doctors',
        'medical.services',
        'rag.conversations',
        'rag.messages',
        'rag.auditlogs'
    }
    
    all_tables = set()
    for schema in ['rag', 'medical']:
        try:
            tables = inspector.get_table_names(schema=schema)
            all_tables.update(f"{schema}.{t.lower()}" for t in tables)
        except Exception as e:
            print(f"Error getting tables for schema {schema}: {e}")
    
    print("\nChecking required tables...")
    missing_tables = required_tables - all_tables
    
    if missing_tables:
        print("\n[WARNING] Missing tables:")
        for table in sorted(missing_tables):
            print(f"- {table}")
    else:
        print("\n[SUCCESS] All required tables exist!")
    
    print("\nExisting tables:")
    for table in sorted(all_tables):
        print(f"- {table}")

def check_rag_schema():
    with engine.connect() as conn:
        print("\nChecking RAG schema...")
        try:
            # Check if Documents table has required columns
            result = conn.execute(text(
                """
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_schema = 'rag' AND table_name = 'documents'
                """
            ))
            print("\nDocuments table columns:")
            for row in result:
                print(f"- {row[0]}: {row[1]}")
                
            # Check if DocChunks table has required columns
            result = conn.execute(text(
                """
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_schema = 'rag' AND table_name = 'docchunks'
                """
            ))
            print("\nDocChunks table columns:")
            for row in result:
                print(f"- {row[0]}: {row[1]}")
                
        except Exception as e:
            print(f"Error checking schema: {e}")

if __name__ == "__main__":
    check_tables_exist()
    check_rag_schema()
