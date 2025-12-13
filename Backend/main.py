import os
import uuid
from typing import List, Tuple
from datetime import datetime
import re

from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import text
import numpy as np

from database import get_db, engine
from models import Document, DocumentChunk, Chat, ChatMessage
from schemas import (
    UploadResponse, AskRequest, AskResponse,
    ChatResponse, MessageResponse, ChatCreate
)
from ingestion import process_document_from_bytes, embed_query
from llm import (
    generate_text, make_prompt, rewrite_query_with_history,
    classify_message_llm, judge_answer_llm, make_unknown_reply_llm
)

app = FastAPI(title="MedAsk RAG Backend")

# Mount static folder
app.mount("/static", StaticFiles(directory="../Frontend"), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- FRONTEND ROUTES ----------
@app.get("/", response_class=HTMLResponse)
def index():
    """Redirect to upload page"""
    return HTMLResponse(content='<html><head><meta http-equiv="refresh" content="0; url=/upload"></head></html>')

@app.get("/upload", response_class=HTMLResponse)
def upload_page():
    try:
        with open("../Frontend/pages/upload.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Upload page not found</h1>", status_code=404)

@app.get("/ask", response_class=HTMLResponse)
def ask_page():
    try:
        with open("../Frontend/pages/ask.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Ask page not found</h1>", status_code=404)

# ---------- CHAT MANAGEMENT ----------
@app.post("/chats", response_model=ChatResponse)
def create_chat(payload: ChatCreate = ChatCreate(), db: Session = Depends(get_db)):
    chat = Chat(title=payload.title or "New Chat")
    db.add(chat)
    db.commit()
    db.refresh(chat)
    
    return ChatResponse(
        chat_id=str(chat.id),
        title=chat.title or "New Chat",
        created_at=chat.created_at.isoformat(),
        message_count=0
    )

@app.get("/chats", response_model=List[ChatResponse])
def get_all_chats(db: Session = Depends(get_db)):
    chats = db.query(Chat).order_by(Chat.created_at.desc()).all()
    return [
        ChatResponse(
            chat_id=str(chat.id),
            title=chat.title or "New Chat",
            created_at=chat.created_at.isoformat(),
            message_count=len(chat.messages)
        )
        for chat in chats
    ]

@app.get("/chats/{chat_id}/messages", response_model=List[MessageResponse])
def get_chat_messages(chat_id: str, db: Session = Depends(get_db)):
    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    messages = db.query(ChatMessage).filter(ChatMessage.chat_id == chat_id).order_by(ChatMessage.created_at).all()
    
    return [
        MessageResponse(
            id=str(msg.id),
            role=msg.role,
            content=msg.content,
            created_at=msg.created_at.isoformat(),
            citations=msg.citations
        )
        for msg in messages
    ]

@app.delete("/chats/{chat_id}")
def delete_chat(chat_id: str, db: Session = Depends(get_db)):
    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    db.delete(chat)
    db.commit()
    return {"message": "Chat deleted successfully"}

@app.put("/chats/{chat_id}/title")
def update_chat_title(chat_id: str, payload: dict, db: Session = Depends(get_db)):
    title = payload.get("title")
    if not title:
        raise HTTPException(status_code=400, detail="title is required")
    
    if len(title) > 100:
        raise HTTPException(status_code=400, detail="Title is too long. Maximum 100 characters allowed.")
    
    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    chat.title = title
    db.commit()
    return {"message": "Chat title updated successfully", "title": title}

# ---------- RAG API with MEMORY ----------
@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest, db: Session = Depends(get_db)):
    # 1) Get (or create) chat
    if payload.chat_id:
        chat = db.query(Chat).filter(Chat.id == payload.chat_id).first()
        if not chat:
            raise HTTPException(status_code=404, detail="Chat not found")
    else:
        chat = db.query(Chat).order_by(Chat.created_at.desc()).first()
        if not chat:
            chat = Chat(title=payload.question[:80] if len(payload.question) > 80 else payload.question)
            db.add(chat)
            db.flush()

    # 2) LLM decides if greeting-only (early exit; NO retrieval; NO sources)
    cls = classify_message_llm(payload.question)
    if cls.get("intent") == "greeting_only":
        greet = cls.get("reply") or ("مرحباً! كيف يمكنني مساعدتك؟" if re.search(r'[\u0600-\u06FF]', payload.question) else "Hi! How can I help you today?")
        try:
            db.add(ChatMessage(chat_id=chat.id, role="user", content=payload.question))
            db.add(ChatMessage(chat_id=chat.id, role="assistant", content=greet, citations=[]))
            db.commit()
        except Exception:
            db.rollback()
        return AskResponse(answer=greet, sources=[])

    # 3) Recent history for rewrite + answer prompt
    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.chat_id == chat.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(8)
        .all()
    )
    history: List[Tuple[str, str]] = [(m.role, m.content) for m in reversed(history_rows)]

    # 4) Rewrite to standalone query
    history_for_rewrite = history[-7:]
    standalone_query = rewrite_query_with_history(
        payload.question, history_for_rewrite + [("user", payload.question)]
    )

    # 5) Embed & retrieve top-K chunks
    qvec = embed_query(standalone_query)
    qvec_np = np.array(qvec, dtype=np.float32)

    top_k = int(os.getenv("RAG_TOP_K", "40"))
    rows = db.execute(
        text(f"""
            SELECT 
                dc.id AS chunk_id,
                dc.content AS content,
                d.filename AS filename,
                (dc.embedding <=> (:q)::vector) AS distance
            FROM document_chunks AS dc
            JOIN documents AS d ON d.id = dc.document_id
            ORDER BY dc.embedding <=> (:q)::vector
            LIMIT {top_k}
        """),
        {"q": qvec_np.tolist()}
    ).fetchall()

    # 5.a) No retrieved rows → ask LLM to produce a polite unknown reply (NO sources)
    if not rows:
        unknown_reply = make_unknown_reply_llm(payload.question)
        try:
            db.add(ChatMessage(chat_id=chat.id, role="user", content=payload.question))
            db.add(ChatMessage(chat_id=chat.id, role="assistant", content=unknown_reply, citations=[]))
            db.commit()
        except Exception:
            db.rollback()
        return AskResponse(answer=unknown_reply, sources=[])

    def row2score(r): return max(0.0, 1.0 - float(r.distance))
    keep = int(os.getenv("RAG_LLM_SNIPPETS", "8"))
    snippets = [r.content for r in rows]

    # 6) Build answer prompt and get LLM draft answer
    history_for_answer = history[-6:]
    prompt = make_prompt(
        question=payload.question,
        context_snippets=snippets[:keep],
        chat_history=history_for_answer
    )

    try:
        answer_text = generate_text(prompt)
        answer_text = re.sub(r'\n*Sources?:.*', '', answer_text, flags=re.IGNORECASE).strip()
    except Exception as e:
        error_msg = str(e)
        provider = os.getenv("LLM_PROVIDER", "groq").upper()
        if "API key" in error_msg or "API_KEY" in error_msg or "not set" in error_msg:
            raise HTTPException(status_code=500, detail=f"API key error: Please check your {provider}_API_KEY environment variable. See LLM_SETUP.md for setup instructions.")
        else:
            raise HTTPException(status_code=500, detail=f"LLM error: {e}")

    # 7) Ask the LLM-judge if this answer is "answerable" or "unknown"
    verdict = judge_answer_llm(payload.question, snippets[:keep], answer_text)
    is_unknown = verdict.get("status") == "unknown"

    # 8) Prepare sources only if answerable
    citations = []
    unique_filenames = []
    final_answer = answer_text

    if not is_unknown:
        citations = [
            {"chunk_id": str(r.chunk_id), "filename": r.filename, "score": row2score(r)}
            for r in rows[:keep]
        ]
        seen = set()
        for r in rows[:keep]:
            if r.filename and r.filename not in seen:
                unique_filenames.append(r.filename)
                seen.add(r.filename)
        if unique_filenames:
            final_answer += "\n\nSources:\n" + "\n".join(unique_filenames)
        sources_to_return = unique_filenames
    else:
        sources_to_return = []

    # 9) Persist exchange
    try:
        db.add(ChatMessage(chat_id=chat.id, role="user", content=payload.question))
        db.add(ChatMessage(
            chat_id=chat.id,
            role="assistant",
            content=final_answer,
            citations=citations if not is_unknown else []
        ))
        
        try:
            msg_count = db.query(ChatMessage).filter(ChatMessage.chat_id == chat.id).count()
            if (msg_count == 0) or (not chat.title) or (chat.title.strip().lower() == "new chat"):
                chat.title = payload.question[:80] if len(payload.question) > 80 else payload.question
        except Exception:
            pass
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error persisting chat: {e}")

    return AskResponse(answer=final_answer, sources=sources_to_return)

# ---------- DOCUMENT UPLOAD ----------
@app.post("/upload", response_model=UploadResponse)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    filetype = file.filename.split(".")[-1] if "." in file.filename else "txt"
    file_bytes = file.file.read()

    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    print(f"Processing upload: {file.filename} ({len(file_bytes)} bytes)")

    try:
        result = process_document_from_bytes(
            db=db,
            file_bytes=file_bytes,
            filename=file.filename,
            filetype=filetype,
        )
        print(f"Upload successful: {result}")
        return UploadResponse(**result)
    except ValueError as e:
        if str(e) == "DUPLICATE_DOCUMENT":
            raise HTTPException(status_code=409, detail="Duplicate document")
        print(f"ValueError during upload: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid document: {e}")
    except Exception as e:
        print(f"Error during upload: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.get("/documents")
def list_documents(db: Session = Depends(get_db)):
    documents = db.query(Document).order_by(Document.uploaded_at.desc()).all()
    
    result = []
    for doc in documents:
        chunk_count = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).count()
        result.append({
            "id": str(doc.id),
            "filename": doc.filename,
            "filetype": doc.filetype,
            "uploaded_at": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
            "chunk_count": chunk_count,
        })
    
    return {"documents": result}

@app.delete("/documents/{document_id}")
def delete_document(document_id: uuid.UUID, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        db.delete(document)
        db.commit()
        return {"message": "Document deleted successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")

# ---------- DB setup ----------
@app.on_event("startup")
def _ensure_indexes():
    """Ensure database indexes and extensions exist"""
    with engine.begin() as conn:
        # Enable pgvector extension
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        
        # Create unique index for content_hash if column exists
        conn.execute(text("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1
                    FROM information_schema.columns
                    WHERE table_name='documents' AND column_name='content_hash'
                ) THEN
                    CREATE UNIQUE INDEX IF NOT EXISTS ux_documents_hash
                    ON documents (content_hash)
                    WHERE content_hash IS NOT NULL;
                END IF;
            END $$;
        """))

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "MedAsk RAG backend is running"}

