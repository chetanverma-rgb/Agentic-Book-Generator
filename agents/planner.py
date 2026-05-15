from __future__ import annotations

from app.models import BookBrief, BookPlan, ChapterPlan
from agents.base import AgentError, BaseAgent
from memory.registry import MemoryRegistry
from memory.schemas import CallbackEntry, ConceptEntry, ToneProfile


class PlannerAgent(BaseAgent):
    name = "planner"
    prompt_file = "planner.md"

    def run(self, brief: BookBrief, memory: MemoryRegistry) -> BookPlan:
        prompt = self.render_prompt(brief=brief.model_dump())
        try:
            plan = self.structured_llm(prompt, BookPlan)
        except Exception:
            plan = self._offline_plan(brief)

        memory.set_tone(self._tone_profile(brief))
        memory.upsert_concepts(
            ConceptEntry(name=item, definition=f"Core concept for {brief.topic}.", first_chapter=idx + 1)
            for idx, chapter in enumerate(plan.chapters)
            for item in chapter.key_concepts
        )
        memory.add_callbacks(
            CallbackEntry(
                callback_id=f"cb-{chapter.chapter_number}-{i}",
                setup_chapter=chapter.chapter_number,
                payoff_chapter=min(chapter.chapter_number + 2, len(plan.chapters)),
                text=target,
            )
            for chapter in plan.chapters
            for i, target in enumerate(chapter.callback_targets, start=1)
        )
        self.log_output("plan_created", plan)
        return plan

    def _offline_plan(self, brief: BookBrief) -> BookPlan:
        title = f"{brief.topic} Without the Fog"
        context_note = f" Context to honor: {brief.additional_context}" if brief.additional_context else ""
        chapters = []
        for number in range(1, brief.chapters + 1):
            is_story = self._is_story_brief(brief)
            chapters.append(
                ChapterPlan(
                    chapter_number=number,
                    title=self._chapter_title(brief.topic, number, brief.chapters, is_story),
                    summary=(
                        f"Advances the central conflict of {brief.topic}, deepens the recurring characters, and plants a callback for later payoff.{context_note}"
                        if is_story
                        else f"Builds a practical beginner-friendly layer of {brief.topic}, with concrete examples and a clear next step.{context_note}"
                    ),
                    key_concepts=(
                        [f"{brief.topic} clue {number}", "character motive", "setting detail"]
                        if is_story
                        else [f"{brief.topic} principle {number}", "habits", "trade-offs"]
                    ),
                    callback_targets=[
                        (
                            f"Bring back the clue or emotional choice introduced in chapter {max(1, number - 1)}"
                            if is_story
                            else f"Revisit the simple choice introduced in chapter {max(1, number - 1)}"
                        )
                    ],
                )
            )
        return BookPlan(
            book_title=title,
            subtitle=(
                f"A {brief.reader_profile.lower()} story in a {brief.tone.value.lower()} voice"
                if self._is_story_brief(brief)
                else f"A {brief.reader_profile.lower()} guide in a {brief.tone.value.lower()} voice"
            ),
            tone_strategy=f"Use {brief.tone.value.lower()} prose across chapters, glossary, preface, afterword, and cover copy.",
            narrative_flow=(
                f"Open with atmosphere, pressure the characters with clues and consequences, then resolve the emotional question alongside the external mystery.{context_note}"
                if self._is_story_brief(brief)
                else f"Move from orientation to action, then from action to maintenance and confident judgment.{context_note}"
            ),
            chapters=chapters,
        )

    def _chapter_title(self, topic: str, number: int, total: int, is_story: bool = False) -> str:
        story_defaults = [
            "The Bell After Rain",
            "A Name Under the Dust",
            "The Door That Would Not Stay Shut",
            "Jonas Keeps a Secret",
            "The Map Behind the Clock",
            "Mira Follows the Lantern",
            "What the Hill Remembered",
            "The Last Quiet Room",
            "A Promise Paid Back",
            "Morning Over the Square",
        ]
        if is_story and number <= len(story_defaults):
            return story_defaults[number - 1]
        defaults = [
            "Start Where You Are",
            "The Map of Your Money",
            "Budgeting That Does Not Feel Like Punishment",
            "Saving for Real Life",
            "Debt, Interest, and Breathing Room",
            "Credit Without Confusion",
            "Investing Before You Feel Ready",
            "Insurance and Risk",
            "Building Systems That Last",
            "Your Next Year With Money",
        ]
        if number <= len(defaults):
            return defaults[number - 1]
        return f"{topic}: Advanced Step {number} of {total}"

    def _is_story_brief(self, brief: BookBrief) -> bool:
        return brief.tone.value == "Storyteller" or any(word in brief.genre.lower() for word in ["fiction", "novella", "novel", "story"])

    def _tone_profile(self, brief: BookBrief) -> ToneProfile:
        forbidden = [
            "it's important to note",
            "delve into",
            "in today's fast-paced world",
            "landscape of",
            "unlock the power",
        ]
        diction = {
            "Conversational": ["plainspoken", "warm", "specific"],
            "Academic": ["precise", "qualified", "evidence-led"],
            "Storyteller": ["scene-led", "sensory", "character-aware"],
            "Motivational": ["direct", "energizing", "practical"],
            "Witty": ["light", "dry", "surprising"],
        }.get(brief.tone.value, ["clear"])
        return ToneProfile(
            tone=brief.tone.value,
            sentence_rhythm="Mix short guidance with medium-length explanation; avoid stacked parallel triads.",
            diction=diction,
            forbidden_phrases=forbidden,
            sample=f"You do not need to become a different person to get better at {brief.topic.lower()}; you need a system that meets you where you are.",
        )
