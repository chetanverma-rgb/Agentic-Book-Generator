from __future__ import annotations

from app.models import BookBrief, ChapterDraft
from agents.base import AgentError, BaseAgent
from agents.prose_utils import dedupe_paragraphs, expand_without_repetition
from memory.registry import MemoryRegistry


class EditorAgent(BaseAgent):
    name = "editor"
    prompt_file = "editor.md"

    def run(self, brief: BookBrief, draft: ChapterDraft, memory: MemoryRegistry) -> ChapterDraft:
        prompt = self.render_prompt(brief=brief.model_dump(), draft=draft.model_dump(), memory=memory.load().model_dump())
        try:
            edited = self.structured_llm(prompt, ChapterDraft)
        except Exception:
            edited = self._offline_edit(draft)
        edited = expand_without_repetition(brief, edited, "editor")
        self.log_output("chapter_edited", edited)
        return edited

    def _offline_edit(self, draft: ChapterDraft) -> ChapterDraft:
        paragraphs = [p.strip() for p in draft.body.split("\n\n") if p.strip()]
        seen = set()
        cleaned = []
        for paragraph in paragraphs:
            key = paragraph.lower()
            if key in seen:
                continue
            seen.add(key)
            cleaned.append(paragraph)
        if cleaned and not cleaned[-1].startswith("Before you move on"):
            cleaned.append("Before you move on, write down the one action this chapter earned. Keep it small enough that you can do it before momentum fades.")
        body = dedupe_paragraphs("\n\n".join(cleaned))
        return draft.model_copy(update={"body": body, "word_count": len(body.split())})
