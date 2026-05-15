from __future__ import annotations

from app.models import ChapterDraft
from agents.base import BaseAgent
from memory.registry import MemoryRegistry
from memory.schemas import CallbackEntry, ConceptEntry, DecisionEntry


class MemoryKeeperAgent(BaseAgent):
    name = "memory_keeper"

    def absorb_chapter(self, draft: ChapterDraft, memory: MemoryRegistry) -> None:
        concepts = [
            ConceptEntry(name=section, definition=f"Section theme from chapter {draft.chapter_number}", first_chapter=draft.chapter_number)
            for section in draft.sections
        ]
        callbacks = [
            CallbackEntry(
                callback_id=f"chapter-{draft.chapter_number}-payoff",
                setup_chapter=draft.chapter_number,
                payoff_chapter=draft.chapter_number + 1,
                text=f"Carry forward the action from '{draft.title}'.",
            )
        ]
        snapshot = memory.load()
        snapshot.decision_log.append(
            DecisionEntry(
                agent=self.name,
                decision=f"Absorbed chapter {draft.chapter_number}",
                rationale="Updated concept bible and callback index after final chapter pass.",
            )
        )
        memory.save(snapshot)
        memory.upsert_concepts(concepts)
        memory.add_callbacks(callbacks)
        self.log_output("memory_absorbed_chapter", {"chapter_number": draft.chapter_number})

