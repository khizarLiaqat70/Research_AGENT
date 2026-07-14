"""
Unit tests focused on logic that doesn't require live API keys —
chunking, scraper heuristics, and schema validation. Agent/LLM calls
are mocked so `pytest` runs green with no network access and no keys.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline.schemas import Claim, ResearchState
from src.tools.embeddings import chunk_text
from src.tools.scraper import needs_fallback


def test_chunk_text_splits_long_text():
    text = "word " * 1000
    chunks = chunk_text(text, chunk_size=800, overlap=120)
    assert len(chunks) > 1
    assert all(len(c) <= 800 for c in chunks)


def test_chunk_text_empty_input():
    assert chunk_text("") == []
    assert chunk_text("   ") == []


def test_needs_fallback_thin_content():
    assert needs_fallback("too short") is True
    assert needs_fallback("x" * 500) is False


def test_claim_schema_defaults():
    c = Claim(text="AI adoption is rising among enterprises")
    assert c.verdict == "unverified"
    assert c.confidence == 0
    assert c.supporting_evidence == []


def test_research_state_is_a_plain_dict():
    state: ResearchState = {"query": "test market"}
    state["loop_count"] = 1
    assert state["query"] == "test market"
    assert state["loop_count"] == 1
