"""
Central configuration for the Agentic QA Assistant.
Change model names here if you pull different Ollama models.
"""

import os

# --- Ollama connection ---
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

# --- Embedding model (used to index & retrieve knowledge base docs) ---
# Smallest/fastest Qwen3 embedding tag. Pull with:
#   ollama pull qwen3-embedding:0.6b
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "qwen3-embedding:0.6b")

# --- Generation model (used to actually write the test cases) ---
# Any Ollama chat model works. Pull with e.g.:
#   ollama pull qwen2.5:7b
GENERATION_MODEL = os.environ.get("GENERATION_MODEL", "qwen2.5:1.5b")

# --- Paths ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KNOWLEDGE_BASE_DIR = os.path.join(BASE_DIR, "knowledge_base")
CHROMA_DB_DIR = os.path.join(BASE_DIR, "chroma_db")
COLLECTION_NAME = "qa_knowledge_base"

# --- Chunking ---
CHUNK_SIZE = 900          # characters per chunk
CHUNK_OVERLAP = 150       # overlap between consecutive chunks

# --- Retrieval ---
TOP_K = 4                 # chunks retrieved per test-category query

# --- Agent: default test categories generated when the user doesn't specify ---
DEFAULT_TEST_CATEGORIES = [
    "Functional / Positive",
    "Negative / Error Handling",
    "Boundary / Input Validation",
    "UI / UX",
]
