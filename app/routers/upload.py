# Upload router endpoints
# app/routers/upload.py
from fastapi import APIRouter, UploadFile, File, Depends
from app.database import SessionLocal
from app.services.extractor import extract_text_auto
from app.services.chunker import chunk_text
from app.models.db_models import Document, DocChunk
from sqlalchemy.orm import Session
import shutil
import os
import uuid
from datetime import datetime

router = APIRouter()

UPLOAD_DIR = "uploaded_docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/upload_document")
async def upload_document(doc_type: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    # Save file locally
    filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Extract text
    extracted_text = extract_text_auto(file_path)

    # Chunk text
    chunks = chunk_text(extracted_text)

    # Insert Document record
    doc = Document(
        filename=filename,
        doc_type=doc_type,
        uploader="admin",
        uploaded_at=datetime.now()
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Insert chunks into DB
    for idx, ch in enumerate(chunks):
        db_chunk = DocChunk(
            document_id=doc.id,
            page_no=None,
            section=None,
            chunk_index=idx,
            text=ch
        )
        db.add(db_chunk)

    db.commit()

    return {"message": "Document uploaded and processed", "document_id": doc.id, "chunks": len(chunks)}
