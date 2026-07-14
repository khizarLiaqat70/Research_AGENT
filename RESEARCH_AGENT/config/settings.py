"""
Centralized configuration.

All tunables live here and are loaded from environment variables / .env.
Nothing in src/ should read os.environ directly — import `settings` instead.
This is the standard MLOps pattern: one source of truth for config,
easy to override per-environment (dev/staging/prod) without touching code.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- LLM ---
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # --- Search ---
    TAVILY_API_KEY: str = ""

    # --- Embeddings / Vector store ---
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    CHROMA_PERSIST_DIR: str = "./data/vectorstore"
    CHROMA_COLLECTION: str = "business_intel_research"

    # --- DB ---
    DATABASE_URL: str = "sqlite:///./data/research.db"

    # --- Research loop controls ---
    MAX_RESEARCH_LOOPS: int = 2
    MAX_QUERIES_PER_LOOP: int = 4
    RESULTS_PER_QUERY: int = 5

    # --- App ---
    LOG_LEVEL: str = "INFO"
    ENV: str = "development"


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton — avoids re-parsing .env on every import."""
    return Settings()


settings = get_settings()
