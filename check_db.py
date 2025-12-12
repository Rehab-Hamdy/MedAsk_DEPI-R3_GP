from app.database import SessionLocal
from app.models.db_models import Document, DocChunk

def check_db():
    db = SessionLocal()
    try:
        # Check Documents table
        print("\nDocuments in database:")
        docs = db.query(Document).all()
        for doc in docs:
            print(f"ID: {doc.id}, Filename: {doc.filename}, Type: {doc.doc_type}")
        
        # Check DocChunks table
        print("\nChunks in database:")
        chunks = db.query(DocChunk).all()
        print(f"Total chunks: {len(chunks)}")
        if chunks:
            print(f"First chunk's document_id: {chunks[0].document_id}")
            
    finally:
        db.close()

if __name__ == "__main__":
    check_db()