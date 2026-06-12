import operator
from typing import Annotated, Optional, TypedDict


class SourceCandidate(TypedDict):
    url: str
    title: str
    content: str
    source: str


class VerifiedSource(TypedDict):
    url: str
    title: str
    content: str
    trust_score: float
    trust_factors: dict
    source_id: str


class WikiWrite(TypedDict):
    slug: str
    type: str
    action: str


class Contradiction(TypedDict):
    claim_a: str
    claim_b: str
    cross_run: bool
    resolved: bool
    resolution: Optional[str]


class ResearchState(TypedDict):
    run_id: str
    question: str
    toggles: dict

    plan: Optional[dict]
    iteration: int
    coverage: float

    memory_hits: Annotated[list[str], operator.add]
    source_candidates: Annotated[list[SourceCandidate], operator.add]

    verified_sources: list[VerifiedSource]

    wiki_writes: list[WikiWrite]
    contradictions: list[Contradiction]

    analysis: Optional[dict]

    report_path: Optional[str]
    groundedness: float
    coverage_final: float
    memory_leverage: float

    events: Annotated[list[dict], operator.add]
    done: bool
    error: Optional[str]
