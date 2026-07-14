"""
Critic Agent.

Reviews the fact-checked claims for gaps before the writer commits to a
final report: missing competitor viewpoints, one-sided sourcing, or
claims resting on weak evidence. This output feeds directly into the
report's own "Limitations / Contradictions" section, mirroring the
target output schema (Contradictions, Confidence score).
"""
from src.llm.client import llm_client
from src.pipeline.schemas import ResearchState
from src.utils.logger import get_logger

log = get_logger("critic_agent")

CRITIC_SYSTEM_PROMPT = """You are a critical reviewer for a business
intelligence report. Given the research question and the claims gathered
so far (with their verdicts), identify:
- missing viewpoints (e.g. a major competitor or region not covered)
- signs of one-sided or low-quality sourcing
- claims whose "weak" or "contradicted" verdict should be flagged prominently

Return JSON:
{"critique_notes": ["...", ...], "missing_viewpoints": ["...", ...]}
Be specific and brief — 2-5 items each, not generic advice."""


def critique(state: ResearchState) -> ResearchState:
    claims = state.get("claims", [])
    claims_text = "\n".join(
        f"- [{c.verdict}, {c.confidence}%] {c.text}" for c in claims
    ) or "No claims extracted."

    try:
        result = llm_client.complete_json(
            CRITIC_SYSTEM_PROMPT,
            f"Research question: {state['query']}\n\nClaims:\n{claims_text}",
        )
        notes = result.get("critique_notes", [])
        missing = result.get("missing_viewpoints", [])
    except Exception as e:
        log.error(f"Critic failed: {e}")
        notes, missing = [], []

    log.info(f"Critic raised {len(notes)} notes, {len(missing)} missing viewpoints")
    return {**state, "critique_notes": notes, "missing_viewpoints": missing}
