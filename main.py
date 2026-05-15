from __future__ import annotations

import argparse
import json

import uvicorn

from app.api import app
from app.models import BookBrief, InsertChapterRequest, RegenerateChapterRequest, Tone
from app.workflow import BookWorkflow, insert_chapter_and_repair, regenerate_chapter


def demo() -> None:
    brief = BookBrief(
        topic="Personal Finance",
        reader_profile="Beginners",
        tone=Tone.conversational,
        genre="Non-fiction",
        chapters=10,
        words_per_chapter=2500,
    )
    state = BookWorkflow().generate(brief)
    print(json.dumps(state.artifacts.model_dump() if state.artifacts else {"run_id": state.run_id}, default=str, indent=2))


def demo_suite() -> None:
    test_a = BookBrief(topic="Personal Finance", reader_profile="Beginners", tone=Tone.conversational, genre="Non-fiction", chapters=10, words_per_chapter=2500)
    state_a = BookWorkflow().generate(test_a)
    print(f"Test A run_id={state_a.run_id}")

    test_b = BookBrief(topic="The Clockmaker's Debt", reader_profile="General readers", tone=Tone.storyteller, genre="Novella", chapters=5, words_per_chapter=1200, recurring_characters=["Mira", "Jonas"])
    state_b = BookWorkflow().generate(test_b)
    print(f"Test B run_id={state_b.run_id}")

    for tone in [Tone.academic, Tone.motivational, Tone.witty]:
        result = regenerate_chapter(RegenerateChapterRequest(run_id=state_a.run_id, chapter_number=3, tone=tone))
        print(f"Test C regenerated chapter 3 in {tone.value}: {len(result['chapter']['body'].split())} words")

    repaired = insert_chapter_and_repair(
        InsertChapterRequest(
            run_id=state_a.run_id,
            after_chapter=4,
            title="When Life Interrupts the Plan",
            summary="A bridge chapter about adapting budgets and goals when reality changes.",
        )
    )
    print(f"Test D repaired run_id={repaired['run_id']} chapters={repaired['chapters']}")


def cli() -> None:
    parser = argparse.ArgumentParser(description="Multi-agent AI book generation system")
    parser.add_argument("command", choices=["serve", "demo", "demo-suite"], nargs="?", default="demo")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    if args.command == "serve":
        uvicorn.run(app, host=args.host, port=args.port)
    elif args.command == "demo-suite":
        demo_suite()
    else:
        demo()


if __name__ == "__main__":
    cli()

