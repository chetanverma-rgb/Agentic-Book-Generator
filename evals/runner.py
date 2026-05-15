from __future__ import annotations

import json
from pathlib import Path

from app.config import settings
from app.models import Tone
from evals.ai_tell_detector import score_ai_tells
from evals.callback_eval import score_callbacks
from evals.factuality_eval import score_factuality
from evals.structure_eval import score_structure
from evals.tone_eval import score_tone


def evaluate_run(run_id: str) -> dict:
    manuscript_path = settings.book_path / run_id / "manuscript.json"
    manuscript = json.loads(manuscript_path.read_text(encoding="utf-8"))
    full_text = "\n".join(chapter["body"] for chapter in manuscript.get("chapters", []))
    tone = Tone(manuscript["brief"]["tone"])
    report = {
        "run_id": run_id,
        "structure": score_structure(manuscript),
        "tone": score_tone(full_text + "\n" + str(manuscript.get("back_matter", [])), tone),
        "ai_tells": score_ai_tells(full_text),
        "callbacks": score_callbacks(manuscript),
        "factuality": score_factuality(manuscript),
    }
    scores = [section["score"] for key, section in report.items() if isinstance(section, dict) and "score" in section]
    report["overall_score"] = round(sum(scores) / len(scores), 3) if scores else 0.0
    path = settings.evaluation_path / f"{run_id}.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report

