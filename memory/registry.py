from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Optional

from app.config import settings
from memory.schemas import CallbackEntry, ConceptEntry, DecisionEntry, MemoryFact, MemorySnapshot, ToneProfile
from observability.trace_logger import TraceLogger


class MemoryRegistry:
    """Persistent structured memory independent of prompt context."""

    def __init__(self, run_id: str, trace: Optional[TraceLogger] = None):
        self.run_id = run_id
        self.trace = trace
        self.path = settings.memory_path / f"{run_id}.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.save(MemorySnapshot())

    def load(self) -> MemorySnapshot:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        snapshot = MemorySnapshot.model_validate(raw)
        if self.trace:
            self.trace.event("memory_keeper", "memory_read", {"path": str(self.path)})
        return snapshot

    def save(self, snapshot: MemorySnapshot) -> None:
        self.path.write_text(snapshot.model_dump_json(indent=2), encoding="utf-8")
        if self.trace:
            self.trace.event("memory_keeper", "memory_write", {"path": str(self.path)})

    def set_tone(self, tone_profile: ToneProfile) -> None:
        snapshot = self.load()
        snapshot.tone_profile = tone_profile
        snapshot.decision_log.append(
            DecisionEntry(agent="memory_keeper", decision="Updated tonality fingerprint", rationale=tone_profile.tone)
        )
        self.save(snapshot)

    def upsert_concepts(self, concepts: Iterable[ConceptEntry]) -> None:
        snapshot = self.load()
        existing = {item.name.lower(): item for item in snapshot.concepts}
        for concept in concepts:
            existing[concept.name.lower()] = concept
        snapshot.concepts = list(existing.values())
        self.save(snapshot)

    def add_facts(self, facts: Iterable[MemoryFact]) -> None:
        snapshot = self.load()
        known = {fact.fact_id for fact in snapshot.facts}
        for fact in facts:
            if fact.fact_id not in known:
                snapshot.facts.append(fact)
        self.save(snapshot)

    def add_callbacks(self, callbacks: Iterable[CallbackEntry]) -> None:
        snapshot = self.load()
        known = {callback.callback_id for callback in snapshot.callbacks}
        for callback in callbacks:
            if callback.callback_id not in known:
                snapshot.callbacks.append(callback)
        self.save(snapshot)

    def repair_after_insert(self, after_chapter: int) -> None:
        snapshot = self.load()
        for concept in snapshot.concepts:
            if concept.first_chapter and concept.first_chapter > after_chapter:
                concept.first_chapter += 1
        for fact in snapshot.facts:
            if fact.chapter_introduced and fact.chapter_introduced > after_chapter:
                fact.chapter_introduced += 1
        for callback in snapshot.callbacks:
            if callback.setup_chapter > after_chapter:
                callback.setup_chapter += 1
            if callback.payoff_chapter and callback.payoff_chapter > after_chapter:
                callback.payoff_chapter += 1
        snapshot.decision_log.append(
            DecisionEntry(
                agent="memory_keeper",
                decision="Repaired chapter-indexed memory after insertion",
                rationale=f"Inserted chapter after {after_chapter}",
            )
        )
        self.save(snapshot)

