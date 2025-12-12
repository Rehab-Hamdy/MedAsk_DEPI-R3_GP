# Text chunking service
# app/services/chunker.py
import tiktoken

def chunk_text(text: str, chunk_size=300, overlap=50):
    """
    Split extracted text into token-based chunks using tiktoken.
    """
    enc = tiktoken.get_encoding("cl100k_base")
    tokens = enc.encode(text)

    chunks = []
    start = 0
    end = chunk_size

    while start < len(tokens):
        chunk_tokens = tokens[start:end]
        chunk_text = enc.decode(chunk_tokens)
        chunks.append(chunk_text)
        start += chunk_size - overlap
        end = start + chunk_size

    return chunks
