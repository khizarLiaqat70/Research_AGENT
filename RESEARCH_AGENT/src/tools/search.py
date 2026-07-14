"""
Web search tool.

The agent never browses the web itself — it calls this function, which
calls Tavily (free tier: 1000 searches/month, built specifically for
LLM/RAG agents so results already come back cleaned and summarized).
"""
from tavily import TavilyClient

from config.settings import settings
from src.pipeline.schemas import SearchResult
from src.utils.logger import get_logger

log = get_logger("search_tool")

_client = TavilyClient(api_key=settings.TAVILY_API_KEY) if settings.TAVILY_API_KEY else None


def search_web(query: str, max_results: int | None = None) -> list[SearchResult]:
    """Run a single web search query and return normalized results."""
    if _client is None:
        log.warning("TAVILY_API_KEY not set — returning empty results")
        return []

    max_results = max_results or settings.RESULTS_PER_QUERY
    try:
        response = _client.search(
            query=query,
            max_results=max_results,
            search_depth="advanced",
            include_answer=False,
        )
    except Exception as e:
        log.error(f"Tavily search failed for query='{query}': {e}")
        return []

    results: list[SearchResult] = []
    for r in response.get("results", []):
        results.append(SearchResult(
            query=query,
            title=r.get("title", ""),
            url=r.get("url", ""),
            content=r.get("content", ""),
            score=r.get("score", 0.0),
        ))
    log.info(f"Query '{query}' -> {len(results)} results")
    return results


def search_web_batch(queries: list[str], max_results: int | None = None) -> list[SearchResult]:
    """Run several queries and flatten the results."""
    all_results: list[SearchResult] = []
    for q in queries:
        all_results.extend(search_web(q, max_results=max_results))
    return all_results
