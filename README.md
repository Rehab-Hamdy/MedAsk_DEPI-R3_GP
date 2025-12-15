# 🩺 MedAsk — Medical Document Question Answering System (RAG)

MedAsk is a **Retrieval-Augmented Generation (RAG)** system that allows users to upload medical documents and ask natural-language questions about them.
The system generates answers **strictly from the uploaded documents**, ensuring safety, accuracy, and zero hallucination — which is critical for medical use cases.

---

## 🚀 Key Features

* 📄 Upload medical documents (PDF, DOCX, TXT, CSV)
* 🔍 Semantic search using vector embeddings (pgvector)
* 🤖 RAG-based question answering (no external knowledge)
* 💬 Conversational chat with memory (multi-turn questions)
* 🌍 Arabic & English support (automatic language detection)
* ⚖️ Answer validation to prevent hallucinations
* 🧠 Free & local embeddings (Sentence-Transformers)
* 🗄 PostgreSQL for both relational data and vector storage

---

## 🧠 How MedAsk Works (High Level)

1. User uploads medical documents
2. Documents are:
   
   * Read and cleaned
   * Split into overlapping text chunks
   * Converted into vector embeddings
   * Stored in PostgreSQL using pgvector
4. User asks a question
5. The question is:

   * Rewritten using chat history
   * Converted into a vector embedding
6. Most relevant document chunks are retrieved
7. The LLM generates an answer **only from retrieved content**
8. The answer is validated against the context
9. Chat history is stored for future follow-up questions

---

## 🧱 System Architecture

**Backend**

* FastAPI (REST API)
* SQLAlchemy ORM

**Database**

* PostgreSQL
* pgvector extension

**AI Components**

* Embedding model:
  `sentence-transformers/distiluse-base-multilingual-cased-v2`
* LLM providers (configurable):

  * Groq

**Frontend**

* HTML / CSS / JavaScript
* Simple UI focused on AI functionality

---

## 🗂 Database Design

### Core Tables

* `documents` — uploaded file metadata
* `document_chunks` — text chunks + vector embeddings
* `chats` — chat sessions
* `chat_messages` — conversation history with citations

### Vector Storage

* Embeddings stored using **pgvector**
* Cosine similarity used for retrieval

---

## 📥 Document Ingestion Pipeline

* Supported formats:

  * PDF
  * DOCX
  * TXT
  * CSV
* Steps:

  1. Extract text
  2. Normalize content
  3. Detect duplicates using SHA-256 hash
  4. Chunk text (800 chars, 100 overlap)
  5. Generate embeddings
  6. Store chunks in database

---

## 🔎 Retrieval Strategy

* Top **K = 40** chunks retrieved from database
* Only top **8 chunks** sent to the LLM
* This balances:

  * High recall (retrieval)
  * High precision (generation)

---

## 💬 Conversational Memory

* Stores both user and assistant messages
* Uses recent messages to:

  * Rewrite follow-up questions
  * Resolve pronouns (e.g., “it”, “this”)
* Uses:

  * 8 messages for history retrieval
  * 7 for query rewriting
  * 6 for final answer prompt

---

## 🌍 Language Handling

* Automatic Arabic / English detection
* Multilingual embeddings allow:

  * Arabic questions
  * English documents
* Retrieval is **language-agnostic**
* Responses are generated in the user’s language

---

## ⚖️ Safety & Hallucination Control

* Strict system rules:

  * Answer only from retrieved context
* LLM-based answerability judge:

  * Validates if answer is supported
* If unsupported:

  * Returns a safe “I don’t know” response
* No medical advice is invented

---

## 📡 API Endpoints

### Upload Documents

```http
POST /upload
```

### Ask Questions

```http
POST /ask
```

### Chat Management

```http
POST /chats
GET  /chats
GET  /chats/{chat_id}/messages
DELETE /chats/{chat_id}
```

### Health Check

```http
GET /health
```

---

## ⚙️ Environment Variables

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_key_here

EMBEDDING_MODEL=sentence-transformers/distiluse-base-multilingual-cased-v2
EMBEDDING_DEVICE=cpu

RAG_TOP_K=40
RAG_LLM_SNIPPETS=8
```

---

## ▶️ How to Run the Project

### 1️⃣ Install dependencies

```bash
pip install -r requirements.txt
```

### 2️⃣ Initialize database

```bash
python init_db.py
```

### 3️⃣ Start the backend

```bash
uvicorn main:app --reload
```

### 4️⃣ Open in browser

```
http://localhost:8000
```

---

## 🎯 Project Goals

* Help users understand medical documents
* Provide safe, grounded, document-based answers
* Demonstrate a full production-ready RAG system
* Focus on AI engineering rather than UI complexity

---

## 📌 Why This Project Matters

* Shows real-world use of RAG
* Demonstrates vector databases in production
* Handles multilingual queries correctly
* Prevents hallucination in sensitive domains
* Combines AI, backend engineering, and system design
