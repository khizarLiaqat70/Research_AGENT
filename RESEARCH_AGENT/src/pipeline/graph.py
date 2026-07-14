"""
LangGraph workflow assembly.

Coordinator Agent
        |
 -----------------------------------------
 |          |            |            |
Planner  Researcher  FactChecker   Critic -> Writer
 (loop back to Researcher until enough_info)

This matches Phase 2 of the design doc: Plan -> Search -> Review ->
Search Again -> Write, expressed as a graph with a conditional loop
edge rather than hand-rolled control flow.
"""
from langgraph.graph import END, StateGraph

from src.agents.critic import critique
from src.agents.fact_checker import retrieve_and_fact_check
from src.agents.planner import plan_initial_queries, review_and_replan
from src.agents.researcher import research
from src.agents.writer import write_report
from src.pipeline.schemas import ResearchState
from src.utils.logger import get_logger

log = get_logger("graph")


def _loop_or_continue(state: ResearchState) -> str:
    return "researcher" if not state.get("enough_info", True) else "fact_checker"


def build_graph():
    graph = StateGraph(ResearchState)

    graph.add_node("planner", plan_initial_queries)
    graph.add_node("researcher", research)
    graph.add_node("replanner", review_and_replan)
    graph.add_node("fact_checker", retrieve_and_fact_check)
    graph.add_node("critic", critique)
    graph.add_node("writer", write_report)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "replanner")
    graph.add_conditional_edges("replanner", _loop_or_continue, {
        "researcher": "researcher",
        "fact_checker": "fact_checker",
    })
    graph.add_edge("fact_checker", "critic")
    graph.add_edge("critic", "writer")
    graph.add_edge("writer", END)

    return graph.compile()


_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


def run_research(query: str) -> ResearchState:
    log.info(f"Starting research run: {query}")
    initial_state: ResearchState = {"query": query, "company_or_market": query}
    final_state = get_graph().invoke(initial_state)
    log.info("Research run complete")
    return final_state
