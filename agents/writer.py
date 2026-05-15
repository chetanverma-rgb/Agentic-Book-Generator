from __future__ import annotations

from app.models import BookBrief, ChapterDraft, ChapterPlan, ResearchBundle
from agents.base import AgentError, BaseAgent
from agents.prose_utils import expand_without_repetition
from memory.registry import MemoryRegistry


class WriterAgent(BaseAgent):
    name = "writer"
    prompt_file = "writer.md"

    def run(self, brief: BookBrief, chapter: ChapterPlan, research: ResearchBundle, memory: MemoryRegistry) -> ChapterDraft:
        snapshot = memory.load()
        prompt = self.render_prompt(
            brief=brief.model_dump(),
            chapter=chapter.model_dump(),
            research=research.model_dump(),
            memory=snapshot.model_dump(),
        )
        try:
            draft = self.structured_llm(prompt, ChapterDraft)
        except Exception:
            draft = self._offline_draft(brief, chapter, research, snapshot)
        draft = expand_without_repetition(brief, draft, "writer")
        self.log_output("draft_created", draft)
        return draft

    def _offline_draft(self, brief: BookBrief, chapter: ChapterPlan, research: ResearchBundle, snapshot) -> ChapterDraft:
        if self._is_story_brief(brief):
            return self._offline_story_draft(brief, chapter, research, snapshot)
        paragraphs = [
            f"Chapter {chapter.chapter_number}: {chapter.title}",
            f"If you are new to {brief.topic.lower()}, this chapter keeps the promise simple: make the next decision clearer than the last one.",
            chapter.summary,
        ]
        if brief.recurring_characters:
            names = " and ".join(brief.recurring_characters[:2])
            paragraphs.append(f"{names} return here as recurring guides, giving the chapter a human thread instead of a floating lesson.")
        if brief.additional_context:
            paragraphs.append(f"Reader context to keep in view: {brief.additional_context}")
        for fact in research.facts:
            paragraphs.append(f"A grounded point to carry with you is this: {fact}")
        paragraphs.extend(
            [
                "Start with a small inventory. Write down what comes in, what goes out, what you owe, and what you already have working in your favor.",
                "Then choose one lever. Beginners often try to fix everything at once, which makes the whole project feel heavier than it needs to be.",
                "The better move is boring in the best way: pick one habit, give it a weekly appointment, and let the evidence build.",
                "By the end of the chapter, you should have a decision you can make this week and a reason that decision fits the larger book.",
            ]
        )
        target_words = brief.words_per_chapter
        body = "\n\n".join(paragraphs)
        return ChapterDraft(
            chapter_number=chapter.chapter_number,
            title=chapter.title,
            summary=chapter.summary,
            sections=["Orientation", "Grounded Principle", "Practice", "Continuity"],
            body=body,
            citations=research.citations,
            callbacks_used=[item.text for item in snapshot.callbacks if item.setup_chapter <= chapter.chapter_number][:3],
            word_count=len(body.split()),
        )

    def _offline_story_draft(self, brief: BookBrief, chapter: ChapterPlan, research: ResearchBundle, snapshot) -> ChapterDraft:
        names = brief.recurring_characters or ["Mira", "Jonas"]
        lead = names[0]
        companion = names[1] if len(names) > 1 else "Jonas"
        context = f" The story keeps this extra instruction close: {brief.additional_context}" if brief.additional_context else ""
        setting = brief.topic.lower()
        paragraphs = [
            f"Chapter {chapter.chapter_number}: {chapter.title}",
            f"Rain had left the hill town shining like a secret someone had almost told. {lead} noticed it first in the square: the clock above the tea shop had stopped at 4:17, though every bell in town insisted it was nearly evening.",
            f"{companion} arrived with his coat buttoned wrong and a folded notice tucked inside his sleeve. He tried to smile before speaking, which told {lead} the news was worse than he wanted it to be.",
            f"'{chapter.title} does not sound like an accident,' {lead} said. The words felt too large for the quiet street, but once they were spoken, the town seemed to lean closer.",
            chapter.summary + context,
            f"The first clue was small enough to dismiss: a streak of blue wax on the clockmaker's step, the same color as the candles burned every year for the founders' vigil. The second clue was harder to ignore. Someone had scratched {lead}'s initials into the brass plate beneath the stopped clock.",
            f"{companion} wanted to go to the constable. {lead} wanted one honest minute to think. Between those two wants sat the real trouble: years ago, before either of them had learned how silence grows teeth, they had promised never to enter the clock tower again.",
            f"Inside the tower, the air smelled of dust, rainwater, and old metal. Every stair complained under their feet. Halfway up, {companion} touched the wall and came away with blue wax on his thumb.",
            f"The room at the top was not empty. A ledger lay open on the workbench, its pages curled from damp. Names filled the left column; debts filled the right. At the bottom, in a hand {lead} recognized from childhood, someone had written: paid when the bell returns.",
            f"{lead} did not say what the handwriting meant. Not yet. Stories in hill towns were dangerous when spoken too early, and this one had already found its way into the machinery.",
        ]
        for fact in research.facts[:1]:
            paragraphs.append(f"Later, when {lead} tried to make sense of the ledger, one practical detail mattered: {fact}")
        paragraphs.extend(
            [
                f"By the time they climbed down, the square had filled with lamplight. {companion} walked beside {lead} without asking the question both of them could hear.",
                f"The stopped clock watched them from above the tea shop. Then, once, softly enough that only the guilty would notice, it ticked.",
            ]
        )
        body = "\n\n".join(paragraphs)
        return ChapterDraft(
            chapter_number=chapter.chapter_number,
            title=chapter.title,
            summary=chapter.summary,
            sections=["Opening Image", "Clue", "Character Pressure", "Hook"],
            body=body,
            citations=research.citations,
            callbacks_used=[item.text for item in snapshot.callbacks if item.setup_chapter <= chapter.chapter_number][:3],
            word_count=len(body.split()),
        )

    def _is_story_brief(self, brief: BookBrief) -> bool:
        return brief.tone.value == "Storyteller" or any(word in brief.genre.lower() for word in ["fiction", "novella", "novel", "story"])
