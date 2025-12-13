# MedAsk - Medical Question Answering System

A simplified RAG (Retrieval-Augmented Generation) chatbot system for medical question answering. This is a mini-project extracted from the original ChatBot-RAG project, focusing only on document upload and Q&A functionality.

## Features

- **Document Upload**: Upload PDF, DOCX, TXT, or CSV files to build a knowledge base
- **Q&A Chatbot**: Ask questions and get answers based on uploaded documents
- **Chat History**: Each chat maintains its own conversation history
- **RAG System**: Uses vector embeddings and semantic search to find relevant information

## Project Structure

```
MedAsk/
├── Backend/
│   ├── main.py           # FastAPI application
│   ├── models.py         # Database models
│   ├── schemas.py        # Pydantic schemas
│   ├── database.py       # Database connection
│   ├── ingestion.py      # Document processing & embedding
│   ├── llm.py            # LLM integration (Gemini)
│   ├── init_db.py        # Database initialization script
│   └── requirements.txt  # Python dependencies
├── Frontend/
│   ├── pages/
│   │   ├── upload.html   # Upload page
│   │   └── ask.html      # Chatbot page
│   ├── css/
│   │   └── style.css     # Main stylesheet
│   └── js/
│       ├── upload.js     # Upload page JavaScript
│       └── ask.js        # Chatbot page JavaScript
└── README.md
```

## Prerequisites

1. **Python 3.8+**
2. **PostgreSQL 12+** with **pgvector extension**
3. **LLM Provider** (choose one):
   - **Groq API Key** (FREE - recommended) - Get at https://console.groq.com/
   - **Ollama** (FREE, local) - Install from https://ollama.ai
   - **Gemini API Key** (if you have quota) - From Google AI Studio

## Installation

### 1. Clone or navigate to the MedAsk directory

```bash
cd MedAsk/Backend
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up PostgreSQL database

Create a new PostgreSQL database:

```sql
CREATE DATABASE medask_db;
```

Then connect to it and enable the pgvector extension:

```sql
\c medask_db
CREATE EXTENSION vector;
```

### 5. Configure database connection

Edit `Backend/database.py` and update the `DATABASE_URL` with your PostgreSQL credentials:

```python
DATABASE_URL = "postgresql+psycopg2://username:password@localhost:5432/medask_db"
```

### 6. Set environment variables

**Choose a FREE LLM provider** (see `Backend/LLM_SETUP.md` for details):

**Option 1: Groq (Recommended - FREE)**
```bash
# Install Groq
pip install groq

# Set environment variables
export LLM_PROVIDER=groq
export GROQ_API_KEY=your_groq_api_key_here  # Get free key at: https://console.groq.com/
```

**Option 2: Ollama (100% Free, Local)**
```bash
# Install Ollama from https://ollama.ai
# Then pull a model: ollama pull llama3.1

export LLM_PROVIDER=ollama
export OLLAMA_MODEL=llama3.1
```

**Option 3: Gemini (If you have quota)**
```bash
export LLM_PROVIDER=gemini
export GEMINI_API_KEY=your_gemini_api_key_here
```

**Other optional variables:**
```bash
EMBEDDING_MODEL=sentence-transformers/distiluse-base-multilingual-cased-v2
EMBEDDING_DEVICE=cpu
RAG_TOP_K=40
RAG_LLM_SNIPPETS=8
```

See `Backend/LLM_SETUP.md` for detailed setup instructions.

### 7. Initialize the database

Run the initialization script to create tables:

```bash
python init_db.py
```

## Running the Application

### Start the FastAPI server

From the `Backend` directory:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The application will be available at:
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Upload Page**: http://localhost:8000/upload
- **Chat Page**: http://localhost:8000/ask

## Usage

### 1. Upload Documents

1. Navigate to http://localhost:8000/upload
2. Drag and drop files or click to browse
3. Supported formats: PDF, DOCX, TXT, CSV
4. Click "Upload Files" to process documents

### 2. Ask Questions

1. Navigate to http://localhost:8000/ask
2. Click "New Chat" to start a conversation
3. Type your question and press Enter or click Send
4. The chatbot will search through uploaded documents and provide answers
5. Each chat maintains its own history

## Database Schema

### Tables

1. **documents**
   - `id` (UUID, PK)
   - `filename` (TEXT)
   - `filetype` (TEXT)
   - `content_hash` (TEXT, unique)
   - `uploaded_at` (TIMESTAMP)

2. **document_chunks**
   - `id` (UUID, PK)
   - `document_id` (UUID, FK → documents)
   - `content` (TEXT)
   - `embedding` (VECTOR(512))
   - `created_at` (TIMESTAMP)

3. **chats**
   - `id` (UUID, PK)
   - `title` (TEXT)
   - `created_at` (TIMESTAMP)

4. **chat_messages**
   - `id` (UUID, PK)
   - `chat_id` (UUID, FK → chats)
   - `role` (TEXT) - "user" or "assistant"
   - `content` (TEXT)
   - `citations` (JSONB)
   - `created_at` (TIMESTAMP)

## API Endpoints

### Document Management
- `POST /upload` - Upload a document
- `GET /documents` - List all documents
- `DELETE /documents/{document_id}` - Delete a document

### Chat Management
- `POST /chats` - Create a new chat
- `GET /chats` - List all chats
- `GET /chats/{chat_id}/messages` - Get messages for a chat
- `DELETE /chats/{chat_id}` - Delete a chat
- `PUT /chats/{chat_id}/title` - Update chat title

### Q&A
- `POST /ask` - Ask a question (RAG endpoint)

## Configuration

### Environment Variables

- `GEMINI_API_KEY` (required): Your Google Gemini API key
- `EMBEDDING_MODEL`: Sentence transformer model (default: distiluse-base-multilingual-cased-v2)
- `EMBEDDING_DEVICE`: Device for embeddings (cpu/cuda) (default: cpu)
- `GEMINI_MODEL`: Gemini model name (default: gemini-1.5-flash)
- `RAG_TOP_K`: Number of chunks to retrieve (default: 40)
- `RAG_LLM_SNIPPETS`: Number of snippets to send to LLM (default: 8)

## Troubleshooting

### Database Connection Issues
- Ensure PostgreSQL is running
- Verify database credentials in `database.py`
- Check that pgvector extension is installed: `CREATE EXTENSION vector;`

### Embedding Model Issues
- First run will download the model (may take time)
- Ensure sufficient disk space for model storage
- For GPU support, install PyTorch with CUDA

### API Key Issues
- Verify GEMINI_API_KEY is set correctly
- Check API key is valid at https://aistudio.google.com/

## Notes

- This is a simplified version without user/organization management
- All documents are shared across all chats
- No authentication is required (add if deploying to production)
- The system uses cosine similarity for semantic search via pgvector

## License

This project is part of the ChatBot-RAG system.

