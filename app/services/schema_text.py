# LLM schema reference
# app/services/schema_text.py

SQL_SCHEMA_TEXT = """
SCHEMA (only these tables exist):

medical.Doctors(
    id, name, specialty, price, rating, telehealth_available, hospital_id, created_at
)

medical.Hospitals(
    id, name, city, address, phone, rating, services, created_at
)

medical.Services(
    id, hospital_id, service_name, price, created_at
)

rag.Documents(
    id, filename, doc_type, uploader, uploaded_at
)

rag.DocChunks(
    id, document_id, page_no, section, chunk_index, text, embedding, created_at
)

rag.Conversations(
    id, user_id, title, created_at
)

rag.Messages(
    id, conversation_id, role, content, embedding, created_at
)
"""
