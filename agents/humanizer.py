from __future__ import annotations

from app.models import BookBrief, ChapterDraft
from agents.base import AgentError, BaseAgent
from memory.registry import MemoryRegistry


FORBIDDEN_REPLACEMENTS = {
    "it's important to note": "notice",
    "It is important to note": "Notice",
    "delve into": "look at",
    "in today's fast-paced world": "these days",
    "landscape of": "world of",
    "unlock the power of": "use",
}


class HumanizerAgent(BaseAgent):
    name = "humanizer"
    prompt_file = "humanizer.md"

    def run(self, brief: BookBrief, draft: ChapterDraft, memory: MemoryRegistry) -> ChapterDraft:
        snapshot = memory.load()
        prompt = self.render_prompt(brief=brief.model_dump(), draft=draft.model_dump(), tone=snapshot.tone_profile.model_dump())
        try:
            humanized = self.structured_llm(prompt, ChapterDraft)
        except Exception:
            humanized = self._offline_humanize(draft, snapshot)
        self.log_output("chapter_humanized", humanized)
        return humanized

    def _offline_humanize(self, draft: ChapterDraft, snapshot) -> ChapterDraft:
        body = draft.body
        for bad, good in FORBIDDEN_REPLACEMENTS.items():
            body = body.replace(bad, good)
        body = body.replace("A grounded point to carry with you is this:", "Here is the useful bit:")
        body = body.replace("The better move is boring in the best way:", "The move that works is almost annoyingly plain:")
        tone = snapshot.tone_profile.tone
        if tone == "Academic":
            body = body.replace("Here is the useful bit:", "The central principle is:")
            body += "\n\nFrom an analytical standpoint, the chapter's recommendation is intentionally modest: reduce decision load before increasing complexity."
        elif tone == "Motivational":
            body += "\n\nStart before the plan feels perfect. Momentum usually arrives after the first honest action, not before it."
        elif tone == "Witty":
            body += "\n\nMoney systems do not need dramatic lighting. They mostly need labels, limits, and the occasional stern look at a subscription you forgot existed."
        elif tone == "Storyteller":
            body += "\n\nBy the close of the scene, the lesson should feel less like a rule and more like a choice someone could actually make."
        if snapshot.callbacks:
            callback = snapshot.callbacks[0].text
            body += f"\n\nThis is where an earlier thread comes back: {callback}. The callback matters because money advice only works when it remembers your actual life."
        humanized = draft.model_copy(update={"body": body, "word_count": len(body.split())})
        return humanized
