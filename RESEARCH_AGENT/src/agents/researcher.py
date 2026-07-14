"""
Researcher Agent.

Executes the planner's queries against the search tool, fills in thin
results with a scrape fallback, chunks the text, and indexes it into
the vector store. This is the only agent that touches external tools
directly (search/scraper/embeddings) — keeps side effects isolated.
"""
from src.pipeline.schemas import ResearchState
from src.tools import scraper
from src.tools.embeddings import chunk_text
from src.tools.search import search_web_batch
from src.utils.logger import get_logger
from src.vectorstore import chroma_store

log = get_logger("researcher_agent")


def research(state: ResearchState) -> ResearchState:
    queries = state.get("search_queries", [])
    if not queries:
        return state

    results = search_web_batch(queries)

    # Fallback scrape for thin results, then chunk + index everything
    all_chunks, all_metas = [], []
    for r in results:
        content = r["content"]
        if scraper.needs_fallback(content) and r["url"]:
            full_text = scraper.fetch_full_text(r["url"])
            if full_text:
                content = full_text
                r["content"] = full_text

        for chunk in chunk_text(content):
            all_chunks.append(chunk)
            all_metas.append({"url": r["url"], "title": r["title"]})

    if all_chunks:
        chroma_store.add_documents(all_chunks, all_metas)

    prior_results = state.get("all_search_results", [])
    log.info(f"Researcher collected {len(results)} results, indexed {len(all_chunks)} chunks")

    return {**state, "search_results": results, "all_search_results": prior_results + results}
