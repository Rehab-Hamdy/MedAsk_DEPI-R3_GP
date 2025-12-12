# Database models
# app/models/db_models.py
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, ForeignKey, TIMESTAMP
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Document(Base):
    __tablename__ = "Documents"
    __table_args__ = {"schema": "rag"}

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    doc_type = Column(String)
    uploader = Column(String)
    uploaded_at = Column(TIMESTAMP)

class DocChunk(Base):
    __tablename__ = "DocChunks"
    __table_args__ = {"schema": "rag"}

    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("rag.Documents.id"))
    page_no = Column(Integer)
    section = Column(Text)
    chunk_index = Column(Integer)
    text = Column(Text, nullable=False)
