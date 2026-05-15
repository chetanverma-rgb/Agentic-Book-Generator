from __future__ import annotations

from app.models import BookBrief, InsertChapterRequest, Tone
from app.workflow import BookWorkflow, insert_chapter_and_repair, regenerate_chapter
from app.models import RegenerateChapterRequest


def test_generate_small_book():
    brief = BookBrief(
        topic="Personal Finance",
        reader_profile="Beginners",
        tone=Tone.conversational,
        genre="Non-fiction",
        chapters=2,
        words_per_chapter=350,
    )
    state = BookWorkflow().generate(brief)
    assert state.artifacts is not None
    assert state.artifacts.docx_path.exists()
    assert state.artifacts.pdf_path.exists()
    assert state.artifacts.evaluation_path.exists()
    for chapter in state.edited.values():
        paragraphs = [p.strip().lower() for p in chapter.body.split("\n\n") if p.strip()]
        assert len(paragraphs) == len(set(paragraphs))


def test_regenerate_chapter_tone():
    brief = BookBrief(topic="Personal Finance", reader_profile="Beginners", tone=Tone.conversational, genre="Non-fiction", chapters=3, words_per_chapter=350)
    state = BookWorkflow().generate(brief)
    result = regenerate_chapter(RegenerateChapterRequest(run_id=state.run_id, chapter_number=2, tone=Tone.witty))
    assert result["chapter"]["chapter_number"] == 2
    assert result["chapter"]["body"]


def test_insert_chapter_repairs_outputs():
    brief = BookBrief(topic="Personal Finance", reader_profile="Beginners", tone=Tone.conversational, genre="Non-fiction", chapters=2, words_per_chapter=350)
    state = BookWorkflow().generate(brief)
    result = insert_chapter_and_repair(
        InsertChapterRequest(run_id=state.run_id, after_chapter=1, title="A New Middle", summary="Inserted continuity test.")
    )
    assert result["chapters"] == 3
    assert result["docx_path"]


def test_story_brief_generates_story_prose_without_duplicate_paragraphs():
    brief = BookBrief(
        topic="A quiet mystery in a hill town",
        reader_profile="Young adults",
        tone=Tone.storyteller,
        genre="Novella",
        chapters=1,
        words_per_chapter=700,
        recurring_characters=["Mira", "Jonas"],
        additional_context="cozy mystery with emotional stakes",
    )
    state = BookWorkflow().generate(brief)
    chapter = next(iter(state.edited.values()))
    paragraphs = [p.strip().lower() for p in chapter.body.split("\n\n") if p.strip()]
    assert len(paragraphs) == len(set(paragraphs))
    assert "mira" in chapter.body.lower()
    assert "jonas" in chapter.body.lower()
    assert "clock" in chapter.body.lower() or "mystery" in chapter.body.lower()
