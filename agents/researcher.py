from __future__ import annotations

from app.models import BookBrief, ChapterPlan, ResearchBundle, Source
from agents.base import BaseAgent
from memory.registry import MemoryRegistry
from memory.schemas import MemoryFact
from rag.retriever import Retriever


class ResearchAgent(BaseAgent):
    name = "researcher"
    prompt_file = "researcher.md"

    def run(self, brief: BookBrief, chapter: ChapterPlan, memory: MemoryRegistry) -> ResearchBundle:
        query = f"{brief.topic} {brief.reader_profile} {chapter.title} {' '.join(chapter.key_concepts)}"
        retrieved = Retriever(self.trace).retrieve(query=query, top_k=5)
        citations = [
            Source(
                source_id=item["source_id"],
                title=item["title"],
                url=item.get("url"),
                publisher=item.get("publisher"),
                year=item.get("year"),
                excerpt=item["text"],
            )
            for item in retrieved
        ]
        facts = [item["text"] for item in retrieved[:3]]
        bundle = ResearchBundle(
            chapter_number=chapter.chapter_number,
            query=query,
            facts=facts,
            citations=citations,
            retrieval_notes="Retrieved from local curated corpus/vector store; no external reference is invented.",
        )
        memory.add_facts(
            MemoryFact(
                fact_id=f"fact-{chapter.chapter_number}-{idx}",
                text=fact,
                citation_id=citations[idx].source_id if idx < len(citations) else None,
                chapter_introduced=chapter.chapter_number,
            )
            for idx, fact in enumerate(facts)
        )
        self.log_output("research_completed", bundle)
        return bundle

