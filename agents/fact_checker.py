from __future__ import annotations

from app.models import ChapterDraft, FactCheckFinding, FactCheckReport
from agents.base import BaseAgent
from memory.registry import MemoryRegistry


class FactCheckerAgent(BaseAgent):
    name = "fact_checker"
    prompt_file = "fact_checker.md"

    def run(self, draft: ChapterDraft, memory: MemoryRegistry) -> tuple[ChapterDraft, FactCheckReport]:
        citation_ids = {citation.source_id for citation in draft.citations}
        findings: list[FactCheckFinding] = []
        for sentence in [part.strip() for part in draft.body.replace("\n", " ").split(".") if part.strip()]:
            looks_factual = any(marker in sentence.lower() for marker in ["interest", "credit", "tax", "inflation", "debt", "insurance"])
            if looks_factual and not citation_ids:
                findings.append(
                    FactCheckFinding(
                        claim=sentence[:240],
                        status="unsupported",
                        citation_id=None,
                        action="softened",
                    )
                )
        body = draft.body
        if findings:
            body += "\n\nSome details in this chapter should be treated as general education, not personalized financial, tax, or legal advice."
        report = FactCheckReport(
            chapter_number=draft.chapter_number,
            findings=findings,
            approved=not any(item.status == "unsupported" for item in findings),
            notes="Citation-or-soften policy applied. No fabricated references added.",
        )
        checked = draft.model_copy(update={"body": body, "word_count": len(body.split())})
        self.log_output("fact_check_completed", report)
        return checked, report

