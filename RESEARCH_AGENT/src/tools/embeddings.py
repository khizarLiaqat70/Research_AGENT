"""
Embedding model wrapper.

all-MiniLM-L6-v2 is ~80MB, 384-dim, and embeds a batch of chunks in
well under a second on CPU — this is the right default for a
CPU-only box (do NOT reach for a 7B embedding model here).
"""
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from config.settings import settings
from src.utils.logger import get_logger

log = get_logger("embeddings")


@lru_cache
def _model() -> SentenceTransformer:
    log.info(f"Loading embedding model '{settings.EMBEDDING_MODEL}' (CPU)")
    return SentenceTransformer(settings.EMBEDDING_MODEL, device="cpu")


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors = _model().encode(texts, batch_size=32, show_progress_bar=False, normalize_embeddings=True)
    return vectors.tolist()


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Simple sliding-window chunker — no external deps needed."""
    text = (text or "").strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return [c for c in chunks if len(c.strip()) > 40]
