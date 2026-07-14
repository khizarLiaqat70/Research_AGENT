"""
Typed schemas for the pipeline.

Two purposes:
1. `ResearchState` — the object LangGraph passes between every node.
   Keeping it a typed dict/BaseModel means every agent knows exactly
   what it receives and must return (no silent key typos).
2. `BusinessIntelReport` — the shape of the final deliverable, matching
   what a Business Intelligence Agent should output (market/competitor
   focused, not academic citations).
"""
from typing import Optional, TypedDict

from pydantic import BaseModel, Field


class SearchResult(TypedDict):
    query: str
    title: str
    url: str
    content: str
    score: float


class EvidenceChunk(TypedDict):
    text: str
    source_url: str
    source_title: str


class Claim(BaseModel):
    text: str
    supporting_evidence: list[str] = Field(default_factory=list)
    verdict: str = "unverified"      # supported | weak | contradicted | unverified
    confidence: int = 0              # 0-100


class ResearchState(TypedDict, total=False):
    # input
    query: str                       # e.g. "EV charging network market in Southeast Asia"
    company_or_market: str

    # planner output
    search_queries: list[str]
    loop_count: int
    enough_info: bool

    # researcher output
    search_results: list[SearchResult]
    all_search_results: list[SearchResult]

    # retrieval
    evidence: list[EvidenceChunk]

    # fact checker output
    claims: list[Claim]

    # critic output
    critique_notes: list[str]
    missing_viewpoints: list[str]

    # writer output
    report_markdown: str
    confidence_score: int
    sources: list[str]


class MarketOverview(BaseModel):
    summary: str
    market_size_signals: list[str] = Field(default_factory=list)
    growth_trends: list[str] = Field(default_factory=list)


class CompetitorProfile(BaseModel):
    name: str
    positioning: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)


class BusinessIntelReport(BaseModel):
    query: str
    executive_summary: str
    market_overview: MarketOverview
    competitors: list[CompetitorProfile] = Field(default_factory=list)
    key_trends: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    confidence_score: int
    raw_markdown: str
