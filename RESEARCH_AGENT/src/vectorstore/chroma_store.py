"""
Local, file-based vector store (Chroma, PersistentClient).

No server to run, no GPU needed — writes to ./data/vectorstore on disk.
We embed ourselves (src/tools/embeddings.py) and pass vectors in directly
rather than letting Chroma manage embedding, so the embedding step stays
swappable and testable in isolation.
"""
import uuid

import chromadb

from config.settings import settings
from src.tools.embeddings import embed_texts
from src.utils.logger import get_logger

log = get_logger("vectorstore")

_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)


def get_collection(name: str | None = None):
    return _client.get_or_create_collection(name=name or settings.CHROMA_COLLECTION)


def reset_collection(name: str | None = None):
    name = name or settings.CHROMA_COLLECTION
    try:
        _client.delete_collection(name)
    except Exception:
        pass
    return get_collection(name)


def add_documents(chunks: list[str], metadatas: list[dict], collection_name: str | None = None):
    """Embed and upsert a batch of text chunks with their metadata (url, title)."""
    if not chunks:
        return
    collection = get_collection(collection_name)
    vectors = embed_texts(chunks)
    ids = [str(uuid.uuid4()) for _ in chunks]
    collection.add(ids=ids, embeddings=vectors, documents=chunks, metadatas=metadatas)
    log.info(f"Indexed {len(chunks)} chunks into '{collection.name}'")


def query(question: str, top_k: int = 6, collection_name: str | None = None) -> list[dict]:
    """Return top_k relevant chunks with source metadata for a question."""
    collection = get_collection(collection_name)
    if collection.count() == 0:
        return []
    vector = embed_texts([question])[0]
    results = collection.query(query_embeddings=[vector], n_results=min(top_k, collection.count()))

    out = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    for doc, meta in zip(docs, metas):
        out.append({"text": doc, "source_url": meta.get("url", ""), "source_title": meta.get("title", "")})
    return out
