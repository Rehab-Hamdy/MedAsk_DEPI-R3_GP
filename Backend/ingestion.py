import os
import uuid
import hashlib
import re
import io
from typing import List, Optional
import pandas as pd
from pypdf import PdfReader
import docx
from sqlalchemy.orm import Session
from sentence_transformers import SentenceTransformer
from models import Document, DocumentChunk
import numpy as np


EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/distiluse-base-multilingual-cased-v2"
)

ST_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu").strip().lower()
ST_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "64"))

_model: Optional[SentenceTransformer] = None

def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        try:
            print(f"Loading embedding model: {EMBEDDING_MODEL} on device={ST_DEVICE}")
            _model = SentenceTransformer(EMBEDDING_MODEL, device=ST_DEVICE)
            print("Embedding model loaded successfully")
        except Exception as e:
            raise RuntimeError(f"Could not load embedding model: {e}")
    return _model

# ---------- File readers ----------
def _read_pdf_bytes(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join([(p.extract_text() or "") for p in reader.pages])

def _read_docx_bytes(data: bytes) -> str:
    d = docx.Document(io.BytesIO(data))
    return "\n".join([para.text for para in d.paragraphs])

def _read_txt_bytes(data: bytes) -> str:
    return data.decode("utf-8", errors="ignore")

def _read_csv_bytes(data: bytes) -> str:
    df = pd.read_csv(io.BytesIO(data))
    df = df.fillna("")
    lines = []
    for _, row in df.iterrows():
        line = " | ".join(f"{col}: {row[col]}" for col in df.columns)
        lines.append(line)
    return "\n".join(lines)

def extract_text_from_bytes(file_bytes: bytes, filetype: str) -> str:
    ft = (filetype or "").lower()
    print(f"Extracting text from {ft} file ({len(file_bytes)} bytes)")
    
    try:
        if ft == "pdf":
            text = _read_pdf_bytes(file_bytes)
        elif ft == "docx":
            text = _read_docx_bytes(file_bytes)
        elif ft == "txt":
            text = _read_txt_bytes(file_bytes)
        elif ft == "csv":
            text = _read_csv_bytes(file_bytes)
        else:
            raise ValueError(f"Unsupported file type: {filetype}")
        
        print(f"Extracted {len(text)} characters of text")
        if len(text.strip()) == 0:
            print("Warning: Extracted text is empty")
        return text
    except Exception as e:
        print(f"Error extracting text from {ft} file: {e}")
        raise Exception(f"Failed to extract text from {ft} file: {e}")

# ---------- Chunk & Embed ----------
def chunk_text(text: str, max_chars: int = 800, overlap: int = 100) -> List[str]:
    text = (text or "").strip()
    print(f"Chunking text of length {len(text)} with max_chars={max_chars}, overlap={overlap}")
    
    if not text:
        print("Warning: Empty text provided for chunking")
        return []
    
    chunks, i, n = [], 0, len(text)
    step = max(1, max_chars - overlap)
    
    while i < n:
        end = min(i + max_chars, n)
        piece = text[i:end].strip()
        if piece:
            chunks.append(piece)
        i += step
    
    print(f"Created {len(chunks)} chunks")
    return chunks

def _embed_passages_batch(texts: List[str]) -> List[List[float]]:
    try:
        print(f"Embedding {len(texts)} text chunks...")
        model = get_model()
        vecs = model.encode(
            texts,
            batch_size=max(1, len(texts)),
            normalize_embeddings=True,   # auto L2 normalize
        )
        result = vecs.tolist()
        print(f"Successfully embedded {len(result)} chunks")
        return result
    except Exception as e:
        print(f"Error during embedding: {e}")
        raise Exception(f"Embedding failed: {e}")

def embed_query(question: str) -> List[float]:
    model = get_model()
    v = model.encode(
        [question],
        batch_size=1,
        normalize_embeddings=True,
    )[0]
    return v.tolist()

# ---------- Hash helpers ----------
def _normalize_text_for_hash(text: str) -> str:
    lowered = text.lower()
    collapsed = re.sub(r"\s+", " ", lowered)
    return collapsed.strip()

def _sha256_hex(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8", errors="ignore")).hexdigest()

# ---------- Ingestion pipeline ----------
def process_document_from_bytes(
    db: Session,
    file_bytes: bytes,
    filename: str,
    filetype: str,
    chunk_size: int = 800,
    chunk_overlap: int = 100,
    embedding_batch_size: int = 64,
    insert_batch_size: int = 200,
):
    text_all = extract_text_from_bytes(file_bytes, filetype)
    normalized = _normalize_text_for_hash(text_all)
    content_hash = _sha256_hex(normalized)

    # Check for duplicate documents
    existing = (
        db.query(Document)
        .filter(Document.content_hash == content_hash)
        .first()
    )
    if existing is not None:
        raise ValueError("DUPLICATE_DOCUMENT")

    doc = Document(
        id=uuid.uuid4(),
        filename=filename,
        filetype=filetype.lower(),
        content_hash=content_hash,
    )
    db.add(doc)
    db.flush()

    chunks = chunk_text(text_all, max_chars=chunk_size, overlap=chunk_overlap)
    total = len(chunks)
    
    print(f"Created {total} chunks from document")

    if total == 0:
        print("Warning: No chunks created from document")
        return {"document_id": doc.id, "chunks": 0}

    try:
        for start in range(0, total, embedding_batch_size):
            end = min(start + embedding_batch_size, total)
            batch_texts = chunks[start:end]
            print(f"Processing batch {start//embedding_batch_size + 1}: chunks {start+1}-{end}")
            
            batch_vecs = _embed_passages_batch(batch_texts)

            batch_objects: List[DocumentChunk] = [
                DocumentChunk(
                    id=uuid.uuid4(),
                    document_id=doc.id,
                    content=content,
                    embedding=vec,
                )
                for content, vec in zip(batch_texts, batch_vecs)
            ]
            for i in range(0, len(batch_objects), insert_batch_size):
                slice_objs = batch_objects[i : i + insert_batch_size]
                if not slice_objs:
                    continue
                db.bulk_save_objects(slice_objs)
                db.flush()
                db.commit()
                print(f"Saved {len(slice_objs)} chunks to database")
    except Exception as e:
        print(f"Error during chunk processing: {e}")
        db.rollback()
        raise Exception(f"Failed to process document chunks: {e}")

    return {"document_id": doc.id, "chunks": total}

