"""
Retrieval + Fact Checker Agent.

First retrieves the most relevant indexed chunks for the core question,
then asks the LLM to extract discrete claims and grade each one against
the retrieved evidence (supported / weak / contradicted), with a
confidence score — this is what lets the final report show
"Contradictions" and a "Confidence score" honestly instead of just
trusting the writer agent's prose.
"""
from src.llm.client import llm_client
from src.pipeline.schemas import Claim, ResearchState
from src.utils.logger import get_logger
from src.vectorstore import chroma_store

log = get_logger("fact_checker_agent")

FACT_CHECK_SYSTEM_PROMPT = """You are a fact-checking analyst for a business
intelligence report. Given retrieved evidence snippets, extract 4-8 concrete
claims relevant to the research question, and grade each against the
evidence provided.

Return JSON:
{"claims": [
  {"text": "...", "supporting_evidence": ["short quote or paraphrase", ...],
   "verdict": "supported|weak|contradicted|unverified", "confidence": 0-100}
]}
Be conservative: only mark "supported" if multiple sources agree. Mark
"contradicted" if sources disagree with each other."""


def retrieve_and_fact_check(state: ResearchState) -> ResearchState:
    question = state["query"]
    evidence = chroma_store.query(question, top_k=10)

    evidence_text = "\n\n".join(
        f"[Source: {e['source_title']} ({e['source_url']})]\n{e['text']}" for e in evidence
    ) or "No evidence retrieved."

    try:
        result = llm_client.complete_json(
            FACT_CHECK_SYSTEM_PROMPT,
            f"Research question: {question}\n\nEvidence:\n{evidence_text}",
        )
        claims = [Claim(**c) for c in result.get("claims", [])]
    except Exception as e:
        log.error(f"Fact checking failed: {e}")
        claims = []

    log.info(f"Retrieved {len(evidence)} chunks, extracted {len(claims)} claims")
    return {**state, "evidence": evidence, "claims": claims}
