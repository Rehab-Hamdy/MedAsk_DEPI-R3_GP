from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID


class UploadResponse(BaseModel):
    document_id: UUID
    chunks: int


class AskRequest(BaseModel):
    question: str
    chat_id: Optional[str] = None


class AskResponse(BaseModel):
    answer: str
    sources: List[str] = []


class ChatCreate(BaseModel):
    title: Optional[str] = "New Chat"


class ChatResponse(BaseModel):
    chat_id: str
    title: str
    created_at: str
    message_count: int = 0


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    created_at: str
    citations: Optional[List] = None

