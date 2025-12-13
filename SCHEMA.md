# MedAsk Database Schema

This document describes the database schema for the MedAsk application.

## Overview

MedAsk uses PostgreSQL with the pgvector extension for vector similarity search. The schema consists of 4 main tables:

1. **documents** - Stores uploaded document metadata
2. **document_chunks** - Stores text chunks and their embeddings
3. **chats** - Stores chat sessions
4. **chat_messages** - Stores individual messages within chats

## Entity Relationship Diagram

```
documents (1) ────────< (many) document_chunks
chats (1) ────────────< (many) chat_messages
```

## Table Definitions

### documents

Stores metadata about uploaded documents.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY, DEFAULT uuid_generate_v4() | Unique document identifier |
| filename | TEXT | NOT NULL | Original filename |
| filetype | TEXT | NOT NULL | File extension (pdf, docx, txt, csv) |
| content_hash | TEXT | UNIQUE, NULLABLE | SHA256 hash of normalized content (for duplicate detection) |
| uploaded_at | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Upload timestamp |

**Indexes:**
- Unique index on `content_hash` (where not null)

### document_chunks

Stores text chunks extracted from documents and their vector embeddings.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY, DEFAULT uuid_generate_v4() | Unique chunk identifier |
| document_id | UUID | FOREIGN KEY → documents(id) ON DELETE CASCADE, NOT NULL | Reference to parent document |
| content | TEXT | NOT NULL | Text content of the chunk |
| embedding | VECTOR(512) | NOT NULL | 512-dimensional embedding vector |
| created_at | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Creation timestamp |

**Indexes:**
- Vector index on `embedding` (created by pgvector for similarity search)
- Foreign key index on `document_id`

**Notes:**
- Chunks are typically 800 characters with 100 character overlap
- Embeddings are L2-normalized
- Deletion of a document cascades to all its chunks

### chats

Stores chat sessions/conversations.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY, DEFAULT uuid_generate_v4() | Unique chat identifier |
| title | TEXT | NULLABLE | Chat title (usually first question or "New Chat") |
| created_at | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Creation timestamp |

**Notes:**
- Title is auto-generated from the first question if not provided
- Title can be updated by users

### chat_messages

Stores individual messages within chats.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY, DEFAULT uuid_generate_v4() | Unique message identifier |
| chat_id | UUID | FOREIGN KEY → chats(id) ON DELETE CASCADE, NOT NULL | Reference to parent chat |
| role | TEXT | NOT NULL | Message role: "user" or "assistant" |
| content | TEXT | NOT NULL | Message content |
| citations | JSONB | NULLABLE | Array of citations/sources (with chunk_id, filename, score) |
| created_at | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Message timestamp |

**Indexes:**
- Foreign key index on `chat_id`
- Index on `created_at` (for ordering messages)

**Notes:**
- Messages are ordered by `created_at` within each chat
- Citations contain metadata about source chunks used to generate the answer
- Deletion of a chat cascades to all its messages

## Relationships

### documents → document_chunks
- **Type**: One-to-Many
- **Foreign Key**: `document_chunks.document_id` → `documents.id`
- **Cascade**: ON DELETE CASCADE (deleting a document deletes all its chunks)

### chats → chat_messages
- **Type**: One-to-Many
- **Foreign Key**: `chat_messages.chat_id` → `chats.id`
- **Cascade**: ON DELETE CASCADE (deleting a chat deletes all its messages)

## Vector Search

The `document_chunks.embedding` column uses pgvector's `VECTOR(512)` type. This enables:

- **Cosine similarity search** using the `<=>` operator
- **Efficient nearest neighbor search** for RAG retrieval
- **L2-normalized vectors** for consistent similarity calculations

### Example Query

```sql
SELECT 
    dc.content,
    d.filename,
    (dc.embedding <=> :query_vector) AS distance
FROM document_chunks dc
JOIN documents d ON d.id = dc.document_id
ORDER BY dc.embedding <=> :query_vector
LIMIT 40;
```

## Data Flow

1. **Document Upload**:
   - Document → Extract text → Chunk text → Generate embeddings → Store in `documents` and `document_chunks`

2. **Question Answering**:
   - Question → Generate query embedding → Vector search in `document_chunks` → Retrieve top-K chunks → LLM generates answer → Store in `chat_messages`

3. **Chat History**:
   - Messages stored chronologically in `chat_messages` linked to `chats`

## Constraints and Validations

- **Duplicate Prevention**: `content_hash` unique constraint prevents uploading the same document twice
- **File Type Validation**: Handled at application level (pdf, docx, txt, csv)
- **Message Role**: Must be "user" or "assistant" (enforced at application level)
- **Title Length**: Maximum 100 characters (enforced at application level)

## Database Extensions Required

- **pgvector**: For vector similarity search
  ```sql
  CREATE EXTENSION vector;
  ```

## Initialization

Run `init_db.py` to:
1. Create all tables
2. Enable pgvector extension
3. Create necessary indexes

```bash
python Backend/init_db.py
```

