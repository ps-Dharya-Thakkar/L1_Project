"""
Thin wrapper around ChromaDB for storing/retrieving knowledge-base chunks,
using Ollama to generate embeddings (Qwen3 embedding model by default).
"""

import os
import glob
import ollama
import chromadb

from src import config


def _embed(texts):
    """Call Ollama's embedding endpoint for a list of texts, one at a time.

    Ollama's /api/embed supports batching, but we keep this simple/robust
    for interns reading the code — one call per text.
    """
    vectors = []
    for t in texts:
        resp = ollama.embed(model=config.EMBEDDING_MODEL, input=t)
        vectors.append(resp["embeddings"][0])
    return vectors


def _chunk_text(text, chunk_size=config.CHUNK_SIZE, overlap=config.CHUNK_OVERLAP):
    """Simple sliding-window character chunker with overlap."""
    chunks = []
    start = 0
    text_len = len(text)
    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunks.append(text[start:end])
        if end == text_len:
            break
        start = end - overlap
    return chunks


def get_client():
    return chromadb.PersistentClient(path=config.CHROMA_DB_DIR)


def get_or_create_collection():
    client = get_client()
    return client.get_or_create_collection(name=config.COLLECTION_NAME)


def build_index(reset=True):
    """Read every .md file in knowledge_base/, chunk it, embed it, and
    store it in the persistent Chroma collection."""
    client = get_client()

    if reset:
        try:
            client.delete_collection(config.COLLECTION_NAME)
        except Exception:
            pass

    collection = client.get_or_create_collection(name=config.COLLECTION_NAME)

    doc_paths = sorted(glob.glob(os.path.join(config.KNOWLEDGE_BASE_DIR, "*.md")))
    if not doc_paths:
        raise RuntimeError(f"No .md files found in {config.KNOWLEDGE_BASE_DIR}")

    all_ids, all_texts, all_metas = [], [], []

    for path in doc_paths:
        source_name = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()

        chunks = _chunk_text(raw)
        for i, chunk in enumerate(chunks):
            all_ids.append(f"{source_name}::chunk{i}")
            all_texts.append(chunk)
            all_metas.append({"source": source_name, "chunk_index": i})

    print(f"Embedding {len(all_texts)} chunks from {len(doc_paths)} files "
          f"using '{config.EMBEDDING_MODEL}'...")
    vectors = _embed(all_texts)

    collection.add(
        ids=all_ids,
        embeddings=vectors,
        documents=all_texts,
        metadatas=all_metas,
    )
    print(f"Indexed {len(all_texts)} chunks into collection "
          f"'{config.COLLECTION_NAME}'.")
    return collection


def query(text, top_k=config.TOP_K):
    """Embed a query string and return the top_k most relevant chunks."""
    collection = get_or_create_collection()
    if collection.count() == 0:
        raise RuntimeError(
            "Knowledge base index is empty. Run `python -m src.ingest` first."
        )

    vector = _embed([text])[0]
    results = collection.query(query_embeddings=[vector], n_results=top_k)

    hits = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]
    for doc, meta, dist in zip(docs, metas, dists):
        hits.append({"text": doc, "source": meta.get("source"), "distance": dist})
    return hits
