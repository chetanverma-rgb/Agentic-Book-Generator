from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class MemoryFact(BaseModel):
    fact_id: str
    text: str
    citation_id: Optional[str] = None
    chapter_introduced: Optional[int] = None
    confidence: float = Field(default=0.8, ge=0, le=1)


class ConceptEntry(BaseModel):
    name: str
    definition: str
    aliases: List[str] = Field(default_factory=list)
    first_chapter: Optional[int] = None


class CallbackEntry(BaseModel):
    callback_id: str
    setup_chapter: int
    payoff_chapter: Optional[int] = None
    text: str
    status: str = "open"


class ToneProfile(BaseModel):
    tone: str
    sentence_rhythm: str = ""
    diction: List[str] = Field(default_factory=list)
    forbidden_phrases: List[str] = Field(default_factory=list)
    sample: str = ""


class DecisionEntry(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    agent: str
    decision: str
    rationale: str


class MemorySnapshot(BaseModel):
    characters: List[Dict[str, Any]] = Field(default_factory=list)
    concepts: List[ConceptEntry] = Field(default_factory=list)
    callbacks: List[CallbackEntry] = Field(default_factory=list)
    facts: List[MemoryFact] = Field(default_factory=list)
    tone_profile: ToneProfile = Field(default_factory=lambda: ToneProfile(tone="Conversational"))
    decision_log: List[DecisionEntry] = Field(default_factory=list)

