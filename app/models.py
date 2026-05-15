from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Tone(str, Enum):
    conversational = "Conversational"
    academic = "Academic"
    storyteller = "Storyteller"
    motivational = "Motivational"
    witty = "Witty"


class BookBrief(BaseModel):
    topic: str
    reader_profile: str
    tone: Tone
    genre: str
    chapters: int = Field(ge=1, le=60)
    words_per_chapter: int = Field(default=2500, ge=300, le=10000)
    recurring_characters: List[str] = Field(default_factory=list)
    additional_context: str = ""


class InsertChapterRequest(BaseModel):
    run_id: str
    after_chapter: int = Field(ge=0)
    title: str
    summary: str


class RegenerateChapterRequest(BaseModel):
    run_id: str
    chapter_number: int = Field(ge=1)
    tone: Tone


class ChapterPlan(BaseModel):
    chapter_number: int
    title: str
    summary: str
    key_concepts: List[str] = Field(default_factory=list)
    callback_targets: List[str] = Field(default_factory=list)


class BookPlan(BaseModel):
    book_title: str
    subtitle: str = ""
    tone_strategy: str
    narrative_flow: str
    chapters: List[ChapterPlan]


class Source(BaseModel):
    source_id: str
    title: str
    author: Optional[str] = None
    url: Optional[str] = None
    publisher: Optional[str] = None
    year: Optional[int] = None
    excerpt: str


class ResearchBundle(BaseModel):
    chapter_number: int
    query: str
    facts: List[str] = Field(default_factory=list)
    citations: List[Source] = Field(default_factory=list)
    retrieval_notes: str = ""


class ChapterDraft(BaseModel):
    chapter_number: int
    title: str
    summary: str
    sections: List[str] = Field(default_factory=list)
    body: str
    citations: List[Source] = Field(default_factory=list)
    callbacks_used: List[str] = Field(default_factory=list)
    word_count: int = 0

    @field_validator("word_count", mode="before")
    @classmethod
    def default_word_count(cls, value: int, info: Any) -> int:
        if value:
            return value
        body = info.data.get("body", "")
        return len(body.split())


class FactCheckFinding(BaseModel):
    claim: str
    status: str
    citation_id: Optional[str] = None
    action: str


class FactCheckReport(BaseModel):
    chapter_number: int
    findings: List[FactCheckFinding] = Field(default_factory=list)
    approved: bool = True
    notes: str = ""


class BookArtifacts(BaseModel):
    run_id: str
    docx_path: Path
    pdf_path: Path
    manuscript_json_path: Path
    trace_path: Path
    evaluation_path: Optional[Path] = None


class WorkflowState(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    run_id: str = Field(default_factory=lambda: uuid4().hex)
    brief: BookBrief
    plan: Optional[BookPlan] = None
    research: Dict[int, ResearchBundle] = Field(default_factory=dict)
    drafts: Dict[int, ChapterDraft] = Field(default_factory=dict)
    humanized: Dict[int, ChapterDraft] = Field(default_factory=dict)
    edited: Dict[int, ChapterDraft] = Field(default_factory=dict)
    fact_checks: Dict[int, FactCheckReport] = Field(default_factory=dict)
    artifacts: Optional[BookArtifacts] = None
    errors: List[str] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
