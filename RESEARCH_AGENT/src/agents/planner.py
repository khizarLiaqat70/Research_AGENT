"""
Planner Agent.

Turns a business question ("EV charging market in Southeast Asia") into
concrete search queries covering the angles a BI report needs: market
size, competitors, trends, regulation/risks. Also decides, on later
loops, whether enough information has been gathered.
"""
from config.settings import settings
from src.llm.client import llm_client
from src.pipeline.schemas import ResearchState
from src.utils.logger import get_logger

log = get_logger("planner_agent")

PLAN_SYSTEM_PROMPT = """You are a Business Intelligence research planner.
Given a business/market question, produce a short list of targeted web
search queries that together cover:
- market size / growth
- key competitors / players
- recent trends
- regulatory, economic, or competitive risks

Return JSON: {"queries": ["...", "...", ...]}
Keep queries concrete and searchable (include years, regions, product
categories where relevant). Max {max_queries} queries."""

ENOUGH_INFO_SYSTEM_PROMPT = """You are a Business Intelligence research planner
reviewing search results so far. Decide if there is enough information to
write a solid market/competitor report, or if another round of more
specific searches is needed.

Return JSON:
{"enough_info": true/false, "gap_queries": ["..."]}
gap_queries should target whatever is currently missing (e.g. specific
competitor names, recent numbers, regional detail). Empty list if enough_info is true."""


def plan_initial_queries(state: ResearchState) -> ResearchState:
    query = state["query"]
    prompt = PLAN_SYSTEM_PROMPT.replace("{max_queries}", str(settings.MAX_QUERIES_PER_LOOP))
    try:
        result = llm_client.complete_json(prompt, f"Business question: {query}")
        queries = result.get("queries", [])[: settings.MAX_QUERIES_PER_LOOP]
    except Exception as e:
        log.error(f"Planner failed, falling back to naive query: {e}")
        queries = [query]

    log.info(f"Planned {len(queries)} initial queries")
    return {**state, "search_queries": queries or [query], "loop_count": 0, "enough_info": False}


def review_and_replan(state: ResearchState) -> ResearchState:
    """Called after a research loop: decide whether to stop or search more."""
    loop_count = state.get("loop_count", 0) + 1
    if loop_count >= settings.MAX_RESEARCH_LOOPS:
        return {**state, "loop_count": loop_count, "enough_info": True}

    evidence_preview = "\n".join(
        f"- {r['title']}: {r['content'][:200]}" for r in state.get("all_search_results", [])[:12]
    )
    try:
        result = llm_client.complete_json(
            ENOUGH_INFO_SYSTEM_PROMPT,
            f"Business question: {state['query']}\n\nResults so far:\n{evidence_preview}",
        )
        enough = result.get("enough_info", True)
        gap_queries = result.get("gap_queries", [])[: settings.MAX_QUERIES_PER_LOOP]
    except Exception as e:
        log.error(f"Replan check failed, stopping loop: {e}")
        enough, gap_queries = True, []

    log.info(f"Loop {loop_count}: enough_info={enough}, gap_queries={gap_queries}")
    return {
        **state,
        "loop_count": loop_count,
        "enough_info": enough,
        "search_queries": gap_queries,
    }
