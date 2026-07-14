"""
Writer Agent.

Synthesizes everything upstream (claims, verdicts, critique, sources)
into the final Business Intelligence report: Executive Summary, Market
Overview, Competitor Analysis, Trends, Opportunities/Risks,
Contradictions, Sources, Confidence Score.
"""
from src.llm.client import llm_client
from src.pipeline.schemas import ResearchState
from src.utils.logger import get_logger

log = get_logger("writer_agent")

WRITER_SYSTEM_PROMPT = """You are a business intelligence report writer.
Produce a professional markdown report with EXACTLY these sections:

# Business Intelligence Report: <topic>

## Executive Summary
## Market Overview
## Competitor Analysis
## Key Trends
## Opportunities
## Risks
## Contradictions & Limitations
## Sources
## Confidence Score

Rules:
- Ground every claim in the evidence/claims provided; do not invent
  figures, company names, or events not present in the input.
- In "Contradictions & Limitations" explicitly surface any "weak" or
  "contradicted" claims and any missing viewpoints noted by the critic.
- "Confidence Score" section must end with a single line: "Overall confidence: NN%"
  where NN is an integer 0-100 reflecting evidence quality/coverage.
- List sources as a markdown bullet list of URLs under "## Sources".
- Be concise but substantive — this is a real deliverable, not a stub."""


def _build_context(state: ResearchState) -> str:
    claims = state.get("claims", [])
    claims_block = "\n".join(
        f"- [{c.verdict}, {c.confidence}%] {c.text} "
        f"(evidence: {'; '.join(c.supporting_evidence) or 'none'})"
        for c in claims
    ) or "No claims extracted."

    sources = sorted({r["url"] for r in state.get("all_search_results", []) if r.get("url")})
    sources_block = "\n".join(f"- {s}" for s in sources) or "No sources."

    critique_block = "\n".join(f"- {n}" for n in state.get("critique_notes", [])) or "None noted."
    missing_block = "\n".join(f"- {m}" for m in state.get("missing_viewpoints", [])) or "None noted."

    return (
        f"Research question: {state['query']}\n\n"
        f"## Claims and verdicts\n{claims_block}\n\n"
        f"## Critic notes\n{critique_block}\n\n"
        f"## Missing viewpoints\n{missing_block}\n\n"
        f"## Sources found\n{sources_block}"
    )


def _extract_confidence(markdown: str) -> int:
    import re
    match = re.search(r"Overall confidence:\s*(\d{1,3})\s*%", markdown)
    if match:
        return max(0, min(100, int(match.group(1))))
    return 50  # neutral default if the model forgot the line


def write_report(state: ResearchState) -> ResearchState:
    context = _build_context(state)
    try:
        markdown = llm_client.complete(WRITER_SYSTEM_PROMPT, context, temperature=0.3, max_tokens=3000)
    except Exception as e:
        log.error(f"Writer failed: {e}")
        markdown = f"# Business Intelligence Report: {state['query']}\n\nReport generation failed: {e}"

    confidence = _extract_confidence(markdown)
    sources = sorted({r["url"] for r in state.get("all_search_results", []) if r.get("url")})

    log.info(f"Report written, confidence={confidence}%, sources={len(sources)}")
    return {**state, "report_markdown": markdown, "confidence_score": confidence, "sources": sources}
