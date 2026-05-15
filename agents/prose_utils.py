from __future__ import annotations

from app.models import BookBrief, ChapterDraft


def dedupe_paragraphs(text: str) -> str:
    paragraphs = [paragraph.strip() for paragraph in text.split("\n\n") if paragraph.strip()]
    seen: set[str] = set()
    kept: list[str] = []
    for paragraph in paragraphs:
        key = " ".join(paragraph.lower().split())
        if key in seen:
            continue
        seen.add(key)
        kept.append(paragraph)
    return "\n\n".join(kept)


def expand_without_repetition(brief: BookBrief, draft: ChapterDraft, stage: str) -> ChapterDraft:
    """Reach the target word count with varied prose blocks, then dedupe.

    This is an offline/demo safety net. Real model output can be shorter than
    requested, but repeating a filler paragraph is worse than missing the exact
    word count. These blocks vary by chapter, topic, tone, and context.
    """

    body = dedupe_paragraphs(draft.body)
    target = brief.words_per_chapter
    blocks = _expansion_blocks(brief, draft, stage)
    idx = 0
    while len(body.split()) < target and idx < len(blocks):
        body = f"{body}\n\n{blocks[idx]}"
        body = dedupe_paragraphs(body)
        idx += 1
    return draft.model_copy(update={"body": body, "word_count": len(body.split())})


def _expansion_blocks(brief: BookBrief, draft: ChapterDraft, stage: str) -> list[str]:
    topic = brief.topic.lower()
    audience = brief.reader_profile.lower()
    context = brief.additional_context.strip()
    context_sentence = f" For this brief, keep the focus on {context}." if context else ""
    characters = brief.recurring_characters or ["the reader", "a careful friend"]
    first = characters[0]
    second = characters[1] if len(characters) > 1 else "someone they trust"
    chapter = draft.chapter_number

    common = [
        (
            f"Picture {first} at the end of an ordinary week, not a dramatic turning point. "
            f"The question is not whether {topic} has suddenly become easy; it is whether one decision now has a name, a place, and a next step.{context_sentence}"
        ),
        (
            f"For {audience}, the useful move is to make the invisible visible. "
            f"Write the choice on paper, attach a number or deadline to it, and notice what becomes less vague once it is outside your head."
        ),
        (
            f"A second pass through the idea should feel calmer than the first. "
            f"If chapter {chapter} gives you a rule, test it against a normal Tuesday: a bill, a delay, a tempting shortcut, or a conversation with {second}."
        ),
        (
            f"The trade-off deserves plain language. You are usually choosing between comfort now, flexibility later, and the emotional cost of keeping too many loose ends open."
        ),
        (
            f"One practical checkpoint is enough: decide what you will review, when you will review it, and what would count as progress. "
            f"That keeps {topic} from becoming an abstract project with no handle."
        ),
        (
            f"The chapter's idea also needs a boundary. It should help you act, not invite you to monitor every detail of your life. "
            f"A good system leaves room for being human."
        ),
        (
            f"Before moving on, translate the concept into one sentence you would actually say out loud. "
            f"If it sounds stiff, simplify it. If it sounds honest, it is probably ready to use."
        ),
        (
            f"Continuity matters here. The decision in this chapter should make the next chapter easier to enter, because the book is building judgment rather than collecting tips."
        ),
    ]
    if brief.tone.value == "Storyteller":
        common.extend(
            [
                f"{first} does not solve everything in one scene. The better story is smaller: a pause, a clearer question, and one action taken before the old habit can gather speed.",
                f"By the time {second} appears in the conversation, the lesson has moved from advice into behavior. That is where a book begins to feel lived in.",
            ]
        )
    elif brief.tone.value == "Academic":
        common.extend(
            [
                f"Framed analytically, the chapter separates observation from intervention: first identify the pattern, then choose the smallest change likely to alter it.",
                f"The recommendation is intentionally bounded. A narrower action is easier to evaluate, revise, and connect to later chapters.",
            ]
        )
    elif brief.tone.value == "Witty":
        common.extend(
            [
                f"This is not the part where a spreadsheet puts on a cape. The win is quieter: fewer mysteries, fewer leaks, and one fewer decision ambushing you at dinner.",
                f"If the system requires heroic discipline, it is auditioning for the wrong job. Let it be boring enough to survive contact with real life.",
            ]
        )
    elif brief.tone.value == "Motivational":
        common.extend(
            [
                f"Start with the action that proves the chapter is yours. Momentum is built by evidence, and evidence begins with one completed step.",
                f"You are not waiting to become the kind of person who can handle this. You become that person through the next clear choice.",
            ]
        )
    return common

