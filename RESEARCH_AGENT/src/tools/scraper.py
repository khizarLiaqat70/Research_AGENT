"""
Fallback page-content fetcher.

Tavily usually returns enough extracted text to work with, but for
sources where `content` looks truncated/thin, we fetch the raw page
and extract the main article text with trafilatura (pure-Python,
no headless browser, fine on CPU-only machines).
"""
import requests
import trafilatura

from src.utils.logger import get_logger

log = get_logger("scraper")

MIN_CONTENT_CHARS = 400
REQUEST_TIMEOUT = 10


def needs_fallback(content: str) -> bool:
    return len((content or "").strip()) < MIN_CONTENT_CHARS


def fetch_full_text(url: str) -> str:
    """Best-effort fetch + extraction. Returns '' on any failure."""
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
    except Exception as e:
        log.debug(f"Scrape fetch failed for {url}: {e}")
        return ""

    extracted = trafilatura.extract(resp.text) or ""
    return extracted
